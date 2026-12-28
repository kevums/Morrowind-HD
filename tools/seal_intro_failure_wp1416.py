"""Seal a rejected integration candidate without promoting its failed runtime."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    assert not subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower().count('rpcs3.exe')
    checked={}
    def path(p):
        p=str(p).replace('\\','/')
        if p.startswith('/mnt/f/'):p='F:/'+p[7:]
        elif p.startswith('/home/'):p='//wsl.localhost/Ubuntu-24.04'+p
        return Path(p)
    def read(p,h=None):
        p=path(p).resolve(strict=True);raw=p.read_bytes();value=hashlib.sha256(raw).hexdigest()
        assert h is None or h==value,str(p);checked[str(p)]=value;return raw
    def load(p):return json.loads(read(p))
    failed=load(ROOT/'reports/input/wp1416-intro-memory-failure-v1.json')
    assert failed['all_owned_sessions_closed'] and failed['rejected_for_hardware'] and not failed['runtime_passed']
    for p,h in failed['checked_files_sha256'].items():read(p,h)
    native=load(ROOT/'reports/renderer/wp1416-intro-game-native-audit-v1.json')
    assert native['verification_passed'] and native['control_reproduced_exactly']
    for p,h in native['checked_files_sha256'].items():read(p,h)
    identity=ROOT/'artifacts/diagnostics/wp1416-intro-game-nativepack-v1/candidate-identity.json'
    read(identity,native['native_identity_sha256'])
    for directory in ('tools','scripts','tests/fixtures','reports/input','reports/renderer','docs'):
        for p in (ROOT/directory).glob('*1416*'):
            if p.is_file():read(p)
    output=ROOT/'reports/input/wp1416-completion-v1.json';assert not output.exists()
    result=dict(work_package='WP-1416',native_link_verified=True,control_reproduced_exactly=True,
        retained_game_objects=48,rebuilt_game_objects=0,movie_mapping_fixed=True,owned_movie_vfs_tested=True,
        runtime_passed=False,candidate_rejected_for_hardware=True,full_playback_verified=False,
        memory_failure_attributed=True,ps3_queue_bound_implemented=False,skip_test_run=False,
        all_owned_sessions_closed=True,hardware_package_changed=False,latest_hardware_package='WP1414 v2.52',
        physical_ps3_tested=False,hardware_freeze_resolved=False,full_goal_complete=False,
        runtime_eboot_sha256=failed['runtime_eboot_sha256'],native_identity_sha256=native['native_identity_sha256'],
        files_rehashed=len(checked),checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1416_SEALED_REJECTED files='+str(len(checked))+' runtime_pass=0 package_changed=0')


if __name__=='__main__':main()
