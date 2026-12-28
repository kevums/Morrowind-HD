"""Prepare a fresh WP1388 full New Game/save/reload observation (WP1390)."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    rows=[]
    def derive(source,target,changes):
        text=(ROOT/source).read_text(encoding='utf-8')
        applied=[]
        for old,new,count in changes:
            actual=text.count(old)
            if count is None: count=actual
            assert count>0 and actual==count,(target,old,actual,count)
            text=text.replace(old,new)
            applied.append(dict(old=old,new=new,count=count))
        path=ROOT/target
        if path.exists():
            assert path.read_bytes()==text.encode(), 'Refusing to replace different output'
        else:
            path.write_bytes(text.encode())
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),
            output=target,output_sha256=digest(path),changes=applied))
    derive('scripts/wp1389-vgamepad-ui.py','scripts/wp1390-vgamepad-ui.py',
           [('WP1389','WP1390',None)])
    old="""        (Test-SinglePlayerMarker $capturedPreGameMarkerText) -and
            $capturedText -like \x60
                '*OPENMW_PS3_TES3MP_GAME_SHELL_RESULT selected=0*ready=1*active=0*config=skipped*connected=0*preinit=0*request=0*response=0*marker=0*status=skipped*' -and"""
    new="""        # Ordinary native single-player startup does not call the TES3MP
        # diagnostic shell. Require its actual handoff and single-player selection.
        (Test-SinglePlayerMarker $capturedPreGameMarkerText) -and
            (Test-RendererHandoff $capturedHandoffText) -and
            (Test-RendererHandoff $capturedText) -and"""
    derive('scripts/run-game-shell-rpcs3-wp1387.ps1','scripts/run-native-session-rpcs3-wp1390.ps1',[
        (old,new,1),
        ("        expected_session_mode = $ExpectedSessionMode","        session_contract = 'ordinary-native-single-player-or-tes3mp'\n        expected_session_mode = $ExpectedSessionMode",1)])
    extras=r"""    native_session_contract = [bool]$base.passed -and $baseExit -eq 0
    full_chargen_state_observed = $tty -match 'MENU_ACTION schema=1 phase=layout state=2 chargen=-1 saving_allowed=1'
    ordinary_save_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=savegame').Count -eq 1
    ordinary_load_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=loadgame').Count -eq 1
    saved_game_reloaded = [regex]::Matches($tty, 'Reading save file [^\r\n]+\.omwsave').Count -eq 1
    no_save_or_load_exception = $tty -notmatch 'Failed to (save|load) (saved )?game'
    populated_scene_cleanup = $tty -match 'WP1388_SCENE_CLEAR_RECLAIM schema=1 native_sink=1 geometry_residents=[1-9][0-9]* '
    cleanup_final_snapshot = $tty -match 'WP1388_SCENE_CLEAR_MEMORY schema=1 stage=allocator_trimmed query_result=0'
"""
    derive('scripts/run-tutorial-observation-rpcs3-wp1387.ps1','scripts/run-full-route-rpcs3-wp1390.ps1',[
        ('WP1387','WP1390',None),('WP-1387','WP-1390',None),('1386','1388',None),
        ('wp1387-vgamepad-ui.py','wp1390-vgamepad-ui.py',None),('WP1373','WP1390',None),
        ('run-game-shell-rpcs3-wp1387.ps1','run-native-session-rpcs3-wp1390.ps1',None),
        ('prepare_boot_selection_wp1388.py','prepare_reload_selection_wp1389_candidate.py',1),
        ('wp1387-tutorial-result.json','wp1390-full-route-result.json',1),
        ("$stage = Join-Path $RuntimeStageRoot 'stage'",
         """$stage = Join-Path $RuntimeStageRoot 'stage'
# A fresh runtime gets no imported save, so New Game is the initial menu selection.
$savesRoot = Join-Path $stage 'USRDIR/userdata/openmw/saves'
if ((Test-Path -LiteralPath $savesRoot) -and @(Get-ChildItem -LiteralPath $savesRoot -Recurse -File).Count) { throw 'Expected a fresh empty save directory' }""",1),
        ('        -UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop \x60',
         '        -UseVideoRenderer -RequireRendererHandoff -RequireEngineLoop -RequireNewGameStart -RequireCellActivation -RequireNativeWorldActive \x60',1),
        ('    native_world_observed = ',extras+'    native_world_observed = ',1),
        ('# The inherited shell runner\'s session gate is separate from these New Game checks.',
         '# Native session, save/reload and initial New Game checks are all required.',1)])
    # Validate all substitutions against immutable source snapshots.
    for row in rows:
        text=(ROOT/row['source']).read_text(encoding='utf-8')
        for c in row['changes']:
            assert text.count(c['old'])==c['count']
            text=text.replace(c['old'],c['new'])
        assert text.encode()==(ROOT/row['output']).read_bytes()
        if row['output'].endswith('.py'): ast.parse(text)
    report=ROOT/'reports/input/wp1390-full-route-tool-derivation.json'
    assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1390',derivations=rows,passed=True),indent=2)+'\n').encode())
    names=[row['output'] for row in rows]+[row['source'] for row in rows]+[
        'tools/prepare_full_route_wp1390.py','tools/prepare_reload_selection_wp1389_candidate.py',
        'scripts/invoke-shared-rpcs3.ps1','scripts/rpcs3-process-guard.ps1',
        'tools/capture_rpcs3_printwindow_wp1370.py','tools/send_pad_command_wp1370.py',
        'tools/prepare_rpcs3_virtual_pad_profile.py','tools/write_ps3_pregame_display_record_wp1209.py',
        'reports/input/wp1390-full-route-tool-derivation.json',
        'artifacts/diagnostics/wp1389-reload-candidate-payload-v1/PAYLOAD-SHA256SUMS',
        'artifacts/diagnostics/wp1389-reload-candidate-payload-v1/result.json',
        'artifacts/diagnostics/wp1389-reload-candidate-payload-v1/stage/USRDIR/EBOOT.BIN',
        'artifacts/diagnostics/wp1388-scene-clear-isolated-nativepack-v1/boot-isolation.json',
        'reports/renderer/wp1388-scene-clear-native-audit-v1.json']
    frozen={str((ROOT/name).resolve()):digest(ROOT/name) for name in sorted(set(names))}
    seal=ROOT/'reports/input/wp1390-full-route-inputs-v1.json'
    assert not seal.exists()
    seal.write_bytes((json.dumps(frozen,indent=2)+'\n').encode())
    print('WP1390_TOOLS_RECONSTRUCTED count=3 frozen_inputs='+str(len(frozen)))


if __name__=='__main__': main()
