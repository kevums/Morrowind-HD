// Actual engine axis-routing bodies with real ICS bindings. Window state and
// settings are host boundaries; no physical SDL backend or MyGUI window runs.
#include <oics/ICSInputControlSystem.h>
#include <apps/openmw/mwinput/actions.hpp>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>

extern "C" const char* SDL_GetScancodeName(SDL_Scancode) { std::abort(); }
namespace MyGUI { enum class KeyCode { Minus, Equals }; }
namespace Settings
{
    struct Input { bool mEnableController = true; } inputSettings;
    struct Gui { bool mControllerMenus = true; int mControllerTriggerPressThreshold = 20000;
        int mControllerTriggerReleaseThreshold = 10000; } guiSettings;
    Input& input() { return inputSettings; }
    Gui& gui() { return guiSettings; }
}
namespace MWGui
{
    struct WindowBase
    {
        bool visible = true, cursorAllowed = false, handled = false;
        void* scroll = nullptr;
        int thumbCalls = 0;
        bool isVisible() const { return visible; }
        bool isGamepadCursorAllowed() const { return cursorAllowed; }
        void* getControllerScrollWidget() const { return scroll; }
        bool onControllerThumbstickEvent(const SDL_ControllerAxisEvent&) { ++thumbCalls; return handled; }
    };
}
namespace MWBase
{
    struct InputManager { bool disabled = false; bool controlsDisabled() const { return disabled; } } input;
    struct WindowManager
    {
        bool gui = false, cursor = false;
        MWGui::WindowBase* top = nullptr;
        int cycles = 0, keypresses = 0;
        bool isGuiMode() const { return gui; }
        bool getCursorVisible() const { return cursor; }
        void setCursorActive(bool) {}
        void setCursorVisible(bool value) { cursor = value; }
        void setControllerTooltipVisible(bool) {}
        void cycleActiveControllerWindow(bool) { ++cycles; }
        void injectKeyPress(MyGUI::KeyCode, int, bool) { ++keypresses; }
        MWGui::WindowBase* getActiveControllerWindow() { return top; }
    } window;
    struct Environment
    {
        static Environment& get() { static Environment instance; return instance; }
        InputManager* getInputManager() { return &input; }
        WindowManager* getWindowManager() { return &window; }
    };
}
namespace MWInput
{
    struct MouseManager { int warps = 0; void warpMouseToWidget(void*) { ++warps; } } mouse;
    struct BindingsManager
    {
        std::unique_ptr<ICS::InputControlSystem> mInputBinder
            = std::make_unique<ICS::InputControlSystem>("", true, nullptr, nullptr, A_Last);
        bool detecting = false, pov = false;
        int calls = 0, lastValue = 0, lastDevice = 0;
        bool isDetectingBindingState() const { return detecting; }
        bool actionIsActive(int action) const { return action == A_TogglePOV && pov; }
        void controllerAxisMoved(int device, const SDL_ControllerAxisEvent& event)
        {
            ++calls; lastValue = event.value; lastDevice = device;
            mInputBinder->axisMoved(device, event);
        }
    };
    struct ControllerManager
    {
        BindingsManager* mBindingsManager;
        MouseManager* mMouseManager = &mouse;
        bool mJoystickLastUsed = false, mGamepadGuiCursorEnabled = true;
        bool mLeftTriggerGuiPressed = false, mRightTriggerGuiPressed = false;
        void axisMoved(int deviceID, const SDL_ControllerAxisEvent& arg);
        bool gamepadToGuiControl(const SDL_ControllerAxisEvent& arg);
    };
#include WP1383_AXIS_BODY
#include WP1383_GUI_BODY
}

namespace
{
    using namespace MWInput;
    unsigned failures = 0, cases = 0;
    void check(const std::string& name, bool passed)
    {
        ++cases; failures += !passed;
        std::cout << "WP1383_CASE name=" << name << " passed=" << passed << '\n';
    }
    struct Fixture
    {
        BindingsManager bindings;
        ControllerManager controller{ &bindings };
        MWGui::WindowBase modal;
        Fixture()
        {
            MWBase::input = {}; MWBase::window = {}; Settings::inputSettings = {}; Settings::guiSettings = {};
            MWInput::mouse = {};
            bindings.mInputBinder->setJoystickDeadZone(.1f);
            for (int axis = 0; axis < SDL_CONTROLLER_AXIS_MAX; ++axis)
            {
                auto* control = new ICS::Control(std::to_string(axis), false, false, .5f, ICS::ICS_MAX, ICS::ICS_MAX);
                bindings.mInputBinder->addControl(control);
                control->attachChannel(bindings.mInputBinder->getChannel(axis), ICS::Channel::DIRECT);
                bindings.mInputBinder->addJoystickAxisBinding(control, 1, axis, ICS::Control::INCREASE);
            }
        }
        void send(int axis, int value, int device = 1)
        {
            SDL_ControllerAxisEvent event{};
            event.axis = axis; event.value = value;
            controller.axisMoved(device, event);
            bindings.mInputBinder->update(1.f / 60.f);
        }
        float value(int axis) { return bindings.mInputBinder->getChannelValue(axis); }
        bool neutral(int axis) { return value(axis) == .5f; }
        void open() { MWBase::window.gui = true; MWBase::window.top = &modal; }
        void close() { MWBase::window.gui = false; MWBase::window.top = nullptr; }
    };
}
int main()
{
    for (int axis = 0; axis < 4; ++axis)
    {
        Fixture f;
        f.send(axis, 25000);
        check("world_"+std::to_string(axis), !f.neutral(axis));
        f.open(); f.send(axis, 0); f.close();
        f.bindings.mInputBinder->update(1.f);
        check("modal_release_"+std::to_string(axis), f.neutral(axis));
        f.send(axis, -25000);
        check("fresh_world_"+std::to_string(axis), f.value(axis) < .5f);
    }
    {
        Fixture f; f.send(0, 25000); f.open(); f.modal.handled = true; f.send(0, -25000); f.close();
        check("consumed_nonzero", f.neutral(0));
    }
    for (bool nonzero : {false, true})
    {
        Fixture f; f.send(1, 25000); MWBase::input.disabled = true; f.send(1, nonzero ? -25000 : 0);
        MWBase::input.disabled = false;
        check(nonzero ? "disabled_nonzero" : "disabled_release", f.neutral(1));
    }
    {
        Fixture f; f.send(2, 25000); Settings::input().mEnableController = false; f.send(2, 0);
        Settings::input().mEnableController = true; check("controller_disabled_release", f.neutral(2));
    }
    {
        Fixture f; f.open(); f.modal.cursorAllowed = true; f.send(0, 25000);
        check("gui_cursor_motion", f.value(0) > .5f && MWBase::window.cursor);
        f.send(0, 0); check("gui_cursor_release", f.neutral(0));
    }
    {
        Fixture f; f.open(); f.modal.cursorAllowed = true; f.modal.scroll = &f; f.send(3, 25000);
        check("right_scroll", f.value(3) > .5f && MWInput::mouse.warps == 1);
    }
    {
        Fixture f; f.open(); f.send(5, 25000); f.send(5, 25000); f.send(5, 0); f.send(5, 25000);
        f.send(4, 25000); f.send(4, 0);
        check("trigger_hysteresis", MWBase::window.cycles == 3 && f.bindings.calls == 0);
    }
    {
        Fixture f; f.bindings.pov = true; f.send(5, 25000);
        check("pov_zoom_consumed", f.bindings.calls == 0);
    }
    {
        Fixture f; f.open(); f.bindings.detecting = true; MWBase::input.disabled = true;
        Settings::input().mEnableController = false; f.send(1, 28000);
        check("rebind_delegated", f.bindings.calls == 1 && f.bindings.lastValue == 28000 && f.value(1) > .5f);
    }
    {
        Fixture f; f.send(0, 25000); f.open(); f.send(0, 0, 7);
        check("device_isolation", !f.neutral(0));
    }
    {
        Fixture f; f.send(1, 1000); check("world_deadzone", f.neutral(1));
        f.send(0, 25000); f.open(); f.send(0, 1000); f.close();
        check("near_zero_modal_release", f.neutral(0));
    }
    std::cout << "WP1383_RESULT cases=" << cases << " failures=" << failures << " real_ics=1 physical_device=0\n";
    return failures ? 1 : 0;
}
