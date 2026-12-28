#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_INPUT_ADAPTER_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_OPENMW_INPUT_ADAPTER_HPP

#include "HandPresentation.hpp"
#include "MotionCombat.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class OpenMwActionChannel : std::uint8_t
    {
        GameMenu = 0,
        Activate,
        Use,
        Jump,
        Sneak,
        MoveForwardBackward,
        MoveLeftRight,
        LookUpDown,
        LookLeftRight,
        Count,
    };

    inline constexpr std::size_t OpenMwActionChannelCount
        = static_cast<std::size_t>(OpenMwActionChannel::Count);

    struct OpenMwActionFrame
    {
        RouteStatus status = RouteStatus::NotStarted;
        InputProfile profile = InputProfile::DualShock3;
        std::array<float, OpenMwActionChannelCount> values {};
        std::array<bool, OpenMwActionChannelCount> authoritative {};
        HandPresentation handPresentation {};
        CombatAttackMetadata combat {};
        float snapYawRadians = 0.0F;
        bool nativeChannelsEnabled = false;
        bool joystickActivity = false;
        bool blockHeld = false;
        bool arcDashAim = false;
        bool arcDashCommit = false;
    };

    class OpenMwInputAdapter
    {
    public:
        RouteStatus start(const InputConfiguration& configuration);
        void stop();
        OpenMwActionFrame update(const MotionRoutedInput& input);

        bool started() const noexcept { return mStarted; }
        const InputConfiguration& configuration() const noexcept
        {
            return mConfiguration;
        }

    private:
        InputConfiguration mConfiguration {};
        bool mStarted = false;

        OpenMwActionFrame neutralFrame(RouteStatus status) const;
    };
}

#endif
