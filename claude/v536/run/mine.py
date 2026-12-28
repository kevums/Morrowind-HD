"""Which emulator is ours: another program folder on this PC may run RPCS3 too, under the same file name."""
import csv
import ctypes
import io
from pathlib import Path
import subprocess

WORK = Path(__file__).resolve().parents[3]
kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.OpenProcess.restype = ctypes.c_void_p
kernel.QueryFullProcessImageNameW.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint))
kernel.CloseHandle.argtypes = (ctypes.c_void_p,)


def emulators():
    """{process id: path of its program, or None if Windows does not tell}"""
    text = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq rpcs3.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    found = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) > 1 and row[0].lower() == 'rpcs3.exe':
            pid, size, name = int(row[1]), ctypes.c_uint(1024), ctypes.create_unicode_buffer(1024)
            handle = kernel.OpenProcess(0x1000, False, pid)
            known = handle and kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size))
            if handle:
                kernel.CloseHandle(handle)
            found[pid] = Path(name.value) if known else None
    return found


def pid():
    own = [p for p, path in emulators().items() if path and path.is_relative_to(WORK)]
    if not own:
        raise SystemExit('our emulator is not running')
    return own[0]


if __name__ == '__main__':
    print(emulators())
