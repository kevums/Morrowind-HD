"""Compile all combined UI/streaming consumers against one retained header tree."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

from build_ui_streaming_hardware_wp1440 import ROOT, ART, BASE, digest
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
PRIOR = ART / 'wp1439-draw-distance-source-v3'
OUT = ART / 'wp1440-ui-streaming-objects-v1'
CANDIDATE = ART / 'wp1440-ui-streaming-source-v1'


def main():
    assert not (OUT / 'result.json').exists(), 'Refusing to replace compiled output'
    baseline = json.loads(BASE.read_text())
    selected = {}
    for path in (ART / 'wp1437-ui-qol-retained-objects-v2/result.json',
                 ART / 'wp1438-mainmenu-objects-v2/result.json',
                 ROOT / 'reports/renderer/wp1439-draw-distance-checks.json'):
        report = json.loads(path.read_text())
        assert report['passed']
        selected.update({u['target']: u for u in report['units']})
    roots = [p for p in ART.iterdir() if p.name.startswith(('wp1437-ui-qol-source-',
             'wp1438-mainmenu-source-', 'wp1439-draw-distance-source-'))]
    if not CANDIDATE.exists():
        shutil.copytree(PRIOR, CANDIDATE)
    OUT.mkdir(exist_ok=True)
    overrides = baseline['engine_applied_copies'] | baseline['retained_root_controls']
    copied = set()

    def copy_input(path):
        path = Path(os.path.normpath(path))
        alias = Path('/home/kevums/.cache/openmw-ps3/repo-link')
        if path.is_relative_to(alias):
            path = ROOT / path.relative_to(alias)
        for root in roots + [SOURCE, ROOT]:
            if path.is_relative_to(root):
                relative = path.relative_to(root)
                destination = CANDIDATE / relative
                if destination in copied:
                    return destination
                if not destination.exists():
                    original = (ROOT if relative.parts[0] == 'platform' else SOURCE) / relative
                    retained = overrides.get(str(original))
                    source = Path(retained['path']) if retained else path
                    if retained:
                        assert digest(source) == retained['sha256']
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, destination)
                copied.add(destination)
                return destination
        return None

    print('WP1440: preparing consistent headers for 19 units', flush=True)
    dependencies = set()
    for unit in selected.values():
        command = unit['command']
        obj = command[command.index('-o') + 1]
        raw = Path(str(obj) + '.d').read_text().replace('\\\n', ' ')
        for name in shlex.split(raw.partition(':')[2]):
            path = Path(name)
            dependencies.add(path if path.is_absolute() else ENGINE / path)
    for path in dependencies:
        copy_input(path)
    results = []
    for index, (target, unit) in enumerate(selected.items()):
        source = copy_input(unit['source'])
        assert source is not None
        output = OUT / str(index) / Path(target).name
        output.parent.mkdir(exist_ok=True)
        assert not output.exists(), 'Refusing to replace compiled object'
        command = isolated_compile(unit['command'], output)
        command[command.index('-c') + 1] = str(source)
        command[1:1] = ['-I', str(CANDIDATE)]
        result = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (output.parent / 'compile.log').write_text(result.stdout)
        row = dict(target=target, source=str(source), source_sha256=digest(source),
                   object=str(output), command=command, passed=result.returncode == 0)
        if row['passed']:
            row['object_sha256'] = digest(output)
        results.append(row)
        print(target, 'PASS' if row['passed'] else result.stdout, flush=True)
        (OUT / 'result.json').write_text(json.dumps(dict(passed=all(u['passed'] for u in results)
            and len(results) == 19, units=results, linked=False, rpcs3_run=False), indent=2) + '\n')
        if not row['passed']:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
