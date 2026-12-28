"""What of the program lies in memory, by library and object, from a link map (WSL or Windows).

  python -B claude/v536/next/mapsize.py LINK_LABEL [--top N] [--of LIBRARY_SUBSTRING]
Reads game.map once and keeps the sums in claude/v536/next/map-<label>.json."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIAG = HERE.parents[2] / 'openmw-ps3/artifacts/diagnostics'
SKIP = ('.debug', '.comment', '.gnu.attributes', '.note', '.stab', '.symtab', '.strtab', '.shstrtab')


def gather(label):
    path = DIAG / ('psreal-balmora-delivery-v513-split520-' + label) / 'game.map'
    out, name, live = defaultdict(Counter), None, False
    outer = None
    with path.open(encoding='utf-8', errors='replace') as f:
        for line in f:
            if not live:
                live = line.startswith('Linker script and memory map')
                continue
            m = re.match(r'(\.[\w.$]+|COMMON)(?:\s+0x([0-9a-f]+)\s+0x([0-9a-f]+))?', line)
            if m:
                outer = m[1]
                continue
            # " .text.foo   0xaddr 0xsize file", or the name alone on one line and the rest on the next
            m = re.match(r'^ (\*fill\*|[.\w$][^\s]*)\s*(?:0x([0-9a-f]+)\s+0x([0-9a-f]+)(?:\s+(\S.*))?)?$', line.rstrip('\n'))
            if m and m[2]:
                name, size, file = m[1], int(m[3], 16), m[4]
            elif m:
                name = m[1]
                continue
            else:
                m = re.match(r'^\s{16,}0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*)$', line.rstrip('\n'))
                if not m or name is None:
                    continue
                size, file = int(m[2], 16), m[3]
            if outer and size and not outer.startswith(SKIP) and int(m[2] if m[2] and len(m[2]) > 6 else '1', 16):
                out[outer][file or '(fill)'] += size
            name = None
    return {k: dict(v) for k, v in out.items()}


def main():
    label = sys.argv[1]
    keep = HERE / f'map-{label}.json'
    if not keep.exists():
        keep.write_text(json.dumps(gather(label)))
    data = json.loads(keep.read_text())
    top = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 25
    only = sys.argv[sys.argv.index('--of') + 1] if '--of' in sys.argv else ''
    for section, files in sorted(data.items(), key=lambda x: -sum(x[1].values())):
        total = sum(files.values())
        if total < 4096:
            continue
        print(f'{section:28} {total:10,}')
    groups = defaultdict(Counter)
    for section, files in data.items():
        for file, size in files.items():
            if only and only not in file:
                continue
            m = re.match(r'(.*?)\((.*)\)$', file)
            library = Path(m[1]).name if m else Path(file).name
            groups[(library if not only else file)][section] += size
    print()
    for name, parts in sorted(groups.items(), key=lambda x: -sum(x[1].values()))[:top]:
        print(f'{sum(parts.values()):10,}  {name[-90:]:60} ' + ' '.join(f'{k}={v:,}' for k, v in parts.most_common(6)))


main()
