#include "GameplaySidebandBinding.hpp"

namespace OpenMWPS3::Input
{
    namespace
    {
        GameplaySidebandBinding sBinding;
    }

    GameplaySidebandBinding gameplaySidebandBinding()
    {
        return sBinding;
    }

    bool publishGameplaySideband(const OpenMwActionFrame& actions,
        std::uint32_t configurationGeneration)
    {
        if (!actions.nativeChannelsEnabled || configurationGeneration == 0)
            return false;
        sBinding.actions = actions;
        sBinding.configurationGeneration = configurationGeneration;
        sBinding.published = true;
        if (++sBinding.sequence == 0)
            ++sBinding.sequence;
        return true;
    }

    void clearGameplaySideband()
    {
        const std::uint64_t sequence = sBinding.sequence;
        sBinding = {};
        sBinding.sequence = sequence;
        if (++sBinding.sequence == 0)
            ++sBinding.sequence;
    }
}
