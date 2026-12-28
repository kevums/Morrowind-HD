"""Build and check the 5.36 update package: 5.35's exact payload, the new EBOOT with its unwind tables, the edited mod files.

  python3 -B claude/v536/release/package536.py LINK_LABEL RUN_SCRIPT [--dry]     (WSL, from the workspace)

RUN_SCRIPT is the link script whose U="..." line lists the units (claude/v536/links/run_*.sh); the link is compared with
5.35's record plus exactly these units once more. --dry stages the payload and compares it with 5.35's file list only.
Stages, receipts and checks follow splitscreen/package.py, which stays as it is. Output: outputs/OpenMW-5.36/.
"""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / 'links'), str(HERE.parent / 'mods'), str(WORK / 'splitscreen'), str(WORK / 'claude/v496')]
import link536
import make
from prepare import CLAUDE, DIAG, ROOT, digest
from make_esp import RELATIVE, build as make_esp
from release497 import full, r493, seating, v451

VERSION = '05.36'
OUT = WORK / 'outputs/OpenMW-5.36'
PKG = 'Morrowind-HD-PS3-05.36-Watercraft-Inventory.pkg'
TABLES = 'USRDIR/eh-tables.bin'
PREVIOUS = DIAG / 'splitscreen-mp-package-tide535a'     # 5.35, the released build
ROLLING = DIAG / 'v526-package-spare-time-r526a'         # the package both lines build on


def units(script):
    line, = re.findall(r'^U="([^"]+)"$', Path(script).read_text(), re.M)
    return [(kind, DIAG / name) for kind, name in (item.split(':') for item in line.split())]


def stages(folder, link):
    """The folders of the payload in their order; the last one wins."""
    extra, update = folder / 'extra', folder / 'assets'
    full.stage(full.selected, extra / full.schedule)
    seating.stage(ROOT, extra)
    assets, edited = make.make(update)
    esp = make_esp(update)
    shutil.copyfile(link / 'eh-tables.bin', update / TABLES)
    return (*r493.STAGES, extra, CLAUDE / 'v494/stage', CLAUDE / 'v496/stage', CLAUDE / 'v501/stage',
            CLAUDE / 'v516/release/stage', CLAUDE / 'v517/weather/stage', CLAUDE / 'v518/release/stage',
            CLAUDE / 'v519/release/stage', CLAUDE / 'v520/release/stage', update), esp, assets, edited


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('script', type=Path)
    cli.add_argument('--dry', action='store_true')
    args = cli.parse_args()
    link = DIAG / (link536.PREFIX + args.label)
    link536.check(args.label, units(args.script), None)      # the released allocator, no profiling build
    new, old = v451.read(link / 'result.json'), v451.read(PREVIOUS / 'result.json')
    assert old['finalized'] and old['version'] == '05.35' and not new.get('diagnostic_only')
    before = old['unpacked']['files']
    assert len(before) == 1216
    OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent, prefix='.p536-') as folder:
        folder = Path(folder)
        order, esp, assets, edited = stages(folder, link)
        assert len(assets) == 341 and all(before[k] == v for k, v in assets.items() if k not in edited), 'mods'
        assert all(before[k] != assets[k] for k in edited) and digest(esp) == before[RELATIVE.as_posix()]
        want = {**before, **assets, 'USRDIR/EBOOT.BIN': new['eboot_sha256'], TABLES: new['unwind_store']['file_sha256']}
        print(len(edited), 'mod files differ from 5.35:', *edited, sep='\n  ')
        if args.dry:
            return
        assert not (OUT / PKG).exists()
        receipt = DIAG / ('v536-package-' + args.label)
        assert not receipt.exists()
        command = v451.previous.package_command(link, VERSION, receipt, str(folder / PKG), order)
        subprocess.run(command, cwd=ROOT, check=True, env=dict(os.environ, OPENMW_PS3_STREAM_PKG='1'))
        result = v451.read(receipt / 'result.json')
        rolling = v451.read(ROLLING / 'result.json')
        assert result['finalized'] and result['version'] == VERSION
        for key in ('content_id', 'title_id', 'display_title'):
            assert result[key] == rolling[key] == old[key], key
        files = result['unpacked']['files']
        assert files == v451.manifest(receipt / 'PAYLOAD-SHA256SUMS')
        want['PARAM.SFO'] = files['PARAM.SFO']
        assert files['PARAM.SFO'] != before['PARAM.SFO'] and files == want, \
            [k for k in files.keys() | want.keys() if files.get(k) != want.get(k)]
        a, b = (v451.manifest(place / 'ROLLING-WITH-PURISTS-SHA256SUMS') for place in (PREVIOUS, receipt))
        changed = {k for k in a if a[k] != b[k]}
        assert a.keys() == b.keys() and changed == {'PARAM.SFO', 'USRDIR/EBOOT.BIN', TABLES, *edited}, changed
        assert digest(folder / PKG) == result['package_sha256']
        result.update(link=link.name, baseline=old['link'], edited=sorted(edited))
        (receipt / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        OUT.mkdir(exist_ok=True)
        shutil.copyfile(esp, OUT / esp.name)
        (folder / PKG).rename(OUT / PKG)
        (OUT / 'SHA256SUMS').write_text(f"{result['package_sha256']}  {PKG}\n{digest(esp)}  {esp.name}\n")
        print('Verified', OUT / PKG, result['bytes'], 'bytes', result['package_sha256'])


if __name__ == '__main__':
    assert __debug__
    main()
