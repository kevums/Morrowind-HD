"""Preserve the supplied physical WP1428 boot-regression files verbatim."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    source=Path('C:/Users/Kevums/Downloads')
    out=ROOT/'reports/hardware/wp1429-boot-freeze-20260926'; assert not out.exists()
    names=['openmw_ps3_w1428_'+n+'.txt' for n in (
        'sdl_initialization_trace','startup_trace','video_confirmation_trace','video_transition_trace',
        'engine_constructor_trace','entry','frame_lifecycle','handoff_trace','pregame_handoff','rsx_init_trace','rsx_sink')]
    names+=['openmw_ps3_'+n+'.txt' for n in ('wp948_sdl_video_trace','wp1168_ui_resource',
        'w1374_gpu_progress','wp1428_installed_runtime_root','w1372_rsx_wait_trace')]
    names+=['openmw-wp1159.log','turnoff']; assert len(names)==18
    assert all((source/n).is_file() for n in names)
    out.mkdir(parents=True); files=[]
    for n in names:
        src=source/n; data=src.read_bytes(); (out/n).write_bytes(data)
        assert src.read_bytes()==data
        files.append(dict(name=n,source=str(src),bytes=len(data),sha256=digest(out/n)))
    (out/'.gitattributes').write_bytes(b'* -text whitespace=cr-at-eol\n')
    log=(out/'openmw-wp1159.log').read_text()
    engine=(out/'openmw_ps3_wp1428_installed_runtime_root.txt').read_text()
    rsx=(out/'openmw_ps3_w1428_rsx_init_trace.txt').read_text()
    assert 'sequence=13 value=0' in engine and 'stage=initialize phase=complete value=1' in rsx
    assert 'Adding data directory' in log and 'Starting a new game' not in log
    report=dict(work_package='WP-1429',physical_ps3=True,profile='OPENMWPS3-W1428',
        user_report='Initial boot black screen and console freeze',files=files,
        renderer_initialization_completed=True,sdl_initialization_completed=True,
        engine_go_entered=True,latest_engine_log_line=log.splitlines()[-1],
        new_game_not_observed=True,exact_fault_unresolved=True,
        scope='Investigate boot regression while retaining the demonstrated need for a larger main stack.')
    target=ROOT/'reports/input/wp1429-hardware-boot-review-v1.json'; assert not target.exists()
    target.write_text(json.dumps(report,indent=2)+'\n')
    print('WP1429_PHYSICAL_BOOT_LOGS_PRESERVED files=18')

if __name__=='__main__': main()
