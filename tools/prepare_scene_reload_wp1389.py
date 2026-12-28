"""Prepare matching controller reload payloads; save fixtures remain outside packages."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    base=ROOT/'artifacts/diagnostics/wp1385-controller-hardware-v1'
    assert digest(base/'PAYLOAD-SHA256SUMS')=='5300e5b7a7237c64ebf03f858d878209e5bb4dfa90e2976f2f76c206327ba0da'
    original=json.loads((base/'result.json').read_bytes())
    save=ROOT/'artifacts/diagnostics/wp1387-tutorial-live-0001/stage/USRDIR/userdata/openmw/saves/1/Day_2___17_Last_Seed_3_p_m_.omwsave'
    prior=json.loads((ROOT/'reports/input/wp1387-tutorial-recovery-review-v1.json').read_bytes())
    assert digest(save)==prior['checked_files_sha256'][str(save)]
    summaries={}
    for role,version,label,eboot in (
        ('control',1386,'tutorial-prompts','016658a7c08af143503010a9a46a14b8e7571d075a3179fade1bb46d395fd7fe'),
        ('candidate',1388,'scene-clear','97acb74c8c22462e72e398e5cb8784106968108fbd8d0e491c15680800885f73')):
        isolated=ROOT/f'artifacts/diagnostics/wp{version}-{label}-isolated-nativepack-v1'
        audit_path=ROOT/f'reports/renderer/wp{version}-{label}-native-audit-v1.json'
        audit=json.loads(audit_path.read_bytes()); boot=json.loads((isolated/'boot-isolation.json').read_bytes())
        assert audit['verification_passed'] and boot['native_audit_sha256']==digest(audit_path)
        assert audit['native_identity_sha256']==boot['native_identity_sha256']
        assert digest(isolated/'EBOOT.BIN')==eboot
        output=ROOT/f'artifacts/diagnostics/wp1389-reload-{role}-payload-v1'
        assert not output.exists(); rows=[]; changed=[]
        for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
            expected,name=line.split('  ./',1); relative=Path(name)
            assert not relative.is_absolute() and '..' not in relative.parts
            source=base/'stage'/relative; assert digest(source)==expected
            if name=='USRDIR/EBOOT.BIN': source=isolated/'EBOOT.BIN'
            target=output/'stage'/relative; target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target); value=digest(target); rows.append((value,name))
            if value!=expected: changed.append(name)
        assert len(rows)==398 and changed==['USRDIR/EBOOT.BIN']
        manifest=output/'PAYLOAD-SHA256SUMS'
        manifest.write_bytes(''.join(f'{value}  ./{name}\n' for value,name in rows).encode())
        result={key:original[key] for key in ('version','stage_files','sfo_sha256','passive_sentinel','config_sha256','config_bytes','settings_sha256')}
        result.update(work_package='WP-1389-RELOAD-RUNTIME',role=role,payload_manifest_sha256=digest(manifest),
            eboot_sha256=eboot,native_identity_sha256=audit['native_identity_sha256'],
            fresh_profile=boot['fresh_profile'],changed_payloads=changed,diagnostic_only=True,
            save_fixture=str(save),save_fixture_sha256=digest(save),save_fixture_bytes=save.stat().st_size,
            runtime_tested=False,hardware_package_promoted=False)
        (output/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode()); summaries[role]=result
    assert summaries['control']['config_sha256']==summaries['candidate']['config_sha256']
    assert summaries['control']['settings_sha256']==summaries['candidate']['settings_sha256']
    print('WP1389_RELOAD_STAGES_PASS each_payloads=398 changed=EBOOT_only save_bytes='+str(save.stat().st_size))


if __name__=='__main__': main()
