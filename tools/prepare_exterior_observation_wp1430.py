"""Observe the owner's exterior save using the unchanged hardware-accepted WP1429."""
import ast
import hashlib
import json
from pathlib import Path
import sys
import struct
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def save_summary(data):
    counts=Counter(); summary={}; cursor=0
    while cursor < len(data):
        assert cursor+16 <= len(data)
        tag,size,_,_=struct.unpack_from('<4sIII',data,cursor)
        start=cursor+16; end=start+size; assert end<=len(data)
        counts[tag.decode('ascii')]+=1
        if tag in (b'SAVE',b'GLOB'):
            subs=[]; pos=start
            while pos<end:
                assert pos+8<=end
                name,length=struct.unpack_from('<4sI',data,pos)
                assert pos+8+length<=end
                subs.append((name,data[pos+8:pos+8+length])); pos+=8+length
            fields=dict(subs)
            if tag==b'SAVE':
                summary['metadata']={key:fields[name].rstrip(b'\0').decode() for key,name in
                    [('name',b'PLNA'),('cell',b'PLCE'),('description',b'DESC')]}
                summary['metadata']['dependencies']=[v.rstrip(b'\0').decode() for n,v in subs if n==b'DEPE']
                summary['metadata']['level']=struct.unpack('<i',fields[b'PLLE'])[0]
                summary['metadata']['screenshot_bytes']=len(fields.get(b'SCRN',b''))
            elif fields.get(b'NAME')==b'\x02CharGenState':
                summary['chargen_state']=struct.unpack('<f',fields[b'FLTV'])[0]
        cursor=end
    assert counts['TES3']==counts['SAVE']==counts['PLAY']==1
    assert summary['metadata']['name']=='kevy' and summary['chargen_state']==-1.0
    summary['record_counts']=counts
    return summary

def main():
    source = Path('C:/Users/Kevums/Downloads/kevy/Day_1___16_Last_Seed_10_a_m_.omwsave')
    fixture = ROOT/'artifacts/diagnostics/wp1430-owner-save-v1/kevy'/source.name
    if fixture.exists(): assert digest(fixture)==digest(source)
    else:
        fixture.parent.mkdir(parents=True)
        fixture.write_bytes(source.read_bytes())
    assert digest(fixture) == digest(source)
    summary = save_summary(fixture.read_bytes())
    schedule = [
        dict(at_seconds=85, kind='host_snapshot', name='before-load'),
        dict(at_seconds=90, kind='button', button='a', duration_ms=180),
        dict(at_seconds=100, kind='button', button='a', duration_ms=180),
        dict(at_seconds=110, kind='host_snapshot', name='load-dispatched'),
        dict(at_seconds=260, kind='host_snapshot', name='exterior-settled'),
        dict(at_seconds=300, kind='capture'),
        dict(at_seconds=330, kind='finish'),
    ]
    schedule_path=ROOT/'tests/fixtures/wp1430-exterior-load-sequence.json'
    assert not schedule_path.exists()
    schedule_path.write_bytes((json.dumps(schedule, indent=2)+'\n').encode())
    derived=[]
    def derive(src,dst,edits):
        p=ROOT/src; text=p.read_text()
        for a,b in edits:
            assert text.count(a)==1,(src,a,text.count(a))
            text=text.replace(a,b)
        out=ROOT/dst; assert not out.exists()
        if out.suffix=='.py': ast.parse(text)
        out.write_bytes(text.encode())
        derived.append(dict(source=src, source_sha256=digest(p), target=dst,
                            target_sha256=digest(out), replacements=edits))
    helper=(ROOT/'scripts/wp1429-new-game-pad.py').read_text()
    assertion=next(s for s in helper.splitlines() if s.strip().startswith('assert schedule =='))
    derive('scripts/wp1429-new-game-pad.py','scripts/wp1430-exterior-pad.py',[
        (assertion, '    assert schedule == '+repr(schedule)),
    ])
    runner=(ROOT/'scripts/run-epa-heap-rpcs3-wp1429.ps1').read_text()
    edits=[
        ("$stage = Join-Path $RuntimeStageRoot 'stage'", """$stage = Join-Path $RuntimeStageRoot 'stage'
$saveFixture = Join-Path $root 'artifacts/diagnostics/wp1430-owner-save-v1/kevy/Day_1___16_Last_Seed_10_a_m_.omwsave'
$saveExpected = '"""+digest(fixture)+"""'
if ((Hash-File $saveFixture) -ne $saveExpected) { throw 'Owner save fixture changed' }
$saveCopy = Join-Path $stage 'USRDIR/userdata/openmw/saves/kevy/Day_1___16_Last_Seed_10_a_m_.omwsave'
if (Test-Path -LiteralPath $saveCopy) { throw 'Unexpected runtime save' }
[void](New-Item -ItemType Directory -Path (Split-Path -Parent $saveCopy) -Force)
Copy-Item -LiteralPath $saveFixture -Destination $saveCopy
if ((Hash-File $saveCopy) -ne $saveExpected) { throw 'Save copy mismatch' }"""),
        ("'tests/fixtures/wp1429-new-game-loader-sequence.json'", "'tests/fixtures/wp1430-exterior-load-sequence.json'"),
        ("$helperArguments = @(('\"{0}\"' -f (Join-Path $PSScriptRoot 'wp1429-new-game-pad.py'))", "$helperArguments = @(('\"{0}\"' -f (Join-Path $PSScriptRoot 'wp1430-exterior-pad.py'))"),
        ("Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1429-new-game-pad.py')", "Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'wp1430-exterior-pad.py')"),
        ("phase=focus_seed name=newgame'", "phase=focus_seed name=loadgame'"),
        ("    ordinary_new_game_order = $tty -match '(?s)MENU_ACTION schema=1 phase=click name=newgame.*Starting a new game.*Loading cell Imperial Prison Ship'", "    ordinary_load_order = $tty -match '(?s)MENU_ACTION schema=1 phase=click name=loadgame.*Reading save file .*Loading cell Seyda Neen'"),
        ("    one_new_game_start = [regex]::Matches($tty, 'Starting a new game').Count -eq 1", "    one_save_load = [regex]::Matches($tty, 'Reading save file ').Count -eq 1\n    no_new_game_started = $tty -notmatch 'Starting a new game'\n    owner_save_preserved = (Hash-File $saveFixture) -eq $saveExpected -and (Hash-File $saveCopy) -eq $saveExpected"),
        ("    new_game_complete = $tty -match 'NEW_GAME_PROGRESS schema=1 sequence=[0-9]+ stage=menu_dispatch_return '", "    exterior_loaded = $tty -match 'Loading cell Seyda Neen'"),
        ("WP1429_TIMED_PAD_DONE commands=3 finished=1", "WP1429_TIMED_PAD_DONE commands=7 finished=1"),
        ("    new_game_trace_collected = Test-Path -LiteralPath (Join-Path $EvidenceDirectory 'openmw_ps3_w1375_new_game_trace.txt')\n    cell_load_trace_collected = Test-Path -LiteralPath $cellTracePath\n    interior_body_completed = $cellTrace -match ' stage=interior_body_complete '\n    interior_scope_exited = $cellTrace -match ' stage=interior_scope_exit '\n", ""),
        ("work_package='WP-1429-NEW-GAME-RPCS3'", "work_package='WP-1430-EXTERIOR-BASELINE-RPCS3'"),
        ("'wp1429-new-game-loader-result.json'", "'wp1430-exterior-baseline-result.json'"),
    ]
    derive('scripts/run-epa-heap-rpcs3-wp1429.ps1','scripts/run-exterior-baseline-rpcs3-wp1430.ps1',edits)
    derive('scripts/invoke-epa-heap-wp1429.ps1','scripts/invoke-exterior-baseline-wp1430.ps1',[
        ('wp1429-loader-mono-session-v1.out','wp1430-exterior-baseline-session-v1.out'),
        ('WP1429 bounded New Game player placement observation','WP1430 owner exterior save on unchanged WP1429'),
        ('run-epa-heap-rpcs3-wp1429.ps1','run-exterior-baseline-rpcs3-wp1430.ps1'),
        ('wp1429-epa-heap-fixture-v1','wp1429-epa-heap-hardware-v1'),
        ('artifacts/diagnostics/wp1429-epa-heap-mono-0001','artifacts/diagnostics/wp1430-exterior-baseline-0001'),
        ('reports/runtime/wp1429-epa-heap-mono-0001','reports/runtime/wp1430-exterior-baseline-0001'),
        ('-ObservationSeconds 480','-ObservationSeconds 390'),
    ])
    paths=[ROOT/r[k] for r in derived for k in ('source','target')]+[fixture,schedule_path,Path(__file__),
        ROOT/'artifacts/diagnostics/wp1429-epa-heap-hardware-v1/result.json',
        ROOT/'artifacts/diagnostics/wp1429-epa-heap-hardware-v1/PAYLOAD-SHA256SUMS',
        ROOT/'artifacts/diagnostics/wp1429-epa-heap-hardware-v1/stage/USRDIR/EBOOT.BIN',
        ROOT/'artifacts/diagnostics/wp1429-epa-heap-isolated-nativepack-v1/boot-isolation.json',
        ROOT/'reports/renderer/wp1429-epa-heap-link-audit-v1.json']
    report=dict(work_package='WP-1430',save_source=str(source),save_fixture=str(fixture),
        save_sha256=digest(fixture),save_bytes=fixture.stat().st_size,save_summary=summary,
        hardware_new_game_accepted_by_user=True,exteriors_reported_missing=True,
        executable_changed=False,save_is_private_not_for_distribution=True,
        derivations=derived,checked_files_sha256={str(p):digest(p) for p in paths})
    out=ROOT/'reports/input/wp1430-exterior-baseline-inputs-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps({k:report[k] for k in ('save_sha256','save_bytes','save_summary')}))

if __name__=='__main__': main()
