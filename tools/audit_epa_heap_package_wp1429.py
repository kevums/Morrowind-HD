"""Verify all 399 raw package payloads and the finalized PS3 update header."""
import json
from pathlib import Path
import re
import struct
from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package,load_host_pkg
from package_epa_heap_wp1429 import ROOT,LABEL,BASE,OUT,ISO,SENTINEL,BASE_MANIFEST,digest,INTRO_REL,INTRO_SHA

def main():
    checked={}
    def check(p,h=None):
        p=Path(p).resolve(strict=True); value=digest(p)
        assert h is None or value==h,str(p)
        checked[str(p)]=value; return value
    def load(p,h=None): check(p,h); return json.loads(Path(p).read_bytes())
    identity=load(OUT/'result.json'); boot=load(ISO/'boot-isolation.json')
    assert identity['version']=='02.60' and identity['fresh_profile']=='OPENMWPS3-W1429'
    assert identity['eboot_sha256']==boot['eboot_sha256'] and identity['native_audit_sha256']==boot['native_audit_sha256']
    assert identity['process_parameters_unchanged_from_wp1427'] and identity['epa_heap_scratch'] and not identity['diagnostic_only'] and not identity['physical_ps3_tested'] and not identity['hardware_freeze_resolved']
    for p,h in identity['checked_inputs_sha256'].items(): check(p,h)
    review=load(ROOT/'reports/input/wp1429-loader-review-v1.json',identity['runtime_review_sha256'])
    visual=load(ROOT/'reports/input/wp1429-visual-review-v1.json',identity['visual_review_sha256'])
    assert review['scoped_passed'] and review['all_owned_sessions_closed'] and visual['name_dialog_and_ship_visible']
    assert review['eboot_sha256']==identity['eboot_sha256']
    check(ISO/'EBOOT.BIN',identity['eboot_sha256'])
    check(BASE/'PAYLOAD-SHA256SUMS',BASE_MANIFEST)
    old={n:h for h,n in (line.split('  ./',1) for line in (BASE/'PAYLOAD-SHA256SUMS').read_text().splitlines())}
    package=ROOT/'artifacts/updates'/LABEL
    for root in (OUT,package): check(root/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    current={}; sizes={}; prefixes=[]
    for line in (OUT/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        h,n=line.split('  ./',1); assert n not in current and not Path(n).is_absolute() and '..' not in Path(n).parts
        for root in (OUT,package): check(root/'stage'/n,h)
        current[n]=h; sizes['/'+n]=(OUT/'stage'/n).stat().st_size; prefixes.append(('/'+n,sizes['/'+n],h))
    assert len(current)==len(old)==399
    assert old.keys()-current.keys()=={'USRDIR/openmw/wp1428-main-stack.enabled'}
    assert current.keys()-old.keys()=={SENTINEL}
    changed=sorted(n for n in current.keys()&old.keys() if current[n]!=old[n])
    assert changed==['PARAM.SFO','USRDIR/EBOOT.BIN'] and sum(current.get(n)==h for n,h in old.items())==396
    for n,h in old.items(): check(BASE/'stage'/n,h)
    for root in (OUT,package):
        stage=root/'stage'; paths=list(stage.rglob('*'))
        assert {p.relative_to(stage).as_posix() for p in paths if p.is_file()}==set(current)
        assert sum(p.is_dir() for p in paths)==68
        assert [p.relative_to(stage).as_posix() for p in paths if p.is_file() and 'userdata' in p.relative_to(stage).parts]==[INTRO_REL]
        for p in paths:
            assert not p.is_symlink() and p.suffix.lower() not in {'.esm','.esp','.bsa','.omwsave','.omwaddon','.omwgame'}
            assert not re.fullmatch(r'\.w\d+of',p.suffix)
        check(stage/INTRO_REL,INTRO_SHA)
        cfg=(stage/'USRDIR/openmw/openmw.cfg').read_text()
        assert re.search(r'^skip-menu=false$',cfg,re.M) and not re.search(r'^(load-savegame|script-run|start)=|^new-game=true',cfg,re.M)
        assert (stage/'USRDIR/config/openmw/openmw.cfg').read_text().strip()==''
    sfo=sfo_strings((OUT/'stage/PARAM.SFO').read_bytes())
    assert sfo['TITLE_ID']=='OMWP00010' and sfo['APP_VER']==sfo['VERSION']=='02.60'
    assert sfo['TITLE']=='OpenMW PS3 WP1429 EPA Heap'
    raw=package/f'openmw-ps3-{LABEL}-update.pkg'; final=package/f'openmw-ps3-{LABEL}-update.gnpdrm.pkg'
    content_id='UP0001-OMWP00010_00-0000000000000000'
    raw_result,inventory=inspect_raw_package(raw,load_host_pkg(Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')),
        expected_content_id=content_id,expected_items=467,expected_files=399,expected_directories=68,
        expected_paths=['/'+n for n in current],forbidden_paths=[],expected_file_prefixes=prefixes)
    assert {p for kind,_,p in inventory if kind=='file'}==set(sizes)
    for kind,size,p in inventory:
        if kind=='file':
            expected=sizes[p]
            if p=='/USRDIR/EBOOT.BIN': expected=((expected-0x30+63)&~63)+0x30
            assert size==expected,(p,size,expected)
    record=load(package/'PACKAGE-VERIFICATION.json'); assert record['verified'] and record['raw_package_sha256']==check(raw)
    header=final.read_bytes()[:128]
    assert struct.unpack_from('>II',header)==(0x7f504b47,0x80000001)
    assert header[48:96].rstrip(b'\0').decode()==content_id
    assert struct.unpack_from('>Q',header,24)[0]==final.stat().st_size==raw.stat().st_size
    final_hash=check(final); assert final_hash!=check(raw)
    for line in (package/'SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1); check(p,h)
    check(__file__)
    report=dict(work_package='WP-1429-HARDWARE',version='02.60',title_id='OMWP00010',
        final_package=str(final),final_package_bytes=final.stat().st_size,final_package_sha256=final_hash,
        eboot_sha256=identity['eboot_sha256'],payload_manifest_sha256=identity['payload_manifest_sha256'],
        raw_package_verified=True,raw_payloads_verified=399,directories=68,items=467,finalized_header_verified=True,
        immutable_base_unchanged=True,unchanged_wp1428_payloads=396,changed_payloads=changed,
        diagnostic_only=False,process_parameters_unchanged_from_wp1427=True,epa_heap_scratch=True,stack_fix_candidate=True,emulator_new_game_name_dialog_verified=True,physical_ps3_tested=False,hardware_freeze_resolved=False,
        no_save_fixture_or_capture_keys=True,private_owner_intro_only=True,checked_files_sha256=checked)
    out=ROOT/'reports/input/wp1429-hardware-package.json'; assert not out.exists()
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('version','final_package','final_package_bytes','final_package_sha256','raw_payloads_verified')}),flush=True)

if __name__=='__main__': main()
