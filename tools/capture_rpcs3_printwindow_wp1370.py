#!/usr/bin/env python3
"""Capture only the RPCS3 window owned by the current test, without guest reads."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-identity', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--hwnd', type=int)
    parser.add_argument('--desktop-check', action='store_true')
    args = parser.parse_args()
    user = C.WinDLL('user32', use_last_error=True)
    kernel = C.WinDLL('kernel32', use_last_error=True)
    user.SetProcessDpiAwarenessContext.argtypes = [W.HANDLE]
    user.SetProcessDpiAwarenessContext(W.HANDLE(-4))
    user.OpenInputDesktop.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    user.OpenInputDesktop.restype = W.HANDLE
    user.GetUserObjectInformationW.argtypes = [W.HANDLE, C.c_int, W.LPVOID, W.DWORD, C.POINTER(W.DWORD)]
    user.GetUserObjectInformationW.restype = W.BOOL
    user.CloseDesktop.argtypes = [W.HANDLE]
    user.CloseDesktop.restype = W.BOOL
    desktop = user.OpenInputDesktop(0, False, 1)
    if not desktop:
        raise RuntimeError('Input desktop unavailable; do not interact with a locked desktop')
    try:
        name = C.create_unicode_buffer(256)
        needed = W.DWORD()
        if not user.GetUserObjectInformationW(desktop, 2, name, C.sizeof(name), C.byref(needed)):
            raise C.WinError(C.get_last_error())
        if name.value != 'Default':
            raise RuntimeError('Input desktop is not the ordinary unlocked desktop')
    finally:
        user.CloseDesktop(desktop)
    if args.desktop_check:
        print('WP1370_DEFAULT_INPUT_DESKTOP_AVAILABLE')
        return
    assert args.host_identity is not None
    identity = json.loads(args.host_identity.read_bytes())
    pid = identity['pid']
    kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    kernel.OpenProcess.restype = W.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]
    kernel.QueryFullProcessImageNameW.restype = W.BOOL
    kernel.CloseHandle.argtypes = [W.HANDLE]
    process = kernel.OpenProcess(0x1000, False, pid)
    if not process:
        raise RuntimeError('The recorded RPCS3 process is not live')
    try:
        executable = C.create_unicode_buffer(32768)
        size = W.DWORD(len(executable))
        if not kernel.QueryFullProcessImageNameW(process, 0, executable, C.byref(size)):
            raise C.WinError(C.get_last_error())
        assert Path(executable.value).resolve() == Path(identity['rpcs3']).resolve()
    finally:
        kernel.CloseHandle(process)
    callback_type = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    user.EnumWindows.argtypes = [callback_type, W.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
    user.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
    user.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
    user.IsWindowVisible.argtypes = [W.HWND]
    windows = []

    @callback_type
    def visit(hwnd, unused):
        owner = W.DWORD()
        user.GetWindowThreadProcessId(hwnd, C.byref(owner))
        if owner.value == pid:
            title = C.create_unicode_buffer(2048)
            user.GetWindowTextW(hwnd, title, len(title))
            rect = W.RECT()
            if user.GetWindowRect(hwnd, C.byref(rect)):
                windows.append(dict(hwnd=int(hwnd), title=title.value,
                    visible=bool(user.IsWindowVisible(hwnd)),
                    rect=[rect.left, rect.top, rect.right, rect.bottom]))
        return True

    user.EnumWindows(visit, 0)
    candidates = [w for w in windows if w['visible'] and w['rect'][2]-w['rect'][0] >= 640
                  and w['rect'][3]-w['rect'][1] >= 360]
    print(json.dumps(dict(pid=pid, windows=windows, candidates=candidates)))
    if args.output is None:
        return
    if args.hwnd is not None:
        candidates = [w for w in candidates if w['hwnd'] == args.hwnd]
    assert len(candidates) == 1, 'Choose exactly one freshly enumerated visible RPCS3 window'
    selected = candidates[0]
    output = args.output.resolve()
    root = Path(__file__).resolve().parents[1]
    assert output.is_relative_to(root/'reports/runtime') or output.is_relative_to(root/'artifacts/diagnostics')
    assert output.suffix == '.png' and output.parent.is_dir() and not output.exists()
    # Direct PrintWindow with PW_RENDERFULLCONTENT; reject failure instead
    # of silently falling back to a desktop capture behind an occluded window.
    hwnd = selected['hwnd']
    width = selected['rect'][2]-selected['rect'][0]
    height = selected['rect'][3]-selected['rect'][1]
    class BitmapHeader(C.Structure):
        _fields_ = [('size',W.DWORD),('width',W.LONG),('height',W.LONG),
            ('planes',W.WORD),('bits',W.WORD),('compression',W.DWORD),
            ('image_bytes',W.DWORD),('xppm',W.LONG),('yppm',W.LONG),
            ('used',W.DWORD),('important',W.DWORD)]
    gdi = C.WinDLL('gdi32', use_last_error=True)
    user.GetDC.argtypes = [W.HWND]; user.GetDC.restype = W.HDC
    user.ReleaseDC.argtypes = [W.HWND,W.HDC]
    user.PrintWindow.argtypes = [W.HWND,W.HDC,W.UINT]; user.PrintWindow.restype = W.BOOL
    gdi.CreateCompatibleDC.argtypes = [W.HDC]; gdi.CreateCompatibleDC.restype = W.HDC
    gdi.CreateDIBSection.argtypes = [W.HDC,C.POINTER(BitmapHeader),W.UINT,C.POINTER(W.LPVOID),W.HANDLE,W.DWORD]
    gdi.CreateDIBSection.restype = W.HBITMAP
    gdi.SelectObject.argtypes = [W.HDC,W.HGDIOBJ]; gdi.SelectObject.restype = W.HGDIOBJ
    gdi.DeleteObject.argtypes = [W.HGDIOBJ]
    gdi.DeleteDC.argtypes = [W.HDC]
    dc = user.GetDC(hwnd)
    memory = gdi.CreateCompatibleDC(dc)
    pointer = W.LPVOID()
    header = BitmapHeader(40,width,-height,1,32,0,width*height*4,0,0,0,0)
    bitmap = gdi.CreateDIBSection(dc,C.byref(header),0,C.byref(pointer),None,0)
    assert dc and memory and bitmap and pointer.value
    previous = gdi.SelectObject(memory,bitmap)
    try:
        C.memset(pointer,0x5a,width*height*4)
        if not user.PrintWindow(hwnd,memory,2):
            raise RuntimeError('PrintWindow failed; no desktop fallback is permitted')
        pixels = C.string_at(pointer,width*height*4)
        im = Image.frombytes('RGB',(width,height),pixels,'raw','BGRX',0,1)
    finally:
        gdi.SelectObject(memory,previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(memory)
        user.ReleaseDC(hwnd,dc)
    im.save(output)
    report = dict(work_package='WP-1370', source='Direct Win32 PrintWindow PW_RENDERFULLCONTENT, no desktop fallback',
        pid=pid, window=selected, png=str(output), width=im.width, height=im.height,
        png_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        host_identity_sha256=hashlib.sha256(args.host_identity.read_bytes()).hexdigest(),
        guest_log_read=False, guest_memory_read=False, native_framebuffer_proof=False)
    output.with_suffix('.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(json.dumps(report))


if __name__ == '__main__':
    main()
