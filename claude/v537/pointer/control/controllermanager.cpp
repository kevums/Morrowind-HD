#include <platform/ps3/real/Lifecycle.hpp>
#include "controllermanager.hpp"
#ifdef __PSL1GHT__
#include <platform/ps3/input/MainMenuPointer.hpp>
#include <platform/ps3/input/InventoryPointer.hpp>
#include <platform/ps3/input/MenuStickDevice.hpp>
#include <platform/ps3/input/NavGameplayTrigger.hpp>
#include <platform/ps3/input/MoveGameplayRemap.hpp>
#include <platform/ps3/audio/ClaudeMicrophoneService.hpp>
#include <platform/ps3/real/SpeakButtons.hpp>
namespace OpenMWPS3::Input
{
    // Claude (v4.78): Move input runtime (Nav Cross at the wand's pointer in the inventory windows).
    void setNavPointerWindow(bool window) noexcept;
    bool moveMenuPointerReady() noexcept;
}
#endif

#include <MyGUI_Button.h>
#include <MyGUI_InputManager.h>

#include <SDL.h>

#include <components/debug/debuglog.hpp>
#include <components/esm/refid.hpp>
#include <components/files/conversion.hpp>
#include <components/sdlutil/sdlmappings.hpp>
#include <components/settings/values.hpp>

#include "../mwbase/environment.hpp"
#include "../mwbase/inputmanager.hpp"
#include "../mwbase/luamanager.hpp"
#include "../mwbase/statemanager.hpp"
#include "../mwbase/windowmanager.hpp"
#include "../mwgui/windowbase.hpp"

#include "actions.hpp"
#include "bindingsmanager.hpp"
#include "mousemanager.hpp"

namespace MWInput
{
#ifdef __PSL1GHT__
    namespace { OpenMWPS3::Input::MenuStickDevice menuStick; }
#endif
    ControllerManager::ControllerManager(BindingsManager* bindingsManager, MouseManager* mouseManager,
        const std::filesystem::path& userControllerBindingsFile, const std::filesystem::path& controllerBindingsFile)
        : mBindingsManager(bindingsManager)
        , mMouseManager(mouseManager)
        , mGyroAvailable(false)
        , mGamepadGuiCursorEnabled(true)
        , mGuiCursorEnabled(true)
        , mJoystickLastUsed(false)
        , mGamepadMousePressed(false)
        , mLeftTriggerGuiPressed(false)
        , mRightTriggerGuiPressed(false)
    {
        if (!controllerBindingsFile.empty())
        {
            const int result
                = SDL_GameControllerAddMappingsFromFile(Files::pathToUnicodeString(controllerBindingsFile).c_str());
            if (result < 0)
                Log(Debug::Error) << "Failed to add game controller mappings from file \"" << controllerBindingsFile
                                  << "\": " << SDL_GetError();
        }

        if (!userControllerBindingsFile.empty())
        {
            const int result
                = SDL_GameControllerAddMappingsFromFile(Files::pathToUnicodeString(userControllerBindingsFile).c_str());
            if (result < 0)
                Log(Debug::Error) << "Failed to add game controller mappings from user file \""
                                  << userControllerBindingsFile << "\": " << SDL_GetError();
        }

        // Open all presently connected sticks
        const int numSticks = SDL_NumJoysticks();
        if (numSticks < 0)
            Log(Debug::Error) << "Failed to get number of joysticks: " << SDL_GetError();

        for (int i = 0; i < numSticks; i++)
        {
            if (SDL_IsGameController(i))
            {
                SDL_ControllerDeviceEvent evt;
                evt.which = i;
                static const int fakeDeviceID = 1;
                ControllerManager::controllerAdded(fakeDeviceID, evt);
                if (const char* name = SDL_GameControllerNameForIndex(i))
                    Log(Debug::Info) << "Detected game controller: " << name;
                else
                    Log(Debug::Warning) << "Detected game controller without a name: " << SDL_GetError();
            }
            else
            {
                if (const char* name = SDL_JoystickNameForIndex(i))
                    Log(Debug::Info) << "Detected unusable controller: " << name;
                else
                    Log(Debug::Warning) << "Detected unusable controller without a name: " << SDL_GetError();
            }
        }

        mBindingsManager->setJoystickDeadZone(Settings::input().mJoystickDeadZone);
    }

    void ControllerManager::update(float dt)
    {
#ifdef __PSL1GHT__
        // Claude: start the microphone service once Options or a talk mode wants it.
        OpenMWPS3::Real::pollCompanion();
        OpenMWPS3::Real::updateLifecycle(dt);
        OpenMWPS3::Audio::Mic::Service::serviceFrame();
        // Claude: emulator probe for Options > Audio > Microphone (marker USRDIR/config/claude-mic-page-probe).
        if (OpenMWPS3::Audio::Mic::Service::pageProbeDue(dt, !MWBase::Environment::get().getWindowManager()->isGuiMode()
                && MWBase::Environment::get().getStateManager()->getState() == MWBase::StateManager::State_Running))
        {
            auto windows = MWBase::Environment::get().getWindowManager();
            windows->pushGuiMode(MWGui::GM_MainMenu);
            if (!windows->isSettingsWindowVisible())
                windows->toggleSettingsWindow();
        }
        auto manager = MWBase::Environment::get().getWindowManager();
        {
            // Claude (v4.78): inventory windows take Nav Cross as a click at the wand's pointer.
            bool navPointer = false;
            if (manager->isGuiMode())
            {
                const auto mode = manager->getMode();
                navPointer = mode == MWGui::GM_Inventory || mode == MWGui::GM_Container || mode == MWGui::GM_Barter
                    || mode == MWGui::GM_Companion;
            }
            OpenMWPS3::Input::setNavPointerWindow(navPointer);
        }
        auto& pointer = OpenMWPS3::Input::mainMenuPointer();
        const bool cursorWindow = mGuiCursorEnabled && Settings::input().mEnableController && pointer.window
            && pointer.active(manager->getActiveControllerWindow());
        menuStick.select(cursorWindow ? pointer.window : nullptr);
        if (cursorWindow)
        {
            float dx = 0, dy = 0;
            auto& gui = MyGUI::InputManager::getInstance();
            const auto before = gui.getMousePosition();
            pointer.observeMouse(before.left, before.top);
            float x=0, y=0;
            const bool moved = menuStick.sample(Settings::input().mJoystickDeadZone,x,y)
                && pointer.stick(x,y,dt,Settings::input().mJoystickDeadZone,
                Settings::input().mGamepadCursorSpeed, manager->getScalingFactor(), dx, dy);
            if (moved)
            {
                mMouseManager->injectMouseMove(dx, dy, 0);
                mMouseManager->warpMouse();
                manager->setCursorActive(true);
                manager->setCursorVisible(true);
                const auto after = gui.getMousePosition();
                pointer.remember(after.left, after.top);
            }
            if (pointer.owner == OpenMWPS3::Input::MenuPointerOwner::Pad)
                OpenMWPS3::Input::observePadMenuHover(pointer.lastX, pointer.lastY, gui.getMouseFocusWidget(), moved);
        }
        else
#endif
        if (mGuiCursorEnabled && !(mJoystickLastUsed && !mGamepadGuiCursorEnabled))
        {
            float xAxis = mBindingsManager->getActionValue(A_MoveLeftRight) * 2.0f - 1.0f;
            float yAxis = mBindingsManager->getActionValue(A_MoveForwardBackward) * 2.0f - 1.0f;
            float zAxis = mBindingsManager->getActionValue(A_LookUpDown) * 2.0f - 1.0f;

            xAxis *= (1.5f - mBindingsManager->getActionValue(A_Use));
            yAxis *= (1.5f - mBindingsManager->getActionValue(A_Use));

            // We keep track of our own mouse position, so that moving the mouse while in
            // game mode does not move the position of the GUI cursor
            float uiScale = MWBase::Environment::get().getWindowManager()->getScalingFactor();
            const float gamepadCursorSpeed = Settings::input().mGamepadCursorSpeed;
            const float xMove = xAxis * dt * 1500.0f / uiScale * gamepadCursorSpeed;
            const float yMove = yAxis * dt * 1500.0f / uiScale * gamepadCursorSpeed;

            float mouseWheelMove = -zAxis * dt * 1500.0f;
            if (xMove != 0 || yMove != 0 || mouseWheelMove != 0)
            {
                mMouseManager->injectMouseMove(xMove, yMove, mouseWheelMove);
                mMouseManager->warpMouse();
                MWBase::Environment::get().getWindowManager()->setCursorActive(true);
            }
        }

        if (!MWBase::Environment::get().getWindowManager()->isGuiMode()
            && MWBase::Environment::get().getStateManager()->getState() == MWBase::StateManager::State_Running
            && MWBase::Environment::get().getInputManager()->getControlSwitch("playercontrols"))
        {
            float xAxis = mBindingsManager->getActionValue(A_MoveLeftRight);
            float yAxis = mBindingsManager->getActionValue(A_MoveForwardBackward);
            if (xAxis != 0.5 || yAxis != 0.5)
            {
                mJoystickLastUsed = true;
                MWBase::Environment::get().getInputManager()->resetIdleTime();
            }
        }
    }

#ifdef __PSL1GHT__
    namespace
    {
        // SDL also exposes the controllers already sampled by the native Move runtime.
        OpenMWPS3::Input::NavGameplayTrigger navButtons;
        bool nativeButtonOwned(const SDL_ControllerButtonEvent& event, bool press)
        {
            using namespace OpenMWPS3::Input;
            const auto& binding = gameplayConfigurationStorage();
            const auto profile = binding.configuration.profile;
            const bool moveGameplay = press && binding.ready
                && (profile == InputProfile::MoveNavigation || profile == InputProfile::DualMove)
                && !MWBase::Environment::get().getWindowManager()->isGuiMode();
            const bool factoryNav = moveGameplay && profile == InputProfile::MoveNavigation
                && !moveGameplayLegacyLayout(profile);
            auto assigned = moveGameplay && profile == InputProfile::MoveNavigation
                ? moveAssignableActionButtons(profile) : 0;
            // Claude (v4.78): while Nav Cross clicks at the wand's pointer (inventory windows), its SDL copy and the
            // paired release stay out of the menu.
            if (press && event.button == SDL_CONTROLLER_BUTTON_A && binding.ready
                && profile == InputProfile::MoveNavigation
                && MWBase::Environment::get().getWindowManager()->isGuiMode() && moveMenuPointerReady())
                assigned |= controlBit(PhysicalControl::NavCross);
            // The native sampler applies the saved permutation for both Move layouts.
            // The GEM pointer already emits the wand's confirm/cancel in the UI.
            // Consume SDL copies from that device, including the paired release.
            const bool pointerButton = event.button == SDL_CONTROLLER_BUTTON_A || event.button == SDL_CONTROLLER_BUTTON_B;
            const bool moveGui = press && pointerButton && binding.ready && profile != InputProfile::DualShock3
                && MWBase::Environment::get().getWindowManager()->isGuiMode();
            return navButtons.gameplayButton(event, press, factoryNav, moveGameplay || moveGui, assigned);
        }

        // Claude (v4.76): the talk buttons of Options > Audio > Microphone (SpeakButtons.hpp). On the DualShock 3,
        // Player speak talks during gameplay, NPC speak in a PSReal conversation and on the Microphone page, both only
        // in Push to talk / Toggle mode; anywhere else the button keeps its stock role. L2 / R2 are SDL axes and use the
        // ids PadL2 / PadR2. The Move layouts are sampled natively (Ps3OpenMwInputRuntime): here only the Navigation's
        // SDL copies of their NPC speak and capture buttons are kept away from the menus.
        OpenMWPS3::Real::MicPadOwnership micPad;
        bool micTalkScreen(MWBase::WindowManager* wm)
        {
            return OpenMWPS3::Audio::Mic::shared.testActive.load()
                || (wm->isGuiMode() && OpenMWPS3::Real::Voice::state.session.load() && wm->getMode() == MWGui::GM_Dialogue);
        }
        bool navTalkCopy(SDL_JoystickID which, int id, OpenMWPS3::Input::InputProfile profile, MWBase::WindowManager* wm)
        {
            namespace Speak = OpenMWPS3::Real::Speak;
            using B = OpenMWPS3::Input::PhysicalControl;
            if (profile != OpenMWPS3::Input::InputProfile::MoveNavigation || !wm->isGuiMode()
                || navButtons.motionController(which))
                return false;
            const B button = id == SDL_CONTROLLER_BUTTON_LEFTSHOULDER ? B::NavL1
                : id == SDL_CONTROLLER_BUTTON_LEFTSTICK ? B::NavL3 : id == Speak::PadL2 ? B::NavL2 : B::Count;
            if (button == B::Count)
                return false;
            // The page may have saved the native capture before this copy arrives.
            if (OpenMWPS3::Audio::Mic::shared.testActive.load()
                && (Speak::waiting.load() >= 0 || Speak::captured.load() >= 0
                    || SDL_GetTicks() - Speak::settledTicks.load() < 500))
                return true;
            bool found = false;
            const auto talk = Speak::moveButton(profile, Speak::Role::Npc, found);
            return found && talk == button && micTalkScreen(wm);
        }
        // A press of an SDL button or trigger: true when the microphone takes it (and its release).
        bool micPress(SDL_JoystickID which, int id)
        {
            namespace Mic = OpenMWPS3::Audio::Mic;
            namespace Speak = OpenMWPS3::Real::Speak;
            const auto profile = OpenMWPS3::Input::gameplayConfigurationStorage().configuration.profile;
            const auto wm = MWBase::Environment::get().getWindowManager();
            const bool menu = wm->isGuiMode();
            bool talk = false;
            if (profile != OpenMWPS3::Input::InputProfile::DualShock3)
            {
                if (!navTalkCopy(which, id, profile, wm))
                    return false;
            }
            else if (menu && Mic::shared.testActive.load() && Speak::waiting.load() >= 0)
            {
                if (id < 0 || id > 0xff || !Speak::offerPad(std::uint8_t(id)))
                    return false; // Circle reaches the page and cancels
            }
            else
            {
                const auto button = Speak::padButton(menu ? Speak::Role::Npc : Speak::Role::Player);
                if (button == Speak::PadNone || id != int(button) || !Speak::buttonMode() || (menu && !micTalkScreen(wm)))
                    return false;
                talk = true;
            }
            micPad.press(which, id);
            if (talk)
                Mic::setTalkPad(true);
            return true;
        }
        bool micButtonOwned(const SDL_ControllerButtonEvent& event, bool press)
        {
            if (!press)
            {
                if (!micPad.matches(event.which, event.button))
                    return false;
                micPad.remove(event.which);
                OpenMWPS3::Audio::Mic::setTalkPad(false);
                return true;
            }
            if (micPad.held())
                return micPad.matches(event.which, event.button);
            return micPress(event.which, event.button);
        }
        // L2 / R2: a press is the rising edge past the menus' trigger threshold, a release the fall below theirs.
        bool micTriggerOwned(const SDL_ControllerAxisEvent& arg)
        {
            namespace Speak = OpenMWPS3::Real::Speak;
            if (arg.axis != SDL_CONTROLLER_AXIS_TRIGGERLEFT && arg.axis != SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
                return false;
            const int id = arg.axis == SDL_CONTROLLER_AXIS_TRIGGERLEFT ? Speak::PadL2 : Speak::PadR2;
            const int pressAt = Settings::gui().mControllerTriggerPressThreshold;
            const int rawRelease = Settings::gui().mControllerTriggerReleaseThreshold;
            const int releaseAt = std::clamp(rawRelease, 0, pressAt - 1);
            static SDL_JoystickID down[2] = { -1, -1 };
            auto& held = down[id - Speak::PadL2];
            const bool wasDown = held == arg.which;
            if (arg.value >= pressAt)
                held = arg.which;
            else if (arg.value <= releaseAt && wasDown)
                held = -1;
            if (micPad.matches(arg.which, id))
            {
                if (arg.value <= releaseAt)
                {
                    micPad.remove(arg.which);
                    OpenMWPS3::Audio::Mic::setTalkPad(false);
                }
                return true;
            }
            if (micPad.held() || wasDown || arg.value < pressAt)
                return false;
            return micPress(arg.which, id);
        }
    }
#endif

    void ControllerManager::buttonPressed(int deviceID, const SDL_ControllerButtonEvent& arg)
    {
#ifdef __PSL1GHT__
        if (!mBindingsManager->isDetectingBindingState() && (micButtonOwned(arg, true) || nativeButtonOwned(arg, true)))
            return;
#endif
        if (!Settings::input().mEnableController || mBindingsManager->isDetectingBindingState())
            return;

        MWBase::Environment::get().getLuaManager()->inputEvent(
            { MWBase::LuaManager::InputEvent::ControllerPressed, arg.button });

        mJoystickLastUsed = true;
        if (MWBase::Environment::get().getWindowManager()->isGuiMode())
        {
            if (gamepadToGuiControl(arg))
                return;

            if (mGamepadGuiCursorEnabled)
            {
                // Temporary mouse binding until keyboard controls are available:
                if (arg.button == SDL_CONTROLLER_BUTTON_A) // We'll pretend that A is left click.
                {
                    bool mousePressSuccess = mMouseManager->injectMouseButtonPress(SDL_BUTTON_LEFT);
                    mGamepadMousePressed = true;
                    if (MyGUI::InputManager::getInstance().getMouseFocusWidget())
                    {
                        MyGUI::Button* b
                            = MyGUI::InputManager::getInstance().getMouseFocusWidget()->castType<MyGUI::Button>(false);
                        if (b && b->getEnabled())
                            MWBase::Environment::get().getWindowManager()->playSound(
                                ESM::RefId::stringRefId("Menu Click"));
                    }

                    mBindingsManager->setPlayerControlsEnabled(!mousePressSuccess);
                }
            }
        }
        else
            mBindingsManager->setPlayerControlsEnabled(true);

        // esc, to leave initial movie screen
        auto kc = SDLUtil::sdlKeyToMyGUI(SDLK_ESCAPE);
        mBindingsManager->setPlayerControlsEnabled(!MyGUI::InputManager::getInstance().injectKeyPress(kc, 0));

        if (!MWBase::Environment::get().getInputManager()->controlsDisabled())
            mBindingsManager->controllerButtonPressed(deviceID, arg);
    }

    void ControllerManager::buttonReleased(int deviceID, const SDL_ControllerButtonEvent& arg)
    {
#ifdef __PSL1GHT__
        if (micButtonOwned(arg, false) || nativeButtonOwned(arg, false))
            return;
#endif
        if (mBindingsManager->isDetectingBindingState())
        {
            mBindingsManager->controllerButtonReleased(deviceID, arg);
            return;
        }

        if (Settings::input().mEnableController)
        {
            MWBase::Environment::get().getLuaManager()->inputEvent(
                { MWBase::LuaManager::InputEvent::ControllerReleased, arg.button });
        }

        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())
            return;

#ifdef __PSL1GHT__
        if (arg.button == SDL_CONTROLLER_BUTTON_A && OpenMWPS3::Input::mainMenuPointer().padCrossHeld)
        {
            OpenMWPS3::Input::mainMenuPointer().padCrossHeld = false;
            mBindingsManager->controllerButtonReleased(deviceID, arg);
            return;
        }
#endif
        mJoystickLastUsed = true;
        if (MWBase::Environment::get().getWindowManager()->isGuiMode())
        {
            if (mGamepadGuiCursorEnabled && (!Settings::gui().mControllerMenus || mGamepadMousePressed))
            {
                // Temporary mouse binding until keyboard controls are available:
                if (arg.button == SDL_CONTROLLER_BUTTON_A) // We'll pretend that A is left click.
                {
                    OpenMWPS3::Input::InventoryClickScope click(mGamepadMousePressed);
                    bool mousePressSuccess = mMouseManager->injectMouseButtonRelease(SDL_BUTTON_LEFT);
                    mGamepadMousePressed = false;
                    if (mBindingsManager->isDetectingBindingState()) // If the player just triggered binding, don't let
                                                                     // button release bind.
                        return;

                    mBindingsManager->setPlayerControlsEnabled(!mousePressSuccess);
                }
            }
        }
        else
            mBindingsManager->setPlayerControlsEnabled(true);

        // esc, to leave initial movie screen
        auto kc = SDLUtil::sdlKeyToMyGUI(SDLK_ESCAPE);
        mBindingsManager->setPlayerControlsEnabled(!MyGUI::InputManager::getInstance().injectKeyRelease(kc));

        mBindingsManager->controllerButtonReleased(deviceID, arg);
    }

    void ControllerManager::axisMoved(int deviceID, const SDL_ControllerAxisEvent& arg)
    {
        if (mBindingsManager->isDetectingBindingState())
        {
            mBindingsManager->controllerAxisMoved(deviceID, arg);
            return;
        }

#if defined(__PSL1GHT__)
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
#ifdef __PSL1GHT__
        if (micTriggerOwned(arg))
            return;
        if (arg.axis == SDL_CONTROLLER_AXIS_TRIGGERLEFT)
        {
            static OpenMWPS3::Input::NavGameplayTrigger trigger;
            const auto route = trigger.route(arg, !MWBase::Environment::get().getWindowManager()->isGuiMode());
            if (route != OpenMWPS3::Input::NavGameplayTrigger::Route::Stock)
            {
                if (route == OpenMWPS3::Input::NavGameplayTrigger::Route::Ignore) return;
                SDL_ControllerAxisEvent released = arg;
                released.value = 0;
                mBindingsManager->controllerAxisMoved(deviceID, released);
                return;
            }
        }
#endif
        if (!Settings::input().mEnableController || MWBase::Environment::get().getInputManager()->controlsDisabled())
        {
#if defined(__PSL1GHT__)
            releaseConsumedStick();
#endif
            return;
        }

        mJoystickLastUsed = true;
        if (MWBase::Environment::get().getWindowManager()->isGuiMode())
        {
            if (gamepadToGuiControl(arg))
            {
#if defined(__PSL1GHT__)
                releaseConsumedStick();
#endif
                return;
            }
        }
        else if (mBindingsManager->actionIsActive(A_TogglePOV)
            && (arg.axis == SDL_CONTROLLER_AXIS_TRIGGERRIGHT || arg.axis == SDL_CONTROLLER_AXIS_TRIGGERLEFT))
        {
            // Preview Mode Gamepad Zooming; do not propagate to mBindingsManager
            return;
        }
        mBindingsManager->controllerAxisMoved(deviceID, arg);
    }

    void ControllerManager::controllerAdded(int deviceID, const SDL_ControllerDeviceEvent& arg)
    {
        mBindingsManager->controllerAdded(deviceID, arg);
#ifdef __PSL1GHT__
        menuStick.invalidate();
#endif
        enableGyroSensor();
    }

    void ControllerManager::controllerRemoved(const SDL_ControllerDeviceEvent& arg)
    {
        mBindingsManager->controllerRemoved(arg);
#ifdef __PSL1GHT__
        if (micPad.remove(arg.which)) OpenMWPS3::Audio::Mic::setTalkPad(false);
        menuStick.invalidate();
#endif
    }

    bool ControllerManager::gamepadToGuiControl(const SDL_ControllerButtonEvent& arg)
    {
        MWBase::WindowManager* winMgr = MWBase::Environment::get().getWindowManager();

#ifdef __PSL1GHT__
        auto& pointer = OpenMWPS3::Input::mainMenuPointer();
        if (pointer.window && (arg.button == SDL_CONTROLLER_BUTTON_A ||
            arg.button == SDL_CONTROLLER_BUTTON_DPAD_UP || arg.button == SDL_CONTROLLER_BUTTON_DPAD_DOWN))
        {
            auto* top = winMgr->getActiveControllerWindow();
            if (pointer.active(top) && top->isVisible())
            {
                if (arg.button == SDL_CONTROLLER_BUTTON_A)
                {
                    if (pointer.padCrossHeld) return true;
                    pointer.padCrossHeld = true;
                }
                else
                {
                    menuStick.input.neutral=false;
                    menuStick.input.moving=false;
                    pointer.usedFocus();
                    winMgr->setCursorActive(false);
                }
                return top->onControllerButtonEvent(arg);
            }
        }
#endif
        if (Settings::gui().mControllerMenus)
        {
            // Update cursor state.
            bool treatAsMouse = winMgr->getCursorVisible();
            winMgr->setCursorActive(false);

            MWGui::WindowBase* topWin = winMgr->getActiveControllerWindow();
            if (topWin && topWin->isVisible())
            {
                // When the inventory tooltip is visible, we don't actually want the A button to
                // act like a mouse button; it should act normally.
                if (treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A && winMgr->getControllerTooltipVisible())
                    treatAsMouse = false;

                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();

                // Fall through to mouse click
                if (mGamepadGuiCursorEnabled && treatAsMouse && arg.button == SDL_CONTROLLER_BUTTON_A)
                    return false;

                if (topWin->onControllerButtonEvent(arg))
                    return true;
            }
        }

        // Presumption of GUI mode will be removed in the future.
        // MyGUI KeyCodes *may* change.
        MyGUI::KeyCode key = MyGUI::KeyCode::None;
        switch (arg.button)
        {
            case SDL_CONTROLLER_BUTTON_DPAD_UP:
                key = MyGUI::KeyCode::ArrowUp;
                break;
            case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:
                key = MyGUI::KeyCode::ArrowRight;
                break;
            case SDL_CONTROLLER_BUTTON_DPAD_DOWN:
                key = MyGUI::KeyCode::ArrowDown;
                break;
            case SDL_CONTROLLER_BUTTON_DPAD_LEFT:
                key = MyGUI::KeyCode::ArrowLeft;
                break;
            case SDL_CONTROLLER_BUTTON_A:
                // If we are using the joystick as a GUI mouse, A must be handled via mouse.
                if (mGamepadGuiCursorEnabled)
                    return false;
                key = MyGUI::KeyCode::Space;
                break;
            case SDL_CONTROLLER_BUTTON_B:
                if (MyGUI::InputManager::getInstance().isModalAny())
                    winMgr->exitCurrentModal();
                else
                    winMgr->exitCurrentGuiMode();
                return true;
            case SDL_CONTROLLER_BUTTON_X:
                key = MyGUI::KeyCode::Semicolon;
                break;
            case SDL_CONTROLLER_BUTTON_Y:
                key = MyGUI::KeyCode::Apostrophe;
                break;
            case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:
                MyGUI::InputManager::getInstance().injectKeyPress(MyGUI::KeyCode::LeftShift);
                winMgr->injectKeyPress(MyGUI::KeyCode::Tab, 0, false);
                MyGUI::InputManager::getInstance().injectKeyRelease(MyGUI::KeyCode::LeftShift);
                return true;
            case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:
                MWBase::Environment::get().getWindowManager()->injectKeyPress(MyGUI::KeyCode::Tab, 0, false);
                return true;
            case SDL_CONTROLLER_BUTTON_LEFTSTICK:
                mGamepadGuiCursorEnabled = !mGamepadGuiCursorEnabled;
                winMgr->setCursorActive(mGamepadGuiCursorEnabled);
                return true;
            default:
                return false;
        }

        // Some keys will work even when Text Input windows/modals are in focus.
        if (SDL_IsTextInputActive())
            return false;

        winMgr->injectKeyPress(key, 0, false);
        return true;
    }

    bool ControllerManager::gamepadToGuiControl(const SDL_ControllerAxisEvent& arg)
    {
        const int triggerPressThreshold = Settings::gui().mControllerTriggerPressThreshold;
        const int rawTriggerReleaseThreshold = Settings::gui().mControllerTriggerReleaseThreshold;
        const int triggerReleaseThreshold = std::clamp(rawTriggerReleaseThreshold, 0, triggerPressThreshold - 1);

        auto handleTriggerPress = [&](Sint16 value, bool& triggerGuiPressed, const auto& onPress) {
            if (value >= triggerPressThreshold && !triggerGuiPressed)
            {
                onPress();
                triggerGuiPressed = true;
            }
            else if (value <= triggerReleaseThreshold)
            {
                triggerGuiPressed = false;
            }
        };

        MWBase::WindowManager* winMgr = MWBase::Environment::get().getWindowManager();

#ifdef __PSL1GHT__
        auto& pointer = OpenMWPS3::Input::mainMenuPointer();
        if ((arg.axis == SDL_CONTROLLER_AXIS_LEFTX || arg.axis == SDL_CONTROLLER_AXIS_LEFTY) &&
            pointer.window && pointer.active(winMgr->getActiveControllerWindow()))
        {
            menuStick.select(pointer.window);
            menuStick.input.axis(arg.which);
            return true;
        }
#endif
        if (Settings::gui().mControllerMenus)
        {
            // A Move trigger is a pointer click. SDL may also expose its analog axis.
            if (OpenMWPS3::Input::moveInventoryProfile
                && (arg.axis == SDL_CONTROLLER_AXIS_TRIGGERLEFT || arg.axis == SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
                && navButtons.motionController(arg.which))
                return true;
            // Left and right triggers toggle through open GUI windows.
            if (arg.axis == SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
            {
                handleTriggerPress(
                    arg.value, mRightTriggerGuiPressed, [&] { winMgr->cycleActiveControllerWindow(true); });
                return true;
            }
            else if (arg.axis == SDL_CONTROLLER_AXIS_TRIGGERLEFT)
            {
                handleTriggerPress(
                    arg.value, mLeftTriggerGuiPressed, [&] { winMgr->cycleActiveControllerWindow(false); });
                return true;
            }

            MWGui::WindowBase* topWin = winMgr->getActiveControllerWindow();
            if (topWin && topWin->isVisible())
            {
                // Update cursor state
                mGamepadGuiCursorEnabled = topWin->isGamepadCursorAllowed();
                if (!mGamepadGuiCursorEnabled)
                    winMgr->setCursorActive(false);

                // Deadzone check
                if (std::abs(arg.value) < 2000)
                    return !mGamepadGuiCursorEnabled;

                if (mGamepadGuiCursorEnabled
                    && (arg.axis == SDL_CONTROLLER_AXIS_LEFTX || arg.axis == SDL_CONTROLLER_AXIS_LEFTY))
                {
                    // Treat the left stick like a cursor, which is the default behavior.
                    winMgr->setControllerTooltipVisible(false);
                    winMgr->setCursorVisible(true);
                    return false;
                }

                // Some windows have a specific widget to scroll with the right stick. Move the mouse there.
                if (arg.axis == SDL_CONTROLLER_AXIS_RIGHTY && topWin->getControllerScrollWidget() != nullptr)
                {
                    mMouseManager->warpMouseToWidget(topWin->getControllerScrollWidget());
                    winMgr->setCursorVisible(false);
                }

                if (topWin->onControllerThumbstickEvent(arg))
                {
                    // Window handled the event.
                    return true;
                }
                else if (arg.axis == SDL_CONTROLLER_AXIS_RIGHTX || arg.axis == SDL_CONTROLLER_AXIS_RIGHTY)
                {
                    // Only right-stick scroll if mouse is visible or there's a widget to scroll.
                    return !winMgr->getCursorVisible() && topWin->getControllerScrollWidget() == nullptr;
                }
            }
        }

        switch (arg.axis)
        {
            case SDL_CONTROLLER_AXIS_TRIGGERRIGHT:
                handleTriggerPress(arg.value, mRightTriggerGuiPressed,
                    [&] { winMgr->injectKeyPress(MyGUI::KeyCode::Minus, 0, false); });
                break;
            case SDL_CONTROLLER_AXIS_TRIGGERLEFT:
                handleTriggerPress(arg.value, mLeftTriggerGuiPressed,
                    [&] { winMgr->injectKeyPress(MyGUI::KeyCode::Equals, 0, false); });
                break;
            case SDL_CONTROLLER_AXIS_LEFTX:
            case SDL_CONTROLLER_AXIS_LEFTY:
            case SDL_CONTROLLER_AXIS_RIGHTX:
            case SDL_CONTROLLER_AXIS_RIGHTY:
                // If we are using the joystick as a GUI mouse, process mouse movement elsewhere.
                if (mGamepadGuiCursorEnabled)
                    return false;
                break;
            default:
                return false;
        }

        return true;
    }

    float ControllerManager::getAxisValue(SDL_GameControllerAxis axis) const
    {
        SDL_GameController* cntrl = mBindingsManager->getControllerOrNull();
        constexpr float axisMaxAbsoluteValue = 32768;
        if (cntrl != nullptr)
            return SDL_GameControllerGetAxis(cntrl, axis) / axisMaxAbsoluteValue;
        return 0;
    }

    bool ControllerManager::isButtonPressed(SDL_GameControllerButton button) const
    {
        SDL_GameController* cntrl = mBindingsManager->getControllerOrNull();
        if (cntrl)
            return SDL_GameControllerGetButton(cntrl, button) > 0;
        else
            return false;
    }

    void ControllerManager::enableGyroSensor()
    {
        mGyroAvailable = false;
        SDL_GameController* cntrl = mBindingsManager->getControllerOrNull();
        if (!cntrl)
            return;
        if (!SDL_GameControllerHasSensor(cntrl, SDL_SENSOR_GYRO))
            return;
        if (const int result = SDL_GameControllerSetSensorEnabled(cntrl, SDL_SENSOR_GYRO, SDL_TRUE); result < 0)
        {
            Log(Debug::Error) << "Failed to enable game controller sensor: " << SDL_GetError();
            return;
        }
        mGyroAvailable = true;
    }

    bool ControllerManager::isGyroAvailable() const
    {
        return mGyroAvailable;
    }

    std::array<float, 3> ControllerManager::getGyroValues() const
    {
        float gyro[3] = { 0.f };
        SDL_GameController* cntrl = mBindingsManager->getControllerOrNull();
        if (cntrl && mGyroAvailable)
        {
            const int result = SDL_GameControllerGetSensorData(cntrl, SDL_SENSOR_GYRO, gyro, 3);
            if (result < 0)
                Log(Debug::Error) << "Failed to get game controller sensor data: " << SDL_GetError();
        }
        return std::array<float, 3>({ gyro[0], gyro[1], gyro[2] });
    }

    int ControllerManager::getControllerType()
    {
#if defined(__PSL1GHT__)
        static bool reported = false;
        if (!reported)
        {
            Log(Debug::Info) << "OPENMW_PS3_WP1190_CONTROLLER_GLYPHS schema=1 "
                                "platform=ps3 presentation=playstation "
                                "face=cross,circle,square,triangle dpad=psx "
                                "shoulders=l1,r1 triggers=l2,r2 "
                                "bindings_unchanged=1";
            reported = true;
        }
        return SDL_CONTROLLER_TYPE_PS3;
#else
        SDL_GameController* cntrl = mBindingsManager->getControllerOrNull();
        if (cntrl)
            return SDL_GameControllerGetType(cntrl);
        return 0;
#endif
    }

    std::string ControllerManager::getControllerButtonIcon(int button)
    {
        int controllerType = ControllerManager::getControllerType();

        bool isXbox = controllerType == SDL_CONTROLLER_TYPE_XBOX360 || controllerType == SDL_CONTROLLER_TYPE_XBOXONE;
        bool isPsx = controllerType == SDL_CONTROLLER_TYPE_PS3 || controllerType == SDL_CONTROLLER_TYPE_PS4
            || controllerType == SDL_CONTROLLER_TYPE_PS5;
        bool isSwitch = controllerType == SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_PRO;

        switch (button)
        {
            case SDL_CONTROLLER_BUTTON_A:
                if (isPsx)
                    return "textures/omw_psx_button_x.dds";
                return "textures/omw_steam_button_a.dds";
            case SDL_CONTROLLER_BUTTON_B:
                if (isPsx)
                    return "textures/omw_psx_button_circle.dds";
                return "textures/omw_steam_button_b.dds";
            case SDL_CONTROLLER_BUTTON_BACK:
                return "textures/omw_steam_button_view.dds";
            case SDL_CONTROLLER_BUTTON_DPAD_DOWN:
            case SDL_CONTROLLER_BUTTON_DPAD_LEFT:
            case SDL_CONTROLLER_BUTTON_DPAD_RIGHT:
            case SDL_CONTROLLER_BUTTON_DPAD_UP:
                if (isPsx)
                    return "textures/omw_psx_button_dpad.dds";
                return "textures/omw_steam_button_dpad.dds";
            case SDL_CONTROLLER_BUTTON_LEFTSHOULDER:
                if (isXbox)
                    return "textures/omw_xbox_button_lb.dds";
                else if (isSwitch)
                    return "textures/omw_switch_button_l.dds";
                return "textures/omw_steam_button_l1.dds";
            case SDL_CONTROLLER_BUTTON_LEFTSTICK:
                return "textures/omw_steam_button_l3.dds";
            case SDL_CONTROLLER_BUTTON_RIGHTSHOULDER:
                if (isXbox)
                    return "textures/omw_xbox_button_rb.dds";
                else if (isSwitch)
                    return "textures/omw_switch_button_r.dds";
                return "textures/omw_steam_button_r1.dds";
            case SDL_CONTROLLER_BUTTON_RIGHTSTICK:
                return "textures/omw_steam_button_r3.dds";
            case SDL_CONTROLLER_BUTTON_START:
                return "textures/omw_steam_button_menu.dds";
            case SDL_CONTROLLER_BUTTON_X:
                if (isPsx)
                    return "textures/omw_psx_button_square.dds";
                return "textures/omw_steam_button_x.dds";
            case SDL_CONTROLLER_BUTTON_Y:
                if (isPsx)
                    return "textures/omw_psx_button_triangle.dds";
                return "textures/omw_steam_button_y.dds";
            case SDL_CONTROLLER_BUTTON_GUIDE:
            case SDL_CONTROLLER_BUTTON_MISC1:
            case SDL_CONTROLLER_BUTTON_PADDLE1:
            case SDL_CONTROLLER_BUTTON_PADDLE2:
            case SDL_CONTROLLER_BUTTON_PADDLE3:
            case SDL_CONTROLLER_BUTTON_PADDLE4:
            case SDL_CONTROLLER_BUTTON_TOUCHPAD:
            default:
                return {};
        }
    }

    std::string ControllerManager::getControllerAxisIcon(int axis)
    {
        int controllerType = ControllerManager::getControllerType();

        bool isXbox = controllerType == SDL_CONTROLLER_TYPE_XBOX360 || controllerType == SDL_CONTROLLER_TYPE_XBOXONE;
        bool isSwitch = controllerType == SDL_CONTROLLER_TYPE_NINTENDO_SWITCH_PRO;

        switch (axis)
        {
            case SDL_CONTROLLER_AXIS_LEFTX:
            case SDL_CONTROLLER_AXIS_LEFTY:
                return "textures/omw_steam_button_lstick.dds";
            case SDL_CONTROLLER_AXIS_RIGHTX:
            case SDL_CONTROLLER_AXIS_RIGHTY:
                return "textures/omw_steam_button_rstick.dds";
            case SDL_CONTROLLER_AXIS_TRIGGERLEFT:
                if (isXbox)
                    return "textures/omw_xbox_button_lt.dds";
                else if (isSwitch)
                    return "textures/omw_switch_button_zl.dds";
                return "textures/omw_steam_button_l2.dds";
            case SDL_CONTROLLER_AXIS_TRIGGERRIGHT:
                if (isXbox)
                    return "textures/omw_xbox_button_rt.dds";
                else if (isSwitch)
                    return "textures/omw_switch_button_zr.dds";
                return "textures/omw_steam_button_r2.dds";
            default:
                return {};
        }
    }

    void ControllerManager::touchpadMoved(int deviceId, const SDLUtil::TouchEvent& arg)
    {
        MWBase::Environment::get().getLuaManager()->inputEvent({ MWBase::LuaManager::InputEvent::TouchMoved, arg });
    }

    void ControllerManager::touchpadPressed(int deviceId, const SDLUtil::TouchEvent& arg)
    {
        MWBase::Environment::get().getLuaManager()->inputEvent({ MWBase::LuaManager::InputEvent::TouchPressed, arg });
    }

    void ControllerManager::touchpadReleased(int deviceId, const SDLUtil::TouchEvent& arg)
    {
        MWBase::Environment::get().getLuaManager()->inputEvent({ MWBase::LuaManager::InputEvent::TouchReleased, arg });
    }
}
