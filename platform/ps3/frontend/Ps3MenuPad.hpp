#ifndef OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_MENU_PAD_HPP
#define OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_MENU_PAD_HPP

#include "../input/PreGamePage.hpp"

#include <cstdint>

namespace OpenMWPS3::Frontend
{
    struct Ps3MenuPadFrame
    {
        Input::PreGameUiInput input {};
        bool dualShock3Connected = false;
        bool exitRequested = false;
        std::uint32_t acceptedPadCount = 0;
        std::int32_t nativeResult = 0;
    };

    class Ps3MenuPad
    {
    public:
        Ps3MenuPad() = default;
        ~Ps3MenuPad();

        Ps3MenuPad(const Ps3MenuPad&) = delete;
        Ps3MenuPad& operator=(const Ps3MenuPad&) = delete;

        bool initialize();
        Ps3MenuPadFrame poll() const;
        void shutdown();

        std::int32_t lastNativeResult() const noexcept
        {
            return mLastNativeResult;
        }

    private:
        std::int32_t mLastNativeResult = 0;
        bool mUsable = false;
        bool mOwned = false;
    };
}

#endif
