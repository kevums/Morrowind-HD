"""Retain the rejected check receipt and remove only identical owned link scratch."""
import json
from pathlib import Path
from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    old_dir=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-nativepack-v1'
    new_dir=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-nativepack-v2'
    old=json.loads((old_dir/'candidate-identity.json').read_bytes())
    new=json.loads((new_dir/'candidate-identity.json').read_bytes())
    assert new['link_passed'] and new['inputs_unchanged'] and new['shared_startup_trace_verified']
    assert old['raw_sha256']==new['raw_sha256'] and old['inputs_unchanged']
    source=str(ROOT/'tools/build_startup_scripts_wp1412.py')
    assert digest(old_dir/'rejected-build-tool.py')==old['watched_input_sha256'][source]
    scratch=Path('/home/kevums/.cache/openmw-ps3/wp1412-startup-scripts-link-v1').resolve(strict=True)
    assert str(scratch)=='/home/kevums/.cache/openmw-ps3/wp1412-startup-scripts-link-v1' and not scratch.is_symlink()
    removed=[]
    for a,b in zip(old['archives'],new['archives']):
        p=Path(a['path']).resolve(strict=True)
        assert p.parent==scratch and a['sha256']==b['sha256']==digest(p)
        removed.append(dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))); p.unlink()
    assert not list(scratch.iterdir()); scratch.rmdir()
    p=old_dir/'openmw-wp1412-v1-raw.elf'
    assert p.parent==old_dir and digest(p)==new['raw_sha256']==digest(new_dir/p.name)
    removed.append(dict(path=str(p),bytes=p.stat().st_size,sha256=digest(p))); p.unlink()
    out=ROOT/'reports/input/wp1412-link-recovery-v1.json'; assert not out.exists()
    result=dict(work_package='WP-1412',reason='The first assertion matched both a function-local trace object and its initialization guard. Exact demangled symbol comparison now verifies the single shared trace.',
        failed_build_session=60828,failed_build_exit=1,successful_build_session=93999,successful_build_exit=0,
        unchanged_objects_relinked=True,raw_elf_reproduced_exactly=True,raw_sha256=new['raw_sha256'],
        removed_identical_owned_scratch=removed,bytes_reclaimed=sum(r['bytes'] for r in removed),
        retained_failed_receipt=str(old_dir/'candidate-identity.json'),retained_failed_receipt_sha256=digest(old_dir/'candidate-identity.json'),
        retained_failed_tool=str(old_dir/'rejected-build-tool.py'),retained_failed_tool_sha256=digest(old_dir/'rejected-build-tool.py'),
        cleanup_tool_sha256=digest(__file__))
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode()); print('WP1412_LINK_RECOVERY_CLOSED bytes_reclaimed='+str(result['bytes_reclaimed']))


if __name__=='__main__': main()
