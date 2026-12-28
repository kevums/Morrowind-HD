"""Bounded external stick/menu chord; no game state or guest reads."""
BUTTONS = {'a','b','x','y','start','back','up','down','left','right','lb','rb','ls','rs'}


def validate_chord(command):
    assert command['kind'] == 'stick_button'
    assert set(command) <= {'sequence','kind','axes','button','lead_ms','duration_ms','note'}
    axes = command['axes']
    assert isinstance(axes, list) and len(axes) == 4
    assert all(type(x) is int and -32768 <= x <= 32767 for x in axes)
    assert any(axes) and command['button'] in BUTTONS
    lead, total = command['lead_ms'], command['duration_ms']
    assert type(lead) is int and type(total) is int
    assert 50 <= lead <= total-50 and total <= 3000


def apply_chord(pad, buttons, command, wait, stopped, now):
    validate_chord(command)
    events = []
    try:
        axes = command['axes']
        pad.left_joystick(x_value=axes[0], y_value=axes[1])
        pad.right_joystick(x_value=axes[2], y_value=axes[3])
        pad.update()
        events.append(dict(phase='stick', monotonic_seconds=now()))
        wait(command['lead_ms'])
        if not stopped():
            pad.press_button(button=buttons[command['button']])
            pad.update()
            events.append(dict(phase='button_with_stick', monotonic_seconds=now()))
            wait(command['duration_ms']-command['lead_ms'])
    finally:
        pad.reset()
        pad.update()
        events.append(dict(phase='neutral', monotonic_seconds=now()))
    return events
