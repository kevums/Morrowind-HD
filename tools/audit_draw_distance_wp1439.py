"""Select checked objects and verify candidate dependency compatibility."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies

ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / 'artifacts/diagnostics'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    candidate = ARTIFACTS / 'wp1439-draw-distance-source-v3'
    roots = [ARTIFACTS / ('wp1439-draw-distance-source-v' + str(i)) for i in (1, 2, 3)]
    selected = {}
    for directory in ('wp1439-draw-distance-objects-v1', 'wp1439-draw-distance-fog-objects-v2',
                      'wp1439-draw-distance-scene-objects-v3'):
        report = json.loads((ARTIFACTS / directory / 'result.json').read_text())
        assert report['passed']
        selected.update({unit['target']: unit for unit in report['units']})
    assert len(selected) == 14
    dependencies = set()
    for unit in selected.values():
        source = Path(unit['source'])
        assert digest(source) == unit['source_sha256']
        command = unit['command']
        obj = Path(command[command.index('-o') + 1])
        unit['object'] = str(obj)
        unit['object_sha256'] = digest(obj)
        for name in compiled_dependencies(obj):
            path = Path(name)
            for root in roots:
                if path.is_relative_to(root):
                    destination = candidate / path.relative_to(root)
                    if not destination.exists():
                        destination.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(path, destination)
                    assert digest(path) == digest(destination), (path, destination)
                    dependencies.add(destination)
                    break
    helper = ROOT / 'platform/ps3/world/ExteriorDrawDistance.hpp'
    assert digest(helper) == digest(candidate / helper.relative_to(ROOT))
    overlay = ROOT / 'overlays/openmw-0.51.0/wp1439-draw-distance.patch'
    assert digest(overlay) == digest(candidate / overlay.name)
    subprocess.run(['git', 'apply', '--check', '--reverse', '--unsafe-paths',
                    '--directory', str(candidate), str(overlay)], cwd=ROOT, check=True)
    host_path = ARTIFACTS / 'wp1439-draw-distance-host-v1/result.json'
    host = json.loads(host_path.read_text())
    assert host['passed'] and len(host['tests']) == 6
    result = dict(passed=True, candidate=str(candidate), host_report=str(host_path),
                  host_report_sha256=digest(host_path), host_tests=6, native_units=14,
                  checked_candidate_dependencies=len(dependencies),
                  dependency_sha256={str(p.relative_to(candidate)): digest(p) for p in sorted(dependencies)},
                  units=list(selected.values()), overlay_reverse_check=True,
                  linked=False, packaged=False, rpcs3_run=False, runtime_validated=False)
    output = ROOT / 'reports/renderer/wp1439-draw-distance-checks.json'
    output.write_text(json.dumps(result, indent=2) + '\n')
    print('PASS: six sanitizer checks, 14 native units,', len(dependencies), 'matching candidate inputs')


if __name__ == '__main__':
    main()
