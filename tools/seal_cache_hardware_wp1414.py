"""Seal the audited hardware test package with the limits of its closed runtime."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'reports/input/wp1414-completion-v1.json';assert not output.exists()
    checked={}
    def read(path,expected=None):
        path=Path(path).resolve(strict=True);raw=path.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert expected is None or actual==expected,str(path)
        checked[str(path)]=actual;return raw
    def load(path):return json.loads(read(path))

    closure=load(ROOT/'reports/input/wp1414-package-closure-v1.json')
    assert closure['all_owned_sessions_closed'] and closure['exclusive_lease_probe_passed']
    assert closure['lock_retained'] and not closure['rpcs3_running'] and not closure['controller_helpers_running']
    assert closure['package_session_exit_code']==closure['package_audit_session_exit_code']==0
    audit=load(ROOT/'reports/input/wp1414-hardware-package.json')
    assert audit['raw_package_verified'] and audit['raw_payloads_verified']==398
    assert audit['immutable_base_unchanged'] and audit['finalized_header_verified']
    assert audit['version']=='02.52' and audit['title_id']=='OMWP00010'
    assert audit['ordinary_new_game_passed'] and audit['executable_unchanged_from_wp1413']
    assert audit['diagnostic_only'] and not audit['controlled_speedup_established']
    assert not audit['hardware_freeze_resolved'] and not audit['current_stereo_retested']
    external={}
    for path,expected in audit['checked_files_sha256'].items():
        prefix='/mnt/f/DEV/OpenMW PS3/openmw-ps3/'
        if path.startswith(prefix):read(ROOT/path[len(prefix):],expected)
        else:
            assert path=='/home/kevums/.local/ps3dev-host-tools-e965e3d8/pkg.py',path
            external[path]=expected
    runtime=load(ROOT/'reports/input/wp1413-completion-v1.json')
    assert runtime['all_owned_sessions_closed'] and runtime['native_audit_passed']
    assert runtime['first_interior_and_name_prompt_visually_verified']
    assert runtime['eboot_sha256']==audit['eboot_sha256']
    assert not runtime['strict_comparison_passed'] and not runtime['controlled_speedup_established']
    for path,expected in runtime['checked_files_sha256'].items():read(path,expected)
    derivation=load(ROOT/'reports/input/wp1414-package-derivation-v1.json')
    assert derivation['runtime_seal_sha256']==checked[str(ROOT/'reports/input/wp1413-completion-v1.json')]
    for row in derivation['derivations']:
        text=read(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old'])==change['count'];text=text.replace(change['old'],change['new'])
        assert text.encode()==read(ROOT/row['output'],row['output_sha256'])
    package=ROOT/audit['final_package'].split('/openmw-ps3/',1)[1]
    read(package,audit['final_package_sha256']);assert package.stat().st_size==audit['final_package_bytes']
    for name in ('tools/derive_cache_package_wp1414.py','docs/wp1414-new-game-cache-hardware-update.md'):
        read(ROOT/name)
    read(__file__)
    result=dict(work_package='WP-1414',package_created=True,package=str(package),
        package_bytes=audit['final_package_bytes'],package_sha256=audit['final_package_sha256'],
        eboot_sha256=audit['eboot_sha256'],package_version='02.52',title_id='OMWP00010',
        settings_profile='OPENMWPS3-W1413',all_owned_sessions_closed=True,native_rebuilt_this_package=False,
        ordinary_mono_new_game_observations=1,scoped_checks_passed=62,
        strict_comparison_passed=False,controlled_speedup_established=False,
        physical_ps3_tested=False,hardware_freeze_resolved=False,current_stereo_retested=False,
        performance_target_verified=False,full_chargen_complete=False,
        production_baseline_promoted=False,full_goal_complete=False,
        files_rehashed=len(checked),external_files_verified_by_completed_linux_audit=external,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(f'WP1414_SEALED package={package.name} files={len(checked)} hardware_acceptance=0')


if __name__=='__main__':main()
