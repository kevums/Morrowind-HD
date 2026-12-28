#include "Ps3MenuPad.hpp"

#include <io/pad.h>

namespace OpenMWPS3::Frontend
{
    namespace
    {
        constexpr std::uint16_t SonyVendor = 0x054c;
        constexpr std::uint16_t NavigationProduct = 0x042f;

        bool isNavigationController(const padInfo& info,
            std::uint32_t port)
        {
            return info.vendor_id[port] == SonyVendor
                && info.product_id[port] == NavigationProduct;
        }
    }

    Ps3MenuPad::~Ps3MenuPad()
    {
        shutdown();
    }

    bool Ps3MenuPad::initialize()
    {
        if (mUsable)
            return true;
        mLastNativeResult = ioPadInit(MAX_PORT_NUM);
        if (mLastNativeResult == PAD_OK)
        {
            mUsable = true;
            mOwned = true;
            return true;
        }
        if (static_cast<std::uint32_t>(mLastNativeResult)
            == static_cast<std::uint32_t>(PAD_ERROR_ALREADY_INITIALIZED))
        {
            mUsable = true;
            return true;
        }
        return false;
    }

    Ps3MenuPadFrame Ps3MenuPad::poll() const
    {
        Ps3MenuPadFrame result;
        if (!mUsable)
        {
            result.nativeResult = PAD_ERROR_NOT_INITIALIZED;
            return result;
        }

        padInfo info {};
        result.nativeResult = ioPadGetInfo(&info);
        if (result.nativeResult != PAD_OK)
            return result;

        for (std::uint32_t port = 0; port < MAX_PORT_NUM; ++port)
        {
            if (info.status[port] == 0
                || isNavigationController(info, port))
                continue;
            result.dualShock3Connected = true;
            ++result.acceptedPadCount;
            padData data {};
            if (ioPadGetData(port, &data) != PAD_OK || data.len == 0)
                continue;
            result.input.up = result.input.up || data.BTN_UP != 0;
            result.input.down = result.input.down || data.BTN_DOWN != 0;
            result.input.left = result.input.left || data.BTN_LEFT != 0;
            result.input.right = result.input.right || data.BTN_RIGHT != 0;
            result.input.confirm = result.input.confirm || data.BTN_CROSS != 0;
            result.exitRequested
                = result.exitRequested || data.BTN_CIRCLE != 0;
        }
        return result;
    }

    void Ps3MenuPad::shutdown()
    {
        if (mOwned)
            static_cast<void>(ioPadEnd());
        mLastNativeResult = 0;
        mUsable = false;
        mOwned = false;
    }
}
