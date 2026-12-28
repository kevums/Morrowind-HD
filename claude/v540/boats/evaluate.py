"""What a run of the plans chests / oldchests / boatpage showed:  python -B claude/v540/boats/evaluate.py NAME... [--all]
Per look at a place: the boats with their distance from home, the chests (how many, how many places, the gold in them), the lanterns; then what
the mod itself wrote (BOATS_RESET, STRAY_...), and errors."""
import json
from pathlib import Path
import re
import sys

WORK = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WORK / 'claude/v536/run'))
import rides

for name in [a for a in sys.argv[1:] if a != '--all']:
    record, folder, tty, session = rides.load(name)
    print(f"=== {name}: {record['link'].split('-')[-1]}, mods {record['mods']}, plan {record['plan']}, switches {record.get('switches')}")
    boats, chests, errors = {}, {}, []
    for line in tty:
        line = re.sub(r'[^\x20-\x7e]', '', line)
        at = line.find('[P536] ')
        text = line[at + 7:] if at >= 0 else ''
        if text.startswith('BOAT '):
            _, label, boat, place, home, yaw = text.split()[:6]
            boats.setdefault(label, []).append(f'{boat.replace("wc_boat_", "").replace("wc_", "")} {home} {yaw}')
        elif text.startswith('CHEST '):
            m = re.match(r'CHEST (\S*) (\S+) on=(\S+) place=(\S+) boat=(\S+) holds=(.*)', text)
            chests.setdefault(m[1], []).append(dict(id=m[2], on=m[3], place=m[4], boat=m[5], holds=m[6]))
        elif text.startswith('CHESTS '):
            label = text.split()[1]
            rows = chests.get(label, [])
            gold = sum(int(n) for r in rows for n in re.findall(r'gold_001\*(\d+)', r['holds']))
            print(f"  {label}: {text.split(' ', 2)[2].strip()}, different places {len({r['place'] for r in rows})}, gold {gold}, hidden {sum(r['on'] != 'true' for r in rows)} | {'; '.join(boats.get(label, []))}")
            for r in rows if '--all' in sys.argv or len(rows) != len({r['place'] for r in rows}) else []:
                print('      ', r['id'], r['place'], r['holds'])
        elif text.startswith('FILLED '):
            print('  ' + text.strip())
        elif re.search(r'BOATS_RESET|STRAY_', line):
            print('  mod: ' + line[line.find('[Watercraft]') + 13:].strip())
        elif text.startswith(('DONE', 'FAIL', 'LOAD ', 'SAVED')):
            print('  ' + text.strip()[:120])
        elif re.search(r'Lua error|not available|STRAY_ERROR|L10n|Message was not found|std::bad_alloc|Execution of script', line):
            errors.append(line[:260])
    print('  errors:', len(errors), *errors[:12], sep='\n    ')
