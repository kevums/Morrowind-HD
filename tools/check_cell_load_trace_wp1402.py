"""Exercise the actual diagnostic writer and verify additive scene instrumentation."""
import json
import re
import subprocess

from prepare_cell_load_trace_wp1402 import ROOT, OUT as INPUT, digest, transform, HELPER


def main():
    out=ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-host-v1'; assert not out.exists()
    checked={}
    def read(path, expected=None):
        value=digest(path); assert expected is None or value==expected,str(path)
        checked[str(path)]=value; return path.read_text()
    manifest_path=INPUT/'source-manifest.json'
    manifest=json.loads(read(manifest_path)); row=manifest['files'][0]
    from pathlib import Path
    before=read(Path(row['control']),row['control_sha256'])
    after=read(Path(row['candidate']),row['candidate_sha256'])
    assert transform(row['relative'],before)==after
    read(HELPER,manifest['helper_sha256']); read(Path(manifest['retained_helper']),manifest['helper_sha256'])
    desktop=[]
    for text in (before,after):
        stripped=re.sub(r'^\s*#\s*include[^\n]*$','',text,flags=re.M)
        result=subprocess.run(['g++','-E','-P','-x','c++','-'],input=stripped,
            text=True,capture_output=True,check=True).stdout
        desktop.append(re.sub(r'\s+',' ',result))
    assert desktop[0]==desktop[1], 'Desktop preprocessed tokens changed'
    # Every original line remains in the same order, except no original line
    # is removed: the diagnostics are insertions around existing operations.
    import difflib
    removed=[line for line in difflib.ndiff(before.splitlines(),after.splitlines()) if line.startswith('- ')]
    assert not removed,removed
    assert 'OPENMW_PS3_HEAVY_CELL_TELEMETRY' in before
    assert after.count('PS3_CELL_SCOPE\n')==2  # Empty macro definition and single use.
    out.mkdir(parents=True)
    test=ROOT/'tests/renderer/cell_load_trace_wp1402.cpp'; read(test)
    command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
        '-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(ROOT),str(test),'-o',str(out/'test')]
    subprocess.run(command,check=True)
    run=subprocess.run([str(out/'test'),str(out/'cases')],capture_output=True,text=True)
    (out/'stdout.txt').write_bytes(run.stdout.encode()); (out/'stderr.txt').write_bytes(run.stderr.encode())
    assert run.returncode==0 and not run.stderr,(run.returncode,run.stdout,run.stderr)
    assert run.stdout.startswith('WP1402_CELL_TRACE_HOST_PASS ')
    for path in out.rglob('*'):
        if path.is_file(): checked[str(path)]=digest(path)
    checked[__file__]=digest(__file__)
    result=dict(work_package='WP-1402',source_manifest_sha256=digest(manifest_path),
        host_tests_passed=True,asan_ubsan=True,actual_trace_writer_tested=True,
        bounded_first_interior_trace=True,original_operations_retained=True,
        class_layout_unchanged=True,desktop_preprocessed_tokens_unchanged=True,
        full_scene_loading_tested=False,physical_ps3_tested=False,compile_command=command,
        stdout=run.stdout,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(run.stdout,end='',flush=True)


if __name__=='__main__': main()
