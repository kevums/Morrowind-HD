"""Adapt the two observed English chargen tutorials to active PS3 pad bindings."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1383-controller-release-nativepack-v1/candidate-identity.json'
BASE_SHA = '11dcba764a4460911e4a062d897a704194c377b3a174c357254c5672ce2df912'
RELATIVE = 'apps/openmw/mwscript/interpretercontext.cpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transform(text):
    include = '#include "../mwbase/world.hpp"\n'
    assert text.count(include) == 1
    text = text.replace(include, include + '\n#if defined(__PSL1GHT__)\n#include "../mwinput/actions.hpp"\n#endif\n')
    start = '    void InterpreterContext::messageBox(std::string_view message, const std::vector<std::string>& buttons)\n    {\n'
    assert text.count(start) == 1
    adaptation = '''#if defined(__PSL1GHT__)
        std::string controllerMessage;
        MWBase::InputManager* input = MWBase::Environment::get().getInputManager();
        if (input && input->joystickLastUsed() && !mReference.isEmpty() && buttons.size() == 1)
        {
            // Only adapt the original English chargen prompts. A translated or
            // modded message, another script, and keyboard/mouse keep their text.
            const auto script = mReference.getClass().getScript(mReference);
            if (script == ESM::RefId::stringRefId("CharGenWalkNPC"))
            {
                const std::string movement = getActionBinding("#{sForward}") + " and "
                    + getActionBinding("#{sBack}") + " move forward and back. "
                    + getActionBinding("#{sLeft}") + " and " + getActionBinding("#{sRight}")
                    + " move side to side";
                if (message == movement + ", and the mouse looks around.")
                    controllerMessage = movement + ". Look around with "
                        + input->getActionControllerBindingName(MWInput::A_LookLeftRight) + " / "
                        + input->getActionControllerBindingName(MWInput::A_LookUpDown) + ".";
            }
            else if (script == ESM::RefId::stringRefId("CharGenClassNPC")
                && message == "Right Clicking allows you to use your menus. When you are done with them, "
                              "right click again to close them.")
            {
                const std::string binding = input->getActionControllerBindingName(MWInput::A_Inventory);
                controllerMessage = "Press " + binding + " to open your menus. Press "
                    + binding + " again to close them.";
            }
            if (!controllerMessage.empty())
                message = controllerMessage;
        }
#endif
'''
    return text.replace(start, start + adaptation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    assert digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    assert len(base['units']) == 43
    assert not any(u['target'].endswith('/interpretercontext.cpp.obj') for u in base['units'])
    original = SOURCE/RELATIVE
    assert str(original) not in base['engine_applied_copies']
    output = args.output.resolve()
    assert not output.exists()
    control = output/'control'/RELATIVE
    candidate = output/'candidate'/RELATIVE
    for path in (control,candidate): path.parent.mkdir(parents=True,exist_ok=True)
    control.write_bytes(original.read_bytes())
    candidate.write_bytes(transform(control.read_text()).encode())
    report = dict(work_package='WP-1386',baseline=str(BASE),baseline_sha256=BASE_SHA,
        relative=RELATIVE,original=str(original),original_sha256=digest(original),
        control=str(control),control_sha256=digest(control),candidate=str(candidate),candidate_sha256=digest(candidate),
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        native_built=False,runtime_tested=False,production_baseline_promoted=False)
    (output/'source-manifest.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1386_TUTORIAL_SOURCE_PREPARED files=1 native_built=0')


if __name__ == '__main__': main()
