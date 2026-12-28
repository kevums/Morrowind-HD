"""Stage 5.39's and 5.40's boat scripts and run test.lua on them:  python -B claude/v540/boats/host/run.py   (host fixture)"""
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2] / 'v539/mods'), str(HERE.parents[1] / 'mods')]
import make539
import make540

BOAT = 'USRDIR/userdata/openmw/watercraft/content/'
wsl = lambda p: '/mnt/' + p.resolve().as_posix()[0].lower() + p.resolve().as_posix()[2:]
with tempfile.TemporaryDirectory(prefix='boats540-') as folder:
    folder = Path(folder)
    for name, module in (('old', make539), ('new', make540)):
        files = make540.make536.payload(module.edits())
        for path, data in files.items():
            if path.startswith(BOAT) and path.endswith(('.lua', '.json', '.yaml', '.omwscripts')):
                target = folder / name / path[len(BOAT):]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
    lua = '~/.cache/openmw-ps3/claude-v536/host-lua-plain/lua'
    done = subprocess.run(['wsl.exe', '-d', 'Ubuntu-24.04', '--', 'bash', '-c', f"{lua} '{wsl(HERE / 'test.lua')}' '{wsl(folder / 'new')}' '{wsl(folder / 'old')}' && {lua} '{wsl(HERE / 'page.lua')}' '{wsl(folder / 'new')}'"],
                          capture_output=True, text=True, encoding='utf-8', errors='replace', cwd='C:/')
    print(done.stdout + done.stderr[-3000:])
sys.exit(done.returncode)
