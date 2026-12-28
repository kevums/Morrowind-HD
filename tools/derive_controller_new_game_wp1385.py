"""Derive the exact-payload New Game check without modifying frozen prior tools."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    sources,outputs,edits = {},{},[]
    def derive(source,destination,replacements):
        before = (ROOT/source).read_bytes()
        sources[source] = hashlib.sha256(before).hexdigest()
        text = before.decode().replace('\r\n','\n')
        for old,new,count in replacements:
            assert text.count(old) == count,(source,old,text.count(old),count)
            text = text.replace(old,new)
            edits.append(dict(source=source,old=old,new=new,count=count))
        target = ROOT/destination
        assert not target.exists()
        target.write_bytes(text.encode())
        outputs[destination] = hashlib.sha256(target.read_bytes()).hexdigest()
    runner = 'scripts/run-main-scene-new-game-rpcs3-wp1381.ps1'
    assessor = 'tools/assess_main_scene_new_game_wp1381.py'
    # Native diagnostic/profile namespace changes to the already isolated W1383
    # executable. New Game w1375 and GPU/wait w1374/w1372 remain unchanged.
    derive(runner,'scripts/run-controller-new-game-rpcs3-wp1385.ps1',[
        ('1379','1383',14),('1381','1385',6),
    ])
    derive(assessor,'tools/assess_controller_new_game_wp1385.py',[
        ('WP-1379','WP-1383',1),('1381','1385',3),
        ('run-main-scene-new-game','run-controller-new-game',1),
    ])
    derive('tools/prepare_boot_selection_wp1379.py','tools/prepare_boot_selection_wp1383.py',[
        ('1379','1383',2),
    ])
    derive('config/param-openmw-wp1381-main-scene.xml','config/param-openmw-wp1385-controller.xml',[
        ('02.46','02.47',2),('WP1381 Main Scene Clear','WP1385 Controller Release',1),
    ])
    target = ROOT/'reports/input/wp1385-new-game-tool-derivation.json'
    assert not target.exists()
    target.write_bytes((json.dumps(dict(sources_sha256=sources,outputs_sha256=outputs,replacements=edits),indent=2)+'\n').encode())
    print('WP1385_TOOL_DERIVATION_PASS outputs=4')


if __name__ == '__main__':
    main()
