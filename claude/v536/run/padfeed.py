"""A real gamepad for a plan: holds the sticks and buttons that the step script asks for on a virtual XInput pad.

The patched launcher of go.py --pad starts it:   python -B padfeed.py TEMPLATE PROFILE TTY_LOG OUTPUT [two|move|movepad]
Lines it follows in the game's own log:          [P536] PAD <number> <segment> <segment> ...
A segment is STATE@SECONDS, STATE is n (all neutral) or comma-separated: lx=-1 ly=1 rx=0.5 ry=0 l2=1 r2=1 b=A+LB.
Buttons by their XInput names: A Cross, B Circle, X Square, Y Triangle, LB L1, RB R1, LS L3, RS R3, BACK Select, START, UP, DOWN,
LEFT, RIGHT. With `two` there is a second pad for player 2: STATE/STATE, or STATE alone for the first pad only.
With `move` the first is a Navigation controller and the second plays the emulator's fake Move wand (its port is 7):
A B X Y its Cross, Circle, Square, Triangle, RB the Move button, r2 the T trigger, lx/ly where it points.
With `movepad` the wand is listed as an ordinary pad too (player 2, product 0x03d5, only its face buttons, Select, Start).
Lines that live.py adds to live.txt while the run goes on are played too, one after the other; live.done holds their number.
The emulator's pad profile of the run is put back at the end. Driver and library: openmw-ps3/.cache/wp1170-vgamepad.
"""
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'openmw-ps3/.cache/wp1170-vgamepad'), str(ROOT / 'openmw-ps3/tools'), str(ROOT / 'claude/soak')]
import vgamepad as vg
from prepare_rpcs3_virtual_pad_profile import virtual_pad_user_index
from rpcs3_continue_pad import PLAYER_ONE, profile_for_user_index, with_virtual_player_one
from soak_host import open_shared_binary

NAMES = dict(A='A', B='B', X='X', Y='Y', LB='LEFT_SHOULDER', RB='RIGHT_SHOULDER', LS='LEFT_THUMB', RS='RIGHT_THUMB', BACK='BACK',
             START='START', UP='DPAD_UP', DOWN='DPAD_DOWN', LEFT='DPAD_LEFT', RIGHT='DPAD_RIGHT')
BUTTON = {k: getattr(vg.XUSB_BUTTON, 'XUSB_GAMEPAD_' + v) for k, v in NAMES.items()}


def hold(pad, state):
    pad.reset()
    values = dict(lx=0.0, ly=0.0, rx=0.0, ry=0.0, l2=0.0, r2=0.0)
    if state != 'n':
        for item in state.split(','):
            name, value = item.split('=')
            if name == 'b':
                for b in value.split('+'):
                    pad.press_button(button=BUTTON[b])
            else:
                values[name] = float(value)
    pad.left_joystick_float(x_value_float=values['lx'], y_value_float=values['ly'])
    pad.right_joystick_float(x_value_float=values['rx'], y_value_float=values['ry'])
    pad.left_trigger_float(value_float=values['l2'])
    pad.right_trigger_float(value_float=values['r2'])
    pad.update()


def main():
    template, profile, log, output = map(Path, sys.argv[1:5])
    pads = [vg.VX360Gamepad()]
    before = profile.read_bytes()
    text = with_virtual_player_one(template.read_bytes(), before, virtual_pad_user_index(pads[0]))
    # Another project's emulator may start beside ours, and it listens to pad 2: that becomes one nobody presses, ours is pad 3.
    spare = vg.VX360Gamepad() if sys.argv[5:] else None
    if spare:
        hold(spare, 'n')
    if sys.argv[5:] in (['move'], ['movepad']):
        for key, value in ((b'Device Class Type', b'5'), (b'Vendor ID', b'1356'), (b'Product ID', b'1071')):
            block, = PLAYER_ONE.findall(text)
            new, count = re.subn(rb'(?m)^( +' + key + rb'): .*?(\r?)$', rb'\1: ' + value + rb'\2', block)
            assert count == 1, key
            text = text.replace(block, new)
        pads.append(vg.VX360Gamepad())
        block, = PLAYER_ONE.findall(profile_for_user_index(template.read_bytes(), virtual_pad_user_index(pads[1])))
        block = block.replace(b'Player 1 Input:', b'Player 7 Input:', 1)
        text, count = re.subn(rb'(?ms)^Player 7 Input:.*\Z', lambda _: block, text)
        assert count == 1
        if sys.argv[5:] == ['movepad']:
            block = block.replace(b'Player 7 Input:', b'Player 2 Input:', 1)
            for key in (b'Left', b'Down', b'Right', b'Up', b'R1', b'R2', b'R3', b'L1', b'L2', b'L3', *(
                    s + b' Stick ' + d for s in (b'Left', b'Right') for d in (b'Left', b'Down', b'Right', b'Up'))):
                block, count = re.subn(rb'(?m)^(    ' + key + rb'): .*?(\r?)$', rb'\1: ""\2', block)
                assert count == 1, key
            block, count = re.subn(rb'(?m)^( +Product ID): .*?(\r?)$', rb'\1: 981\2', block)
            assert count == 1
            text, count = re.subn(rb'(?ms)^Player 2 Input:.*?(?=^Player 3 Input:)', lambda _: block, text)
            assert count == 1
    if sys.argv[5:] == ['two']:
        pads.append(vg.VX360Gamepad())
        block, = PLAYER_ONE.findall(profile_for_user_index(template.read_bytes(), virtual_pad_user_index(pads[1])))
        block = block.replace(b'Player 1 Input:', b'Player 2 Input:', 1)
        text, count = re.subn(rb'(?ms)^Player 2 Input:.*?(?=^Player 3 Input:)', lambda _: block, text)
        assert count == 1

    def both(state):
        parts = state.split('/')
        for one, wanted in zip(pads, parts + ['n'] * (len(pads) - len(parts)), strict=True):
            hold(one, wanted)

    profile.write_bytes(text)
    began, done, notes = time.time(), 0, (output / 'p536-pad.log').open('w')
    live = Path(__file__).with_name('live.txt')

    def orders():
        return live.read_text().split('\n')[:-1] if live.exists() else []

    def play(sequence):
        for segment in sequence.split():
            state, seconds = segment.rsplit('@', 1)
            both(state)
            time.sleep(float(seconds))
        both('n')

    played = len(orders())
    live.with_suffix('.done').write_text(str(played))
    (output / 'p536-pad-ready').touch()
    try:
        lock = ROOT / 'claude/rpcs3.lock'
        mark, limit = lock.read_text() if lock.exists() else None, began + 1500
        while time.time() < limit:
            try:
                with open_shared_binary(log) as f:
                    text = f.read().replace(b'\0', b'').decode('utf-8', 'replace') if log.stat().st_mtime > began else ''
            except OSError:
                text = ''
            if not text and mark:      # the start itself may wait long for another project's emulator; without go.py's lock nobody starts any more
                limit = time.time() + 1500
                if not lock.exists() or lock.read_text() != mark:
                    break
            lines = re.findall(r'^.*\[P536\] PAD (\d+) ([^\r\n]+)\r?\n', text, re.M)
            for number, sequence in lines[done:]:
                play(sequence)
                done += 1
                print(f'{time.time() - began:.2f} {number} {sequence}', file=notes, flush=True)
            for sequence in orders()[played:]:
                play(sequence)
                played += 1
                live.with_suffix('.done').write_text(str(played))
                print(f'{time.time() - began:.2f} live {sequence}', file=notes, flush=True)
            if re.search(r'\[P536\] (DONE|FAIL)', text):
                break
            time.sleep(0.1)
    finally:
        both('n')
        profile.write_bytes(before)
        notes.close()


main()
