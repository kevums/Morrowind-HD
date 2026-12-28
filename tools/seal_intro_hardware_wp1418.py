"""Bind the delivered private update to closed WP1417 and the package audit."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    target=ROOT/'reports/input/wp1418-completion-v1.json';assert not target.exists()
    checked={}
    def local(p):
        p=str(p).replace('\\','/')
        if p.startswith('/mnt/f/'):p='F:/'+p[7:]
        elif p.startswith('/home/'):p='//wsl.localhost/Ubuntu-24.04'+p
        return Path(p)
    def read(p,h=None):
        p=local(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or h==actual,str(p);checked[str(p)]=actual;return raw
    def load(p,h=None):return json.loads(read(p,h))
    audit=load(ROOT/'reports/input/wp1418-hardware-package.json')
    assert audit['raw_package_verified'] and audit['finalized_header_verified']
    assert audit['raw_payloads_verified']==399 and audit['items']==467
    assert audit['immutable_base_unchanged'] and audit['unchanged_base_payloads']==394
    assert audit['private_owner_intro_only'] and audit['executable_and_movie_mapping_match_closed_runtime']
    for p,h in audit['checked_files_sha256'].items():read(p,h)
    seal=load(ROOT/'reports/input/wp1417-completion-v1.json')
    assert seal['all_owned_sessions_closed'] and seal['ordinary_new_game_full_intro_passed']
    assert seal['controller_start_skip_observed'] and seal['first_interior_and_name_prompt_visually_verified']
    assert seal['eboot_sha256']==audit['eboot_sha256'] and seal['prior_oom_candidate_remains_rejected']
    assert not seal['hardware_freeze_resolved'] and not audit['physical_ps3_tested']
    closure=load(ROOT/'reports/input/wp1418-package-closure-v1.json')
    assert closure['package_exit_code']==closure['audit_exit_code']==0
    assert closure['all_package_sessions_terminal'] and not closure['emulator_running']
    for folder in ('tools','config','docs','reports/input'):
        for p in (ROOT/folder).glob('*1418*'):
            if p.is_file():read(p)
    result=dict(work_package='WP-1418-HARDWARE',version='02.53',title_id='OMWP00010',
        final_package=str(local(audit['final_package'])),final_package_bytes=audit['final_package_bytes'],
        final_package_sha256=audit['final_package_sha256'],eboot_sha256=audit['eboot_sha256'],
        raw_payloads_verified=399,finalized_header_verified=True,unchanged_wp1414_payloads=394,
        exact_closed_runtime_executable=True,private_owner_intro_included=True,
        installed_content_and_saves_preserved_by_payload_scope=True,
        ordinary_new_game_full_intro_passed=True,controller_start_skip_observed=True,
        first_interior_and_name_prompt_visually_verified=True,all_owned_sessions_closed=True,
        physical_ps3_tested=False,hardware_freeze_resolved=False,current_stereo_retested=False,
        full_character_creation_tested=False,audible_output_verified=False,av_sync_verified=False,
        production_baseline_promoted=False,full_goal_complete=False,files_rehashed=len(checked),
        checked_files_sha256=checked)
    target.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1418_SEALED files='+str(len(checked))+' private_update=1 physical=0')


if __name__=='__main__':main()
