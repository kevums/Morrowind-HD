"""Bind an RPCS3 test profile to its ViGEm device's actual XInput slot."""
import ctypes
import re
import time


def profile_for_user_index(source: bytes, user_index: int) -> bytes:
    if not 0 <= user_index <= 3:
        raise ValueError("XInput user index must be in 0..3")
    block = re.search(rb"(?m)^Player 1 Input:\r?\n(?:[ \t].*\r?\n|\r?\n)*", source)
    if block is None or len(re.findall(rb"(?m)^Player 1 Input:", source)) != 1:
        raise ValueError("Expected exactly one Player 1 input block")
    text = block.group()
    if not re.search(rb"(?m)^  Handler: XInput\r?$", text):
        raise ValueError("The test profile must use XInput")
    updated, count = re.subn(rb'(?m)^(  Device: )"XInput Pad #[1-4]"(\r?)$',
                            lambda m: m[1] + f'"XInput Pad #{user_index + 1}"'.encode() + m[2], text)
    if count != 1:
        raise ValueError("Expected exactly one XInput device in Player 1")
    return source[:block.start()] + updated + source[block.end():]


def virtual_pad_user_index(pad, timeout_seconds=10):
    # get_index() is a ViGEm bus index, not an XInput player index.
    from vgamepad.win import vigem_client, vigem_commons
    deadline = time.monotonic() + timeout_seconds
    xinput = ctypes.WinDLL("xinput1_4.dll")
    while time.monotonic() < deadline:
        index = ctypes.c_ulong(0xFFFFFFFF)
        status = vigem_client.vigem_target_x360_get_user_index(pad._busp, pad._devicep, ctypes.byref(index))
        if status == vigem_commons.VIGEM_ERRORS.VIGEM_ERROR_NONE and 0 <= index.value <= 3:
            if xinput.XInputGetState(index.value, ctypes.create_string_buffer(16)) == 0:
                return index.value
        time.sleep(0.05)
    raise RuntimeError("ViGEm device did not acquire a connected XInput user index")
