"""Replace only the two UI consumers in the coherent WP1440 native object set."""
import json
import subprocess
from pathlib import Path
from build_ui_streaming_hardware_wp1440 import ROOT, ART, digest
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment

SOURCE = ART / 'wp1442-working-set-source-v1'
OUT = ART / 'wp1442-working-set-objects-v1'

def main():
    assert not OUT.exists()
    OUT.mkdir()
    prior = json.loads((ART / 'wp1441-ui-refinement-objects-v1/result.json').read_text())
    assert prior['passed'] and len(prior['units']) == 19
    rows = []
    for index, unit in enumerate(prior['units']):
        assert digest(unit['object']) == unit['object_sha256']
        assert digest(unit['source']) == unit['source_sha256']
        if Path(unit['source']).name in ('scene.cpp', 'renderingmanager.cpp'):
            source = SOURCE / 'apps/openmw' / ('mwworld' if Path(unit['source']).name == 'scene.cpp' else 'mwrender') / Path(unit['source']).name
            output = OUT / str(index) / Path(unit['target']).name
            output.parent.mkdir()
            command = isolated_compile(unit['command'], output)
            command[command.index('-c') + 1] = str(source)
            command[1:1] = ['-I', str(SOURCE)]
            run = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            (output.parent / 'compile.log').write_text(run.stdout)
            print(unit['target'], run.returncode, run.stdout[-4000:], flush=True)
            run.check_returncode()
            unit = dict(unit, source=str(source), source_sha256=digest(source),
                object=str(output), object_sha256=digest(output), command=command, passed=True)
        rows.append(unit)
    (OUT / 'result.json').write_text(json.dumps(dict(passed=True, units=rows,
        recompiled_units=2, retained_units=17, rpcs3_run=False), indent=2)+'\n')

if __name__ == '__main__':
    main()
