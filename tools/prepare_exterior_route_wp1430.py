"""Retain WP1429 and exercise actual New Game/door transitions with external pad input."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    rows=[]
    def derive(src,dst,edits):
        source=ROOT/src; text=source.read_text()
        for a,b in edits:
            assert text.count(a)==1,(src,a,text.count(a))
            text=text.replace(a,b)
        target=ROOT/dst; assert not target.exists(); target.write_bytes(text.encode())
        rows.append(dict(source=src,source_sha256=digest(source),target=dst,
            target_sha256=digest(target),replacements=edits))
    runner=(ROOT/'scripts/run-epa-heap-rpcs3-wp1429.ps1').read_text()
    timed=next(s for s in runner.splitlines() if "$helperArguments += @('--host-identity'" in s)
    derive('scripts/run-epa-heap-rpcs3-wp1429.ps1','scripts/run-exterior-route-rpcs3-wp1430.ps1',[
        ('[ValidateRange(240,1200)]','[ValidateRange(240,7200)]'),
        ("$stage = Join-Path $RuntimeStageRoot 'stage'", """$stage = Join-Path $RuntimeStageRoot 'stage'
if (Test-Path -LiteralPath (Join-Path $stage 'USRDIR/userdata/openmw/saves')) { throw 'Fresh New Game route must have no imported saves' }"""),
        ("$helperArguments = @(('\"{0}\"' -f (Join-Path $PSScriptRoot 'wp1429-new-game-pad.py'))", "$helperArguments = @(('\"{0}\"' -f (Join-Path $PSScriptRoot 'wp1390-vgamepad-ui.py'))"),
        (timed,''),
        ("'WP1429_TIMED_PAD_READY'", "'WP1390_VGAMEPAD_READY'"),
        ("Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1429-new-game-pad.py')", "Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1390-vgamepad-ui.py')"),
        ("'WP1429_TIMED_PAD_DONE commands=3 finished=1 guest_reads=0'", "'WP1390_VGAMEPAD_DONE bootstrap=0 commands=[0-9]+ captured=1 finished=1'"),
        ("work_package='WP-1429-NEW-GAME-RPCS3'", "work_package='WP-1430-EXTERIOR-NEW-GAME-ROUTE'"),
        ("movement_requested=$false; name_input_requested=$false; interactive_commands=$false; timed_commands=$true;", "movement_requested=$true; name_input_requested=$true; interactive_commands=$true; timed_commands=$false;"),
        ("'wp1429-new-game-loader-result.json'", "'wp1430-exterior-route-result.json'"),
    ])
    derive('scripts/invoke-epa-heap-wp1429.ps1','scripts/invoke-exterior-route-wp1430.ps1',[
        ('wp1429-loader-mono-session-v1.out','wp1430-exterior-route-session-v1.out'),
        ('WP1429 bounded New Game player placement observation','WP1430 fresh New Game through the actual tutorial exterior doors'),
        ('run-epa-heap-rpcs3-wp1429.ps1','run-exterior-route-rpcs3-wp1430.ps1'),
        ('wp1429-epa-heap-fixture-v1','wp1429-epa-heap-hardware-v1'),
        ('artifacts/diagnostics/wp1429-epa-heap-mono-0001','artifacts/diagnostics/wp1430-exterior-route-0001'),
        ('reports/runtime/wp1429-epa-heap-mono-0001','reports/runtime/wp1430-exterior-route-0001'),
        ('-ObservationSeconds 480','-ObservationSeconds 7200'),
    ])
    paths=[ROOT/r[k] for r in rows for k in ('source','target')]+[Path(__file__),
        ROOT/'scripts/wp1390-vgamepad-ui.py',ROOT/'tools/send_pad_command_wp1370.py',
        ROOT/'tools/capture_rpcs3_printwindow_wp1370.py',ROOT/'scripts/invoke-shared-rpcs3.ps1']
    out=ROOT/'reports/input/wp1430-exterior-route-inputs-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(dict(work_package='WP-1430',derivations=rows,
        fresh_new_game=True,imported_saves=False,executable_changed=False,
        controller_input_only=True,guest_reads_while_running=False,
        checked_files_sha256={str(p):digest(p) for p in paths}),indent=2)+'\n').encode())
    print('WP1430_FRESH_ROUTE_READY ordinary_new_game=1 skips=0 imported_saves=0')

if __name__=='__main__': main()
