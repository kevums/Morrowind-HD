"""Retain the rejected strict gate and derive an explicitly observational report."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    source = ROOT/'tools/compare_startup_ref_cache_wp1413.py'
    output = ROOT/'tools/review_cache_observation_wp1413.py'
    report = ROOT/'reports/input/wp1413-observation-derivation-v1.json'
    assert not output.exists() and not report.exists()
    text = source.read_bytes().decode().replace('\r\n', '\n')
    edits = [
        ('Compare closed ordinary-New-Game observations and verify cache accounting.',
         'Report closed cache observations without claiming an identical script workload.'),
        ("    assert Counter(signature(old))==Counter(signature(new)), 'Script workload differs; do not attribute a speedup blindly'",
         """    old_counts, new_counts = Counter(signature(old)), Counter(signature(new))
    control_only, candidate_only = old_counts-new_counts, new_counts-old_counts
    assert control_only == Counter({('compile','bloodmoonScript',2,1):1})
    assert candidate_only == Counter({(phase,'bloodmoonScript',1,1):1 for phase in ('compile','target','execute','run')})
    same_workload = old_counts == new_counts
    assert not same_workload, 'This report must not silently become a controlled comparison'
    def differences(counts):
        return [dict(phase=p,script=s,pass_number=n,result=r,count=c) for (p,s,n,r),c in sorted(counts.items())]
    read(ROOT/'reports/input/wp1413-strict-comparison-rejected-v1.out')
    read(ROOT/'tools/compare_startup_ref_cache_wp1413.py')"""),
        ("        a=old_scripts[r['script']];assert r['runs']==a['runs'] and r['compile_calls']==a['compile_calls']",
         """        a=old_scripts[r['script']]
        assert r['compile_calls']==a['compile_calls']
        assert r['runs']==a['runs']+(1 if r['script']=='bloodmoonScript' else 0)"""),
        ("rows.append(dict(script=r['script'],runs=r['runs'],control_execute_seconds=a['execute_seconds'],",
         "rows.append(dict(script=r['script'],control_runs=a['runs'],candidate_runs=r['runs'],control_execute_seconds=a['execute_seconds'],"),
        ('cache_accounting_passed=True,same_script_workload=True,',
         "cache_accounting_passed=True,same_script_workload=same_workload,\n        strict_comparison_passed=False,controlled_speedup_established=False,\n        unmatched_control_spans=differences(control_only),unmatched_candidate_spans=differences(candidate_only),"),
        ('Same input schedule, content and script workload; wall intervals include diagnostics. This is not a hardware timing or gameplay FPS claim.',
         'Same input schedule and content, but different script order and one extra bloodmoonScript execution. Strict comparison rejected. The reported reduction is observational, not a controlled speedup, hardware timing, gameplay FPS, or full gameplay-equivalence claim.'),
    ]
    changes=[]
    for old,new in edits:
        count=text.count(old); assert count == 1, old
        text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
    ast.parse(text)
    output.write_bytes(text.encode())
    value=dict(work_package='WP-1413',strict_gate_preserved=True,strict_comparison_passed=False,
        source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        output=str(output),output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),changes=changes)
    report.write_bytes((json.dumps(value,indent=2)+'\n').encode())
    print('WP1413_OBSERVATION_TOOL_READY strict_gate_preserved=1 controlled_comparison=0')


if __name__ == '__main__': main()
