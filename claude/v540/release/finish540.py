"""Finish outputs/OpenMW-5.40 after package540.py: README.md, Tests.md, Test-results.json, the source zip, SHA256SUMS.

  python -B claude/v540/release/finish540.py LINK_LABEL          (Windows or WSL, from the workspace)

README.md is 5.39's with the head from texts/README.md in the place of its first paragraphs, and with the sentences of FIXED corrected.
release/runs.json names the runs behind the texts. Nothing that exists is overwritten with something else.
"""
import importlib.util
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
MINE = HERE.parent
WORK = HERE.parents[2]
spec = importlib.util.spec_from_file_location('finish537', WORK / 'claude/v537/release/finish537.py')
f537 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f537)
OLD, OUT = WORK / 'outputs/OpenMW-5.39', WORK / 'outputs/OpenMW-5.40'
PKG, ESP, SOURCE = OUT / 'Morrowind-HD-PS3-05.40-Boats-and-Crash-Fix.pkg', OUT / 'SplitscreenMP.esp', OUT / 'OpenMW-5.40-source.zip'
NOT_OURS = {'emulator-mods', 'check', 'before', 'companion'}        # other authors' files; PlayStation Real
FIXED = json.loads((HERE / 'texts/fixed.json').read_text(encoding='utf-8'))        # [[sentence in 5.39's README, the corrected one], ...]


def package(label):
    data, old = (f537.read(f537.DIAG / f'v{n}-package-{name}' / 'result.json') for n, name in ((540, label), (539, 'take539q')))
    assert data['finalized'] and data['version'] == '05.40' and data['link'].endswith(label) and data['edited']
    assert PKG.stat().st_size == data['bytes'] and f537.file_hash(PKG) == data['package_sha256']
    assert f537.file_hash(ESP) == f537.file_hash(OLD / ESP.name)
    a, b = old['unpacked']['files'], data['unpacked']['files']
    changed = sorted(k for k in b if a.get(k) != b[k])
    boat = 'USRDIR/userdata/openmw/watercraft/content/'
    assert b.keys() - a.keys() == {boat + 'scripts/Watercraft/' + n for n in ('areas.lua', 'settings-menu.lua', 'strays.lua')} and a.keys() <= b.keys()
    assert changed == ['PARAM.SFO', 'USRDIR/EBOOT.BIN', 'USRDIR/eh-tables.bin', *data['edited']] and all(k.startswith(boat) for k in data['edited']), changed
    return dict(version=data['version'], link=data['link'], package_sha256=data['package_sha256'], bytes=data['bytes'],
                files=len(b), eboot_sha256=data['eboot_sha256'], changed_since_539=changed)


def readme():
    old = (OLD / 'README.md').read_text(encoding='utf-8')
    for before, after in FIXED:
        assert old.count(before) == 1, before
        old = old.replace(before, after)
    head, mark = (HERE / 'texts/README.md').read_text(encoding='utf-8'), '## What is new in 5.39\n'
    assert old.count(mark) == 1 and head.count('{REST}') == 1
    return head.replace('{REST}', '## What was new in 5.39\n' + old[old.index(mark) + len(mark):].rstrip())


def sources():
    with zipfile.ZipFile(OLD / 'OpenMW-5.39-source.zip') as z:
        assert z.testzip() is None
        files = {k: z.read(k) for k in z.namelist() if not k.startswith('outputs/OpenMW-5.39/')}
    for home in (WORK / 'claude/v536', WORK / 'claude/v537', WORK / 'claude/v538', WORK / 'claude/v539', MINE):       # the run tools went on growing
        for path in sorted(home.rglob('*')):
            parts = path.relative_to(home).parts
            if (path.is_file() and path.suffix in f537.TYPES and not (f537.SKIP | NOT_OURS) & set(parts) and parts[:2] != ('mods', 'files')
                    and '.samples' not in path.name and len(parts) > 1):
                files[path.relative_to(WORK).as_posix()] = path.read_bytes()
    for path in (HERE / 'runs.json', HERE / 'texts/fixed.json', *(OUT / n for n in ('README.md', 'Tests.md', 'Test-results.json'))):
        files[path.relative_to(WORK).as_posix()] = path.read_bytes()
    assert all('..' not in Path(k).parts and not Path(k).is_absolute() for k in files)
    bad = sorted(k for k, v in files.items() if k.startswith(('claude/v536/', 'claude/v537/', 'claude/v538/', 'claude/v539/', 'claude/v540/', 'outputs/')) and f537.PRIVATE.search(v))
    assert not bad, ('an address stands in', bad)
    if not SOURCE.exists():
        with zipfile.ZipFile(SOURCE, 'x') as z:
            for name in sorted(files):
                z.writestr(zipfile.ZipInfo(name), files[name], compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(SOURCE) as z:
        assert sorted(files) == z.namelist() and z.testzip() is None and all(z.read(k) == v for k, v in files.items())
    return len(files)


def main(label):
    f537.HERE = HERE                        # runs() reads the runs.json beside this file
    data = dict(package=package(label), runs=f537.runs(), before=dict(version='05.39', results='Test-results.json in outputs/OpenMW-5.39'))
    f537.write(OUT / 'README.md', readme())
    f537.write(OUT / 'Tests.md', (HERE / 'texts/Tests.md').read_text(encoding='utf-8'))
    f537.write(OUT / 'Test-results.json', json.dumps(data, indent=1))
    count = sources()
    listed = [PKG, ESP, SOURCE, OUT / 'README.md', OUT / 'Tests.md', OUT / 'Test-results.json']
    assert {p.name for p in OUT.iterdir()} - {'SHA256SUMS'} == {p.name for p in listed}
    (OUT / 'SHA256SUMS').write_bytes(''.join(f'{f537.file_hash(p)}  {p.name}\n' for p in listed).encode())
    print('Finished', OUT, data['package']['package_sha256'], count, 'source files')


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
