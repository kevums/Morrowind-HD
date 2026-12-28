"""Is anybody looking? Windows 11 ignores a program's request for short sleeps (1 ms instead of 15.6) while none of its windows can be seen.
Prints how long ago the last key or mouse movement was, whether the screen is locked, and each emulator window: shown, minimised, covered.

  python -B claude/v536/run/seen.py
"""
import ctypes
from ctypes import wintypes
from datetime import datetime
import subprocess

import mine

user, kernel, dwm = ctypes.WinDLL('user32'), ctypes.WinDLL('kernel32'), ctypes.WinDLL('dwmapi')


class LastInput(ctypes.Structure):
    _fields_ = [('size', ctypes.c_uint), ('time', ctypes.c_uint)]


last = LastInput(ctypes.sizeof(LastInput), 0)
user.GetLastInputInfo(ctypes.byref(last))
print(f'{datetime.now():%H:%M:%S} last input {(kernel.GetTickCount() - last.time) / 60000:.1f} min ago')
tasks = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.lower()
print('lock screen program running:', '"logonui.exe"' in tasks)
emulators = mine.emulators()
CALL = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def each(handle, _):
    pid = wintypes.DWORD()
    user.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value in emulators:
        rect, cloaked = wintypes.RECT(), ctypes.c_int()
        user.GetWindowRect(handle, ctypes.byref(rect))
        dwm.DwmGetWindowAttribute(handle, 14, ctypes.byref(cloaked), 4)
        path = emulators[pid.value]
        whose = 'ours' if path and path.is_relative_to(mine.WORK) else 'other'
        if rect.right - rect.left > 50:
            print(' ', whose, pid.value, 'visible' if user.IsWindowVisible(handle) else 'hidden', 'minimised' if user.IsIconic(handle) else 'open', 'cloaked', cloaked.value,
                  (rect.left, rect.top, rect.right, rect.bottom))
    return True


user.EnumWindows(CALL(each), 0)
