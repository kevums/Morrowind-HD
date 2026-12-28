"""One edited mod file: starts from 5.35's text, every replacement must match exactly as often as it says.
The result lands in mods/files/ (see make.py); a file already there is overwritten from 5.35's text again, so an edit
script always describes the whole difference of its files. MODS_OUT names another folder for a trial."""
from pathlib import Path
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MODS = 'USRDIR/userdata/openmw/'


class Edit:
    def __init__(self, name):
        self.name = MODS + name
        self.raw = (HERE.parent / 'work/stage535' / self.name).read_bytes()
        self.text = self.raw.decode('utf-8').replace('\r\n', '\n')

    def once(self, old, new, count=1):
        assert self.text.count(old) == count, (self.name, self.text.count(old), old[:120])
        assert old != new
        self.text = self.text.replace(old, new)

    def save(self):
        target = Path(os.environ.get('MODS_OUT') or HERE / 'files') / self.name
        if 'MODS_OUT' in os.environ:
            target.parent.mkdir(parents=True, exist_ok=True)
        elif not target.exists():
            subprocess.run([sys.executable, '-B', str(HERE / 'make.py'), '--take', self.name], check=True)
        text = self.text.replace('\n', '\r\n') if b'\r\n' in self.raw else self.text
        target.write_bytes(text.encode('utf-8'))
        print('edited', self.name.split('/content/')[-1], len(self.raw), '->', target.stat().st_size, 'bytes')
