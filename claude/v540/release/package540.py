"""Build and check the 5.40 update package: 5.39's exact payload with a new EBOOT (one member changed: claude/v540/park) and the boats'
scripts (claude/v540/boats, assembled by claude/v540/mods/make540.py). No other file differs.

  python3 -B claude/v540/release/package540.py LINK_LABEL RUN_SCRIPT [--dry]     (WSL, from the workspace)

RUN_SCRIPT is the link script whose U="..." line lists the units (claude/v540/links/run_540.sh); the link is compared with
5.35's record plus exactly these units once more, a link with the compact descriptor table also with its plain twin (see
CONTROL). --dry stages the payload and compares it with 5.39's file list only. Copy of claude/v539/release/package539.py.
Output: outputs/OpenMW-5.40/.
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
V539 = HERE.parents[1] / 'v539'
sys.path[:0] = [str(HERE.parent / 'mods'), str(V539 / 'mods'), str(V537 / 'links'), str(HERE.parents[1] / 'v538/mods'), str(V537 / 'mods'), str(WORK / 'splitscreen'), str(WORK / 'claude/v496')]
import link537
import make538
import make539
import make540
from prepare import CLAUDE, DIAG, ROOT, digest
from make_esp import RELATIVE, build as make_esp
from release497 import full, r493, seating, v451

VERSION = '05.40'
OUT = WORK / 'outputs/OpenMW-5.40'
PKG = 'Morrowind-HD-PS3-05.40-Boats-and-Crash-Fix.pkg'
TABLES = 'USRDIR/eh-tables.bin'
PREVIOUS = DIAG / 'v539-package-take539q'               # 5.39, the released build
ROLLING = DIAG / 'v526-package-spare-time-r526a'         # the package both lines build on
CONTROL = {'script540q': 'script540p'}                       # links with the compact descriptor table: their plain twins
MEMBERS = [(255, 'cellstore.cpp.obj')]


def units(script):
    line, = re.findall(r'^U="([^"]+)"$', Path(script).read_text(), re.M)
    return [(kind, DIAG / name) for kind, name in (item.split(':') for item in line.split())]


def stages(folder, link):
    """The folders of the payload in their order; the last one wins."""
    extra, update = folder / 'extra', folder / 'assets'
    full.stage(full.selected, extra / full.schedule)
    seating.stage(ROOT, extra)
    assets, _ = make540.make(update)
    esp = make_esp(update)
    shutil.copyfile(link / 'eh-tables.bin', update / TABLES)
    return (*r493.STAGES, extra, CLAUDE / 'v494/stage', CLAUDE / 'v496/stage', CLAUDE / 'v501/stage',
            CLAUDE / 'v516/release/stage', CLAUDE / 'v517/weather/stage', CLAUDE / 'v518/release/stage',
            CLAUDE / 'v519/release/stage', CLAUDE / 'v520/release/stage', V539 / 'release/stage', update), esp, assets


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('script', type=Path)
    cli.add_argument('--dry', action='store_true')
    args = cli.parse_args()
    link = DIAG / (link537.PREFIX + args.label)
    if args.label in CONTROL:                                # the check of the compact table contains the plain one
        subprocess.run([sys.executable, '-B', str(V539 / 'opd/link_opd.py'), args.label, CONTROL[args.label], '--check',
                        *(f'{kind}:{folder.name}' for kind, folder in units(args.script))], cwd=WORK, check=True)
    else:
        link537.check(args.label, units(args.script), None)  # the released allocator, no profiling build
    new, old = v451.read(link / 'result.json'), v451.read(PREVIOUS / 'result.json')
    assert old['finalized'] and old['version'] == '05.39' and not new.get('diagnostic_only')
    before = old['unpacked']['files']
    assert len(before) == 1217 and before['USRDIR/EBOOT.BIN'] != new['eboot_sha256']
    # The program differs from 5.39's in one member, which the link record names.
    was = v451.read(DIAG / old['link'] / 'result.json')
    members = lambda record: {(c['index'], c['name']): c['after'] for c in record['game_member_changes']}
    a, b = members(was), members(new)
    assert a.keys() == b.keys() and sorted(k for k in b if a[k] != b[k]) == MEMBERS, 'game members'
    assert was['renderer_changes'] == new['renderer_changes'] and was['renderer_followups'] == new['renderer_followups']
    OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent, prefix='.p540-') as folder:
        folder = Path(folder)
        order, esp, assets = stages(folder, link)
        edited = sorted(k for k, v in assets.items() if before.get(k) != v)
        added = {make540.boats.BASE + name for name in make540.boats.NEW}
        assert len(assets) == 345 and assets.keys() - before.keys() == added and len(added) == 3 and edited == make540.CHANGED, edited
        assert digest(esp) == before[RELATIVE.as_posix()]
        want = {**before, **assets, 'USRDIR/EBOOT.BIN': new['eboot_sha256'], TABLES: new['unwind_store']['file_sha256']}
        print(sorted(k for k in want if want[k] != before.get(k)), 'differ from 5.39')
        if args.dry:
            return
        assert not (OUT / PKG).exists()
        receipt = DIAG / ('v540-package-' + args.label)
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
        assert b.keys() - a.keys() == added and not a.keys() - b.keys(), b.keys() ^ a.keys()
        assert changed <= {'PARAM.SFO', 'USRDIR/EBOOT.BIN', TABLES, *edited} and {'USRDIR/EBOOT.BIN', *edited} <= changed, changed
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
