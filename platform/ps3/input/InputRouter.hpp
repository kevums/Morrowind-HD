#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_ROUTER_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_INPUT_ROUTER_HPP

#include "InputContracts.hpp"

#include <array>
#include <cstdint>

namespace OpenMWPS3::Input
{
    class InputRouter
    {
    public:
        RouteStatus start(const InputConfiguration& configuration);
        void stop();
        RoutedInput route(const RawInputFrame& frame);

        bool started() const noexcept { return mStarted; }
        const InputConfiguration& configuration() const noexcept
        {
            return mConfiguration;
        }

    private:
        InputConfiguration mConfiguration {};
        std::array<bool, static_cast<std::size_t>(IntentAction::Count)>
            mPreviousActions {};
        std::uint64_t mLastTimestampUs = 0;
        bool mHaveTimestamp = false;
        bool mPreviousAttackHeld = false;
        bool mPreviousArcDashAim = false;
        bool mStarted = false;

        RouteStatus readiness(const RawInputFrame& frame) const;
        bool actionHeld(const RawInputFrame& frame, IntentAction action) const;
    };
}

#endif
