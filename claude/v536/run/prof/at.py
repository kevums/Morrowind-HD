"""Run a command when a go.py run reaches a line: python -B prof/at.py RUN_NAME "text in the log" command...
Waits for this very run (the lock names it), never for another session's emulator."""
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[3] / 'openmw-ps3'
LOCK = HERE.parents[2] / 'rpcs3.lock'


def main():
    import ctypes
    import ctypes.wintypes as W
    import msvcrt
    import os
    name, text, *command = sys.argv[1:]
    tty = ROOT / 'reports/runtime/wp1711-v391-simulated-move-6411/portable/log/TTY.log'
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    kernel.CreateFileW.restype = W.HANDLE

    def log():
        handle = kernel.CreateFileW(str(tty), 0x80000000, 7, None, 3, 0x80, None)
        if handle in (None, ctypes.c_void_p(-1).value):
            return b''
        with os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), 'rb') as f:
            return f.read()

    ours = lambda: LOCK.exists() and LOCK.read_text().endswith('go.py ' + name)
    for _ in range(3600):
        if ours():
            break
        time.sleep(1)
    else:
        raise SystemExit('the run never started')
    began = time.time()
    while time.time() - began < 900 and ours():
        time.sleep(.5)
        try:
            if tty.stat().st_mtime > began and text.encode() in log():
                return subprocess.call(command)
        except OSError:
            pass
    raise SystemExit('the run never logged ' + text)


raise SystemExit(main())
