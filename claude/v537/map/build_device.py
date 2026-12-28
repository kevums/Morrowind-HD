"""Builds the display device that keeps the small map's drawing surface (5.37, WSL): Codex's builder with my text on top.

  python3 -B claude/v537/map/build_device.py NAME          NAME like splitscreen-device-537-map-a
  python3 -B claude/v537/map/build_device.py NAME --check  only verify an existing unit

Every small-map picture took two blocks of video memory for its colour and depth surface and gave them back at once. The finished
picture has the size of one of them, so the interface's texture was put exactly where the surface had been. With the surface kept
(128 to 205 KB, taken once) no other data ever lies there. config/local-map-original: taken and given back per picture, as before.
The builder first compiles the unchanged device and compares it with the shipped object. The unit starts from the same object as
Codex's splitscreen-device-526-shift1 and takes its place in a link.
"""
import difflib
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'splitscreen'), str(ROOT / 'splitscreen/perf/adaptive')]
import shift

device = shift.device
SHIPPED = device.DIAG / shift.NAME / 'device.cpp'


def once(code, old, new):
    assert code.count(old) == 1, (code.count(old), old)
    return code.replace(old, new)


def transform(code):
    """The shipped device text -> mine (newlines are \\n here)."""
    code = once(code, """        mLocalMapReadbackMapped = false;
        freeRenderTarget(mLocalMapTarget);
        return true;
""", """        mLocalMapReadbackMapped = false;
        // Claude 5.37: the surface stays for the next picture. Its video memory must not go to the texture of the
        // picture that was just read back from it.
        static const bool claudeFrees = claudeSwitch("/dev_hdd0/game/OMWP00010/USRDIR/config/local-map-original");
        if (claudeFrees)
            freeRenderTarget(mLocalMapTarget);
        return true;
""")
    code = once(code, """        if (!freeLocalMapTarget()) return false;
        if (!allocateRenderTarget(mLocalMapTarget, request.width, request.height))
        {
            freeLocalMapTarget();
            return false;
        }
""", """        if (!freeLocalMapTarget()) return false;
        const bool claudeKept = mLocalMapTarget.colorAddress != nullptr && mLocalMapTarget.depthAddress != nullptr
            && mLocalMapTarget.width == request.width && mLocalMapTarget.height == request.height;
        if (!claudeKept)
            freeRenderTarget(mLocalMapTarget);
        if (!claudeKept && !allocateRenderTarget(mLocalMapTarget, request.width, request.height))
        {
            freeLocalMapTarget();
            freeRenderTarget(mLocalMapTarget);
            return false;
        }
""")
    return once(code, """            static_cast<void>(endLocalMap(mLocalMapRequest, {}, false));
        freeLocalMapTarget();
""", """            static_cast<void>(endLocalMap(mLocalMapRequest, {}, false));
        freeLocalMapTarget();
        freeRenderTarget(mLocalMapTarget);
""")


def main():
    name = sys.argv[1]
    with shift.configure():
        _, _, headers = device.stage()
        shipped = SHIPPED.read_bytes()
        assert device.stage()[0] == shipped, 'not the shipped device text'
    newline = '\r\n' if b'\r\n' in shipped else '\n'
    text = shipped.decode()
    code = transform(text.replace('\r\n', '\n')).replace('\n', newline).encode()
    assert code != shipped and (newline == '\n' or code.count(b'\r\n') == code.count(b'\n'))
    base = (device.CLAUDE / 'v520/device/hotfix.cpp').read_bytes()
    path = b'platform/ps3/rsx/RsxRenderDevice.cpp'
    delta = b''.join(difflib.diff_bytes(difflib.unified_diff, base.splitlines(True), code.splitlines(True), b'a/' + path, b'b/' + path))
    with patch.object(device, 'stage', lambda: (code, delta, headers)):
        if '--check' not in sys.argv:
            device.build(name)
        print(name, device.verify(name)['after_sha256'])


if __name__ == '__main__':
    assert __debug__
    main()
