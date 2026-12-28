"""Preserve the failed full-game observation and attribute the movie memory failure."""
import hashlib
import json
from pathlib import Path
import re

from assess_map_menu_wp1355 import records

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'reports/runtime/wp1416-intro-game-full-0001'


def main():
    checked={}
    def read(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();value=hashlib.sha256(raw).hexdigest()
        assert h is None or h==value,str(p);checked[str(p)]=value;return raw
    def load(n):return json.loads(read(EVIDENCE/n))
    closure=load('host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
    assert closure['exit_code']==1 and closure['guest_logs_read_only_after_exit']
    base=load('result.json');scoped=load('wp1416-new-game-loader-result.json');payload=load('post-run-payload-audit.json')
    assert not base['passed'] and not scoped['passed'] and payload['passed'] and payload['selected_rpcs3_stopped']
    assert base['new_game_start_failed'] and not base['live_guest_log_reads'] and not base['host_observation_completed']
    assert base['exit_code']==0 and not base['timed_out']
    owners=load('owner-movie-audit.json');assert all(row['passed'] for row in owners)
    inputs=json.loads(read(ROOT/'reports/input/wp1416-execution-inputs-v1.json'))
    for p,h in inputs.items():read(ROOT/p,h)
    tty=read(EVIDENCE/'TTY.log').decode('utf-8-sig',errors='replace')
    rpc=read(EVIDENCE/'RPCS3.log').decode('utf-8-sig',errors='replace')
    progress=records(read(EVIDENCE/'openmw_ps3_w1375_new_game_trace.txt').decode(),'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert progress==records(tty,'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert [int(r['sequence']) for r in progress]==list(range(1,35))
    stages={r['stage']:int(r['sampled_us']) for r in progress}
    assert 'video_play_begin' in stages and 'video_play_end' not in stages and 'world_start_complete' not in stages
    assert stages['new_game_exception']>stages['video_play_begin']
    assert 'OPENMW_PS3_UI_STAGING_OOM kind=texture width=640 height=480' in tty
    assert 'Native UI packet rejected with status 7 backend reason 0' in tty
    assert 'CELL_ENOMEM' in rpc and '0x1a000 available' in rpc
    assert 'owned-goty-v1/media/Video/mw_intro.bik' in rpc
    assert 'Failed to open video' not in tty and 'Unsupported codec' not in tty
    memory=records(tty,'OPENMW_PS3_WP1388_SCENE_CLEAR_MEMORY')
    assert int(memory[0]['kernel_free'])==106496
    assert 'before_available=23830528' in tty
    source=Path('//wsl.localhost/Ubuntu-24.04/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source/extern/osg-ffmpeg-videoplayer')
    header=read(source/'include/osg-ffmpeg-videoplayer/videostate.hpp').decode()
    cpp=read(source/'videostate.cpp').decode()
    assert '#define VIDEO_PICTURE_QUEUE_SIZE 50' in header
    assert 'std::array<VideoPicture, VIDEO_PICTURE_QUEUE_SIZE+1> pictq' in header
    assert 'constexpr AVPixelFormat kPixFmt = AV_PIX_FMT_RGBA;' in cpp
    assert 'this->pictq_windex = (this->pictq_windex+1) % this->pictq.size();' in cpp
    # Freeze the source actually responsible for the player, without editing it.
    copies=ROOT/'artifacts/diagnostics/wp1416-intro-memory-attribution-v1';assert not copies.exists();copies.mkdir()
    for name,data in (('videostate.hpp',header),('videostate.cpp',cpp)):
        p=copies/name;p.write_bytes(data.encode());read(p)
    for name in ('vgamepad.out','vgamepad.err','host-runtime-pid.json','commands/host-anchor.json',
                 'commands/0001.json','commands/0001.done.json','commands/0002.json','commands/0002.done.json',
                 'openmw_ps3_w1402_cell_load_trace.txt','openmw_ps3_w1413_reference_cache.txt'):
        read(EVIDENCE/name)
    assert not (EVIDENCE/'commands/0003.done.json').exists()
    assert not (EVIDENCE/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm').exists()
    result=dict(work_package='WP-1416',runtime_passed=False,rejected_for_hardware=True,
        runtime_eboot_sha256=scoped['eboot_sha256'],all_owned_sessions_closed=True,guest_logs_read_only_after_exit=True,
        failed_checks=[k for k,v in scoped['checks'].items() if not v],
        ordinary_new_game_selected=True,first_interior_body_completed=True,movie_file_opened=True,
        first_movie_allocation_to_new_game_exception_seconds=(stages['new_game_exception']-stages['video_play_begin'])/1e6,
        new_game_succeeded=False,menu_dispatch_return_is_exception_recovery=True,
        exception='Native UI packet rejected with status 7 backend reason 0',
        video_frame_allocation_failures=tty.count('av_image_alloc failed'),ui_texture_allocation_failures=tty.count('OPENMW_PS3_UI_STAGING_OOM'),
        kernel_free_at_scene_cleanup=106496,available_after_first_interior=23830528,
        decoded_frame_width=640,decoded_frame_height=480,bytes_per_pixel=4,
        queued_frames=50,extra_display_slot=1,rgba_queue_ceiling_bytes=51*640*480*4,
        proposed_ps3_queued_frames=2,proposed_rgba_queue_ceiling_bytes=3*640*480*4,
        source_attribution='The original player can allocate 51 full RGBA frames, exceeding the observed pre-playback kernel headroom. Runtime confirms frame allocation and UI staging OOM. Peak exact queue occupancy was not instrumented.',
        retry_loop_observed=True,skip_test_run=False,full_playback_verified=False,native_movie_frame_captured=False,
        physical_ps3_tested=False,hardware_freeze_resolved=False,hardware_package_changed=False,
        latest_hardware_package='WP1414 v2.52',checked_files_sha256=checked)
    target=ROOT/'reports/input/wp1416-intro-memory-failure-v1.json';assert not target.exists()
    target.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','failed_checks')},indent=2))


if __name__=='__main__':main()
