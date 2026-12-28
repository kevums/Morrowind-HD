"""Compile every recorded consumer of the changed MainMenu class; no emulator."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment, recorded_dependencies
from relink_scene_heap_census_wp1313 import rule


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    header = str((args.source / 'apps/openmw/mwgui/mainmenu.hpp').resolve())
    dependencies = recorded_dependencies(ENGINE)
    targets = sorted(target for target, data in dependencies.items() if header in data['paths'])
    assert targets and all(dependencies[target]['valid'] for target in targets)
    baseline = json.loads(args.baseline.read_text())
    units = {unit['target']: unit for unit in baseline['units']}
    results = []
    for target in targets:
        command = list(units[target]['compile_command']) if target in units else rule(ENGINE, target)
        original = Path(command[command.index('-c') + 1])
        source = args.candidate / original.relative_to(args.source)
        if not source.exists():
            retained = baseline['engine_applied_copies'].get(str(original))
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(Path(retained['path']).read_bytes() if retained else original.read_bytes())
        output = args.output / Path(target).name
        command = isolated_compile(command, output)
        command[command.index('-c') + 1] = str(source)
        command[1:1] = ['-I', str(args.candidate)]
        command += ['-iquote', str(original.parent)]
        result = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (args.output / (output.name + '.log')).write_text(result.stdout)
        results.append(dict(target=target, source=str(source), command=command, passed=result.returncode == 0,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
        print(target, 'PASS' if result.returncode == 0 else result.stdout, flush=True)
    passed = all(row['passed'] for row in results)
    (args.output / 'result.json').write_text(json.dumps(dict(passed=passed, units=results,
        mainmenu_header_consumers=targets, rpcs3_run=False, linked=False, packaged=False), indent=2) + '\n')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
