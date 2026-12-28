"""Record the owner-stopped test without claiming the unfinished return route."""
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(path):
    return [dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in path.read_text(errors='replace').splitlines()]

def main():
    evidence=ROOT/'reports/runtime/wp1434-exterior-budget-0001'
    result=json.loads((evidence/'wp1434-exterior-budget-result.json').read_bytes())
    failures={k for k,v in result['checks'].items() if not v}
    assert failures=={'hardware_payloads_and_expected_runtime_settings','controller_helper_completed',
        'capture_ready_emitted','capture_collected'}
    audit=json.loads((evidence/'post-run-payload-audit.json').read_bytes())
    assert audit['selected_rpcs3_stopped'] and all(r['passed'] for r in audit['owner_files'])
    assert [r['path'] for r in audit['payloads'] if not r['passed']]==['USRDIR/config/openmw/settings.cfg']
    original=ROOT/'artifacts/diagnostics/wp1434-exterior-heap-hardware-v1/stage/USRDIR/config/openmw/settings.cfg'
    runtime=ROOT/'artifacts/diagnostics/wp1434-exterior-budget-0001/stage/USRDIR/config/openmw/settings.cfg'
    before=original.read_text(); after=runtime.read_text()
    additions=after[len(before):] if after.startswith(before) else None
    assert additions is not None and additions.strip()=='[Saves]\ncharacter = kevy\n\n[Video]\nresolution x = 1280\nresolution y = 720'
    tty=(evidence/'TTY.log').read_text(errors='replace')
    assert 'failed to render' not in tty
    updates=[dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in tty.splitlines()
        if line.startswith('OPENMW_PS3_EXTERIOR_RESIDENCY_UPDATE ')]
    replacements=[line for line in tty.splitlines() if line.startswith('OPENMW_PS3_WP1434_STREAM_REPLACE ')]
    timings={}
    for version in ('1433','1434'):
        path=ROOT/f'reports/runtime/wp{version}-exterior-budget-0001/openmw_ps3_w{version}_exterior_transition.txt'
        records=[r for r in rows(path) if r.get('generation')=='2']
        start=next(int(r['sampled_us']) for r in records if r['stage']=='exterior_ready')
        reached=next(r for r in records if r['stage'] in ('batch','blocked') and int(r['residents'])>=40)
        timings[version]=dict(residents=int(reached['residents']), seconds=(int(reached['sampled_us'])-start)/1e6)
    report=dict(work_package='WP-1434-INTERRUPTED',owner_requested_no_rpcs3=True,
        rpcs3_stopped=True,restoration_checks_passed=True,package_payloads_unchanged=True,
        runtime_settings_only_added_last_character_and_720p=True,
        saved_test_settings_diff=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))),
        exact_delivered_eboot=result['eboot_sha256'],ordinary_load_verified=True,office_exit_visually_verified=True,
        completed_return_trip=False,bridge_swamp_tested=False,hardware_tested=False,
        interrupted_checks=sorted(failures),new_area_and_return_acceptance=False,
        near_population_timing=timings,pressure_replacements=len(replacements),
        expensive_full_cache_clears=[r for r in updates if int(r['retired'])>0 and int(r['native_geometry_cleared'])>0],
        checked_files_sha256={str(p.relative_to(ROOT)):digest(p) for p in (
            evidence/'TTY.log',evidence/'wp1434-exterior-budget-result.json',evidence/'post-run-payload-audit.json',
            original,runtime,evidence/'10-exterior-return.png',evidence/'11-town-route.png')})
    out=ROOT/'reports/input/wp1434-interrupted-runtime-closure-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(timings=timings,pressure_replacements=len(replacements),restored=True)))

if __name__=='__main__': main()
