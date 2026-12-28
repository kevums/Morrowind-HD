"""Check the corrected closed-log review against missing and misplaced evidence."""
import hashlib
import json
from pathlib import Path

from check_save_preview_phases_wp1399_v2 import review_previews

ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'reports/input/wp1399-review-order-contract-v1.json'; assert not output.exists()
    checked={}
    def read(path):
        path=Path(path).resolve(strict=True); raw=path.read_bytes()
        checked[str(path)]=hashlib.sha256(raw).hexdigest(); return raw
    closure=json.loads(read(ROOT/'reports/runtime/wp1399-save-preview-roundtrip-0001/host-closure.json'))
    assert closure['owned_processes_stopped'] and closure['guest_logs_read_only_after_exit']
    report=json.loads(read(ROOT/'reports/input/wp1399-save-preview-roundtrip-review-v2.json'))
    lines=read(ROOT/'reports/runtime/wp1399-save-preview-roundtrip-0001/TTY.log').decode().splitlines()
    fixture='Day_2___17_Last_Seed_5_p_m_.omwsave'
    def assess(value): return review_previews(value,report['saves'],fixture)
    marker='OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM '
    reclaim=next(i for i,line in enumerate(lines) if marker in line)
    second_read=[i for i,line in enumerate(lines) if 'Reading save file ' in line][1]
    assert reclaim<second_read
    bad=list(lines); entry=bad.pop(reclaim); bad.insert(second_read,entry)
    before=list(lines); entry=before.pop(reclaim); before.insert(0,entry)
    checks=dict(actual_closed_route_passes=assess(lines)['passed'],
        missing_cleanup_rejected=not assess([line for line in lines if marker not in line])['passed'],
        cleanup_after_read_rejected=not assess(bad)['passed'],
        cleanup_before_first_save_rejected=not assess(before)['passed'],
        release_false_rejected=not assess([line.replace('readback_released=1','readback_released=0') for line in lines])['passed'],
        reused_tile_rejected=not assess([line.replace('existing_readback=0','existing_readback=1') for line in lines])['passed'],
        missing_encoding_query_rejected=not assess([line for line in lines if 'SAVE_PREVIEW_MEMORY schema=1 phase=encode ' not in line])['passed'])
    old=json.loads(read(ROOT/'reports/input/wp1397-map-retention-review-v1.json'))
    old_lines=read(ROOT/'reports/runtime/wp1397-map-retention-0001/TTY.log').decode().splitlines()
    old_result=review_previews(old_lines,old['saves'],fixture)
    checks['previous_missing_second_preview_still_rejected']=not old_result['passed']
    read(ROOT/'tools/check_save_preview_phases_wp1399_v2.py'); read(__file__)
    result=dict(work_package='WP-1399',passed=all(checks.values()),checks=checks,
        altered_lines_are_checker_negative_controls_only=True,native_runtime_rerun=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=result['passed'],checks=checks),indent=2))
    assert result['passed']


if __name__=='__main__': main()
