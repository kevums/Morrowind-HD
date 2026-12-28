"""Build the private update from WP1417's closed full/Skip observations.

Run under the pinned WSL environment. No rebuild or game launch is performed.
The owner's original intro is copied into the tested VFS path, outside Git.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from prepare_nearby_hardware_wp1353 import EXCLUDED

ROOT=Path(__file__).resolve().parents[1]
LABEL='wp1418-v2.53-new-game-intro'
BASE=ROOT/'artifacts/diagnostics/wp1414-new-game-cache-hardware-v1'
FIXTURE=ROOT/'artifacts/diagnostics/wp1417-movie-queue-fixture-v1'
ISOLATED=ROOT/'artifacts/diagnostics/wp1417-movie-queue-isolated-nativepack-v1'
OUT=ROOT/'artifacts/diagnostics/wp1418-new-game-intro-hardware-v1'
HOST=Path('/home/kevums/.local/ps3dev-host-tools-e965e3d8')
SDK=Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
EBOOT='88d5f3de811b7309a1afdeb6e494d85b4facb7d7dc1205e6994b51d51b264866'
BASE_MANIFEST='02c06c7c0a24d4a680de566a398e17136bc479d65f9be2d3f7ba070b1f20c4f0'
FIXTURE_MANIFEST='df770c3bc693ac40fc9b3f8c67493b5afd90b8af38cf473237f02dc9d242653a'
INTRO=ROOT.parent/'Morrowind/Video/mw_intro.bik'
INTRO_SHA='e882bd7ee2b3c8b0f5848652f177c94812457c0ac0f2fb4087fa79933cbabd16'
INTRO_REL='USRDIR/userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik'
SENTINEL='USRDIR/openmw/wp1418-new-game-intro.enabled'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def entries(directory):
    result={}
    for row in (directory/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,name=row.split('  ./',1)
        p=Path(name)
        assert not p.is_absolute() and '..' not in p.parts and name not in result
        assert digest(directory/'stage'/name)==expected,name
        result[name]=expected
    assert {p.relative_to(directory/'stage').as_posix() for p in (directory/'stage').rglob('*') if p.is_file()}==set(result)
    return result


def check_payload(stage):
    user_files=[]
    for p in stage.rglob('*'):
        assert not p.is_symlink()
        assert p.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave'}
        assert not re.fullmatch(r'\.w\d+of',p.suffix)
        if p.is_file() and 'userdata' in p.relative_to(stage).parts:
            user_files.append(p.relative_to(stage).as_posix())
    assert user_files==[INTRO_REL]
    assert digest(stage/INTRO_REL)==INTRO_SHA
    for name in EXCLUDED:assert not (stage/'USRDIR/openmw'/name).exists()


def main():
    assert not OUT.exists() and not (ROOT/'artifacts/updates'/LABEL).exists()
    checked={}
    def check(p,h=None):
        actual=digest(p);assert h is None or h==actual,str(p)
        checked[str(p)]=actual;return actual
    def load(p,h=None):check(p,h);return json.loads(p.read_bytes())
    seal=load(ROOT/'reports/input/wp1417-completion-v1.json')
    assert seal['all_owned_sessions_closed'] and seal['native_audit_passed']
    assert seal['ordinary_new_game_full_intro_passed'] and seal['controller_start_skip_observed']
    assert seal['first_interior_and_name_prompt_visually_verified'] and seal['native_intro_frame_visually_verified']
    assert seal['prior_oom_candidate_remains_rejected'] and not seal['physical_ps3_tested']
    assert seal['eboot_sha256']==EBOOT
    audit=load(ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json')
    native=load(ROOT/'artifacts/diagnostics/wp1417-movie-queue-nativepack-v2/candidate-identity.json',seal['native_identity_sha256'])
    boot=load(ISOLATED/'boot-isolation.json')
    assert audit['verification_passed'] and audit['source_restored']
    assert seal['native_identity_sha256']==audit['native_identity_sha256']==boot['native_identity_sha256']
    assert boot['fresh_profile']=='OPENMWPS3-W1417'
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(4,48)
    check(ISOLATED/'EBOOT.BIN',EBOOT)
    check(ISOLATED/'openmw-wp1417-runtime-linked.elf',boot['linked_sha256'])
    # Rebind the observations used to accept this exact executable; avoid copying
    # inherited fixture metadata that still describes the old WP1414 delivery.
    for mode in ('full','skip'):
        for kind in ('review','visual'):
            path=ROOT/f'reports/input/wp1417-intro-{mode}-{kind}-v1.json'
            matches=[h for p,h in seal['checked_files_sha256'].items() if p.replace('\\','/').endswith('/'+path.relative_to(ROOT).as_posix())]
            assert len(matches)==1
            result=load(path,matches[0])
            if kind=='review':assert result['eboot_sha256']==EBOOT and result['inherited_scoped_passed'] and not result['failed_checks']
    check(BASE/'PAYLOAD-SHA256SUMS',BASE_MANIFEST)
    check(FIXTURE/'PAYLOAD-SHA256SUMS',FIXTURE_MANIFEST)
    old=load(BASE/'result.json')
    original=entries(BASE);tested=entries(FIXTURE)
    assert len(original)==len(tested)==398 and set(original)==set(tested)
    assert sorted(n for n in tested if tested[n]!=original[n])==['USRDIR/EBOOT.BIN','USRDIR/openmw/openmw.cfg']
    check(INTRO,INTRO_SHA);assert INTRO.stat().st_size==25969988
    stage=OUT/'stage'
    for name in tested:
        if name in ('PARAM.SFO',old['passive_sentinel']):continue
        destination=stage/name;destination.parent.mkdir(parents=True,exist_ok=True)
        os.link(FIXTURE/'stage'/name,destination)
    (stage/SENTINEL).write_bytes(b'WP1418 private New Game intro update; physical validation pending\n')
    destination=stage/INTRO_REL;destination.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(INTRO,destination)
    subprocess.run([sys.executable,str(HOST/'sfo.py'),'--title','OpenMW PS3 WP1418 New Game Intro',
        '--appid','OMWP00010','-f',str(ROOT/'config/param-openmw-wp1418-new-game-intro.xml'),str(stage/'PARAM.SFO')],check=True)
    config=stage/'USRDIR/openmw/openmw.cfg';text=config.read_text()
    assert re.search(r'^skip-menu=false$',text,re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=|^new-game=true',text,re.M)
    assert 'fallback=Movies_New_Game,mw_intro.bik' in text
    assert 'data="/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/media"' in text
    check_payload(stage)
    rows=[(digest(p),p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
    directories=sum(p.is_dir() for p in stage.rglob('*'))
    assert len(rows)==399 and directories==68
    (OUT/'PAYLOAD-SHA256SUMS').write_bytes(''.join(f'{h}  ./{name}\n' for h,name in rows).encode())
    identity=dict(work_package='WP-1418-HARDWARE',version='02.53',title_id='OMWP00010',
        eboot_sha256=EBOOT,eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'],native_identity_sha256=seal['native_identity_sha256'],
        native_audit_sha256=digest(ROOT/'reports/renderer/wp1417-movie-queue-native-audit-v1.json'),
        runtime_seal_sha256=digest(ROOT/'reports/input/wp1417-completion-v1.json'),
        fresh_profile=boot['fresh_profile'],payload_manifest_sha256=digest(OUT/'PAYLOAD-SHA256SUMS'),
        source_manifest_sha256=BASE_MANIFEST,tested_manifest_sha256=FIXTURE_MANIFEST,
        stage_files=399,stage_directories=68,sfo_sha256=digest(stage/'PARAM.SFO'),passive_sentinel=SENTINEL,
        config_sha256=digest(config),config_bytes=config.stat().st_size,
        settings_sha256=digest(stage/'USRDIR/config/openmw/settings.cfg'),
        controlled_game_objects=52,rebuilt_game_objects=4,retained_game_objects=48,
        native_build_baseline='WP1416',delivery_baseline='WP1414',
        ordinary_new_game_full_intro_passed=True,controller_start_skip_observed=True,
        owner_content_included=True,private_owner_intro_only=True,owner_intro_path=INTRO_REL,
        owner_intro_sha256=INTRO_SHA,owner_intro_bytes=25969988,save_fixture_included=False,
        executable_unchanged_from_wp1417=True,physical_ps3_tested=False,hardware_freeze_resolved=False,
        current_stereo_retested=False,full_character_creation_tested=False,audible_output_verified=False,
        av_sync_verified=False,production_baseline_promoted=False,checked_inputs_sha256=checked)
    (OUT/'result.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
    values=dict(WORK_PACKAGE='WP1418',LABEL=LABEL,TESTED_ROOT=OUT,
        MANIFEST_SHA256=identity['payload_manifest_sha256'],SFO_SHA256=identity['sfo_sha256'],
        EBOOT_SHA256=EBOOT,CONFIG_SHA256=identity['config_sha256'],EBOOT_BYTES=identity['eboot_bytes'],
        CONFIG_BYTES=identity['config_bytes'],EXPECTED_FILES=399,EXPECTED_DIRECTORIES=68,
        EXPECTED_ITEMS=467,NATIVE_MENU_MODE=1,EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR',VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+name for name in sorted(EXCLUDED)),
        STAGE_TOOL=Path(__file__).resolve(),PACKAGE_SCRIPT=Path(__file__).resolve())
    environment=dict(os.environ,PS3DEV=str(SDK),PS3_HOST_TOOLS=str(HOST))
    environment.update({'OPENMW_PS3_PHYSICAL_'+k:str(v) for k,v in values.items()})
    print('WP1418_HARDWARE_STAGE_READY files=399 private_owned_intro=1 native_changes=0',flush=True)
    subprocess.run(['bash',str(ROOT/'scripts/package-physical-video-handoff-wp939.sh')],env=environment,check=True)
    check(INTRO,INTRO_SHA)


if __name__=='__main__':main()
