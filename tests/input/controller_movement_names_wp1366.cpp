// Exact engine name-lookup bodies and real OICS channels/bindings. No physical device.
#include <platform/ps3/input/ControllerMovementBindingName.hpp>
#include <apps/openmw/mwinput/actions.hpp>
#include <cassert>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <string>

// OICS references SDL's keyboard-name helper in optional logging. These tests
// never use that path; fail if it is reached instead of simulating its output.
extern "C" const char* SDL_GetScancodeName(SDL_Scancode) { std::abort(); }

namespace SDLUtil
{
#include WP1366_SDL_NAMES_BODY
}

namespace MWInput
{
    static const int sFakeDeviceId = 1;
    class BindingsManager
    {
    public:
        std::unique_ptr<ICS::InputControlSystem> mInputBinder
            = std::make_unique<ICS::InputControlSystem>("", true, nullptr, nullptr, A_Last);
        std::string getActionControllerBindingName(int action);
    };
#include WP1366_BINDINGS_BODY
}

namespace
{
    using namespace MWInput;
    struct Fixture : BindingsManager
    {
        ICS::Control* control(int channel, float initial = .5f,
            ICS::Channel::ChannelDirection direction = ICS::Channel::DIRECT, float weight = 1.f)
        {
            auto* c = new ICS::Control(std::to_string(channel), false, false, initial, ICS::ICS_MAX, ICS::ICS_MAX);
            mInputBinder->addControl(c);
            c->attachChannel(mInputBinder->getChannel(channel), direction, weight);
            return c;
        }
        ICS::Control* axis(int channel, int axis, ICS::Control::ControlChangingDirection binding = ICS::Control::INCREASE,
            ICS::Channel::ChannelDirection direction = ICS::Channel::DIRECT, float weight = 1.f)
        {
            auto* c = control(channel, .5f, direction, weight);
            mInputBinder->addJoystickAxisBinding(c, sFakeDeviceId, axis, binding);
            return c;
        }
        bool movement(int axis, int value, int channel, bool positive)
        {
            SDL_ControllerAxisEvent event {};
            event.axis = static_cast<Uint8>(axis); event.value = static_cast<Sint16>(value);
            mInputBinder->axisMoved(sFakeDeviceId, event);
            mInputBinder->update(0.f);
            const float v = mInputBinder->getChannelValue(channel);
            return positive ? v > .5f : v < .5f;
        }
    };
    unsigned failed = 0;
    void check(const char* name, bool pass)
    {
        std::cout << "WP1366_MOVEMENT_NAME_CASE name=" << name << " passed=" << pass << '\n';
        failed += !pass;
    }
}

int main()
{
    using namespace MWInput;
    const std::string none = "#{Interface:None}";
    Fixture f;
    for (int a : {A_MoveForward, A_MoveBackward, A_MoveLeft, A_MoveRight}) f.control(a, 0.f);
    f.axis(A_MoveForwardBackward, SDL_CONTROLLER_AXIS_LEFTY);
    f.axis(A_MoveLeftRight, SDL_CONTROLLER_AXIS_LEFTX);
    check("forward", f.getActionControllerBindingName(A_MoveForward) == "Left Stick Up"
        && f.movement(SDL_CONTROLLER_AXIS_LEFTY, -32768, A_MoveForwardBackward, false));
    check("backward", f.getActionControllerBindingName(A_MoveBackward) == "Left Stick Down"
        && f.movement(SDL_CONTROLLER_AXIS_LEFTY, 32767, A_MoveForwardBackward, true));
    check("left", f.getActionControllerBindingName(A_MoveLeft) == "Left Stick Left"
        && f.movement(SDL_CONTROLLER_AXIS_LEFTX, -32768, A_MoveLeftRight, false));
    check("right", f.getActionControllerBindingName(A_MoveRight) == "Left Stick Right"
        && f.movement(SDL_CONTROLLER_AXIS_LEFTX, 32767, A_MoveLeftRight, true));
    const auto value = f.mInputBinder->getChannelValue(A_MoveLeftRight);
    const auto controls = f.mInputBinder->getControlCount();
    for (int i = 0; i < 100; ++i) f.getActionControllerBindingName(A_MoveRight);
    check("lookup_does_not_modify_input", value == f.mInputBinder->getChannelValue(A_MoveLeftRight)
        && controls == f.mInputBinder->getControlCount());

    auto* discrete = f.mInputBinder->getChannel(A_MoveForward)->getAttachedControls().front().control;
    f.mInputBinder->addJoystickButtonBinding(discrete, sFakeDeviceId, SDL_CONTROLLER_BUTTON_DPAD_UP, ICS::Control::INCREASE);
    check("explicit_button_preferred", f.getActionControllerBindingName(A_MoveForward) == "DPad Up");
    f.mInputBinder->removeJoystickButtonBinding(sFakeDeviceId, SDL_CONTROLLER_BUTTON_DPAD_UP);
    f.mInputBinder->addJoystickAxisBinding(discrete, sFakeDeviceId, SDL_CONTROLLER_AXIS_TRIGGERRIGHT, ICS::Control::INCREASE);
    check("explicit_axis_preferred", f.getActionControllerBindingName(A_MoveForward)
        == SDLUtil::sdlControllerAxisToString(SDL_CONTROLLER_AXIS_TRIGGERRIGHT));
    auto* activate = f.control(A_Activate, 0.f);
    f.mInputBinder->addJoystickButtonBinding(activate, sFakeDeviceId, SDL_CONTROLLER_BUTTON_A, ICS::Control::INCREASE);
    check("ordinary_button_name_retained", f.getActionControllerBindingName(A_Activate)
        == SDLUtil::sdlControllerButtonToString(SDL_CONTROLLER_BUTTON_A));
    check("unbound_other_action", f.getActionControllerBindingName(A_Journal) == none);

    Fixture empty;
    check("unbound_movement", empty.getActionControllerBindingName(A_MoveForward) == none);
    empty.axis(A_MoveForwardBackward, SDL_CONTROLLER_AXIS_RIGHTY);
    check("missing_discrete_channel", empty.getActionControllerBindingName(A_MoveForward) == "Right Stick Up");
    check("remapped_axis", empty.getActionControllerBindingName(A_MoveBackward) == "Right Stick Down"
        && empty.movement(SDL_CONTROLLER_AXIS_RIGHTY, 32767, A_MoveForwardBackward, true));

    Fixture reverse;
    reverse.axis(A_MoveForwardBackward, SDL_CONTROLLER_AXIS_RIGHTY, ICS::Control::DECREASE);
    check("inverted_binding", reverse.getActionControllerBindingName(A_MoveForward) == "Right Stick Down"
        && reverse.movement(SDL_CONTROLLER_AXIS_RIGHTY, 32767, A_MoveForwardBackward, false));
    Fixture channelReverse;
    channelReverse.axis(A_MoveLeftRight, SDL_CONTROLLER_AXIS_RIGHTX, ICS::Control::INCREASE, ICS::Channel::INVERSE);
    check("inverted_channel", channelReverse.getActionControllerBindingName(A_MoveRight) == "Right Stick Left"
        && channelReverse.movement(SDL_CONTROLLER_AXIS_RIGHTX, -32768, A_MoveLeftRight, true));
    Fixture negative;
    negative.axis(A_MoveLeftRight, SDL_CONTROLLER_AXIS_LEFTX, ICS::Control::INCREASE, ICS::Channel::DIRECT, -1.f);
    check("negative_weight", negative.getActionControllerBindingName(A_MoveLeft) == "Left Stick Right"
        && negative.movement(SDL_CONTROLLER_AXIS_LEFTX, 32767, A_MoveLeftRight, false));
    Fixture doubleReverse;
    doubleReverse.axis(A_MoveForwardBackward, SDL_CONTROLLER_AXIS_LEFTY, ICS::Control::DECREASE, ICS::Channel::INVERSE);
    check("double_inversion", doubleReverse.getActionControllerBindingName(A_MoveForward) == "Left Stick Up"
        && doubleReverse.movement(SDL_CONTROLLER_AXIS_LEFTY, -32768, A_MoveForwardBackward, false));

    Fixture buttons;
    auto* combined = buttons.control(A_MoveForwardBackward);
    buttons.mInputBinder->addJoystickButtonBinding(combined, sFakeDeviceId, SDL_CONTROLLER_BUTTON_DPAD_UP, ICS::Control::DECREASE);
    buttons.mInputBinder->addJoystickButtonBinding(combined, sFakeDeviceId, SDL_CONTROLLER_BUTTON_DPAD_DOWN, ICS::Control::INCREASE);
    check("combined_direction_buttons", buttons.getActionControllerBindingName(A_MoveForward) == "DPad Up"
        && buttons.getActionControllerBindingName(A_MoveBackward) == "DPad Down");
    Fixture zero;
    zero.axis(A_MoveLeftRight, SDL_CONTROLLER_AXIS_LEFTX, ICS::Control::INCREASE, ICS::Channel::DIRECT, 0.f);
    check("zero_weight_unbound", zero.getActionControllerBindingName(A_MoveRight) == none);
    std::cout << "WP1366_MOVEMENT_NAMES_RESULT failures=" << failed << " real_oics=1 physical_device=0\n";
    return failed ? 1 : 0;
}
