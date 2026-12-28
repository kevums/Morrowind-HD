"""Record the supplied WP1429 physical-console evidence without inferring missing telemetry."""
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    directory=ROOT/'reports/hardware/wp1430-exterior-missing-20260926'
    manifest=json.loads((directory/'manifest.json').read_text(encoding='utf-8-sig'))
    assert len(manifest)==13
    for row in manifest:
        p=directory/row['name']
        assert digest(p)==row['sha256'] and p.stat().st_size==row['bytes']
    log=(directory/'openmw-wp1159.log').read_text()
    cell=(directory/'openmw_ps3_w1402_cell_load_trace.txt').read_text()
    stages=re.findall(r' sequence=(\d+) stage=(\S+)',cell)
    assert len(stages)==1575 and stages[-1]==('1575','interior_scope_exit')
    loads=[dict(line=i,text=line) for i,line in enumerate(log.splitlines(),1) if 'Loading cell ' in line]
    assert len(loads)==30
    checks=dict(new_game_started='Starting a new game' in log,
        ship_loaded=any('Imperial Prison Ship' in r['text'] for r in loads),
        office_loaded_twice=sum('Census and Excise Office' in r['text'] for r in loads)==2,
        three_exterior_grids=sum('Loading cell Seyda Neen (-2, -9)' in r['text'] for r in loads)==3,
        chargen_completed='chargen=-1 saving_allowed=1' in log,
        save_write_completed="is saved in 1589.53ms" in log,
        normal_engine_quit='Quitting peacefully.' in log,
        no_residency_telemetry='EXTERIOR_RESIDENCY' not in log,
        no_suspension_telemetry='CHARGEN_WORLD_SUSPENSION' not in log)
    assert all(checks.values())
    out=ROOT/'reports/input/wp1430-hardware-review-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1430',
        baseline='WP1429 v2.60',user_acceptance='New Game works on physical PS3; scenery missing after tutorial exit',
        checks=checks,cell_load_events=loads,
        initial_cell_trace_records=1575,initial_cell_trace_exterior_coverage=False,
        native_readback_visual='Jiub and ship interior; not the failed exterior',
        initial_cell_end_kernel_free=23044096,exterior_kernel_free=None,
        exterior_malloc_free=None,exterior_residents=None,exterior_suspension_state=None,
        missing_scenery_root_cause_established=False,hardware_fps_measured=False,
        input_binding_shutdown_error='Cannot rename input_v3.xml.new over input_v3.xml; separate from scenery issue',
        priority=['reliable nearby exterior scenery','framerate and texture pop-in','stereo'],
        checked_files_sha256={str(directory/r['name']):r['sha256'] for r in manifest}),indent=2)+'\n').encode())
    print('WP1430_HARDWARE_REVIEW_PASS files=13 new_game_accepted=1 exterior_cause_unresolved=1')

if __name__=='__main__': main()
