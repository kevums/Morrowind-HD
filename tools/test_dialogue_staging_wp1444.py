"""Exercise actual finalization with real INFO ordering, overrides and deletion."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
SOURCE = ART / 'wp1444-traversal-source-v8'
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT = ART / 'wp1444-dialogue-staging-host-v1'

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=False)
    name = 'components/esm3/loaddial.cpp'
    text = (SOURCE / name).read_text()
    method = text[text.index('    void Dialogue::setUp()'):text.rfind('\n}')]
    fixture = OUT / 'finalize.cpp'
    fixture.write_text('#include <components/esm3/loaddial.hpp>\nnamespace ESM {\n' + method + '\n}\n')
    test = ROOT / 'tests/world/test_dialogue_staging_wp1444.cpp'
    command = ['g++', '-std=c++20', '-g', '-fsanitize=address,undefined', '-D__PSL1GHT__',
        '-I', str(SOURCE), '-I', str(ENGINE), str(fixture), str(test), '-o', str(OUT/'test')]
    subprocess.run(command, check=True)
    subprocess.run([str(OUT/'test')], check=True)
    control = OUT / 'retaining-control.cpp'
    control.write_text(fixture.read_text().replace('        mInfoOrder = {};', ''))
    control_command = list(command)
    control_command[control_command.index(str(fixture))] = str(control)
    control_command[-1] = str(OUT/'control')
    subprocess.run(control_command, check=True)
    run = subprocess.run([str(OUT/'control')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    (OUT/'control.log').write_text(run.stdout)
    assert run.returncode != 0 and 'mInfoOrder.getOrderedInfo().empty()' in run.stdout
    report = dict(passed=True, asan_ubsan=True, retained_control_rejected=True,
        source_sha256={name: digest(SOURCE/name), 'apps/openmw/mwscript/dialogueextensions.cpp':
            digest(SOURCE/'apps/openmw/mwscript/dialogueextensions.cpp')}, test_sha256=digest(test))
    (OUT/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    print('PASS finalized dialogue order/overrides/deletions/scripts/idempotence; duplicate-retaining control fails')

if __name__ == '__main__': main()
