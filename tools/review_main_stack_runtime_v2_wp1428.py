"""Review closed New Game evidence, including all new placement spans."""
import hashlib
import json
from pathlib import Path
import re
from PIL import Image
from analyze_ps3_stereo_ppm import read_p6
from assess_map_menu_wp1355 import records
from assess_new_game_progress_wp1375 import STAGES
from review_startup_scripts_wp1412 import parse_trace

ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'reports/runtime/wp1428-main-stack-mono-0001'

def local(p):
    p=str(p)
    if p.startswith('/mnt/') and __import__('os').name=='nt': return Path(p[5].upper()+':/'+p[7:])
    return Path(p)

def main():
    checked={}
    def read(p,h=None):
        p=local(p).resolve(strict=True); raw=p.read_bytes(); sha=hashlib.sha256(raw).hexdigest()
        assert h is None or sha==h,str(p)
        checked[str(p)]=sha; return raw
    def load(p): return json.loads(read(p))
    closure=load(E/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed'] and not closure['rpcs3_running']
    base=load(E/'result.json'); scoped=load(E/'wp1428-new-game-loader-result.json')
    payload=load(E/'post-run-payload-audit.json'); boot=load(E/'boot-isolation.json'); native=load(E/'native-audit.json')
    assert payload['selected_rpcs3_stopped'] and payload['passed'] and (payload['payload_count'],payload['owner_count'])==(399,6)
    assert base['eboot_sha256']==scoped['eboot_sha256']==boot['eboot_sha256']
    assert boot['native_identity_sha256']==native['native_identity_sha256'] and native['verification_passed']
    frozen=load(ROOT/'reports/input/wp1428-loader-inputs-v1.json')
    for p,h in frozen.items(): read(p,h)
    for dst,src in [('executed-runner.ps1','scripts/run-main-stack-rpcs3-wp1428.ps1'),
        ('executed-helper.py','scripts/wp1428-new-game-pad.py'),('executed-base-runner.ps1','scripts/run-game-shell-rpcs3-wp1370.ps1')]:
        assert read(E/dst)==read(ROOT/src)
    schedule=load(ROOT/'tests/fixtures/wp1428-new-game-loader-sequence.json'); receipts=[]
    assert len(schedule)==3 and schedule[0]['duration_ms']==180
    for i,planned in enumerate(schedule,1):
        raw=read(E/f'commands/{i:04d}.json'); receipt=load(E/f'commands/{i:04d}.done.json')
        assert json.loads(raw)==dict(sequence=i,**planned)
        assert receipt['command_sha256']==hashlib.sha256(raw).hexdigest() and receipt['axes_neutral_after'] and not receipt['guest_log_read']
        receipts.append(receipt)
    tty=read(E/'TTY.log').decode('utf-8-sig')
    ng=records(read(E/'openmw_ps3_w1375_new_game_trace.txt').decode(),'OPENMW_PS3_NEW_GAME_PROGRESS')
    trace,spans=parse_trace(read(E/'openmw_ps3_w1412_startup_scripts.txt').decode())
    bullet=[]; bullet_stack=[]; bullet_spans=[]
    for line in read(E/'openmw_ps3_w1428_bullet_sweep.txt').decode().splitlines():
        r=dict(p.split('=',1) for p in line.split()[1:]); bullet.append(r)
        assert int(r['sequence'])==len(bullet) and r['lost']==r['dropped']=='0'
        if r['event']=='begin':
            assert r['parent']==(bullet_stack[-1]['span'] if bullet_stack else '0')
            bullet_stack.append(r)
        else:
            b=bullet_stack.pop(); assert r['span']==b['span'] and r['result']=='1'
            bullet_spans.append(dict(phase=r['phase'],detail=r['script'],seconds=(int(r['sampled_us'])-int(b['sampled_us']))/1e6))
    assert not bullet_stack and bullet[-1]['phase']=='startup' and bullet[-1]['result']=='1'
    assert bullet[1]['script'].endswith('_b_1048576')
    assert int(bullet[1]['script'].split('_')[1])>900000
    phases={r['phase'] for r in bullet}
    assert {'stack_available','query_shape','sweep_enter','profile_hook','sweep_velocity','temporal_aabb',
        'sweep_callback_setup','sweep_broadphase','dbvt_thread_index','dbvt_tree_0','dbvt_tree_1','candidate_object','object_query'}<=phases
    placement=[s for s in spans if s['script']=='player_placement']
    ground=[s for s in spans if s['script']=='ground_query']
    ground_phases={'physics_actor_lookup','physics_probe_flags','physics_movement_solver','solver_actor_offset','solver_find_ground','solver_ground_flag','solver_floor_ray','sweep_setup','bullet_convex_sweep','ground_sweep_helper'}
    required={'world_move','world_interior','scene_interior','interior_container_scripts','move_container_scripts',
        'move_console_ptr','move_global_ptrs','move_rendering','move_physics','player_moved','world_rotate',
        'rotation_scene','world_adjust','adjust_conditions','adjust_trace_down','adjust_move','chargen_weather'}
    times={r['stage']:int(r['sampled_us'])/1e6 for r in ng}
    movie=times.get('video_play_end',0)-times.get('video_play_begin',0)
    ppm=E/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm'; raw=read(ppm)
    width,height,pixels=read_p6(ppm)
    marker=records(read(E/'openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt').decode(),'OPENMW_PS3_NATIVE_WORLD_READBACK')
    assert len(marker)==1 and (width,height)==(1280,720)
    fnv=1469598103934665603
    for b in pixels: fnv=((fnv^b)*1099511628211)&0xffffffffffffffff
    assert int(marker[0]['image_hash'],16)==fnv and marker[0]['image_written']=='1' and int(marker[0]['image_bytes'])==len(raw)
    png=E/'new-game-placement.verified.png'; assert not png.exists()
    Image.frombytes('RGB',(width,height),pixels).save(png)
    with Image.open(png) as im: assert im.convert('RGB').tobytes()==pixels
    read(png)
    checks=dict(scoped['checks'])
    checks.update(bullet_trace_complete=True,bullet_internal_phases_verified=True,all_main_stack_phases=ground_phases<={s['phase'] for s in ground},
        all_main_stack_spans_successful=bool(ground) and all(s['result']==1 for s in ground),
        exact_ordered_new_game_stages=[r['stage'] for r in ng]==list(STAGES),
        no_live_guest_reads=not base['live_guest_log_reads'],
        all_required_placement_spans=required<={s['phase'] for s in placement},
        all_placement_spans_successful=bool(placement) and all(s['result']==1 for s in placement),
        complete_startup_trace=trace[-1]['phase']=='startup' and trace[-1]['result']==1,
        full_intro_sampled_duration=55<=movie<=75,
        native_capture_verified=True,payloads_and_owner_files_preserved=True,
        no_intro_allocation_failure=not re.search(r'av_image_alloc failed|UI_STAGING_OOM|Fatal error:|CELL_ENOMEM',tty))
    read(__file__)
    report=dict(work_package='WP-1428',eboot_sha256=base['eboot_sha256'],scoped_passed=all(checks.values()),
        checks=checks,failed_checks=[k for k,v in checks.items() if not v],checks_total=len(checks),
        checks_passed=sum(bool(v) for v in checks.values()),movie_seconds=movie,
        bullet_records=len(bullet),bullet_spans=bullet_spans,placement_spans=placement,main_stack_spans=ground,startup_records=len(trace),all_owned_sessions_closed=True,
        frame_fnv_verified=True,lossless_conversion_verified=True,native_image=str(png),
        framebuffer_visually_inspected=False,physical_ps3_tested=False,hardware_freeze_resolved=False,
        full_character_creation_tested=False,command_receipts=receipts,checked_files_sha256=checked)
    out=ROOT/'reports/input/wp1428-loader-review-v1.json'; assert not out.exists()
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('scoped_passed','failed_checks','checks_total','movie_seconds','startup_records','native_image')}))
    assert report['scoped_passed']

if __name__=='__main__': main()
