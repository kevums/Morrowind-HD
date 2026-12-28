"""Build and check the 5.38 update package: 5.37's exact payload and EBOOT, two scripts of the inventory corrected.

  python3 -B claude/v538/release/package538.py LINK_LABEL RUN_SCRIPT [--dry]     (WSL, from the workspace)

RUN_SCRIPT is the link script whose U="..." line lists the units (claude/v537/links/run_*.sh); the link is compared with
5.35's record plus exactly these units once more, a link with the compact descriptor table also with its plain twin (see
CONTROL). --dry stages the payload and compares it with 5.37's file list only. Copy of claude/v537/release/package537.py.
Output: outputs/OpenMW-5.38/.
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
V537 = HERE.parents[1] / 'v537'
sys.path[:0] = [str(V537 / 'links'), str(HERE.parent / 'mods'), str(V537 / 'mods'), str(WORK / 'splitscreen'), str(WORK / 'claude/v496')]
import link537
import make538
from prepare import CLAUDE, DIAG, ROOT, digest
from make_esp import RELATIVE, build as make_esp
from release497 import full, r493, seating, v451

VERSION = '05.38'
OUT = WORK / 'outputs/OpenMW-5.38'
PKG = 'Morrowind-HD-PS3-05.38-Drop-Items.pkg'
TABLES = 'USRDIR/eh-tables.bin'
PREVIOUS = DIAG / 'v537-package-full537q'               # 5.37, the released build
ROLLING = DIAG / 'v526-package-spare-time-r526a'         # the package both lines build on
CONTROL = {'full537f': 'full537e', 'full537h': 'full537g', 'full537i': 'full537g', 'full537k': 'full537j', 'full537q': 'full537p'}                       # links with the compact descriptor table: their plain twins


def units(script):
    line, = re.findall(r'^U="([^"]+)"$', Path(script).read_text(), re.M)
    return [(kind, DIAG / name) for kind, name in (item.split(':') for item in line.split())]


def stages(folder, link):
    """The folders of the payload in their order; the last one wins."""
    extra, update = folder / 'extra', folder / 'assets'
    full.stage(full.selected, extra / full.schedule)
    seating.stage(ROOT, extra)
    assets, _ = make538.make(update)
    esp = make_esp(update)
    shutil.copyfile(link / 'eh-tables.bin', update / TABLES)
    return (*r493.STAGES, extra, CLAUDE / 'v494/stage', CLAUDE / 'v496/stage', CLAUDE / 'v501/stage',
            CLAUDE / 'v516/release/stage', CLAUDE / 'v517/weather/stage', CLAUDE / 'v518/release/stage',
            CLAUDE / 'v519/release/stage', CLAUDE / 'v520/release/stage', update), esp, assets


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('script', type=Path)
    cli.add_argument('--dry', action='store_true')
    args = cli.parse_args()
    link = DIAG / (link537.PREFIX + args.label)
    if args.label in CONTROL:                                # the check of the compact table contains the plain one
        subprocess.run([sys.executable, '-B', str(V537 / 'opd/link_opd.py'), args.label, CONTROL[args.label], '--check',
                        *(f'{kind}:{folder.name}' for kind, folder in units(args.script))], cwd=WORK, check=True)
    else:
        link537.check(args.label, units(args.script), None)  # the released allocator, no profiling build
    new, old = v451.read(link / 'result.json'), v451.read(PREVIOUS / 'result.json')
    assert old['finalized'] and old['version'] == '05.37' and not new.get('diagnostic_only')
    before = old['unpacked']['files']
    assert len(before) == 1217 and before['USRDIR/EBOOT.BIN'] == new['eboot_sha256'] and before[TABLES] == new['unwind_store']['file_sha256']
    OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent, prefix='.p538-') as folder:
        folder = Path(folder)
        order, esp, assets = stages(folder, link)
        edited = sorted(k for k, v in assets.items() if before.get(k) != v)
        assert len(assets) == 342 and assets.keys() <= before.keys() and edited == sorted({*make538.CHANGES, make538.STAMP}), 'mods'
        assert digest(esp) == before[RELATIVE.as_posix()]
        want = {**before, **assets, 'USRDIR/EBOOT.BIN': new['eboot_sha256'], TABLES: new['unwind_store']['file_sha256']}
        print(len(edited), 'mod files differ from 5.37:', *edited, sep='\n  ')
        if args.dry:
            return
        assert not (OUT / PKG).exists()
        receipt = DIAG / ('v538-package-' + args.label)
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
        changed = {k for k in b if a.get(k) != b[k]}
        assert a.keys() == b.keys(), b.keys() ^ a.keys()
        assert changed == {'PARAM.SFO', *edited}, changed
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
