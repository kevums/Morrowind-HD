"""Retain the original review and correct its cleanup/read-log ordering assumption."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'reports/input/wp1399-review-order-correction-v1.json'
    assert not output.exists()
    checked={}
    def watch(path):
        path=Path(path).resolve(strict=True)
        checked[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
        return path
    original=watch(ROOT/'reports/input/wp1399-save-preview-roundtrip-review-v1.json')
    report=json.loads(original.read_bytes())
    assert not report['passed']
    assert [k for k,v in report['checks'].items() if not v]==['post_reload_capture_uses_new_tile']
    source=watch(ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-source-v1/candidate/apps/openmw/mwstate/statemanagerimp.cpp')
    body=source.read_text().split('void MWState::StateManager::loadGame(',1)[1]
    assert body.index('cleanup();')<body.index('Log(Debug::Info) << "Reading save file "')
    derivations=[]
    def derive(source_name,output_name,changes):
        src=watch(ROOT/source_name); text=src.read_text(); substitutions=[]
        for old,new,count in changes:
            assert text.count(old)==count,(source_name,old,text.count(old))
            text=text.replace(old,new)
            substitutions.append(dict(old=old,new=new,count=count))
        dest=ROOT/output_name; assert not dest.exists(); dest.write_bytes(text.encode())
        watch(dest)
        derivations.append(dict(source=source_name,source_sha256=checked[str(src)],
            output=output_name,output_sha256=checked[str(dest)],changes=substitutions))
    derive('tools/check_save_preview_phases_wp1399.py','tools/check_save_preview_phases_wp1399_v2.py',[
        ("and loads[1]['line']<reclaim[0]['line']<pairs[1]['start_line']",
         "and pairs[0]['completed_line']<reclaim[0]['line']<loads[1]['line']<pairs[1]['start_line']",1)])
    derive('tools/assess_save_preview_roundtrip_wp1399.py','tools/assess_save_preview_roundtrip_wp1399_v2.py',[
        ('from check_save_preview_phases_wp1399 import review_previews','from check_save_preview_phases_wp1399_v2 import review_previews',1),
        ('wp1399-save-preview-roundtrip-review-v1.json','wp1399-save-preview-roundtrip-review-v2.json',1)])
    derive('tools/extract_save_preview_images_wp1399.py','tools/extract_save_preview_images_wp1399_v2.py',[
        ('wp1399-save-preview-roundtrip-review-v1.json','wp1399-save-preview-roundtrip-review-v2.json',1)])
    seal_correction="""    correction=read(ROOT/'reports/input/wp1399-review-order-correction-v1.json')
    for p,h in correction['checked_files_sha256'].items(): watch(p,h)
    for row in correction['derivations']:
        code=watch(ROOT/row['source'],row['source_sha256']).read_text()
        for change in row['changes']:
            assert code.count(change['old'])==change['count']; code=code.replace(change['old'],change['new'])
        assert watch(ROOT/row['output'],row['output_sha256']).read_bytes()==code.encode()
    contract=read(ROOT/'reports/input/wp1399-review-order-contract-v1.json')
    assert contract['passed'] and all(contract['checks'].values())
    for p,h in contract['checked_files_sha256'].items(): watch(p,h)
"""
    derive('tools/seal_save_preview_roundtrip_wp1399.py','tools/seal_save_preview_roundtrip_wp1399_v2.py',[
        ('wp1399-completion-seal-v1.json','wp1399-completion-seal-v2.json',1),
        ('wp1399-save-preview-roundtrip-review-v1.json','wp1399-save-preview-roundtrip-review-v2.json',1),
        ("    runner=read(EVIDENCE/'wp1399-save-preview-roundtrip-result.json')",seal_correction+"    runner=read(EVIDENCE/'wp1399-save-preview-roundtrip-result.json')",1)])
    watch(__file__)
    result=dict(work_package='WP-1399',original_review_retained=True,native_change=False,
        original_failure='Checker required read-log before cleanup; actual loadGame performs cleanup before the read-log.',
        corrected_order='First save complete, scene readback release, second read-log, second save capture.',
        derivations=derivations,checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1399_REVIEW_ORDER_CORRECTED original_report_retained=1 native_change=0')


if __name__=='__main__': main()
