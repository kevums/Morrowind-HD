"""Build and check the 5.41 update package: 5.40's exact payload and program with MorrowRead's changed files (claude/v541/reader). No other file differs.

  python3 -B claude/v541/release/package541.py [--dry]     (WSL, from the workspace)

Copy of claude/v540/release/package540.py; the program is 5.40's own link, so its link checks are not repeated, its hash is compared.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path.insert(0, str(WORK / 'claude/v540/release'))
import package540 as P
from package540 import DIAG, ROOT, RELATIVE, TABLES, ROLLING, digest, v451

VERSION, LABEL = '05.41', 'script540q'
OUT = WORK / 'outputs/OpenMW-5.41'
PKG = 'Morrowind-HD-PS3-05.41-MorrowRead.pkg'
PREVIOUS = DIAG / 'v540-package-script540q'             # 5.40, the released build
STAGE = HERE.parent / 'reader/stage'


def main():
    link = DIAG / (P.link537.PREFIX + LABEL)
    new, old = v451.read(link / 'result.json'), v451.read(PREVIOUS / 'result.json')
    before = old['unpacked']['files']
    assert old['finalized'] and old['version'] == '05.40' and old['link'] == link.name and len(before) == 1220
    assert before['USRDIR/EBOOT.BIN'] == new['eboot_sha256'] == digest(link / 'EBOOT.BIN') and before[TABLES] == digest(link / 'eh-tables.bin')
    reader = {p.relative_to(STAGE).as_posix(): digest(p) for p in sorted(STAGE.rglob('*')) if p.is_file()}
    assert len(reader) == 27 and all(k in before and before[k] != v and '/morrowread/' in k for k, v in reader.items())
    OUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUT.parent, prefix='.p541-') as folder:
        folder = Path(folder)
        order, esp, assets = P.stages(folder, link)
        assert all(before[k] == v for k, v in assets.items()) and digest(esp) == before[RELATIVE.as_posix()], 'the mods are not 5.40\'s'
        assert not reader.keys() & assets.keys()
        order = (*order, STAGE)
        want = {**before, **reader}
        print(len(reader), 'files differ from 5.40, all of MorrowRead')
        if '--dry' in sys.argv:
            return
        receipt = DIAG / 'v541-package-reader'
        assert not OUT.exists() and not receipt.exists()
        subprocess.run(v451.previous.package_command(link, VERSION, receipt, str(folder / PKG), order), cwd=ROOT, check=True,
                       env=dict(os.environ, OPENMW_PS3_STREAM_PKG='1'))
        result, rolling = v451.read(receipt / 'result.json'), v451.read(ROLLING / 'result.json')
        assert result['finalized'] and result['version'] == VERSION
        for key in ('content_id', 'title_id', 'display_title'):
            assert result[key] == rolling[key] == old[key], key
        files = result['unpacked']['files']
        assert files == v451.manifest(receipt / 'PAYLOAD-SHA256SUMS')
        want['PARAM.SFO'] = files['PARAM.SFO']
        assert files['PARAM.SFO'] != before['PARAM.SFO'] and files == want, [k for k in files.keys() | want.keys() if files.get(k) != want.get(k)]
        a, b = (v451.manifest(place / 'ROLLING-WITH-PURISTS-SHA256SUMS') for place in (PREVIOUS, receipt))
        assert a.keys() == b.keys() and {k for k in b if a[k] != b[k]} == {'PARAM.SFO', *reader}
        assert digest(folder / PKG) == result['package_sha256']
        result.update(link=link.name, baseline=old['link'], edited=sorted(reader))
        (receipt / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        OUT.mkdir()
        shutil.copyfile(esp, OUT / esp.name)
        (folder / PKG).rename(OUT / PKG)
        (OUT / 'SHA256SUMS').write_text(f"{result['package_sha256']}  {PKG}\n{digest(esp)}  {esp.name}\n")
        print('Verified', OUT / PKG, result['bytes'], 'bytes', result['package_sha256'])


if __name__ == '__main__':
    assert __debug__
    main()
