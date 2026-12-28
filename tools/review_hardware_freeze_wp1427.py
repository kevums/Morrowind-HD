"""Preserve the supplied physical-PS3 batch and report its last completed boundaries."""
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('C:/Users/Kevums/Downloads')
OUT=ROOT/'reports/hardware/wp1427-new-game-freeze-20260926'
NAMES=['openmw_ps3_w1426_'+s+'.txt' for s in (
    'video_transition_trace','engine_constructor_trace','entry','frame_lifecycle','handoff_trace',
    'pregame_handoff','rsx_init_trace','rsx_sink','sdl_initialization_trace','startup_trace','video_confirmation_trace')]
NAMES += ['openmw_ps3_'+s+'.txt' for s in ('wp500_input_consumer','wp948_sdl_video_trace',
    'wp1168_ui_resource','wp1426_installed_runtime_root','w1402_cell_load_trace',
    'w1412_startup_scripts','w1372_rsx_wait_trace','w1374_gpu_progress','w1375_new_game_trace')]
NAMES += ['openmw-wp1159.log', 'turnoff']

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(name):
    return [dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in (OUT/name).read_text().splitlines()]

def main():
    assert not OUT.exists(); OUT.mkdir(parents=True)
    copied=[]
    for name in NAMES:
        src=SOURCE/name; dst=OUT/name; h=digest(src)
        shutil.copyfile(src,dst); assert digest(src)==digest(dst)==h
        copied.append(dict(name=name,source=str(src),bytes=src.stat().st_size,sha256=h))
    ng=rows('openmw_ps3_w1375_new_game_trace.txt')
    cell=rows('openmw_ps3_w1402_cell_load_trace.txt')
    startup=rows('openmw_ps3_w1412_startup_scripts.txt')
    for data in (ng,cell,startup):
        assert [int(r['sequence']) for r in data]==list(range(1,len(data)+1))
    paired={}; stack=[]
    for r in startup:
        if r['event']=='begin': stack.append(r)
        else:
            b=stack.pop(); assert b['span']==r['span']
            paired[r['span']]=dict(script=r['script'],phase=r['phase'],seconds=(int(r['sampled_us'])-int(b['sampled_us']))/1e6)
    assert ng[-1]['stage']=='startup_scripts_begin'
    assert [r['stage'] for r in cell[-2:]]==['interior_body_complete','interior_scope_exit']
    assert stack[-1]['script']=='ground_query' and stack[-1]['phase']=='bullet_convex_sweep'
    assert all(r['lost']==r['dropped']=='0' for r in startup)
    assert any(v['phase']=='world_rotate' for v in paired.values())
    report=dict(work_package='WP-1427',physical_ps3=True,user_report='New Game progress bar freezes',
        native_profile='OPENMWPS3-W1426',files=copied,new_game_last=ng[-1],cell_last=cell[-1],
        cell_seconds=(int(cell[-1]['sampled_us'])-int(cell[0]['sampled_us']))/1e6,
        new_game_elapsed_to_last_cell_seconds=(int(cell[-1]['sampled_us'])-int(ng[0]['sampled_us']))/1e6,
        open_startup_spans=stack,completed_execute_spans=[v for v in paired.values() if v['phase']=='execute'], completed_placement_spans=[v for v in paired.values() if v['script']=='player_placement'], startup_records=len(startup), completed_ground_query_spans=[v for v in paired.values() if v['script']=='ground_query'],
        kernel_available_at_cell_exit=int(cell[-1]['kernel_free']),
        all_cell_records_without_lost_writes=all(r['lost']=='0' for r in cell),
        diagnosis='Cell load, move, rotation, actor lookup, probe flags, actor offset and sweep setup complete. Bullet convexSweepTest begins at record 90 with no exit. Floor ray has not started. Exact internal failure is not established.',
        root_cause_confirmed=False,hardware_freeze_resolved=False,
        limits=['Durable last records are a boundary, not proof of the faulting instruction.',
                'First-frame GPU markers do not establish GPU health at the later freeze.',
                'Available memory does not exclude fragmentation, later allocation failure, or corruption.'],
        priority=['New Game loading','Interior transitions','Framerate and texture pop-in','3D'])
    target=ROOT/'reports/input/wp1427-hardware-freeze-review-v1.json'
    assert not target.exists(); target.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('cell_seconds','new_game_elapsed_to_last_cell_seconds','kernel_available_at_cell_exit','root_cause_confirmed')}))

if __name__=='__main__': main()
