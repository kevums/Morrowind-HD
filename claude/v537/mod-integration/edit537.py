"""One mod file edited for 5.37: starts from 5.36's text, every replacement must match exactly as often as it says. The
result lands in mods/files/ (see make537.py) and is always made from 5.36's text again, so the edit scripts describe the
whole difference. MODS_OUT names another folder for a trial."""
import os
from pathlib import Path

import make537

MODS = make537.make536.MODS


class Edit:
    def __init__(self, name):
        self.name = MODS + name
        self.raw = make537.text536(self.name)
        assert self.raw is not None, self.name
        self.text = self.raw.decode('utf-8').replace('\r\n', '\n')

    def once(self, old, new, count=1):
        assert self.text.count(old) == count, (self.name, self.text.count(old), old[:160])
        assert old != new
        self.text = self.text.replace(old, new)

    def save(self):
        make537.note(self.name)
        target = Path(os.environ.get('MODS_OUT') or make537.FILES) / self.name
        target.parent.mkdir(parents=True, exist_ok=True)
        text = self.text.replace('\n', '\r\n') if b'\r\n' in self.raw else self.text
        target.write_bytes(text.encode('utf-8'))
        print('edited', self.name.split('/content/')[-1], len(self.raw), '->', target.stat().st_size, 'bytes')
