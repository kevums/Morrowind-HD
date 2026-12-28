"""Bind the bounded queue, closed playback/skip observations, and native identity."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    checked={}
    def local(p):
        p=str(p).replace('\\','/')
        if p.startswith('/mnt/f/'):p='F:/'+p[7:]
        elif p.startswith('/home/'):p='//wsl.localhost/Ubuntu-24.04'+p
        return Path(p)
    def read(p,h=None):
        p=local(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or h==actual,str(p);checked[str(p)]=actual;return raw
    def load(p,h=None):return json.loads(read(p,h))
    frozen=load(ROOT/'reports/input/wp1417-execution-inputs-v1.json')
    for p,h in frozen.items():read(ROOT/p,h)
    native=load(ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json')
    assert native['verification_passed'] and native['source_restored']
    assert native['control_objects_reproduced_exactly'] and not native['full_control_relink_performed']
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(4,48)
    assert (native['ps3_queued_frames'],native['intro_rgba_queue_ceiling_bytes'])==(2,3686400)
    for p,h in native['checked_files_sha256'].items():read(p,h)
    identity=load(ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/candidate-identity.json',native['native_identity_sha256'])
    compiled=load(identity['compiler_result'],identity['compiler_result_sha256'])
    assert compiled['original_controls_reproduced'] and compiled['all_consumers_compiled'] and compiled['inputs_unchanged']
    for p,h in compiled['checked_files_sha256'].items():read(p,h)
    for u in compiled['units']:
        read(u['candidate_object'],u['candidate_sha256']);read(u['candidate_object']+'.d',u['generated_dependencies_sha256'])
    assert set(compiled['changed_objects'])=={'videostate.cpp.obj','audiodecoder.cpp.obj','videoplayer.cpp.obj'}
    reviews={}
    for mode in ('full','skip'):
        report=load(ROOT/f'reports/input/wp1417-intro-{mode}-review-v1.json');reviews[mode]=report
        assert report['inherited_scoped_passed'] and not report['failed_checks']
        assert report['movie_mapping_observed'] and report['progress_stage_count']==40
        assert report['new_game_returned'] and report['image']
        assert report['natural_duration_consistent'] if mode=='full' else report['skip_timing_consistent']
        for p,h in report['checked_files_sha256'].items():read(p,h)
        visual=load(ROOT/f'reports/input/wp1417-intro-{mode}-visual-v1.json')
        assert visual['inspected_after_runtime_closure']
        read(ROOT/f'reports/input/wp1417-intro-{mode}-review-v1.json',visual['review_sha256'])
        assert visual['movie_frame_visually_verified'] if mode=='full' else visual['first_interior_and_name_prompt_visually_verified']
        read(visual['image'],visual['image_sha256'])
        evidence=ROOT/f'reports/runtime/wp1417-movie-queue-{mode}-0001'
        read(evidence/'host-closure.json',visual['closure_sha256'])
        closure=load(evidence/'host-closure.json');assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
        assert not closure['rpcs3_running'] and closure['exit_code']==0
        scoped=load(evidence/'wp1417-new-game-loader-result.json')
        assert all(scoped['checks'].values()) and scoped['passed']
        # The inherited shell session gate remains false; do not rewrite it.
        assert not scoped['inherited_base_passed']
    assert reviews['full']['eboot_sha256']==reviews['skip']['eboot_sha256']
    rejected=load(ROOT/'reports/input/wp1416-completion-v1.json')
    assert not rejected['runtime_passed'] and rejected['candidate_rejected_for_hardware']
    cleanup=load(ROOT/'reports/input/wp1417-rejected-scratch-cleanup-v1.json')
    assert cleanup['rejected_receipts_retained'] and cleanup['freed_bytes']==185500692
    for row in cleanup['removed_generated_archives']:assert not local(row['path']).exists()
    for revision in ('v1','v2'):
        load(ROOT/f'artifacts/diagnostics/wp1417-movie-queue-native-objects-{revision}/compiler-result.json')
    failed_link=load(ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v1/candidate-identity.json')
    assert not failed_link['link_passed'] and failed_link['inputs_unchanged']
    for directory in ('tools','scripts','tests/fixtures','reports/input','reports/renderer','overlays/openmw-0.51.0','docs'):
        for p in (ROOT/directory).glob('*1417*'):
            if p.is_file():read(p)
    target=ROOT/'reports/input/wp1417-completion-v1.json';assert not target.exists()
    result=dict(work_package='WP-1417',native_audit_passed=True,control_objects_reproduced_exactly=True,
        full_control_relink_performed=False,header_consumers_rebuilt=4,other_game_objects_retained=48,
        decoded_frame_queue_bound_bytes=3686400,desktop_queue_unchanged=True,
        ordinary_new_game_full_intro_passed=True,controller_start_skip_observed=True,
        native_intro_frame_visually_verified=True,first_interior_and_name_prompt_visually_verified=True,
        full_intro_seconds=reviews['full']['video_play_seconds'],skipped_intro_seconds=reviews['skip']['video_play_seconds'],
        estimated_skip_to_video_end_seconds=reviews['skip']['estimated_skip_to_video_end_seconds'],
        eboot_sha256=reviews['full']['eboot_sha256'],native_identity_sha256=native['native_identity_sha256'],
        all_owned_sessions_closed=True,prior_oom_candidate_remains_rejected=True,
        audible_output_verified=False,av_sync_verified=False,keyboard_skip_tested=False,
        physical_ps3_tested=False,hardware_freeze_resolved=False,current_stereo_retested=False,
        hardware_package_changed=False,latest_hardware_package='WP1414 v2.52',full_goal_complete=False,
        files_rehashed=len(checked),checked_files_sha256=checked)
    target.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1417_SEALED files='+str(len(checked))+' full_intro=1 start_skip=1 hardware=0')


if __name__=='__main__':main()
