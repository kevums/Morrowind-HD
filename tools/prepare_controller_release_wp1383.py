#!/usr/bin/env python3
"""Stage stick-state release on consumed PS3 controller events over WP1379."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1379-main-scene-nativepack-v1/candidate-identity.json'
BASE_SHA = '9b2b628da7ca52e11fd41d7a35257635d0220620d3b8d19b439912d15c7774fb'
RELATIVE = 'apps/openmw/mwinput/controllermanager.cpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transform(text):
    start = text.index('    void ControllerManager::axisMoved(')
    end = text.index('    void ControllerManager::controllerAdded(', start)
    body = text[start:end]
    old = '''        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())
            return;'''
    new = '''#if defined(__PSL1GHT__)
        // A modal can consume the release after a stick moved in the world.
        // Clear its stored binding even though the event belongs to the GUI.
        const auto releaseConsumedStick = [&] {
            if (arg.axis >= SDL_CONTROLLER_AXIS_LEFTX && arg.axis <= SDL_CONTROLLER_AXIS_RIGHTY)
            {
                SDL_ControllerAxisEvent released = arg;
                released.value = 0;
                mBindingsManager->controllerAxisMoved(deviceID, released);
            }
        };
#endif
        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())
        {
#if defined(__PSL1GHT__)
            releaseConsumedStick();
#endif
            return;
        }'''
    assert body.count(old) == 1
    body = body.replace(old, new)
    old = '''            if (gamepadToGuiControl(arg))
                return;'''
    new = '''            if (gamepadToGuiControl(arg))
            {
#if defined(__PSL1GHT__)
                releaseConsumedStick();
#endif
                return;
            }'''
    assert body.count(old) == 1
    return text[:start] + body.replace(old, new) + text[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    assert not any(u['target'].endswith('/controllermanager.cpp.obj') for u in base['units'])
    original = SOURCE/RELATIVE
    assert str(original) not in base['engine_applied_copies']
    output = args.output.resolve()
    assert not output.exists()
    control = output/'control'/RELATIVE
    candidate = output/'candidate'/RELATIVE
    for path in (control, candidate): path.parent.mkdir(parents=True, exist_ok=True)
    control.write_bytes(original.read_bytes())
    candidate.write_bytes(transform(control.read_text()).encode())
    report = dict(work_package='WP-1383', baseline=str(BASE), baseline_sha256=BASE_SHA,
        relative=RELATIVE, original=str(original), original_sha256=digest(original),
        control=str(control), control_sha256=digest(control), candidate=str(candidate),
        candidate_sha256=digest(candidate), preparer=str(Path(__file__).resolve()),
        preparer_sha256=digest(__file__), native_control_reproduced=False,
        native_built=False, runtime_tested=False, production_baseline_promoted=False)
    (output/'source-manifest.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1383_SOURCE_PREPARED files=1 gamepad_sticks=4 native_built=0')


if __name__ == '__main__': main()
