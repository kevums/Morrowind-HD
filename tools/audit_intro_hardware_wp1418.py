"""Verify all WP1418 package payloads, including the private owner intro."""
import hashlib
import json
from pathlib import Path
import re
import struct

from audit_hardware_package_wp1362 import sfo_strings
from verify_ps3_raw_pkg import inspect_raw_package,load_host_pkg

ROOT=Path(__file__).resolve().parents[1]
LABEL='wp1418-v2.53-new-game-intro'
EBOOT='88d5f3de811b7309a1afdeb6e494d85b4facb7d7dc1205e6994b51d51b264866'
INTRO_SHA='e882bd7ee2b3c8b0f5848652f177c94812457c0ac0f2fb4087fa79933cbabd16'
INTRO_REL='USRDIR/userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik'
CONTENT_ID='UP0001-OMWP00010_00-0000000000000000'


def main():
    output=ROOT/'reports/input/wp1418-hardware-package.json';assert not output.exists()
    package=ROOT/'artifacts/updates'/LABEL
    source=ROOT/'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1'
    base=ROOT/'artifacts/diagnostics/wp1414-new-game-cache-hardware-v1'
    fixture=ROOT/'artifacts/diagnostics/wp1417-movie-queue-fixture-v1'
    checked={}
    def check(p,h=None):
        p=Path(p);value=hashlib.sha256(p.read_bytes()).hexdigest()
        assert h is None or h==value,str(p);checked[str(p)]=value;return value
    def load(p,h=None):check(p,h);return json.loads(p.read_bytes())
    identity=load(source/'result.json')
    assert identity['eboot_sha256']==EBOOT and identity['version']=='02.53'
    assert identity['fresh_profile']=='OPENMWPS3-W1417' and identity['private_owner_intro_only']
    assert identity['ordinary_new_game_full_intro_passed'] and identity['controller_start_skip_observed']
    assert not identity['physical_ps3_tested'] and not identity['hardware_freeze_resolved']
    for p,h in identity['checked_inputs_sha256'].items():check(p,h)
    seal=load(ROOT/'reports/input/wp1417-completion-v1.json',identity['runtime_seal_sha256'])
    assert seal['all_owned_sessions_closed'] and seal['eboot_sha256']==EBOOT
    check(base/'PAYLOAD-SHA256SUMS',identity['source_manifest_sha256'])
    original={row.split('  ./',1)[1]:row.split('  ./',1)[0] for row in (base/'PAYLOAD-SHA256SUMS').read_text().splitlines()}
    check(source/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    check(package/'PAYLOAD-SHA256SUMS',identity['payload_manifest_sha256'])
    names,prefixes,sizes=set(),[],{}
    for row in (source/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        value,name=row.split('  ./',1);p=Path(name)
        assert not p.is_absolute() and '..' not in p.parts and name not in names
        names.add(name)
        for stage in (source/'stage',package/'stage'):check(stage/name,value)
        sizes['/'+name]=(source/'stage'/name).stat().st_size
        prefixes.append(('/'+name,sizes['/'+name],value))
    assert len(names)==399
    assert set(original)-names=={'USRDIR/openmw/wp1414-new-game-cache.enabled'}
    assert names-set(original)=={'USRDIR/openmw/wp1418-new-game-intro.enabled',INTRO_REL}
    changed=[]
    for name,h in original.items():
        check(base/'stage'/name,h)
        if name in names and check(source/'stage'/name)!=h:changed.append(name)
    assert sorted(changed)==['PARAM.SFO','USRDIR/EBOOT.BIN','USRDIR/openmw/openmw.cfg']
    for stage in (source/'stage',package/'stage'):
        assert {p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()}==names
        user_files=[]
        for p in stage.rglob('*'):
            assert not p.is_symlink()
            assert p.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave'}
            assert not re.fullmatch(r'\.w\d+of',p.suffix)
            if p.is_file() and 'userdata' in p.relative_to(stage).parts:user_files.append(p.relative_to(stage).as_posix())
        assert user_files==[INTRO_REL]
        assert sum(p.is_dir() for p in stage.rglob('*'))==68
    check(source/'stage'/INTRO_REL,INTRO_SHA)
    check(ROOT.parent/'Morrowind/Video/mw_intro.bik',INTRO_SHA)
    assert sizes['/'+INTRO_REL]==25969988
    # Both executable and movie mapping must match the observed fixture.
    for name in ('USRDIR/EBOOT.BIN','USRDIR/openmw/openmw.cfg'):
        assert check(source/'stage'/name)==check(fixture/'stage'/name)
    sfo=sfo_strings((source/'stage/PARAM.SFO').read_bytes())
    assert sfo['TITLE_ID']=='OMWP00010' and sfo['APP_VER']==sfo['VERSION']=='02.53'
    assert sfo['CATEGORY']=='HG' and sfo['TITLE']=='OpenMW PS3 WP1418 New Game Intro'
    raw=package/f'openmw-ps3-{LABEL}-update.pkg'
    final=package/f'openmw-ps3-{LABEL}-update.gnpdrm.pkg'
    raw_result,inventory=inspect_raw_package(raw,
        load_host_pkg(Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')),
        expected_content_id=CONTENT_ID,expected_items=467,expected_files=399,
        expected_directories=68,expected_paths=['/'+n for n in names],forbidden_paths=[],
        expected_file_prefixes=prefixes)
    assert {p for kind,_,p in inventory if kind=='file'}==set(sizes)
    for kind,size,path in inventory:
        if kind!='file':continue
        expected=sizes[path]
        if path=='/USRDIR/EBOOT.BIN':expected=((expected-0x30+63)&~63)+0x30
        assert size==expected,(path,size,expected)
    raw_record=load(package/'PACKAGE-VERIFICATION.json')
    assert raw_record['verified'] and raw_record['raw_package_sha256']==check(raw)
    final_hash=check(final);header=final.read_bytes()[:128]
    assert struct.unpack_from('>II',header)==(0x7f504b47,0x80000001)
    assert header[48:96].rstrip(b'\0').decode()==CONTENT_ID
    assert struct.unpack_from('>Q',header,24)[0]==final.stat().st_size==raw.stat().st_size
    assert final_hash!=check(raw)
    for row in (package/'SHA256SUMS').read_text().splitlines():
        h,name=row.split('  ',1);check(name,h)
    for p in (package/'SHA256SUMS',package/'PACKAGE-CONTENTS.txt',Path(__file__),
        ROOT/'tools/package_intro_hardware_wp1418.py',ROOT/'config/param-openmw-wp1418-new-game-intro.xml',
        ROOT/'reports/input/wp1418-hardware-package-v1.log'):check(p)
    result=dict(work_package='WP-1418-HARDWARE',version='02.53',title_id='OMWP00010',
        final_package=str(final),final_package_bytes=final.stat().st_size,final_package_sha256=final_hash,
        eboot_sha256=EBOOT,payload_manifest_sha256=identity['payload_manifest_sha256'],
        raw_package_verified=True,raw_payloads_verified=399,directories=68,items=467,
        finalized_header_verified=True,immutable_base_unchanged=True,unchanged_base_payloads=394,
        changed_payloads=sorted(changed),passive_label_replaced=True,fresh_profile='OPENMWPS3-W1417',
        executable_and_movie_mapping_match_closed_runtime=True,owner_content_included=True,
        private_owner_intro_only=True,owner_intro_path=INTRO_REL,owner_intro_sha256=INTRO_SHA,
        no_save_fixture_or_capture_keys=True,ordinary_new_game_full_intro_passed=True,
        controller_start_skip_observed=True,hardware_freeze_resolved=False,physical_ps3_tested=False,
        current_stereo_retested=False,full_character_creation_tested=False,audible_output_verified=False,
        av_sync_verified=False,production_baseline_promoted=False,checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k!='checked_files_sha256'},indent=2))


if __name__=='__main__':main()
