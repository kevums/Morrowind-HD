"""Compile changed units and every recorded scene.hpp consumer, without linking."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment, recorded_dependencies
from relink_scene_heap_census_wp1313 import rule


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'candidate', 'baseline', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--only', help='Recheck a changed unit after the full consumer build')
    args = parser.parse_args()
    for name in ('source', 'candidate', 'baseline', 'output'):
        setattr(args, name, getattr(args, name).resolve())
    args.output.mkdir(parents=True, exist_ok=False)
    baseline = json.loads(args.baseline.read_text())
    units = {u['target']: u for u in baseline['units']}
    dependencies = recorded_dependencies(ENGINE)
    header = str(args.source / 'apps/openmw/mwworld/scene.hpp')
    targets = {target for target, data in dependencies.items() if header in data['paths']}
    assert targets and all(dependencies[t]['valid'] for t in targets)
    for unit in ('mwworld/scene.cpp', 'mwgui/settingswindow.cpp', 'mwrender/renderingmanager.cpp'):
        targets.add('apps/openmw/CMakeFiles/openmw-lib.dir/' + unit + '.obj')
    if args.only:
        targets = {target for target in targets if args.only in target}
        assert targets

    def overlay(original):
        relative = original.relative_to(args.source)
        destination = args.candidate / relative
        if not destination.exists():
            retained = baseline['engine_applied_copies'].get(str(original))
            source = Path(retained['path']) if retained else original
            if retained:
                assert hashlib.sha256(source.read_bytes()).hexdigest() == retained['sha256']
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(source.read_bytes())
        return destination

    # Quote includes in transitive headers must see the changed nested vector
    # element layout as well; -I alone cannot override a sibling quote include.
    for target in targets:
        for name in dependencies.get(target, {}).get('paths', ()):
            path = Path(name)
            if path.is_relative_to(args.source) and path.suffix in ('.h', '.hpp', '.inl'):
                overlay(path)
    results = []
    print('Compiling', len(targets), 'units', flush=True)
    for index, target in enumerate(sorted(targets)):
        command = list(units[target]['compile_command']) if target in units else rule(ENGINE, target)
        original = Path(command[command.index('-c') + 1])
        source = overlay(original)
        output = args.output / (str(index) + '-' + Path(target).name)
        command = isolated_compile(command, output)
        command[command.index('-c') + 1] = str(source)
        command[1:1] = ['-I', str(args.candidate)]
        command += ['-iquote', str(original.parent)]
        result = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (args.output / (output.name + '.log')).write_text(result.stdout)
        results.append(dict(target=target, command=command, source=str(source), passed=result.returncode == 0,
                            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
        print(target, 'PASS' if result.returncode == 0 else result.stdout, flush=True)
    passed = all(u['passed'] for u in results)
    (args.output / 'result.json').write_text(json.dumps(dict(passed=passed, units=results,
        rpcs3_run=False, linked=False, packaged=False), indent=2) + '\n')
    if not passed:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
