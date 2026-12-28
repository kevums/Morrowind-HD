"""Exercise the actual admission helper and verify its binding to the retained scene."""
import json
from pathlib import Path
import subprocess
from prepare_exterior_recovery_wp1430 import ROOT,OUT as SOURCE,HEADER,digest,transform

def main():
    out=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-host-v1'
    assert not out.exists() or not list(out.iterdir())
    out.mkdir(exist_ok=True)
    manifest=SOURCE/'source-manifest.json'; source=json.loads(manifest.read_bytes()); row=source['files'][0]
    assert transform(Path(row['control']).read_text())==Path(row['candidate']).read_text()
    assert digest(ROOT/HEADER)==source['helper_sha256']
    candidate=Path(row['candidate']).read_text()
    control=Path(row['control']).read_text()
    constants=['ps3ExteriorActivationMemoryFloorBytes = 8 * 1024 * 1024',
               'ps3DistantStructureMemoryFloorBytes = 12 * 1024 * 1024']
    # Record exact definitions, independent of whitespace and integer suffix spelling.
    import re
    definitions={name:re.search(r'\b'+name+r'\s*=\s*[^;]+;',control).group() for name in
                 ('ps3ExteriorActivationMemoryFloorBytes','ps3DistantStructureMemoryFloorBytes',
                  'ps3ExteriorReferenceActivationRadius','ps3ExteriorActiveGridRadius')}
    assert all(value in candidate for value in definitions.values())
    test=ROOT/'tests/world/test_exterior_transition_recovery_wp1430.cpp'
    executable=out/'recovery-test'
    command=['g++','-std=c++20','-Wall','-Wextra','-Werror','-O1','-g',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(ROOT),str(test),'-o',str(executable)]
    subprocess.run(command,check=True)
    result=subprocess.run([str(executable)],capture_output=True,text=True)
    (out/'test.out').write_bytes((result.stdout+result.stderr).encode())
    assert result.returncode==0,result.stderr
    checked={str(p):digest(p) for p in (manifest,Path(row['control']),Path(row['candidate']),
        ROOT/HEADER,test,Path(__file__),executable,out/'test.out')}
    report=dict(work_package='WP-1430',source_manifest_sha256=digest(manifest),host_tests_passed=True,
        asan_ubsan=True,scene_recovery_contract_passed=True,source_transform_matches=True,
        unchanged_policy_definitions=definitions,compile_command=command,test_exit=0,
        scenarios=['no_entry_no_recovery','recover_then_requery','10000_blocked_updates_one_flush',
                   'failed_query_closed','far_reserve_retained','sufficient_memory_no_flush',
                   'exception_consumes_attempt','new_entry_rearms','failed_post_query_closed'],
        hardware_fix_verified=False,runtime_tested=False,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1430_HOST_PASS scenarios=9 blocked_updates=10000 asan_ubsan=1')

if __name__=='__main__': main()
