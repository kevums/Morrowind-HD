"""Derive frozen observation runners for two ordinary controller save loads."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    rows=[]; outputs={}
    def derive(source,target,changes):
        text=(ROOT/source).read_text(); applied=[]
        for old,new,count in changes:
            actual=text.count(old)
            if count is None: count=actual
            assert count>0 and actual==count,(target,old,actual,count)
            text=text.replace(old,new); applied.append(dict(old=old,new=new,count=count))
        assert not (ROOT/target).exists(); outputs[target]=text.encode()
        rows.append(dict(source=source,source_sha256=digest(ROOT/source),output=target,
                         output_sha256=hashlib.sha256(text.encode()).hexdigest(),changes=applied))
    original=(ROOT/'scripts/wp1387-vgamepad-recovery.py').read_text()
    retry=original[original.index('def read_host_command('):original.index('def completed_prefix(')]
    derive('scripts/wp1387-vgamepad-ui.py','scripts/wp1389-vgamepad-ui.py',[
        ('def main():',retry+'def main():',1),
        ('raw = command_path.read_bytes()','raw = read_host_command(command_path)',1),
        ('WP1373','WP1389',None)])
    for role,generation in (('control','1386'),('candidate','1388')):
        derive('tools/prepare_boot_selection_wp1386.py',f'tools/prepare_reload_selection_wp1389_{role}.py',
               [('1386',generation,None)] if generation!='1386' else [('isolated test saved-selection','isolated control reload saved-selection',1)])
        changes=[('WP1387','WP1389',None),('WP-1387','WP-1389',None),
                 ('wp1387-vgamepad-ui.py','wp1389-vgamepad-ui.py',None),('WP1373','WP1389',None),
                 ('wp1387-tutorial-result.json','wp1389-reload-result.json',1),
                 ('WP-1389-NEW-GAME-RPCS3','WP-1389-RELOAD-RPCS3',1),
                 ('[ValidateRange(600,7200)][int] $ObservationSeconds = 7200,',
                  '[ValidateRange(600,7200)][int] $ObservationSeconds = 2700,',1),
                 ('    [ValidateSet(0)][int] $DisplayProfile = 0',
                  '    [Parameter(Mandatory=$true)][string] $SaveFixture,\n    [ValidateSet(0)][int] $DisplayProfile = 0',1)]
        if generation!='1386': changes.append(('1386',generation,None))
        changes += [(f'prepare_boot_selection_wp{generation}.py',f'prepare_reload_selection_wp1389_{role}.py',1),
          ("$stage = Join-Path $RuntimeStageRoot 'stage'", """$stage = Join-Path $RuntimeStageRoot 'stage'
$SaveFixture = [IO.Path]::GetFullPath($SaveFixture)
if ($SaveFixture -ne $identity.save_fixture -or (Hash-File $SaveFixture) -ne $identity.save_fixture_sha256) { throw 'Save fixture identity changed' }
$saveCopy = Join-Path $stage 'USRDIR/userdata/openmw/saves/1/Day_2___17_Last_Seed_3_p_m_.omwsave'
if (Test-Path -LiteralPath $saveCopy) { throw 'Unexpected existing runtime save' }
[void](New-Item -ItemType Directory -Path (Split-Path -Parent $saveCopy) -Force)
Copy-Item -LiteralPath $SaveFixture -Destination $saveCopy
if ((Hash-File $saveCopy) -ne $identity.save_fixture_sha256) { throw 'Save copy mismatch' }""",1)]
        source=(ROOT/'scripts/run-tutorial-observation-rpcs3-wp1387.ps1').read_text()
        begin=source.index('    ordinary_new_game_order = '); end=source.index('    native_world_observed = ',begin)
        changes.append((source[begin:end],"""    two_ordinary_save_loads = [regex]::Matches($tty, 'Reading save file Day_2___17_Last_Seed_3_p_m_\\.omwsave').Count -eq 2
    two_save_headers_read = [regex]::Matches($tty, "Loading saved game 'Day 2 - 17 Last Seed 3 p.m.' for character '1'").Count -eq 2
    ordinary_load_menu = [regex]::Matches($tty, 'MENU_ACTION schema=1 phase=click name=loadgame').Count -eq 2
    no_new_game_started = $tty -notmatch 'Starting a new game'
    save_fixture_source_preserved = (Hash-File $SaveFixture) -eq $identity.save_fixture_sha256
    save_fixture_copy_preserved = (Hash-File $saveCopy) -eq $identity.save_fixture_sha256
""",1))
        changes += [("    new_game_trace_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1375_new_game_trace.txt')\n",'',1),
            ("    no_new_game_exception = $tty -notmatch 'Failed to start new game|NEW_GAME_PROGRESS[^\\r\\n]*stage=new_game_exception'",
             "    no_load_exception = $tty -notmatch 'Failed to load saved game'",1),
            ("    physical_ps3_evidence=$false; gameplay_validated=$false; chargen_complete=$false;",
             "    physical_ps3_evidence=$false; gameplay_validated=$false; visual_reload_verified=$false;",1)]
        derive('scripts/run-tutorial-observation-rpcs3-wp1387.ps1',f'scripts/run-save-reload-rpcs3-wp1389-{role}.ps1',changes)
    for name,data in outputs.items(): (ROOT/name).write_bytes(data)
    for row in rows:
        text=(ROOT/row['source']).read_text()
        for c in row['changes']:
            assert text.count(c['old'])==c['count']; text=text.replace(c['old'],c['new'])
        assert text.encode()==(ROOT/row['output']).read_bytes()
    report=ROOT/'reports/input/wp1389-reload-tool-derivation.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1389',passed=True,derivations=rows,
        recovery_retry_source_sha256=digest(ROOT/'scripts/wp1387-vgamepad-recovery.py')),
        indent=2)+'\n').encode())
    print('WP1389_RELOAD_TOOLS_RECONSTRUCTED count='+str(len(rows)))


if __name__=='__main__': main()
