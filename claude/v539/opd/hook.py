"""Stands in for claude/v504/eh/ehpack.py in a link with a compact function descriptor table (5.37, see link_opd.py).

The linker tool calls it with the stripped image. It checks and rewrites the table in that temporary image, then runs the
original packer on the result, which verifies every unwind record against it. Taken from Codex's opd_hook.py (5.28)."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compact import DIAG, PREFIX, EH, EW, Image, require, rewrite, sha


def main():
    source, target = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    require(len(sys.argv) == 5 and sys.argv[3] == '--json', 'Expected the original unwind packaging call')
    require(source.parent == target.parent and target.name == 'eh-tables.bin' and not target.exists()
            and source.parent.parent == (Path.home() / '.cache/openmw-ps3').resolve()
            and source.parent.name.startswith('v391-relink-') and source.name == 'game.elf' and source.stat().st_nlink == 1
            and Path(sys.argv[4]).resolve() == source.parent / 'eh-tables.json', 'Expected a transient link image')
    label = os.environ['P537_DESCRIPTORS']
    require(re.fullmatch(r'[a-z0-9]+', label), 'Unexpected link name')
    folder = DIAG / (PREFIX + label)
    raw = (folder / 'game.elf').read_bytes()
    require(sha(EH.read_bytes()) == EW, 'Unverified unwind packer')
    out, stats = rewrite(Image(raw), source.read_bytes())
    require(stats['rounded_segment_saved'] >= 1024 * 1024, 'Less than a MiB available')
    source.write_bytes(out)
    subprocess.run([sys.executable, '-B', str(EH), *sys.argv[1:]], check=True)
    record = json.loads(Path(sys.argv[4]).read_bytes())
    require(record['live_fdes'] == record['records_checked'] and record['live_fdes'] > 100000, 'Missing FDE verification')
    here = Path(__file__).resolve().parent
    stats.update(fdes=record['records_checked'], unwind_sha256=sha(target.read_bytes()),
                 transform_sha256=sha((here / 'compact.py').read_bytes()), hook_sha256=sha(Path(__file__).read_bytes()),
                 stock_packer=EW)
    with (folder / 'descriptor-audit.json').open('x') as fp:
        json.dump(stats, fp, indent=2)


if __name__ == '__main__':
    main()
