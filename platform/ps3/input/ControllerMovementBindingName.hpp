#pragma once

#include <components/sdlutil/sdlmappings.hpp>
#include <oics/ICSInputControlSystem.h>
#include <cmath>
#include <string>

namespace OpenMWPS3::Input
{
    inline std::string controllerAxisDirectionName(int axis, bool positive)
    {
        switch (axis)
        {
            case SDL_CONTROLLER_AXIS_LEFTX: return positive ? "Left Stick Right" : "Left Stick Left";
            case SDL_CONTROLLER_AXIS_LEFTY: return positive ? "Left Stick Down" : "Left Stick Up";
            case SDL_CONTROLLER_AXIS_RIGHTX: return positive ? "Right Stick Right" : "Right Stick Left";
            case SDL_CONTROLLER_AXIS_RIGHTY: return positive ? "Right Stick Down" : "Right Stick Up";
            default: return SDLUtil::sdlControllerAxisToString(axis) + (positive ? " (+)" : " (-)");
        }
    }

    // Called only after the discrete direction's explicit binding lookup fails.
    // Follow the same axis -> control -> channel inversions used by OICS.
    inline std::string controllerMovementBindingName(
        ICS::InputControlSystem& input, int device, int channel, bool positive)
    {
        if (channel < 0 || channel >= input.getChannelCount()) return "#{Interface:None}";
        for (const auto& attached : input.getChannel(channel)->getAttachedControls())
        {
            if (!attached.control || !std::isfinite(attached.percentage) || attached.percentage == 0.f) continue;
            bool controlPositive = positive;
            if (attached.direction == ICS::Channel::INVERSE) controlPositive = !controlPositive;
            if (attached.percentage < 0.f) controlPositive = !controlPositive;
            for (auto direction : {ICS::Control::INCREASE, ICS::Control::DECREASE})
            {
                const int axis = input.getJoystickAxisBinding(attached.control, device, direction);
                if (axis != ICS::InputControlSystem::UNASSIGNED)
                    return controllerAxisDirectionName(axis,
                        direction == ICS::Control::INCREASE ? controlPositive : !controlPositive);
            }
            const auto direction = controlPositive ? ICS::Control::INCREASE : ICS::Control::DECREASE;
            const auto button = input.getJoystickButtonBinding(attached.control, device, direction);
            if (button != ICS_MAX_DEVICE_BUTTONS) return SDLUtil::sdlControllerButtonToString(button);
        }
        return "#{Interface:None}";
    }
}
