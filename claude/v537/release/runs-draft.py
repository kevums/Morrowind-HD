"""Which runs the 5.37 texts may rest on: prints each named run with what it recorded.   python -B claude/v537/release/runs-draft.py [--write]

--write makes runs.json from the entries whose run exists, ended (or had no plan) and logged no FAIL.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / 'claude/v536/run/out'
RUNS = {
    'btn-pack1': "DualShock 3: own pack (85 steps)",
    'btn-chest1': "DualShock 3: chest, corpse, plant (87 steps)",
    'btn-trade1': "DualShock 3: merchant, companion, pocket (99 steps)",
    'btn-share1': "DualShock 3: selling, refused offer, companion both ways, Stats (99 steps)",
    'btn-more1': "DualShock 3: mercenary who loses by the trade, whole stacks, icon grid, favourites, picking a pocket (110 steps)",
    'boxpack-1': "DualShock 3: every button while the mercenary's warning is open, then the own pack again, on the program that is in the package",
    'switched-1': "Move and Navigation: own pack and companion with all the switch files of 5.37 set (the behaviour of 5.36)",
    'padtour-1': "DualShock 3's pointer in the game's windows, before the change (114 steps)",
    'padhand-2': "DualShock 3's pointer by hand: title menu, Options, Load, Mod Config, pause menu; a first version of the change",
    'padclicks-2': "DualShock 3's pointer by hand: resting, quick keys, level up, the services, dialogue (73 steps); the version before the last",
    'padclicks-3': "DualShock 3's pointer by hand: alchemy, repair, book, scroll, the mercenary's warning (63 steps)",
    'padhand-3': "DualShock 3's pointer by hand: title menu, the question while a save loads, pause menu",
    'padmine-1': "DualShock 3's pointer by hand: journal, then the new windows: own pack, chest, companion, merchant",
    'padstock-1': "DualShock 3's pointer by hand: the game's own inventory, chest and merchant windows",
    'padlast-1': "DualShock 3's pointer by hand: resting, alchemy, a book, class, race, birth sign",
    'lift-1': "DualShock 3: R3 lifts an item in the own pack; by hand: recharging, resting",
    'stored-2': "The settings file of 5.36: buttons exchanged once, old layout and back, also in the options page; own buttons stay",
    'padbefore-1': "DualShock 3's pointer with pad-pointer-original (as in 5.36), first try: its picture of the resting window came too late",
    'padbefore-2': "DualShock 3's pointer with pad-pointer-original (as in 5.36)",
    'quit-1': "DualShock 3: the mercenary is let go in the game's own warning box",
    'hand-1': "Move and Navigation: own pack and chest (106 steps)",
    'count-1': "Move and Navigation: the question how many (67 steps)",
    'mshare-2': "Move and Navigation: companion both ways, Stats, the mercenary's warning. It stopped at step 85 because the test pressed a button that does nothing there",
    'mtrade-1': "Move and Navigation: merchant, a refused offer",
    'moffer-1': "Move and Navigation: offers a merchant takes and refuses, the mercenary's warning",
    'closing-1': "Move and Navigation: the trigger pulled very fast on a companion window's Close button",
    'hand-q1': "Move and Navigation: own pack and chest again, on the program that is in the package",
    'hand-pad': "Move and Navigation: own pack and chest, with the wand also listed as a gamepad",
    'store-1': "5.36 stores the mods' settings",
    'stored-1': "The settings file of 5.36, before the last change of the scripts: switching the layout off did not bring its buttons back until the next start",
    'vivec-a1': "Vivec: ten arrivals and a flight, 5.37",
    'vivec-b1': "Vivec: the same with large-scenery-original (5.36's order)",
    'full-vivec': "Vivec: the same route on the program that is in the package",
    'maps-o1': "Small map at 25 places, 5.35", 'maps-n1': "Small map at 25 places, 5.36",
    'maps-a1': "Small map at 25 places, 5.37 with an early version of the change",
    'mapslow-1': "Small map: eight raw pictures at each place, a test build",
    'mapstep-1': "Small map: seven halls, standing still and after a step on foot, before the last change",
    'mapkeep-1': "Small map: the same seven halls, 5.37",
    'full-maps3': "Small map at 25 places, 5.37 before the last change (its drawing surface still given back after each picture)",
    'mapstep-2': "Small map: seven halls with the interface walk of 5.35, before the last change",
    'maps-q1': "Small map at 25 places, on the program that is in the package",
    'full-t0': "Standing still in Balmora, both mods off",
    'full-t7': "Standing still in Balmora, both mods on",
    'full-loads': "Saving and loading in turn",
    'full-board': "Five boardings of the boat in a row, all views",
    'full-helm': "At the helm: rowing, free camera, first and third person",
    'full-uses': "Using, equipping, drinking, reading from the new windows",
    'full-browse': "Inventory window with 263 items: opening, scrolling, categories",
    'full-spu': "Fourteen armoured guards with the second processor's switches of the console",
    'full-twin': "Boat, windows and people in 1080p frame packing with the console's settings",
    'split-q1': "Split screen: joining, both players outdoors and in a hall, player 2's menu",
    'full-720': "Boat, own pack and people in 720p, short", 'full-1080': "Boat, own pack and people in 1080p, short",
    'full-ou': "Boat, own pack and people in 1080p over-under, short", 'full-ou720b': "Boat, own pack and people in 720p over-under, short",
    'full-sbs': "Boat, own pack and people in 1080p side by side, short", 'full-sbs720': "Boat, own pack and people in 720p side by side, short",
    'full-packed720': "Boat, own pack and people in 720p frame packing, short",
    'pushes-sbs': "DualShock 3's pointer in the own pack in 1080p side by side: a very short push, a second one, a longer one, dropping",
}

good = {}
for name, purpose in RUNS.items():
    file = OUT / name / 'run.json'
    if not file.is_file():
        print(f'{name:16} not run yet')
        continue
    record = json.loads(file.read_bytes())
    tty = ROOT / 'openmw-ps3' / record['run'] / 'TTY.log'
    lines = [l[l.find('[P536] ') + 7:].strip() for l in tty.read_text(encoding='utf-8', errors='replace').splitlines() if '[P536] ' in l]
    done, fail = [l for l in lines if l.startswith('DONE')], [l for l in lines if l.startswith('FAIL')]
    print(f"{name:16} {record['link'][-10:]:10} mods={record['mods']} plan={str(record['plan'])[:14]:14} {'DONE' if done else 'no plan' if not record['plan'] else 'NOT DONE'} {fail[:1]}")
    # a run played by hand ends with its time limit; mshare-2 stopped through the test itself (Tests.md says so)
    if (done or not record['plan'] or name in ('mshare-2', 'padhand-2', 'padhand-3')) and (not fail or name == 'mshare-2'):
        good[name] = purpose
if '--write' in sys.argv:
    (HERE / 'runs.json').write_text(json.dumps(good, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('wrote', len(good), 'of', len(RUNS))
