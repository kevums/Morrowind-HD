#!/usr/bin/env python3
"""Apply the reviewed UI binding reuse to the native code shipped by WP1405."""
import argparse
import json
from pathlib import Path

from prepare_ui_program_reuse_wp1373 import (
    ROOT, HEADER, BACKEND, DEVICE, digest, header, backend, methods,
    foreign_bindings, invalidate_methods,
)

BASE = ROOT/'artifacts/diagnostics/wp1403-composition-order-nativepack-v1/candidate-identity.json'
BASE_SHA = '96bfe8e4530272f7d34af4f8d421d71e1bf3a072cd16302e4a2748ca9aeed4dc'
AUDIT = ROOT/'reports/renderer/wp1403-composition-order-native-audit-v1.json'
AUDIT_SHA = '7aa14ddf412e6c075e176406345bcb5b7abeeb78f6e19f74972066c3a131e862'
SEAL = ROOT/'reports/input/wp1403-native-completion-seal-v1.json'
SEAL_SHA = 'c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = digest(path)
        assert expected is None or actual == expected, str(path)
        assert str(path) not in checked or checked[str(path)] == actual, str(path)
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    audit = read(AUDIT, AUDIT_SHA)
    seal = read(SEAL, SEAL_SHA)
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    assert seal['candidate_sealed'] and seal['native_session_closed'] and seal['linked']
    assert seal['native_identity_sha256'] == BASE_SHA and seal['native_audit_sha256'] == AUDIT_SHA
    assert len(base['units']) == 45 and base['source_restored'] and base['inputs_unchanged']
    latest = read(base['source_manifest'], base['source_manifest_sha256'])
    controls = dict(base['retained_root_controls'])
    for row in latest['files']:
        controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    prior_path = ROOT/'artifacts/diagnostics/wp1373-ui-program-source-v1/source-manifest.json'
    prior = read(prior_path)
    prior_rows = {row['relative']: row for row in prior['files']}
    watch(ROOT/'tools/prepare_ui_program_reuse_wp1373.py')
    watch(__file__)
    root_before = {str(ROOT/rel): digest(ROOT/rel) for rel in (HEADER, BACKEND, DEVICE)}
    files, invalidations = [], {}
    for rel in (HEADER, BACKEND, DEVICE):
        row = controls[str(ROOT/rel)]
        control = watch(row['path'], row['sha256'])
        old = prior_rows[rel]
        for role in ('control', 'candidate'):
            watch(old[role], old[role+'_sha256'])
        source = control.read_text()
        if rel == HEADER:
            assert digest(control) == old['control_sha256']
            result = header(source)
        elif rel == BACKEND:
            assert digest(control) == old['control_sha256']
            result, invalidations[rel] = backend(source)
        else:
            names = foreign_bindings(source, 'RsxRenderDevice')
            assert names
            result = invalidate_methods(source, 'RsxRenderDevice', names,
                'mNativeWorld.invalidateUiProgramBinding();')
            invalidations[rel] = names
            # Preserve every current device operation, including WP1403 ordering.
            assert result.replace('        mNativeWorld.invalidateUiProgramBinding();\n', '') == source
        if rel != DEVICE:
            assert result.encode() == Path(old['candidate']).read_bytes()
        dest = out/'candidate'/rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(result.encode())
        files.append(dict(relative=rel, control=str(control), control_sha256=digest(control),
            candidate=str(dest), candidate_sha256=digest(dest)))
    engine = base['engine_applied_copies']
    for row in engine.values():
        watch(row['path'], row['sha256'])
    assert any('wp1402-cell-load-trace' in row['path'] for row in engine.values())
    assert any('wp1375-new-game' in row['path'] for row in engine.values())
    assert all(digest(path) == expected for path, expected in root_before.items())
    assert all(digest(path) == expected for path, expected in checked.items())
    manifest = dict(work_package='WP-1406', baseline=str(BASE), baseline_sha256=BASE_SHA,
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        native_audit=str(AUDIT), native_audit_sha256=AUDIT_SHA,
        native_seal=str(SEAL), native_seal_sha256=SEAL_SHA,
        baseline_source_manifest=base['source_manifest'],
        baseline_source_manifest_sha256=base['source_manifest_sha256'],
        prior_manifest=str(prior_path), prior_manifest_sha256=digest(prior_path),
        files=files, invalidation_methods=invalidations,
        retained_wait_diagnostics=True, retained_first_frame_gpu_diagnostics=True,
        retained_engine_sources=engine, retained_composition_order=True,
        backend_and_header_identical_to_reviewed_wp1373=True,
        device_unchanged_except_entry_invalidations=True,
        packet_state_and_draw_order_preserved=True, root_untouched=True,
        protected_root_sha256=root_before, checked_files_sha256=checked,
        compiled=False, runtime_tested=False, hardware_freeze_resolved=False,
        production_baseline_promoted=False)
    (out/'source-manifest.json').write_bytes((json.dumps(manifest, indent=2)+'\n').encode())
    print('WP1406_SOURCE_READY files=3 root_untouched=1 native_compiled=0', flush=True)


if __name__ == '__main__':
    main()
