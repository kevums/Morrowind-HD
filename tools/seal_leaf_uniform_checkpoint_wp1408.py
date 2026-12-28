"""Seal WP1408's source, host and compiled-object checkpoint without claiming runtime acceptance."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = {}

    def watch(path):
        path = Path(path).resolve(strict=True)
        checked[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        return path

    def load(path):
        return json.loads(watch(path).read_bytes())

    review = load(ROOT/'reports/renderer/wp1408-uniform-batch-native-review-v1.json')
    assert review['verification_passed'] and review['exact_control_reproduced'] and review['source_restored']
    assert (review['rebuilt_units'], review['retained_units']) == (1, 44)
    assert not review['linked'] and not review['runtime_tested']
    closure = load(ROOT/'reports/input/wp1408-native-closure-v1.json')
    assert closure['all_sessions_terminal'] and closure['shared_lease_available']
    assert closure['owned_build_runners_stopped'] and closure['lock_retained']
    for directory, pattern in (('tools', '*wp1408*'), ('scripts', '*wp1408*'),
        ('tests/renderer', '*wp1408*'), ('overlays/openmw-0.51.0', '*wp1408*'),
        ('reports/input', 'wp1408*'), ('reports/renderer', 'wp1408*')):
        for path in (ROOT/directory).glob(pattern):
            if path.is_file(): watch(path)
    watch(ROOT/'docs/wp1408-leaf-uniform-batch.md')
    for version in ('v1', 'v2', 'v3'):
        for stem in ('source', 'host'):
            folder = ROOT/f'artifacts/diagnostics/wp1408-leaf-uniform-batch-{stem}-{version}'
            for path in folder.rglob('*'):
                if path.is_file(): watch(path)
    for stem in ('native-plan-v1', 'native-objects-v2'):
        for path in (ROOT/f'artifacts/diagnostics/wp1408-leaf-uniform-batch-{stem}').rglob('*'):
            if path.is_file(): watch(path)
    compiled = load(ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-native-objects-v2/compiler-result.json')
    assert hashlib.sha256((ROOT/'artifacts/diagnostics/wp1408-leaf-uniform-batch-native-objects-v2/compiler-result.json').read_bytes()).hexdigest() == review['compiler_result_sha256']
    assert compiled['original_consumers_reproduced'] and compiled['all_consumers_compiled']
    output = ROOT/'reports/input/wp1408-checkpoint-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(dict(work_package='WP-1408', compiled_checkpoint_verified=True,
        rebuilt_units=1, retained_units=44, failed_attempts_preserved=True, source_restored=True,
        linked=False, runtime_tested=False, hardware_package_created=False,
        production_baseline_promoted=False, hardware_fps_verified=False, full_port_goal_complete=False,
        checked_files_sha256=checked), indent=2)+'\n').encode())
    print('WP1408_CHECKPOINT_SEALED files='+str(len(checked))+' linked=0 runtime=0')


if __name__ == '__main__':
    main()
