"""Square, Triangle and Select of the Move wand in the scripts' windows (5.37). Three texts change:

runtime  Ps3OpenMwInputRuntime.cpp (link slot 133): hands out the buttons that it samples anyway, no GEM call is added
manager  inputmanagerimp.cpp (member 44): sends them on as pad buttons while a window of the scripts is open
windows  windowmanagerimp.cpp (member 56, claude/v537/windows/edits.py): says whether one is open

Before, a menu got only T, the Move button, Cross and Circle of the wand. The console may list the wand as a pad of its own,
then SDL delivers the three already and nothing is sent. Switch file: config/wand-buttons-original.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGIC = HERE / 'WandMenuButtons.hpp'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def runtime(text):
    line = "    MoveMenuSample liveMoveMenuSample() { return sMenuActive ? sMenuSample : MoveMenuSample{}; }\n"
    text = once(text, line, line + """    // Claude (5.37): all buttons that belong to that sample, for the windows of the scripts.
    static std::uint64_t sMenuControls = 0;
    std::uint64_t moveMenuControls() noexcept { return sMenuActive && sMenuSample.ready ? sMenuControls : 0; }
""")
    text = once(text, "                sMenuSample = menu;\n", "                sMenuSample = menu;\n                sMenuControls = 0;\n")
    return once(text, "            : MoveMenuSample {};\n        // Claude (v4.78): Nav Cross is Move Cross",
                "            : MoveMenuSample {};\n        sMenuControls = cameraFrame.controls;\n        // Claude (v4.78): Nav Cross is Move Cross")


def manager(text):
    logic = LOGIC.read_text(encoding='utf-8').replace('\r\n', '\n').replace('#pragma once\n\n', '')
    line = "    bool moveOffhandTriggerHeld() noexcept;\n}\n"
    text = once(text, line, line + "\n#include <io/pad.h>\n" + logic + """
extern "C" bool openmwPs3ScriptsPane() noexcept; // windowmanagerimp.cpp

namespace OpenMWPS3::Input
{
    std::uint64_t moveMenuControls() noexcept; // Ps3OpenMwInputRuntime.cpp
    namespace
    {
        unsigned wandMenuControls(std::uint64_t controls) noexcept
        {
            using C = PhysicalControl;
            const auto down = [controls](C one, C two) { return (controls & (controlBit(one) | controlBit(two))) != 0; };
            return (down(C::MovePrimarySquare, C::MoveSecondarySquare) ? WandMenuButtons::Square : 0U)
                | (down(C::MovePrimaryTriangle, C::MoveSecondaryTriangle) ? WandMenuButtons::Triangle : 0U)
                | (down(C::MovePrimarySelect, C::MoveSecondarySelect) ? WandMenuButtons::Select : 0U);
        }

        // The system lists the wand as a pad and SDL has opened it: the same press comes that way too.
        bool wandIsPad() noexcept
        {
            padInfo pads {};
            if (ioPadGetInfo(&pads) != PAD_OK)
                return false;
            for (int i = 0, count = SDL_NumJoysticks(); i < count; ++i)
            {
                const int port = SDL_JoystickGetDevicePlayerIndex(i);
                if (port >= 0 && port < MAX_PORT_NUM && pads.vendor_id[port] == 0x054c
                    && (pads.product_id[port] == 0x03d5 || pads.product_id[port] == 0x0c5e)
                    && SDL_GameControllerFromInstanceID(SDL_JoystickGetDeviceInstanceID(i)) != nullptr)
                    return true;
            }
            return false;
        }

        bool wandButtonsOff() noexcept
        {
            static const bool off = [] {
                std::FILE* const file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/wand-buttons-original", "rb");
                if (file != nullptr)
                    std::fclose(file);
                return file != nullptr;
            }();
            return off;
        }
    }
}
""")
    line = """            if (edges.cancelPress) mControllerManager->buttonPressed(-1, button);
            else mControllerManager->buttonReleased(-1, button);
        }
"""
    return once(text, line, line + """        // Claude (5.37): the scripts' windows name Square, Triangle and Select in their hints. They go on as Circle does.
        {
            using Wand = OpenMWPS3::Input::WandMenuButtons;
            static Wand wand;
            static unsigned elsewhere = 0; // held, and SDL has them
            const bool scripts = moveMenuActive && pointer.ready && openmwPs3ScriptsPane();
            const auto changes = wand.update(
                scripts ? OpenMWPS3::Input::wandMenuControls(OpenMWPS3::Input::moveMenuControls()) : 0U, scripts);
            if (changes.press)
            {
                const bool pad = OpenMWPS3::Input::wandIsPad(), off = OpenMWPS3::Input::wandButtonsOff();
                if (pad || off)
                    elsewhere |= changes.press;
                OpenMWPS3::Diagnostics::hardwareLog("wand_menu_button", "buttons=%u pad=%u off=%u", changes.press, unsigned(pad), unsigned(off));
            }
            constexpr std::pair<unsigned, SDL_GameControllerButton> list[] = { { Wand::Square, SDL_CONTROLLER_BUTTON_X },
                { Wand::Triangle, SDL_CONTROLLER_BUTTON_Y }, { Wand::Select, SDL_CONTROLLER_BUTTON_BACK } };
            for (const auto& [bit, code] : list)
            {
                if (!((changes.press | changes.release) & bit))
                    continue;
                const bool press = (changes.press & bit) != 0;
                if (!(elsewhere & bit))
                {
                    SDL_ControllerButtonEvent button{};
                    button.which = -1; // of no SDL device: the filter for its copies lets it pass
                    button.button = code;
                    button.state = press ? SDL_PRESSED : SDL_RELEASED;
                    if (press) mControllerManager->buttonPressed(-1, button);
                    else mControllerManager->buttonReleased(-1, button);
                }
                if (!press)
                    elsewhere &= ~bit;
            }
        }
""")
