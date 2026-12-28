"""Finish outputs/OpenMW-5.37 after package537.py: README.md, Tests.md, Test-results.json, the source zip, SHA256SUMS.

  python -B claude/v537/release/finish537.py LINK_LABEL          (Windows or WSL, from the workspace)

The two texts are written by hand in release/texts/. In README.md the line {CONTROLS} stands for 5.36's text from
"## Start here" on, whose section about the inventory is replaced (INVENTORY). release/runs.json names the runs that the texts rest on, each with its purpose;
their records go into Test-results.json. Nothing that exists is overwritten with something else: delete the five files by
hand to finish again.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
MINE = HERE.parent
WORK = HERE.parents[2]
ROOT = WORK / 'openmw-ps3'
DIAG = ROOT / 'artifacts/diagnostics'
OLD = WORK / 'outputs/OpenMW-5.36'
OUT = WORK / 'outputs/OpenMW-5.37'
PKG = OUT / 'Morrowind-HD-PS3-05.37-Companions-Vivec.pkg'
ESP = OUT / 'SplitscreenMP.esp'
SOURCE = OUT / 'OpenMW-5.37-source.zip'
FRESH = 'USRDIR/userdata/openmw/inventory-redone/content/scripts/inventoryextenderredone/ps3buttons.lua'
INVENTORY = '''## Inventory

The buttons are in the table at the top of this file. **Inventory Extender Redone settings**, **UI Toolkit** and **UI Tooltips** in
the Mod Config menu hold the options for layout and behavior. Saved settings and buttons you changed there stay in force.

The separate SplitscreenMP guest panel remains unchanged. These mods use OpenMW's main player and do not give the guest an
independent helm.

'''
TYPES = {'.py', '.sh', '.lua', '.cpp', '.hpp', '.inc', '.md', '.cc', '.c', '.h'}
SKIP = {'logs', 'tmp', 'out', 'stage535', 'evidence', '__pycache__', 'work', 'tree536'}      # runs, logs, copies of released files
PRIVATE = re.compile(rb'[\w.+-]+@(?:gmail|outlook|hotmail|yahoo|proton)[\w.]*|\b192\.168\.\d+\.\d+|\b10\.\d+\.\d+\.\d+\b|'
                     rb'\b172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+', re.I)

sys.path.insert(0, str(MINE.parent / 'v536/run'))


def file_hash(path):
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, text):
    assert '<<' not in text or path.suffix != '.md', f'{path.name} still has open places'
    data = (text.strip() + '\n').encode()
    if path.exists():
        assert path.read_bytes() == data, f'{path.name} exists with another text'
    else:
        path.write_bytes(data)


def package(label):
    data = read(DIAG / ('v537-package-' + label) / 'result.json')
    old = read(DIAG / 'v536-package-count536a/result.json')
    assert data['finalized'] and data['version'] == '05.37' and data['link'].endswith(label)
    assert PKG.stat().st_size == data['bytes'] and file_hash(PKG) == data['package_sha256']
    assert file_hash(ESP) == file_hash(OLD / ESP.name)
    a, b = old['unpacked']['files'], data['unpacked']['files']
    changed = sorted(k for k in b if a.get(k) != b[k])
    assert b.keys() - a.keys() == {FRESH} and a.keys() < b.keys()
    assert changed == sorted({'PARAM.SFO', 'USRDIR/EBOOT.BIN', 'USRDIR/eh-tables.bin', *data['edited']})
    return dict(version=data['version'], link=data['link'], package_sha256=data['package_sha256'], bytes=data['bytes'],
                files=len(b), eboot_sha256=data['eboot_sha256'], changed_since_536=changed)


def runs():
    """What each run recorded, with nothing left out that went wrong."""
    import heap
    import rides
    found = {}
    for name, purpose in read(HERE / 'runs.json').items():
        record, folder, tty, session = rides.load(name)
        text = [line[line.find('[P536] ') + 7:] for line in tty if '[P536] ' in line]
        play = [r for r in heap.read(name)[1] if r[0] != 'load']
        kernel, used = [r[1] for r in play], [r[3] for r in play]
        found[name] = dict(
            purpose=purpose, link=record['link'], mods=record['mods'], mask=record['mask'], plan=record['plan'],
            display=record.get('display'), switches=record.get('switches'), session=record['run'].replace('\\', '/'),
            finished=any(t.startswith('DONE') for t in text) if record['plan'] else 'no plan, ended by time', failures=[t for t in text if t.startswith('FAIL')],
            log_problems=[s for s in tty if rides.BAD.search(s) and 'glDisablei' not in s],
            allocation_failures=sum('event=allocation_failed ' in s for s in session),
            refused_draws=sum('event=refused_draw ' in s for s in session),
            kernel_free_mib=dict(first=kernel[0], least=min(kernel), last=kernel[-1]) if kernel else None,
            heap_used_mib=dict(first=used[0], most=max(used), last=used[-1]) if used else None)
    return found


def sources():
    with zipfile.ZipFile(OLD / 'OpenMW-5.36-source.zip') as z:
        assert z.testzip() is None
        files = {k: z.read(k) for k in z.namelist() if not k.startswith('outputs/OpenMW-5.36/')}
    for home in (MINE.parent / 'v536', MINE):       # the run tools of 5.36 went on growing
        for path in sorted(home.rglob('*')):
            parts = path.relative_to(home).parts
            # The mods belong to their authors: the edit scripts are here, the edited files are not.
            if (path.is_file() and path.suffix in TYPES and not SKIP & set(parts) and parts[:2] != ('mods', 'files')
                    and '.samples' not in path.name and len(parts) > 1):
                files[path.relative_to(WORK).as_posix()] = path.read_bytes()
    for name in ('runs.json',):
        files[(HERE / name).relative_to(WORK).as_posix()] = (HERE / name).read_bytes()
    for name in ('README.md', 'Tests.md', 'Test-results.json'):
        files[(OUT / name).relative_to(WORK).as_posix()] = (OUT / name).read_bytes()
    assert all('..' not in Path(k).parts and not Path(k).is_absolute() for k in files)
    bad = sorted(k for k, v in files.items() if k.startswith(('claude/v536/', 'claude/v537/', 'outputs/')) and PRIVATE.search(v))
    assert not bad, ('an address stands in', bad)
    if not SOURCE.exists():
        with zipfile.ZipFile(SOURCE, 'x') as z:
            for name in sorted(files):
                z.writestr(zipfile.ZipInfo(name), files[name], compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(SOURCE) as z:
        assert sorted(files) == z.namelist() and z.testzip() is None and all(z.read(k) == v for k, v in files.items())
    return len(files)


def main(label):
    data = dict(package=package(label), runs=runs())
    old = (OLD / 'README.md').read_text(encoding='utf-8')
    begin, end = old.index('## Inventory\n'), old.index('## Find a boat\n')
    assert 'so the companion window stays native' in old[begin:end] and old.index('## Start here') < begin
    old = old[:begin] + INVENTORY + old[end:]
    guide = (HERE / 'texts/README.md').read_text(encoding='utf-8')
    assert guide.count('{CONTROLS}') == 1
    write(OUT / 'README.md', guide.replace('{CONTROLS}', old[old.index('## Start here'):].strip()))
    write(OUT / 'Tests.md', (HERE / 'texts/Tests.md').read_text(encoding='utf-8'))
    write(OUT / 'Test-results.json', json.dumps(data, indent=1))
    count = sources()
    listed = [PKG, ESP, SOURCE, OUT / 'README.md', OUT / 'Tests.md', OUT / 'Test-results.json']
    assert {p.name for p in OUT.iterdir()} - {'SHA256SUMS'} == {p.name for p in listed}
    (OUT / 'SHA256SUMS').write_bytes(''.join(f'{file_hash(p)}  {p.name}\n' for p in listed).encode())
    print('Finished', OUT, data['package']['package_sha256'], count, 'source files')


if __name__ == '__main__':
    assert __debug__
    main(sys.argv[1])
