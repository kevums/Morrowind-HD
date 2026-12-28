"""Create a private menu-first test stage differing from v2.47 only in EBOOT."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    base=ROOT/'artifacts/diagnostics/wp1385-controller-hardware-v1'
    output=ROOT/'artifacts/diagnostics/wp1387-tutorial-payload-v1'
    isolated=ROOT/'artifacts/diagnostics/wp1386-tutorial-prompts-isolated-nativepack-v1'
    assert not output.exists()
    audit_path=ROOT/'reports/renderer/wp1386-tutorial-prompts-native-audit-v1.json'
    assert digest(audit_path)=='754ca6a1998b93421f3cc2e7255a4f6e43ab91329e4c21418b59691881e73861'
    audit=json.loads(audit_path.read_bytes()); boot=json.loads((isolated/'boot-isolation.json').read_bytes())
    review=json.loads((ROOT/'reports/input/wp1386-tutorial-isolation-v1.json').read_bytes())
    assert audit['verification_passed'] and review['passed'] and review['isolation_exact']
    assert boot['native_audit_sha256']==digest(audit_path)
    assert boot['native_identity_sha256']==audit['native_identity_sha256']==review['native_identity_sha256']
    assert boot['fresh_profile']=='OPENMWPS3-W1386'
    eboot=digest(isolated/'EBOOT.BIN')
    assert eboot=='016658a7c08af143503010a9a46a14b8e7571d075a3179fade1bb46d395fd7fe'
    assert digest(isolated/'openmw-wp1386-runtime-linked.elf')==boot['linked_sha256']==review['isolated_sha256']
    assert digest(base/'PAYLOAD-SHA256SUMS')=='5300e5b7a7237c64ebf03f858d878209e5bb4dfa90e2976f2f76c206327ba0da'
    old=json.loads((base/'result.json').read_bytes()); rows=[]; changed=[]; seen=set()
    for line in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,name=line.split('  ./',1); relative=Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts and name not in seen
        seen.add(name); original=base/'stage'/relative
        assert digest(original)==expected
        source=isolated/'EBOOT.BIN' if name=='USRDIR/EBOOT.BIN' else original
        target=output/'stage'/relative
        target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(source,target)
        value=digest(target); rows.append((value,name))
        if value!=expected: changed.append(name)
    assert len(rows)==398 and changed==['USRDIR/EBOOT.BIN']
    assert sum(p.is_dir() for p in (output/'stage').rglob('*'))==63
    manifest=output/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{value}  ./{name}\n' for value,name in rows).encode())
    result={key:old[key] for key in ('version','stage_files','sfo_sha256','passive_sentinel','config_sha256','config_bytes','settings_sha256')}
    result.update(work_package='WP-1387-TUTORIAL-RUNTIME',source_manifest_sha256=digest(base/'PAYLOAD-SHA256SUMS'),
        payload_manifest_sha256=digest(manifest),eboot_sha256=eboot,eboot_bytes=(isolated/'EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'],native_identity_sha256=boot['native_identity_sha256'],
        fresh_profile=boot['fresh_profile'],changed_payloads=changed,diagnostic_only=True,runtime_tested=False,
        title_metadata_note='Private runtime stage retains WP1385 v2.47 SFO/label; only EBOOT differs. This is not a signed update.',
        hardware_package_promoted=False,hardware_freeze_resolved=False,production_baseline_promoted=False)
    (output/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1387_STAGE_PASS payloads=398 changed=EBOOT_only fresh_profile=W1386 signed_update=0')


if __name__=='__main__': main()
