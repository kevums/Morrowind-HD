"""Rebase the sealed preview change onto the retained native RSX declaration."""
import difflib
import hashlib
import json
from pathlib import Path

from inspect_save_preview_build_wp1392 import ROOT, BASE, BASE_SHA, SOURCE
from prepare_save_preview_wp1391 import transform

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    assert digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    prior=ROOT/'artifacts/diagnostics/wp1391-save-preview-source-v1/source-manifest.json'
    assert digest(prior)=='c1f27be94a1087dea955758a7db3a6f6c2e842a8cec231210c88c54bc2ba7686'
    old=json.loads(prior.read_bytes())
    host_path=ROOT/'reports/input/wp1391-save-preview-host-v1.json'
    host=json.loads(host_path.read_bytes())
    for p,h in host['checked_files_sha256'].items(): assert digest(p)==h,p
    assert all(host[k] for k in ('helper_tests_passed','asan_ubsan_passed',
        'actual_capture_body_tested','actual_dialog_body_tested','native_headers_compiled'))
    engine_identity=json.loads(Path(base['source_identity']).read_bytes())
    assert digest(base['source_identity'])==base['source_identity_sha256']
    out=ROOT/'artifacts/diagnostics/wp1392-save-preview-source-v2'
    assert not out.exists()
    rows=[]; chunks=[]
    for old_row in old['files']:
        relative=old_row['relative']
        for role in ('control','candidate'): assert digest(old_row[role])==old_row[role+'_sha256']
        control=Path(old_row['control'])
        if relative=='platform/ps3/rsx/RsxRenderDevice.hpp':
            retained=base['retained_root_controls'][str(ROOT/relative)]
            control=Path(retained['path']); assert digest(control)==retained['sha256']
        elif relative=='apps/openmw/mwgui/savegamedialog.cpp':
            retained=engine_identity['files'][relative]
            control=Path(retained['production']); assert digest(control)==retained['production_sha256']
        before=control.read_text(); after=transform(relative,before)
        if relative.endswith('savegamedialog.cpp'):
            # WP1391 used the parked diagnostic source; shipped control omits
            # its load-dispatch log. The tested preview section stays identical.
            prior_after=Path(old_row['candidate']).read_text()
            start='        // Reset the image for the case'
            assert after[after.index(start):]==prior_after[prior_after.index(start):]
            assert before.count('phase=load_dispatch')==0
        elif not relative.endswith('RsxRenderDevice.hpp'):
            assert after==Path(old_row['candidate']).read_text()
        row=dict(relative=relative,original=str(control),original_sha256=digest(control))
        for role,text in (('control',before),('candidate',after)):
            p=out/role/relative; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(text.encode())
            row[role]=str(p); row[role+'_sha256']=digest(p)
        rows.append(row)
        if relative.startswith('platform/'):
            chunks.append(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),
                fromfile='a/'+relative,tofile='b/'+relative)))
    patch=ROOT/'overlays/openmw-0.51.0/wp1392-ps3-save-preview-rsx.patch'
    if patch.exists(): assert patch.read_bytes()==''.join(chunks).encode()
    else: patch.write_bytes(''.join(chunks).encode())
    engine_patch=ROOT/'overlays/openmw-0.51.0/wp1392-ps3-save-preview-engine.patch'
    assert not engine_patch.exists()
    engine_patch.write_bytes(''.join(''.join(difflib.unified_diff(
        Path(r['control']).read_text().splitlines(True),Path(r['candidate']).read_text().splitlines(True),
        fromfile='a/'+r['relative'],tofile='b/'+r['relative'])) for r in rows if r['relative'].startswith('apps/')).encode())
    report=dict(work_package='WP-1392',baseline=str(BASE),baseline_sha256=BASE_SHA,
        prior_source_manifest=str(prior),prior_source_manifest_sha256=digest(prior),
        files=rows,preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        patch=str(patch),patch_sha256=digest(patch),host_result=str(host_path),host_result_sha256=digest(host_path),
        engine_patch=str(engine_patch),engine_patch_sha256=digest(engine_patch),
        actual_host_tested_bodies_unchanged=True,retained_rsx_header_restored=True,
        native_compiled=False,runtime_tested=False,hardware_freeze_resolved=False)
    (out/'source-manifest.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1392_SOURCE_REBASED retained_header=1 host_tested_bodies_unchanged=1',flush=True)

if __name__=='__main__': main()
