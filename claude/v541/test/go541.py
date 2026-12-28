"""One emulator run of the released 5.40 program with MorrowRead as 5.40 ships it (old) or with claude/v541/reader (new).
  python -B claude/v541/test/go541.py NAME old|new [display]          pictures (png) in claude/v536/run/out/NAME/shots; waits for a free emulator"""
from pathlib import Path
import shutil, subprocess, sys
W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / 'claude/v536/run'))
name, version, display_name = sys.argv[1], sys.argv[2], (sys.argv[3:] or ['ou'])[0]
if version == 'shots':
    text = (W / 'claude/v536/run/shots.py').read_text(encoding='utf-8')
    a = text.index("            from PIL import Image\n"); b = text.index("            print(png.with_suffix('.jpg').name")
    text = (text[:a] + text[b:]).replace("png.with_suffix('.jpg').name", 'png.name').replace('Path(__file__).resolve()', f"Path({str(W / 'claude/v536/run/shots.py')!r})")
    sys.argv = ['shots.py', str(W / 'claude/v536/run/out' / name / 'shots'), '900']
    exec(compile(text, 'shots541', 'exec'), {'__name__': '__main__'})
    raise SystemExit
import go
from hashlib import sha256
import json
go.NAMES = (*go.NAMES, 'morrowread')
go.plans.PLANS['reader541'] = lambda: dict(steps=[dict(op='wait', s=900)], needs='inventory')
payload = go.payload
FILES = json.loads((W / 'openmw-ps3/artifacts/diagnostics/v540-package-script540q/result.json').read_text())['unpacked']['files']
def with_reader(kind, out):
    result = payload(kind, out)
    target = out / go.MODS / 'morrowread'
    shutil.copytree(W / 'claude/v491/consolemods/morrowread', target)
    for p in target.rglob('*'):
        if p.is_file(): assert FILES[(go.MODS / 'morrowread' / p.relative_to(target)).as_posix()] == sha256(p.read_bytes()).hexdigest(), p
    if version == 'new':
        shutil.copytree(W / 'claude/v541/reader/stage' / go.MODS / 'morrowread', target, dirs_exist_ok=True)
    shutil.copyfile(Path(__file__).with_name('p541.lua'), target / 'content/scripts/morrowread/p541.lua')
    with (target / 'content/morrowread.omwscripts').open('ab') as f: f.write(b'\nPLAYER: scripts/morrowread/p541.lua\n')
    return result
go.payload = with_reader
from argparse import Namespace
args = Namespace(name=name, link='script540q', mask=1, plan='reader541', mods='540', display=display_name, quality='Quality', switch=[], resolution='Off', view=go.VIEW,
                 limit=300, emulator=[], pad=True, storage=None, released=False, taunts=False, sky=None, save=None, patch=None, wand_pad=False, camera=False,
                 controller='Gamepad', title=False, trace=False, stock_scripts=False)
shots = subprocess.Popen([sys.executable, '-B', __file__, name, 'shots'], stdout=(W / f'claude/v541/test/shots-{name}.log').open('w'), stderr=subprocess.STDOUT)
try: code = go.run(args)
finally:
    try: shots.wait(20)
    except subprocess.TimeoutExpired: shots.terminate()
raise SystemExit(code)
