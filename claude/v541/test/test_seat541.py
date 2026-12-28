"""claude/v469/test_seat.py (seated L3 turning, also while reading) with the 5.41 reader scripts and the complete desktop engine."""
from pathlib import Path
import shutil, sys, tempfile
W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / 'claude/v469'))
import test_seat as S
B = 'USRDIR/userdata/openmw/morrowread/content/scripts/morrowread'
new = Path(tempfile.mkdtemp(prefix='MorrowRead-541-seat-'))
(new / 'scripts/morrowread').mkdir(parents=True)
for name in ('player.lua', 'view.lua'): shutil.copyfile(W / 'claude/v541/reader/stage' / B / name, new / 'scripts/morrowread' / name)
shutil.copyfile(S.READER_NEW / 'scripts/morrowread/find.lua', new / 'scripts/morrowread/find.lua')
here = new / 'here'; here.mkdir(); shutil.copyfile(S.HERE / 'test_seat_driver.lua', here / 'test_seat_driver.lua')
S.READER_NEW, S.HERE = new, here
S.ENGINE = new / 'engine'; S.ENGINE.mkdir()
class Engine(type(new)):
    def __truediv__(self, other): return W / '.cache/wp110/runtime-win/OpenMW-0.51.0-Windows-x64/openmw.exe' if other == 'runtime/openmw.exe' else super().__truediv__(other)
S.ENGINE = Engine(new)
S.main()
