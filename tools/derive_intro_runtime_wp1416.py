"""Derive timed full-playback/skip observations without live guest inspection."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    checked={};changes=[]
    def digest(raw):return hashlib.sha256(raw).hexdigest()
    def derive(src,dst,edits):
        raw=(ROOT/src).read_bytes();checked[src]=digest(raw);text=raw.decode().replace('\r\n','\n');rows=[]
        for old,new in edits:
            count=text.count(old);assert count,(src,old);text=text.replace(old,new)
            rows.append(dict(old=old,new=new,count=count))
        p=ROOT/dst;assert not p.exists()
        if p.suffix=='.py':ast.parse(text)
        p.write_bytes(text.encode());checked[dst]=digest(p.read_bytes())
        changes.append(dict(source=src,target=dst,changes=rows))
    full=[dict(at_seconds=90,kind='button',button='a',duration_ms=2000),
          dict(at_seconds=245,kind='capture'),dict(at_seconds=600,kind='finish')]
    skip=[dict(at_seconds=90,kind='button',button='a',duration_ms=2000),
          dict(at_seconds=250,kind='button',button='start',duration_ms=2000),
          dict(at_seconds=540,kind='capture'),dict(at_seconds=600,kind='finish')]
    for name,seq in (('full',full),('skip',skip)):
        p=ROOT/f'tests/fixtures/wp1416-intro-{name}-sequence.json';assert not p.exists()
        p.write_bytes((json.dumps(seq,indent=2)+'\n').encode());checked[str(p.relative_to(ROOT))]=digest(p.read_bytes())
    helper=(ROOT/'scripts/wp1413-new-game-pad.py').read_text()
    old_schedule=helper[helper.index('    assert schedule == ['):helper.index('    root = Path')]
    derive('scripts/wp1413-new-game-pad.py','scripts/wp1416-intro-pad.py',[
        ('1413','1416'),(old_schedule,'    assert schedule in ('+repr(full)+', '+repr(skip)+')\n'),
        ('pad.press_button(button=vg.XUSB_BUTTON.XUSB_GAMEPAD_A); pad.update()',
         "button = {'a': vg.XUSB_BUTTON.XUSB_GAMEPAD_A, 'start': vg.XUSB_BUTTON.XUSB_GAMEPAD_START}[planned['button']]\n                pad.press_button(button=button); pad.update()"),
        ('Select ordinary New Game once, then capture the loader outcome without guest reads.',
         'Observe the real intro and optional Start-button skip using host-timed input only.')])
    derive('tools/prepare_startup_selection_wp1413.py','tools/prepare_intro_selection_wp1416.py',[('1413','1416')])
    derive('scripts/close-startup-ref-cache-wp1413.ps1','scripts/close-intro-game-wp1416.ps1',[
        ('1413','1416'),('wp1416-new-game-pad','wp1416-intro-pad'),("ValidateSet('control','candidate')","ValidateSet('full','skip')")])
    runner='scripts/run-startup-ref-cache-rpcs3-wp1413.ps1'
    old_args=next(x for x in (ROOT/runner).read_text().splitlines() if "$helperArguments += @('--host-identity'" in x).replace('1413','1416')
    new_args=old_args.replace("'tests/fixtures/wp1416-new-game-loader-sequence.json'","('tests/fixtures/wp1416-intro-' + $MovieTest + '-sequence.json')")
    owner_setup='''$ownerMovies = Join-Path (Split-Path -Parent $OwnerContent) 'Video'
$movieBefore = [ordered]@{}
foreach ($file in Get-ChildItem -LiteralPath $ownerMovies -File) { $movieBefore[$file.Name] = Hash-File $file.FullName }
if ($movieBefore['mw_intro.bik'] -ne 'e882bd7ee2b3c8b0f5848652f177c94812457c0ac0f2fb4087fa79933cbabd16') { throw 'Owned intro changed' }
$movieRoot = Join-Path $stage 'USRDIR/userdata/openmw/owned-goty-v1/media'
[void](New-Item -ItemType Directory -Path $movieRoot)
[void](New-Item -ItemType Junction -Path (Join-Path $movieRoot 'Video') -Target $ownerMovies)
'''
    movie_audit='''$movieAudit = @($movieBefore.Keys | ForEach-Object {
    $actual = Hash-File (Join-Path $ownerMovies $_)
    [ordered]@{ path=$_; expected_sha256=$movieBefore[$_]; actual_sha256=$actual; passed=($actual -eq $movieBefore[$_]) }
})
$moviesPreserved = $movieAudit.Count -eq $movieBefore.Count -and @($movieAudit | Where-Object { -not $_.passed }).Count -eq 0
[IO.File]::WriteAllText((Join-Path $EvidenceDirectory 'owner-movie-audit.json'), ($movieAudit | ConvertTo-Json -Depth 6) + "`n", [Text.UTF8Encoding]::new($false))
'''
    derive(runner,'scripts/run-intro-game-rpcs3-wp1416.ps1',[
        ('1413','1416'),
        ('[ValidateSet(0)][int] $DisplayProfile = 0','[ValidateSet(0)][int] $DisplayProfile = 0,\n    [ValidateSet(\'full\',\'skip\')][string] $MovieTest = \'full\''),
        ('(1372|1374|1375|1402|1412|1416)','(1372|1374|1375|1402|1412|1413|1416)'),
        ('wp1416-new-game-pad.py','wp1416-intro-pad.py'),
        ('prepare_startup_selection_wp1416.py','prepare_intro_selection_wp1416.py'),
        (old_args,new_args),
        ('$emulatorRoot = Split-Path -Parent $Rpcs3Exe',owner_setup+'$emulatorRoot = Split-Path -Parent $Rpcs3Exe'),
        ('$payloadsPreserved =',movie_audit+'$payloadsPreserved ='),
        ('    owner_files_preserved = $ownersPreserved','    owner_files_preserved = $ownersPreserved\n    owner_movies_preserved = $moviesPreserved'),
        ("-match 'WP1416_TIMED_PAD_DONE commands=3 finished=1 guest_reads=0'",
         "-match ('WP1416_TIMED_PAD_DONE commands=' + $(if ($MovieTest -eq 'full') { '3' } else { '4' }) + ' finished=1 guest_reads=0')"),
        ("    display_profile=$DisplayProfile; movement_requested=$false;", "    movie_test=$MovieTest; display_profile=$DisplayProfile; movement_requested=$false;"),
        ("    no_new_game_exception =", "    no_movie_error = $tty -notmatch 'Failed to play video|Unsupported codec|Could not open.*video|Failed to open.*video'\n    no_new_game_exception =")])
    derive('scripts/invoke-startup-ref-cache-wp1413.ps1','scripts/invoke-intro-game-wp1416.ps1',[
        ('param()','param([ValidateSet(\'full\',\'skip\')][string]$MovieTest=\'full\')'),
        ('1413','1416'),('startup-ref-cache','intro-game'),
        ("'reports/input/wp1416-loader-mono-session-v1.out'","('reports/input/wp1416-intro-' + $MovieTest + '-session-v1.out')"),
        ("'artifacts/diagnostics/wp1416-intro-game-mono-0001'","('artifacts/diagnostics/wp1416-intro-game-' + $MovieTest + '-0001')"),
        ("'reports/runtime/wp1416-intro-game-mono-0001'","('reports/runtime/wp1416-intro-game-' + $MovieTest + '-0001')"),
        ('-ObservationSeconds 660 -DisplayProfile 0','-ObservationSeconds 660 -DisplayProfile 0 -MovieTest $MovieTest'),
        ('WP1416 ordinary New Game reference-cache validation','WP1416 real intro playback and return to character creation')])
    report=ROOT/'reports/input/wp1416-runtime-derivation-v1.json';assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1416',derivations=changes,checked_files_sha256=checked,
        full_movie_schedule=full,skip_schedule=skip,live_guest_reads=False),indent=2)+'\n').encode())
    print('WP1416_RUNTIME_TOOLS_READY modes=full,skip guest_reads=0')


if __name__=='__main__':main()
