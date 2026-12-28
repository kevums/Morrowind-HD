"""Sample a running go.py run: python -B claude/v536/run/prof/record.py LINK_LABEL OUTFILE SECONDS
Starts when the first [P536] step line appears and stops with the emulator (or after SECONDS)."""
from pathlib import Path
import subprocess
import ctypes
import ctypes.wintypes as W
import msvcrt
import os
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3] / 'openmw-ps3'
TTY = ROOT / 'reports/runtime/wp1711-v391-simulated-move-6411/portable/log/TTY.log'
label, out, seconds, name = sys.argv[1:5]
kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
kernel.CreateFileW.restype = W.HANDLE


def text():
    """The log while the emulator writes it (an ordinary open is refused)."""
    handle = kernel.CreateFileW(str(TTY), 0x80000000, 7, None, 3, 0x80, None)
    if handle in (None, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_last_error())
    with os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), 'rb') as f:
        return f.read()

lock = HERE.parents[2] / 'rpcs3.lock'
for _ in range(3600):   # only this run, never another session's emulator
    if lock.exists() and lock.read_text().endswith('go.py ' + name):
        break
    time.sleep(1)
began = time.time()
while time.time() - began < 900:
    time.sleep(1)
    try:
        if TTY.stat().st_mtime > began and b'[P536] STEP 2 ' in text():
            break
    except OSError:
        pass
else:
    raise SystemExit('the run never reached its steps')
link = ROOT / 'artifacts/diagnostics' / ('psreal-balmora-delivery-v513-split520-' + label)
raise SystemExit(subprocess.call([sys.executable, '-B', str(HERE / 'sampler.py'), str(link), out, seconds]))
