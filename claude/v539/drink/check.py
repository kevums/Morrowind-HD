"""Apply drink.py to 5.38's exact files, write the results into claude/v539/drink/check and list what differs."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'v538/mods'), str(HERE)]
import drink
import make538
files = make538.make537.make536.payload(make538.edits())
new = drink.edited(lambda n: files[n].decode('utf-8'))
out = HERE / 'check'
out.mkdir(exist_ok=True)
for name, text in new.items():
    (out / name.rsplit('/', 1)[-1]).write_bytes(text.encode('utf-8'))
    print(name.split('content/')[1], len(files[name]), '->', len(text.encode('utf-8')))
print([line for line in new[drink.BASE + drink.S + 'toolkit/inventory.lua'].split('\n') if 'ps3buttons' in line])
