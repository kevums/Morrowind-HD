"""Derive an ordinary controller New Game/save/load observation of shipped WP1418."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    rows=[]
    def derive(source,target,changes):
        raw=(ROOT/source).read_bytes();text=raw.decode().replace('\r\n','\n');applied=[]
        for old,new,count in changes:
            actual=text.count(old)
            assert actual==count and count>0,(old,actual,count)
            text=text.replace(old,new);applied.append(dict(old=old,new=new,count=count))
        output=ROOT/target;assert not output.exists();output.write_bytes(text.encode())
        rows.append(dict(source=source,source_sha256=hashlib.sha256(raw).hexdigest(),
            output=target,output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),changes=applied))
    source='scripts/run-movie-queue-rpcs3-wp1417.ps1'
    text=(ROOT/source).read_text()
    helper_line=next(line for line in text.splitlines() if '$helperArguments += ' in line and "--host-identity" in line)
    helper_check=next(line for line in text.splitlines() if 'controller_helper_completed =' in line)
    new_checks=r"""    native_session_contract = [bool]$base.passed -and $baseExit -eq 0
    ordinary_name_committed = $tty -match 'WP1054_CHARGEN schema=1 stage=name_committed bytes=1 '
    ordinary_name_stage_advanced = $tty -match 'WP1054_CHARGEN schema=1 stage=name_stage_advanced creation_stage=1'
    review_accepted = $tty -match 'stage=review_accepted '
    full_chargen_state_observed = $tty -match 'MENU_ACTION schema=1 phase=layout state=2 chargen=-1 saving_allowed=1'
    ordinary_save_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=savegame').Count -ge 1
    ordinary_save_completed = [regex]::Matches($tty, "'[^\r\n]+' is saved in [0-9.]+ms").Count -ge 1
    ordinary_load_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=loadgame').Count -ge 1
    saved_game_reloaded = [regex]::Matches($tty, 'Reading save file [^\r\n]+\.omwsave').Count -ge 1
    no_save_or_load_exception = $tty -notmatch 'Failed to (save|load) (saved )?game'
    populated_scene_cleanup = $tty -match 'WP1388_SCENE_CLEAR_RECLAIM schema=1 native_sink=1 geometry_residents=[1-9][0-9]* '
"""
    derive(source,'scripts/run-intro-route-rpcs3-wp1419.ps1',[
        ("[ValidateRange(660,1200)][int] $ObservationSeconds = 660,","[ValidateRange(660,5400)][int] $ObservationSeconds = 5400,",1),
        ("[ValidateSet(0)][int] $DisplayProfile = 0,\n    [ValidateSet('full','skip')][string] $MovieTest = 'full'","[ValidateSet(0)][int] $DisplayProfile = 0",1),
        ("$profileName = 'WP1417-'","$profileName = 'WP1419-'",1),
        ('WP1417 externally requested','WP1419 externally requested',1),
        ("[void](New-Item -ItemType Directory -Path $movieRoot)\n[void](New-Item -ItemType Junction -Path (Join-Path $movieRoot 'Video') -Target $ownerMovies)",
         "if ((Hash-File (Join-Path $movieRoot 'Video/mw_intro.bik')) -ne $movieBefore['mw_intro.bik']) { throw 'Packaged intro differs from owner source' }",1),
        ("$stage = Join-Path $RuntimeStageRoot 'stage'", """$stage = Join-Path $RuntimeStageRoot 'stage'
$savesRoot = Join-Path $stage 'USRDIR/userdata/openmw/saves'
if ((Test-Path -LiteralPath $savesRoot) -and @(Get-ChildItem -LiteralPath $savesRoot -Recurse -File).Count) { throw 'Fresh New Game observation cannot import saves' }""",1),
        ('wp1417-intro-pad.py','wp1390-vgamepad-ui.py',2),
        (helper_line+'\n','',1),
        ('WP1417_TIMED_PAD_READY','WP1390_VGAMEPAD_READY',1),
        ('run-game-shell-rpcs3-wp1370.ps1','run-native-session-rpcs3-wp1390.ps1',2),
        ('-WorkPackage WP-1417','-WorkPackage WP-1419',1),
        ('-UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop `',
         '-UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop -RequireNewGameStart -RequireCellActivation -RequireNativeWorldActive `',1),
        ("work_package='WP-1417';","work_package='WP-1419';",1),
        (helper_check,"    controller_helper_completed = [IO.File]::ReadAllText($helperOut) -match 'WP1390_VGAMEPAD_DONE bootstrap=0 commands=[0-9]+ captured=1 finished=1'",1),
        ('    native_world_observed = ',new_checks+'    native_world_observed = ',1),
        ("work_package='WP-1417-NEW-GAME-RPCS3'","work_package='WP-1419-INTRO-ROUTE-RPCS3'",1),
        ('movie_test=$MovieTest; display_profile=$DisplayProfile; movement_requested=$false; name_input_requested=$false; interactive_commands=$false; timed_commands=$true;',
         'display_profile=$DisplayProfile; movement_requested=$true; name_input_requested=$true; interactive_commands=$true; timed_commands=$false;',1),
        ('wp1417-new-game-loader-result.json','wp1419-intro-route-result.json',1),
        ("# The inherited shell runner's session gate is separate from these New Game checks.",
         '# Ordinary native session, complete character creation, and save/reload are required.',1),
    ])
    derive('scripts/close-movie-queue-wp1417.ps1','scripts/close-intro-route-wp1419.ps1',[
        ("[ValidateSet('full','skip')][string] $Role","[ValidateSet('route')][string] $Role",1),
        ('*wp1417-intro-pad*','*wp1390-vgamepad-ui*',1),
        ('WP-1417','WP-1419',1),('WP1417_LOADER_CLOSED','WP1419_ROUTE_CLOSED',1),
    ])
    report=ROOT/'reports/input/wp1419-intro-route-derivation-v1.json';assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1419',native_changes=False,derivations=rows),indent=2)+'\n').encode())
    print('WP1419_DERIVED runners=2 native_changes=0')


if __name__=='__main__':main()
