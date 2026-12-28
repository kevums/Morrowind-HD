"""Prepare a longer observed chargen/save route with actual command-count validation."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    records=[]
    for source,target in (
        ('scripts/run-controller-new-game-rpcs3-wp1385.ps1','scripts/run-tutorial-observation-rpcs3-wp1387.ps1'),
        ('scripts/run-game-shell-rpcs3-wp1370.ps1','scripts/run-game-shell-rpcs3-wp1387.ps1'),
        ('scripts/wp1373-vgamepad-ui.py','scripts/wp1387-vgamepad-ui.py'),
        ('tools/prepare_boot_selection_wp1383.py','tools/prepare_boot_selection_wp1386.py'),
        ('tools/assess_chargen_observation_wp1382.py','tools/assess_tutorial_observation_wp1387.py')):
        raw=(ROOT/source).read_bytes(); text=raw.decode().replace('\r\n','\n'); changes=[]
        def change(old,new,count=1):
            nonlocal text
            assert text.count(old)==count,(source,old,text.count(old),count)
            text=text.replace(old,new); changes.append(dict(old=old,new=new,count=count))
        if source.startswith('scripts/run-controller'):
            for a,b in [('1385','1387'),('1383','1386')]: change(a,b,text.count(a))
            change('[ValidateRange(600,1200)][int] $ObservationSeconds = 900','[ValidateRange(600,7200)][int] $ObservationSeconds = 7200')
            change('run-game-shell-rpcs3-wp1370.ps1','run-game-shell-rpcs3-wp1387.ps1',text.count('run-game-shell-rpcs3-wp1370.ps1'))
            change('wp1373-vgamepad-ui.py','wp1387-vgamepad-ui.py',text.count('wp1373-vgamepad-ui.py'))
            change('commands=7 captured=1 finished=1','commands=[0-9]+ captured=1 finished=1')
            change('movement_requested=$false;',"movement_requested=@(Get-ChildItem -LiteralPath $commands -Filter '*.json' | Where-Object { $_.Name -match '^[0-9]{4}\\.json$' } | ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json } | Where-Object { $_.kind -eq 'axes' -and ($_.axes[0] -ne 0 -or $_.axes[1] -ne 0) }).Count -gt 0;")
            change('wp1387-new-game-result.json','wp1387-tutorial-result.json')
        elif source.startswith('scripts/run-game'):
            change('[ValidateRange(60, 4000)]','[ValidateRange(60, 7320)]')
            change('[ValidateRange(5, 3600)]','[ValidateRange(5, 7200)]')
        elif source.startswith('scripts/wp'):
            change('120 <= args.hold_seconds <= 4000','120 <= args.hold_seconds <= 7320')
        elif source.startswith('tools/prepare'):
            change('1383','1386',text.count('1383'))
        else:
            change('wp1382-chargen-result.json','wp1387-tutorial-result.json')
            change('scripts/run-chargen-observation-rpcs3-wp1382.ps1','scripts/run-tutorial-observation-rpcs3-wp1387.ps1')
            change('scripts/wp1373-vgamepad-ui.py','scripts/wp1387-vgamepad-ui.py')
            change('scripts/run-game-shell-rpcs3-wp1370.ps1','scripts/run-game-shell-rpcs3-wp1387.ps1')
            change("'WP-1379'","'WP-1386'")
            change("'WP-1382'","'WP-1387'")
            change("    assert [c['kind'] for c in commands[:5]] == ['button']*5\n",'')
            change("commands[5:-2]","commands[:-2]")
            change("actions = [c['button'] for c in commands[:5]]\n    assert actions == ['a','a','start','a','a']",
                   "actions = [c['button'] for c in commands if c['kind']=='button']\n"
                   "    assert commands[0]['kind']=='button' and commands[0]['button']=='a'\n"
                   "    assert any(c['kind']=='button' and c['button']=='start' for c in commands)")
        path=ROOT/target; assert not path.exists(); path.write_bytes(text.encode())
        reconstructed=raw.decode().replace('\r\n','\n')
        for row in changes:
            assert reconstructed.count(row['old'])==row['count']
            reconstructed=reconstructed.replace(row['old'],row['new'])
        assert reconstructed.encode()==path.read_bytes()
        records.append(dict(source=source,source_sha256=hashlib.sha256(raw).hexdigest(),
            output=target,output_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),changes=changes))
    report=ROOT/'reports/input/wp1387-observation-tool-derivation.json'; assert not report.exists()
    report.write_bytes((json.dumps(dict(work_package='WP-1387',passed=True,
        generated_tools_reconstructed=5,derivations=records),indent=2)+'\n').encode())
    print('WP1387_OBSERVATION_TOOLS_PASS reconstructed=5 maximum_seconds=7200')


if __name__=='__main__': main()
