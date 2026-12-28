"""Read closed runtime evidence; keep playback, presentation and skip claims separate."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=('full','skip'),required=True)
    args=parser.parse_args()
    evidence=ROOT/f'reports/runtime/wp1417-movie-queue-{args.mode}-0001'
    target=ROOT/f'reports/input/wp1417-intro-{args.mode}-review-v1.json';assert not target.exists()
    checked={}
    def read(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or h==actual,str(p);checked[str(p)]=actual;return raw
    def load(n):return json.loads(read(evidence/n))
    closure=load('host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
    assert closure['guest_logs_read_only_after_exit']
    base=load('result.json');scoped=load('wp1417-new-game-loader-result.json');payload=load('post-run-payload-audit.json')
    native=load('native-audit.json');identity=load('hardware-stage-identity.json');boot=load('boot-isolation.json')
    assert base['eboot_sha256']==scoped['eboot_sha256']==identity['eboot_sha256']
    assert native['native_identity_sha256']==identity['native_identity_sha256']==boot['native_identity_sha256']
    assert payload['selected_rpcs3_stopped'] and payload['passed']
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    owners=load('owner-movie-audit.json');assert all(row['passed'] for row in owners)
    derivation=json.loads(read(ROOT/'reports/input/wp1417-runtime-derivation-v1.json'))
    for p,h in derivation['checked_files_sha256'].items():read(ROOT/p,h)
    for copy,original in (('executed-runner.ps1','scripts/run-movie-queue-rpcs3-wp1417.ps1'),
                          ('executed-helper.py','scripts/wp1417-intro-pad.py'),
                          ('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')):
        assert read(evidence/copy)==read(ROOT/original)
    schedule=json.loads(read(ROOT/f'tests/fixtures/wp1417-intro-{args.mode}-sequence.json'))
    commands=[]
    for i,planned in enumerate(schedule,1):
        raw=read(evidence/f'commands/{i:04d}.json');receipt=load(f'commands/{i:04d}.done.json')
        assert json.loads(raw)==dict(sequence=i,**planned)
        assert receipt['command_sha256']==hashlib.sha256(raw).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
        commands.append(receipt)
    tty=read(evidence/'TTY.log').decode('utf-8-sig',errors='replace')
    rpc=read(evidence/'RPCS3.log').decode('utf-8-sig',errors='replace')
    progress=records(read(evidence/'openmw_ps3_w1375_new_game_trace.txt').decode(),'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert progress==records(tty,'OPENMW_PS3_NEW_GAME_PROGRESS')
    assert [int(row['sequence']) for row in progress]==list(range(1,len(progress)+1))
    stages={row['stage']:int(row['sampled_us'])/1e6 for row in progress}
    duration=stages.get('video_play_end',0)-stages.get('video_play_begin',0) if 'video_play_end' in stages and 'video_play_begin' in stages else None
    # This estimate aligns the first menu-sound trace with the timed Cross
    # press. It is not an independent host/guest clock synchronization proof.
    offset=commands[0]['started_seconds']-stages['menu_sound_begin'] if 'menu_sound_begin' in stages else None
    estimated_end=stages['video_play_end']+offset if offset is not None and 'video_play_end' in stages else None
    skip_input_end_delta=estimated_end-commands[1]['started_seconds'] if args.mode=='skip' and estimated_end is not None else None
    ppm=evidence/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm'
    image=None
    if ppm.exists():
        read(ppm);width,height,pixels=read_p6(ppm);out=evidence/'intro-observation.png'
        assert not out.exists();Image.frombytes('RGB',(width,height),pixels).save(out)
        read(out);image=dict(path=str(out),width=width,height=height,visually_inspected=False)
    result=dict(work_package='WP-1417',mode=args.mode,eboot_sha256=identity['eboot_sha256'],
        inherited_scoped_passed=scoped['passed'],failed_checks=[k for k,v in scoped['checks'].items() if not v],
        movie_mapping_observed=('owned-goty-v1/media/Video/mw_intro.bik' in rpc),movie_bink_metadata_observed=('bink' in tty and 'binkaudio_rdft' in tty),
        progress_stage_count=len(progress),new_game_returned='menu_dispatch_return' in stages,
        video_play_seconds=duration,estimated_video_end_host_seconds=estimated_end,
        estimated_skip_to_video_end_seconds=skip_input_end_delta,commands=commands,image=image,
        natural_duration_consistent=(duration is not None and 55<=duration<=75) if args.mode=='full' else None,
        skip_timing_consistent=(duration is not None and 0<duration<55 and skip_input_end_delta is not None and -.25<=skip_input_end_delta<=5) if args.mode=='skip' else None,
        physical_ps3_tested=False,audible_output_verified=False,av_sync_verified=False,
        keyboard_skip_tested=False,hardware_freeze_resolved=False,checked_files_sha256=checked)
    target.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k not in ('checked_files_sha256','commands')},indent=2))


if __name__=='__main__':main()
