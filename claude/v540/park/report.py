"""What a run says about scripts of objects whose place was put away.   python -B claude/v540/park/report.py NAME...

Log of the game: lanterns (P536_Lamps), CELL_PARK_SCRIPT, scripts_dropped, "Execution of script"; the emulator's log: "Access violation";
claude/v536/logs/scripts-watch.log: the list of running scripts as the reader saw it during the run.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

WORK = Path(__file__).resolve().parents[3]
RUN = WORK / 'claude/v536/run'


def watched(name):
    """The part of the reader's log that belongs to the last start of this run."""
    log = WORK / 'claude/v536/logs/scripts-watch.log'
    parts = re.split(r'(?m)^=== ', log.read_text(encoding='utf-8')) if log.exists() else []
    mine = [p for p in parts if re.match(rf'\S+ \S+ {re.escape(name)} pid', p)]
    return mine[-1].splitlines() if mine else []


def show(name):
    record = json.loads((RUN / 'out' / name / 'run.json').read_text())
    folder = WORK / 'openmw-ps3' / record['run'].replace('\\', '/')
    text = (folder / 'TTY.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace').splitlines()
    print(f"=== {name}: {record['link'].rsplit('-', 1)[-1]}, plan {record['plan']}, switches {record.get('switches')}, end: "
          + ', '.join(sorted({l[l.find('[P536] ') + 7:][:60] for l in text if re.search(r'\[P536\] (DONE|FAIL)', l)}) or ['none']))
    emulator = next((folder / n for n in ('RPCS3.log', 'rpcs3.log') if (folder / n).is_file()), None)
    crashes = [l for l in emulator.read_bytes().replace(b'\0', b'').decode('utf-8', 'replace').splitlines() if 'Access violation' in l] if emulator else ['no emulator log']
    print('  access violations:', len(crashes), *(c[:170] for c in crashes[:2]))
    failed = [l for l in text if 'Execution of script' in l]
    print('  "Execution of script":', len(failed), *(('\n    ' + l[:190]) for l in failed[:6]))
    dropped = [l for l in text if 'CELL_PARK_SCRIPT' in l]
    print('  scripts stopped when a place was put away:', len(dropped), dict(Counter(re.search(r'script="?([^" ]+)', l).group(1) for l in dropped)))
    for l in dropped[:12]:
        print('    ', l[l.find('cell='):][:150])
    counts = [int(m.group(1)) for l in text for m in [re.search(r'scripts_dropped=(\d+)', l)] if m]
    print('  scripts_dropped in the census:', counts[-1] if counts else 'never')
    for l in text:
        if re.search(r'\[P536\] LAMPS? ', l):
            print('  ', l[l.find('LAMP'):][:210])
    seen = watched(name)
    heads = [l for l in seen if 'DANGLING=' in l]
    worst = max((int(re.search(r'DANGLING=(\d+)', l).group(1)) for l in heads), default=None)
    print(f'  reader: {len(heads)} looks with a change, most entries for places not in memory: {worst}')
    kinds = Counter((l.split()[0], l.split()[1]) for l in seen if l.startswith('    '))
    for (kind, script), n in kinds.most_common(14):
        print('    ', kind, script, n)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        show(n)
