"""Seal the closed ordinary-save result without claiming hardware stereo success."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'reports/runtime/wp1399-save-preview-roundtrip-0001'
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    output=ROOT/'reports/input/wp1399-completion-seal-v2.json'; assert not output.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return path
    def read(path,expected=None): return json.loads(watch(path,expected).read_bytes())
    closure=read(EVIDENCE/'host-closure.json')
    assert all(closure[k] for k in ('owned_processes_stopped','exclusive_lease_probe_passed',
        'guest_logs_read_only_after_exit','shared_release_notified'))
    assert not closure['lock_deleted'] and closure['unified_exec_exit_code']==0
    review_path=ROOT/'reports/input/wp1399-save-preview-roundtrip-review-v2.json'
    review=read(review_path)
    assert review['passed'] and review['runtime_state']=='closed' and all(review['checks'].values())
    assert review['per_save_preview_review']['passed'] and review['screenshot_admission_required_for_this_map_test']
    native='670aa6d17c8e3af3c5fc239a0d846cce1ff10f636b36c0ca2bc3c72d88f48b13'
    eboot='7ae4d55a24c498e955c043fb2420dfae0dd1c0a3daa8941ff55716ed5f1446af'
    assert review['native_identity_sha256']==native and review['eboot_sha256']==eboot
    frozen=read(ROOT/'reports/input/wp1399-save-preview-roundtrip-inputs-v1.json')
    assert len(frozen)==27
    for p,h in frozen.items(): watch(p,h)
    for row in read(ROOT/'reports/input/wp1399-save-preview-roundtrip-tool-derivation-v1.json')['derivations']:
        text=watch(ROOT/row['source'],row['source_sha256']).read_text()
        for change in row['changes']:
            assert text.count(change['old'])==change['count']; text=text.replace(change['old'],change['new'])
        assert watch(ROOT/row['output'],row['output_sha256']).read_bytes()==text.encode()
    correction=read(ROOT/'reports/input/wp1399-review-order-correction-v1.json')
    for p,h in correction['checked_files_sha256'].items(): watch(p,h)
    for row in correction['derivations']:
        code=watch(ROOT/row['source'],row['source_sha256']).read_text()
        for change in row['changes']:
            assert code.count(change['old'])==change['count']; code=code.replace(change['old'],change['new'])
        assert watch(ROOT/row['output'],row['output_sha256']).read_bytes()==code.encode()
    contract=read(ROOT/'reports/input/wp1399-review-order-contract-v1.json')
    assert contract['passed'] and all(contract['checks'].values())
    for p,h in contract['checked_files_sha256'].items(): watch(p,h)
    runner=read(EVIDENCE/'wp1399-save-preview-roundtrip-result.json')
    assert runner['passed'] and all(runner['checks'].values())
    images=read(ROOT/'reports/input/wp1399-save-preview-images-v1.json')
    visual=read(ROOT/'reports/input/wp1399-save-preview-roundtrip-visual-v1.json')
    assert images['passed'] and len(images['preview_images'])==2 and images['lossless_frame_conversion']
    assert all(visual[k] for k in ('first_new_save_thumbnail_visible','second_new_save_thumbnail_visible',
        'ordinary_reload_returned_to_world','journal_entry_retained_visually','world_map_visible_after_reload',
        'original_native_images_inspected'))
    for p,h in images['checked_files_sha256'].items(): watch(p,h)
    for name in visual['observations']:
        record=read(EVIDENCE/Path(name).with_suffix('.json'))
        watch(EVIDENCE/name,record['image_sha256'])
    for p in (ROOT/'tools').glob('*wp1399.py'): ast.parse(watch(p).read_text(),filename=str(p))
    for name in ('wp1399-save-preview-roundtrip.md','current-handoff.md'): watch(ROOT/'docs'/name)
    report=dict(work_package='WP-1399',checkpoint_sealed=True,native_save_reload_preview_passed=True,
        per_save_preview_count=2,post_reload_fresh_tile_capture_passed=True,explored_map_pixels_retained=192,
        preserved_map_count=3,runner_check_count=len(runner['checks']),independent_check_count=len(review['checks']),
        native_identity_sha256=native,isolated_eboot_sha256=eboot,runtime_review_sha256=digest(review_path),
        no_new_native_build=True,shared_lease_released=True,hardware_package_promoted=False,
        physical_ps3_tested=False,hardware_freeze_resolved=False,full_goal_status='active',checked_files_sha256=checked)
    output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1399_CHECKPOINT_SEALED previews=2 maps=3 hardware_freezes_unresolved=1')


if __name__=='__main__': main()
