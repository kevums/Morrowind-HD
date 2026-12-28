"""Adapt the retained object reproducer to the shipped WP1417 native identity."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT/'tools/compile_leaf_uniform_batch_v2_wp1408.py'
    output = ROOT/'tools/compile_map_sun_wp1420.py'
    report = ROOT/'reports/renderer/wp1420-compiler-derivation-v1.json'
    assert not output.exists() and not report.exists()
    raw = source.read_bytes()
    text = raw.decode().replace('\r\n', '\n')
    changes = []

    def replace(old, new, count=1):
        nonlocal text
        assert text.count(old) == count, (old, text.count(old))
        text = text.replace(old, new)
        changes.append(dict(old=old, new=new, count=count))

    replace('Reproduce the current render-leaf object and compile the per-leaf uniform candidate.',
        'Reproduce the shipped render-leaf object and compile the map-sun candidate.')
    replace("BASE = ROOT/'artifacts/diagnostics/wp1406-ui-reuse-current-nativepack-v1/candidate-identity.json'",
        "BASE = ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/candidate-identity.json'")
    replace("BASE_SHA = 'a7851f442701c94d0b25399cbfc9a4aa470179b291c13a8aee61eeb071742e90'",
        "BASE_SHA = 'b2ae2e093dc0fa0405cc59f7ee0d969490fa411e4f06342df15f3d503143f843'")
    replace("AUDIT = ROOT/'reports/renderer/wp1406-ui-reuse-current-native-audit-v1.json'",
        "AUDIT = ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json'")
    replace("AUDIT_SHA = '3041f63db804ef59ce156f6a36d52d7decf211d2114301a8631c2228d6f1d9eb'",
        "AUDIT_SHA = '908a95d9c8fba306909709bdfe0faa79f0a56dd9b7c5d5af53a938eef8326c4d'")
    replace("('actual_resolver_and_batch','exhaustive_semantics_passed','allocation_free',\n        'source_scope_verified','asan_ubsan_passed')",
        "('actual_world_state_resolver','actual_uniform_resolution','actual_ubo_resolution',\n        'control_reproduces_dropped_sun_override','camera_override_preserved',\n        'nonzero_point_counts_preserved','ubo_priority_preserved','source_scope_verified','asan_ubsan_passed')")
    replace("    prior=read(base['source_manifest'],base['source_manifest_sha256'])\n    for row in prior['files']:\n        controls[str((ROOT/row['relative']).resolve())]=watch(row['candidate'],row['candidate_sha256'])\n", '')
    replace('len(units)==45', 'len(units)==52')
    replace('rebuilt=1 retained=44', 'rebuilt=1 retained=51')
    replace('WP-1408', 'WP-1420', 2)
    replace('WP1408_', 'WP1420_', 2)
    output.write_bytes(text.encode())
    result = dict(work_package='WP-1420', source=str(source), source_sha256=hashlib.sha256(raw).hexdigest(),
        output=str(output), output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(), changes=changes,
        expected_rebuilt_objects=1, expected_retained_objects=51, root_baseline_built=False)
    report.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print('WP1420_COMPILER_DERIVED rebuilt=1 retained=51')


if __name__ == '__main__':
    main()
