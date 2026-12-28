"""Derive the current native link and audit for the verified single-leaf consumer."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    checkpoint = ROOT/'reports/input/wp1408-checkpoint-v1.json'
    seal = json.loads(checkpoint.read_bytes())
    for path, value in seal['checked_files_sha256'].items():
        assert digest(path) == value, path
    review = ROOT/'reports/renderer/wp1408-uniform-batch-native-review-v1.json'
    checked = json.loads(review.read_bytes())
    assert checked['verification_passed'] and checked['exact_control_reproduced']
    assert (checked['rebuilt_units'], checked['retained_units']) == (1, 44)
    rows = []

    def derive(source, output, edits):
        text = (ROOT/source).read_text()
        changes = []
        for old, new in edits:
            count = text.count(old)
            assert count, (source, old)
            text = text.replace(old, new)
            changes.append(dict(old=old, new=new, count=count))
        destination = ROOT/output
        if destination.suffix == '.py':
            ast.parse(text)
        if destination.exists():
            assert destination.read_bytes() == text.encode(), str(destination)
        else:
            destination.write_bytes(text.encode())
        rows.append(dict(source=source, source_sha256=digest(ROOT/source), output=output,
            output_sha256=digest(destination), changes=changes))

    common = [
        ('prepare_ui_reuse_current_wp1406', 'compile_leaf_uniform_batch_v2_wp1408'),
        ('wp1406-ui-reuse-current-review-v1.json', 'wp1408-uniform-batch-native-review-v1.json'),
        ('0814e7183d6212c0d9451ab744290ca83340fa29e809492cdd8830bffb060aed', digest(review)),
        ("review['verification_passed'] and review['baseline_sha256']==BASE_SHA",
         "review['verification_passed'] and review['exact_control_reproduced']"),
        ("'WP-1406'", "'WP-1408'"),
        ('len(targets) == 4', 'len(targets) == 1'),
        ('rebuilt_game_objects=4, retained_game_objects=41', 'rebuilt_game_objects=1, retained_game_objects=44'),
        ('openmw-wp1406', 'openmw-wp1408'),
        ('WP1406_', 'WP1408_'),
        ('rebuilt=4 retained=41', 'rebuilt=1 retained=44'),
    ]
    derive('tools/build_ui_reuse_current_wp1406.py', 'tools/build_leaf_uniform_batch_wp1408.py', [
        ('Link four UI reuse consumers while retaining current stereo, save and loading code.',
         'Link the per-leaf uniform object while retaining current UI, stereo, save and loading code.'),
        *common,
        ("    compiled = read(args.compiler_result)",
         "    compiled = read(args.compiler_result, review['compiler_result_sha256'])"),
    ])
    derive('scripts/link-ui-reuse-current-wp1406.sh', 'scripts/link-leaf-uniform-batch-wp1408.sh', [
        ('build_ui_reuse_current_wp1406.py', 'build_leaf_uniform_batch_wp1408.py'),
        ('wp1406-ui-reuse-current', 'wp1408-leaf-uniform-batch'),
        ('openmw-wp1406', 'openmw-wp1408'),
    ])
    derive('tools/audit_ui_reuse_current_wp1406.py', 'tools/audit_leaf_uniform_batch_wp1408.py', [
        ('Independently verify the UI reuse native build, dependency closure and retained code.',
         'Independently verify the leaf uniform native build, dependency closure and retained code.'),
        *[row for row in common if row[0] not in ('len(targets) == 4',
            'rebuilt_game_objects=4, retained_game_objects=41')],
        ("native['rebuilt_game_objects']==4 and native['retained_game_objects']==41",
         "native['rebuilt_game_objects']==1 and native['retained_game_objects']==44"),
        ('len(targets)==4', 'len(targets)==1'),
        ('len(changed)==3', 'len(changed)==1'),
        ("('asan_ubsan_passed','actual_submit_ui','actual_surface_invalidation',\n        'all_non_program_commands_identical','program_state_at_every_draw_identical')",
         "('asan_ubsan_passed','actual_resolver_and_batch','exhaustive_semantics_passed',\n        'allocation_free','source_scope_verified')"),
        ('scripts/link-ui-reuse-current-wp1406.sh', 'scripts/link-leaf-uniform-batch-wp1408.sh'),
        ('rebuilt_game_objects=4,retained_game_objects=41', 'rebuilt_game_objects=1,retained_game_objects=44'),
        ('control_objects_reproduced=4', 'control_objects_reproduced=1'),
    ])
    report = ROOT/'reports/input/wp1408-link-tool-derivation-v1.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1408', checkpoint_sha256=digest(checkpoint),
        native_review_sha256=digest(review), derivations=rows, linked=False,
        preparation_retry='First derivation stopped on an absent whitespace-specific audit token; '
            'two identical generated files retained and checked on retry. No build started.'), indent=2)+'\n').encode())
    print('WP1408_LINK_TOOLS_READY files=3 linked=0')


if __name__ == '__main__':
    main()
