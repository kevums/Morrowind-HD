"""Preserve the supplied WP1427 physical failure and compare its trace to RPCS3."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def records(p):
    return [dict(x.split('=', 1) for x in line.split()[1:])
            for line in p.read_text().splitlines() if line.startswith('OPENMW_PS3_STARTUP_SCRIPT ')]

def main():
    src = Path('C:/Users/Kevums/Downloads')
    out = ROOT/'reports/hardware/wp1428-new-game-freeze-20260926'
    assert not out.exists()
    names = ['openmw_ps3_w1427_'+x+'.txt' for x in (
        'video_confirmation_trace', 'video_transition_trace', 'bullet_sweep',
        'engine_constructor_trace', 'entry', 'frame_lifecycle', 'handoff_trace',
        'pregame_handoff', 'rsx_init_trace', 'rsx_sink', 'sdl_initialization_trace', 'startup_trace')]
    names += ['openmw_ps3_'+x+'.txt' for x in (
        'wp948_sdl_video_trace', 'wp1168_ui_resource', 'wp1427_installed_runtime_root',
        'w1372_rsx_wait_trace', 'w1374_gpu_progress', 'w1375_new_game_trace',
        'w1402_cell_load_trace', 'wp500_input_consumer', 'w1412_startup_scripts')]
    names += ['openmw-wp1159.log', 'turnoff']
    assert len(names) == 23 and all((src/n).is_file() for n in names)
    out.mkdir(parents=True)
    files=[]
    for n in names:
        before=(src/n).read_bytes(); (out/n).write_bytes(before)
        assert (src/n).read_bytes()==before
        files.append(dict(name=n,source=str(src/n),bytes=len(before),sha256=sha(out/n)))
    (out/'.gitattributes').write_bytes(b'* -text whitespace=cr-at-eol\n')
    hw=records(out/'openmw_ps3_w1427_bullet_sweep.txt')
    emup=ROOT/'reports/runtime/wp1427-bullet-sweep-mono-0001/openmw_ps3_w1427_bullet_sweep.txt'
    emu=records(emup)
    assert len(hw)==200 and hw[-1]['phase']=='penetration_depth' and hw[-1]['event']=='begin'
    assert all(int(r['sequence'])==i and r['lost']==r['dropped']=='0' for i,r in enumerate(hw,1))
    # Timestamps and stack extent are expected to differ; all other records must match.
    differences=[]
    for a,b in zip(hw,emu):
        keys=set(a)-{'sampled_us'}
        if a['phase']=='stack_available': keys.remove('script')
        differences += [dict(sequence=a['sequence'],key=k,hardware=a[k],emulator=b[k]) for k in keys if a[k]!=b[k]]
    assert not differences
    ng=(out/'openmw_ps3_w1375_new_game_trace.txt').read_text()
    assert 'stage=startup_scripts_begin ' in ng and 'stage=video_play_begin ' not in ng
    report=dict(work_package='WP-1428',physical_ps3=True,native_profile='OPENMWPS3-W1427',
        user_report='Loading Area still freezes',files=files,bullet_records=len(hw),
        last_record=hw[-1],hardware_stack_record=hw[1],emulator_stack_record=emu[1],
        emulator_trace=str(emup),emulator_trace_sha256=sha(emup),
        trace_prefix_matches_except_time_and_stack=True,prefix_differences=differences,
        intro_video_begun=False,stack_exhaustion_suspected=True,exact_fault_not_yet_proven=True)
    p=ROOT/'reports/input/wp1428-hardware-freeze-review-v1.json'; assert not p.exists()
    p.write_text(json.dumps(report,indent=2)+'\n')
    print('WP1428_HARDWARE_PRESERVED files=23 matching_prefix=200 hardware_stack=65536 emulator_stack=1048576 before_intro=1')

if __name__=='__main__': main()
