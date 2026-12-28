"""The left stick's pointer in every window of the game (5.37). Two texts change:

controller  controllermanager.cpp (member 42): brings the pointer up, keeps it after a click, hides one that is left over
manager     inputmanagerimp.cpp (member 44): lets a DualShock 3 beside a Move wand have the pointer until the wand moves; the pointer
            while a question waits in a loop of its own ("this save was made with other files", asked while it loads)

Before, eleven windows took no pointer from a pad (message boxes, resting, travel, training, spells, repair, level up, persuasion,
confirmations, assigning a quick key, two of the class boxes), and everywhere the pointer vanished with each click, so that a
second Cross at the same place meant the highlighted entry. The title and pause menu have had a pointer of their own since 3.96.
Switch file: config/pad-pointer-original.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = HERE / 'PadPointer.hpp'
NOTE = "The left stick's pointer in every window of the game; it stays after a click"


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def controller(text):
    line = "#include <platform/ps3/input/MainMenuPointer.hpp>\n"
    text = once(text, line, line + "#include <platform/ps3/input/PadPointer.hpp>\n")
    line = "    bool moveMenuPointerReady() noexcept;\n}\n"
    text = once(text, line, line + """namespace OpenMWPS3::Input
{
    PadPointer& padPointer() noexcept
    {
        static PadPointer pointer;
        return pointer;
    }
}
extern "C" bool openmwPs3ScriptsPane() noexcept; // windowmanagerimp.cpp: the windows on the screen are the scripts'
""")
    line = "    namespace { OpenMWPS3::Input::MenuStickDevice menuStick; }\n"
    text = once(text, line, line + """    namespace
    {
        // Claude (5.37): PadPointer.hpp. The file config/pad-pointer-original brings back the pointer as it was in 5.36.
        bool padPointerOff()
        {
            static const bool off = [] {
                std::FILE* file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/pad-pointer-original", "rb");
                if (file) std::fclose(file);
                return file != nullptr;
            }();
            return off;
        }

        bool padMoveLayout()
        {
            const auto& binding = OpenMWPS3::Input::gameplayConfigurationStorage();
            return binding.ready && binding.configuration.profile != OpenMWPS3::Input::InputProfile::DualShock3;
        }

        // With a Move layout the wand points and the Navigation controller's stick does not. A DualShock 3 beside them does.
        bool padPointerStick(SDL_JoystickID which)
        {
            if (!padMoveLayout())
                return true;
            static SDL_JoystickID known = -1;
            static bool pad = false;
            if (which == known)
                return pad;
            SDL_Joystick* const joystick = SDL_JoystickFromInstanceID(which);
            const int port = joystick ? SDL_JoystickGetPlayerIndex(joystick) : -1;
            padInfo pads{};
            if (port < 0 || port >= MAX_PORT_NUM || ioPadGetInfo(&pads) != PAD_OK || !pads.status[port])
                return false;
            const unsigned product = pads.vendor_id[port] == 0x054c ? pads.product_id[port] : 0;
            known = which;
            pad = product != 0x042f && product != 0x03d5 && product != 0x0c5e;
            return pad;
        }

        // The window that gets the pad's events. The title and pause menu keep their own pointer.
        MWGui::WindowBase* padPointerWindow(MWBase::WindowManager* manager)
        {
            if (!Settings::gui().mControllerMenus || !manager->isGuiMode())
                return nullptr;
            auto* const top = manager->getActiveControllerWindow();
            return top && top->isVisible() && !OpenMWPS3::Input::mainMenuPointer().active(top) ? top : nullptr;
        }

        // What is open, for a pointer that stays after a click: null in the world, one value for all windows of the scripts.
        const void* padPointerPlace(MWBase::WindowManager* manager)
        {
            static const char scripts = 0;
            if (!manager->isGuiMode())
                return nullptr;
            return openmwPs3ScriptsPane() ? static_cast<const void*>(&scripts) : manager->getActiveControllerWindow();
        }
    }

    // Claude (5.37): a question that waits for its answer in a loop of its own, while a save is loading for example. The controller
    // manager has no frame there, so the stick moved nothing. InputManager::update calls this instead.
    void padPointerWaits(MouseManager& mouse, float dt)
    {
        const auto manager = MWBase::Environment::get().getWindowManager();
        auto& pad = OpenMWPS3::Input::padPointer();
        if (padPointerOff() || !Settings::gui().mControllerMenus || !Settings::input().mEnableController || (!pad.taken && padMoveLayout()))
            return;
        if (pad.left(padPointerPlace(manager)))
            manager->setCursorActive(false);
        auto* const top = padPointerWindow(manager);
        if (!top)
            return;
        if (manager->getCursorVisible() && pad.leftOver(top, top->isGamepadCursorAllowed()))
            manager->setCursorActive(false);
        if (!pad.on(top))
            return;
        const auto part = [](int raw) {
            const float value = raw / 32767.f;
            return std::abs(value) < Settings::input().mJoystickDeadZone ? 0.f : value;
        };
        const float x = part(pad.x), y = part(pad.y);
        if (x == 0.f && y == 0.f)
            return;
        const float move = std::min(dt, .1f) * 1500.f / manager->getScalingFactor() * Settings::input().mGamepadCursorSpeed;
        mouse.injectMouseMove(x * move, y * move, 0);
        mouse.warpMouse();
        manager->setCursorActive(true);
    }
""")
    # once a frame
    line = "        auto& pointer = OpenMWPS3::Input::mainMenuPointer();\n        const bool cursorWindow ="
    text = once(text, line, """        auto& pad = OpenMWPS3::Input::padPointer();
        if (!padPointerOff() && Settings::gui().mControllerMenus && Settings::input().mEnableController
            && (pad.taken || !padMoveLayout()))
        {
            if (pad.left(padPointerPlace(manager)))
                manager->setCursorActive(false);
            if (mGuiCursorEnabled && manager->getCursorVisible())
            {
                auto* const top = padPointerWindow(manager);
                if (pad.leftOver(top, !top || top->isGamepadCursorAllowed()))
                {
                    manager->setCursorActive(false);
                    mGamepadGuiCursorEnabled = false;
                    mJoystickLastUsed = true;
                }
            }
            if (mGuiCursorEnabled && pad.resume(mGamepadGuiCursorEnabled))
            {
                SDL_ControllerAxisEvent again{};
                again.type = SDL_CONTROLLERAXISMOTION;
                again.which = pad.device;
                again.axis = SDL_CONTROLLER_AXIS_LEFTX;
                again.value = static_cast<Sint16>(pad.x);
                mBindingsManager->controllerAxisMoved(pad.deviceID, again);
                again.axis = SDL_CONTROLLER_AXIS_LEFTY;
                again.value = static_cast<Sint16>(pad.y);
                mBindingsManager->controllerAxisMoved(pad.deviceID, again);
            }
        }
""" + line)
    # the title and pause menu: a pointer that went out of sight there or in a box over it no longer has Cross
    line = "            pointer.observeMouse(before.left, before.top);\n"
    text = once(text, line, line + """            if (!padPointerOff() && !manager->getCursorVisible() && (pointer.owner == OpenMWPS3::Input::MenuPointerOwner::Pad
                    || pointer.owner == OpenMWPS3::Input::MenuPointerOwner::Mouse))
                pointer.usedFocus();
""")
    # a click
    line = "                    bool mousePressSuccess = mMouseManager->injectMouseButtonPress(SDL_BUTTON_LEFT);\n"
    text = once(text, line, """#ifdef __PSL1GHT__
                    // Beside a wand: the scripts' windows tell its T from Cross, and this is a Cross.
                    if (padMoveLayout() && !padPointerOff())
                        OpenMWPS3::Input::movePointerCross = true;
                    OpenMWPS3::Input::padPointer().waitingClick
                        = MWBase::Environment::get().getInputManager()->controlsDisabled() && !padPointerOff();
#endif
""" + line)
    line = """        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())
            return;

#ifdef __PSL1GHT__
        if (arg.button == SDL_CONTROLLER_BUTTON_A && OpenMWPS3::Input::mainMenuPointer().padCrossHeld)
"""
    text = once(text, line, """#ifdef __PSL1GHT__
        if (arg.button == SDL_CONTROLLER_BUTTON_A && !padPointerOff())
        {
            // Let go while a question waits in a loop of its own (padPointerWaits): the menu that asked must not wait for it any more,
            // and a click at the pointer ends here.
            if (MWBase::Environment::get().getInputManager()->controlsDisabled())
                OpenMWPS3::Input::mainMenuPointer().padCrossHeld = false;
            if (OpenMWPS3::Input::padPointer().waitingClick)
            {
                OpenMWPS3::Input::padPointer().waitingClick = false;
                mGamepadMousePressed = false;
                mMouseManager->injectMouseButtonRelease(SDL_BUTTON_LEFT);
                return;
            }
        }
#endif
""" + line)
    text = once(text, "            if (mGamepadGuiCursorEnabled && (!Settings::gui().mControllerMenus || mGamepadMousePressed))\n",
                """#ifdef __PSL1GHT__
            // What was pressed at the pointer is let go there too, whatever has become of the pointer meanwhile.
            const bool clicking = mGamepadGuiCursorEnabled || (mGamepadMousePressed && !padPointerOff());
#else
            const bool clicking = mGamepadGuiCursorEnabled;
#endif
            if (clicking && (!Settings::gui().mControllerMenus || mGamepadMousePressed))
""")
    # the stick
    line = "        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())\n        {\n#if defined(__PSL1GHT__)\n            releaseConsumedStick();\n"
    text = once(text, line, """#ifdef __PSL1GHT__
        if ((arg.axis == SDL_CONTROLLER_AXIS_LEFTX || arg.axis == SDL_CONTROLLER_AXIS_LEFTY) && !padPointerOff()
            && padPointerStick(arg.which))
        {
            const auto windows = MWBase::Environment::get().getWindowManager();
            auto& pad = OpenMWPS3::Input::padPointer();
            pad.deviceID = deviceID;
            pad.axis(padPointerWindow(windows), arg.which, arg.axis == SDL_CONTROLLER_AXIS_LEFTY, arg.value);
            if (windows->isGuiMode() && pad.pushed())
                pad.taken = true;
        }
#endif
""" + line)
    text = once(text, """                // Update cursor state
                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();
""", """                // Update cursor state
                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();
#ifdef __PSL1GHT__
                if (OpenMWPS3::Input::padPointer().on(topWin))
                    mGamepadGuiCursorEnabled = true;
#endif
""")
    # the buttons
    text = once(text, """                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();

                // Fall through to mouse click
                if (mGamepadGuiCursorEnabled && treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A)
                    return false;
""", """                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();
#ifdef __PSL1GHT__
                if (arg.button >= SDL_CONTROLLER_BUTTON_DPAD_UP && arg.button <= SDL_CONTROLLER_BUTTON_DPAD_RIGHT)
                    OpenMWPS3::Input::padPointer().off();
                if (OpenMWPS3::Input::padPointer().on(topWin))
                    mGamepadGuiCursorEnabled = true;
#endif

                // Fall through to mouse click
                if (mGamepadGuiCursorEnabled && treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A)
                {
#ifdef __PSL1GHT__
                    // It vanished with every click, and the next Cross at the same place meant the highlighted entry.
                    if (!padPointerOff())
                    {
                        winMgr->setCursorActive(true);
                        OpenMWPS3::Input::padPointer().keep(padPointerPlace(winMgr));
                    }
#endif
                    return false;
                }
""")
    text = once(text, """                if (topWin->onControllerButtonEvent(arg))
                    return true;
            }
        }

        // Presumption of GUI mode""", """                if (topWin->onControllerButtonEvent(arg))
                    return true;
            }
#ifdef __PSL1GHT__
            // In the scripts' windows Cross goes on clicking at the pointer after any other button: it must not be out of sight.
            // Their own scripts put it away when the D-pad is used.
            else if (treatAsMouse && mGamepadGuiCursorEnabled && !padPointerOff() && openmwPs3ScriptsPane()
                && (arg.button < SDL_CONTROLLER_BUTTON_DPAD_UP || arg.button > SDL_CONTROLLER_BUTTON_DPAD_RIGHT))
            {
                winMgr->setCursorActive(true);
                OpenMWPS3::Input::padPointer().keep(padPointerPlace(winMgr));
            }
#endif
        }

        // Presumption of GUI mode""")
    return text


def manager(text):
    """After claude/v537/input/edits.py."""
    line = "#include <platform/ps3/input/MainMenuPointer.hpp>\n"
    if text.count(line) == 1:
        text = text.replace(line, line + "#include <platform/ps3/input/PadPointer.hpp>\n")
    else:
        text = once(text, 'extern "C" bool openmwPs3ScriptsPane() noexcept; // windowmanagerimp.cpp\n',
                    'extern "C" bool openmwPs3ScriptsPane() noexcept; // windowmanagerimp.cpp\n#include <platform/ps3/input/PadPointer.hpp>\n')
    text = once(text, """            OpenMWPS3::Input::readMoveFreeLook(rates, seconds, false, 0.0F);
#endif
            mMouseManager->updateCursorMode();
            return;
""", """            OpenMWPS3::Input::readMoveFreeLook(rates, seconds, false, 0.0F);
#endif
            mMouseManager->updateCursorMode();
#if defined(OPENMW_PS3_NATIVE_GAMEPLAY_INPUT)
            // A question that waits for its answer in a loop of its own (the loading screen itself takes no input).
            if (!disableEvents)
                padPointerWaits(*mMouseManager, dt);
#endif
            return;
""")
    text = once(text, "    void InputManager::update(float dt, bool disableControls, bool disableEvents)\n",
                "    void padPointerWaits(MouseManager& mouse, float dt); // controllermanager.cpp\n\n"
                "    void InputManager::update(float dt, bool disableControls, bool disableEvents)\n")
    return once(text, "        const bool moveCursor = !mainMenu || menu.wand(pointer.ready, pointer.x, pointer.y, edges.press);\n",
                """        // Claude (5.37): a DualShock 3 beside the wand may have the pointer in the other windows, until the wand is moved.
        const bool moveCursor = mainMenu ? menu.wand(pointer.ready, pointer.x, pointer.y, edges.press)
            : OpenMWPS3::Input::padPointer().wand(pointer.ready, pointer.x, pointer.y, edges.press || edges.cancelPress);
""")
