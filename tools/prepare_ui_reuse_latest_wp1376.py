#!/usr/bin/env python3
"""Rebase the reviewed UI change onto v2.45, retaining both freeze diagnostics."""
import argparse
import json
from pathlib import Path

from prepare_ui_program_reuse_wp1373 import (
    ROOT, HEADER, BACKEND, DEVICE, digest, header, backend,
    foreign_bindings, invalidate_methods,
)
from prepare_first_frame_progress_wp1374 import candidate as gpu_diagnostic

BASE = ROOT/'artifacts/diagnostics/wp1375-new-game-nativepack-v1/candidate-identity.json'
BASE_SHA = 'f873420f05096ac9e20ad9779c95ff6ef4cd823e1c4376974d0570c8dbdac1a1'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists() and digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    audit_path = ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json'
    audit = json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    assert len(base['units']) == 41 and base['source_restored'] and base['inputs_unchanged']
    prior_path = ROOT/'artifacts/diagnostics/wp1373-ui-program-source-v1/source-manifest.json'
    prior = json.loads(prior_path.read_bytes())
    prior_rows = {r['relative']:r for r in prior['files']}
    files = []
    invalidations = {}
    for rel in (HEADER,BACKEND,DEVICE):
        control_row = base['retained_root_controls'][str(ROOT/rel)]
        control = Path(control_row['path'])
        assert digest(control) == control_row['sha256']
        old = prior_rows[rel]
        assert digest(old['control']) == old['control_sha256']
        assert digest(old['candidate']) == old['candidate_sha256']
        source = control.read_text()
        if rel == HEADER:
            assert digest(control) == old['control_sha256']
            result = header(source)
        elif rel == BACKEND:
            assert digest(control) == old['control_sha256']
            result,invalidations[rel] = backend(source)
        else:
            assert digest(control) == 'e0327b254c1d8b002620fb2a7948f721b0d80bd15003d7b9846096251b9492ec'
            names = foreign_bindings(source,'RsxRenderDevice')
            assert names == prior['invalidation_methods'][rel]
            result = invalidate_methods(source,'RsxRenderDevice',names,
                'mNativeWorld.invalidateUiProgramBinding();')
            invalidations[rel] = names
            # The two independent transformations must commute byte for byte.
            assert result == gpu_diagnostic(Path(old['candidate']).read_text())
            assert result.replace('        mNativeWorld.invalidateUiProgramBinding();\n','') == source
        if rel != DEVICE: assert result.encode() == Path(old['candidate']).read_bytes()
        dest = out/'candidate'/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(result.encode())
        files.append(dict(relative=rel,control=str(control),control_sha256=digest(control),
            candidate=str(dest),candidate_sha256=digest(dest)))
    # New Game diagnostic sources are unchanged inherited engine copies.
    engine = {}
    for path,row in base['engine_applied_copies'].items():
        if 'wp1375-new-game-source-v2' not in row['path']: continue
        assert digest(row['path']) == row['sha256']
        engine[path] = row
    assert len(engine) == 4
    manifest = dict(work_package='WP-1376',baseline=str(BASE),baseline_sha256=BASE_SHA,
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        native_audit=str(audit_path),native_audit_sha256=digest(audit_path),files=files,
        prior_manifest=str(prior_path),prior_manifest_sha256=digest(prior_path),
        invalidation_methods=invalidations,retained_wait_diagnostics=True,
        retained_first_frame_gpu_diagnostics=True,retained_new_game_engine_sources=engine,
        ui_and_gpu_transformations_commute=True,packet_state_and_draw_order_preserved=True,
        compiled=False,runtime_tested=False,hardware_freeze_resolved=False,
        production_baseline_promoted=False)
    (out/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1376_SOURCE_READY files=3 gpu_diagnostics_retained=1 new_game_sources_retained=4')


if __name__ == '__main__': main()
