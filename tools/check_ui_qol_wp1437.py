"""Cross-compile UI changes to isolated objects without running an emulator."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--only', help='Compile only targets containing this string')
    parser.add_argument('--baseline', type=Path, help='Use retained per-unit compiler flags and include paths')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    targets = [
        'apps/openmw/CMakeFiles/openmw-lib.dir/mwgui/windowmanagerimp.cpp.obj',
        'apps/openmw/CMakeFiles/openmw-lib.dir/mwgui/loadingscreen.cpp.obj',
        'components/CMakeFiles/components.dir/home/kevums/.cache/openmw-ps3/repo-link/platform/ps3/osg/OsgMyGuiBridge.cpp.obj',
        'components/CMakeFiles/components.dir/myguiplatform/myguirendermanager.cpp.obj',
    ]
    results = []
    baseline = json.loads(args.baseline.read_text()) if args.baseline else {}
    units = {unit['target']: unit for unit in baseline.get('units', [])}
    for target in targets:
        if args.only and args.only not in target:
            continue
        command = list(units[target]['compile_command']) if target in units else rule(ENGINE, target)
        original = Path(command[command.index('-c') + 1])
        source = args.candidate / 'apps/openmw/mwgui' / original.name
        root = Path(__file__).resolve().parents[1]
        if original.resolve().is_relative_to(root):
            source = args.candidate / original.resolve().relative_to(root)
        output = args.output / Path(target).name
        command = isolated_compile(command, output)
        command[1:1] = ['-I', str(args.candidate)]
        if source.exists():
            command[command.index('-c') + 1] = str(source)
            command += ['-iquote', str(original.parent)]
        else:
            source = original
        completed = subprocess.run(command, cwd=ENGINE, env=sdk_environment(command),
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (args.output / (output.name + '.log')).write_text(completed.stdout)
        results.append(dict(target=target, source=str(source), command=command,
                            passed=completed.returncode == 0,
                            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
        print(target, 'PASS' if completed.returncode == 0 else completed.stdout, flush=True)
    (args.output / 'result.json').write_text(json.dumps(dict(units=results,
        passed=all(row['passed'] for row in results), rpcs3_run=False, linked=False), indent=2) + '\n')
    if not all(row['passed'] for row in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
