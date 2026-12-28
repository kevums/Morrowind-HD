#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_GAMEPLAY_SIDEBAND_BINDING_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_GAMEPLAY_SIDEBAND_BINDING_HPP

#include "OpenMwInputAdapter.hpp"

#include <cstdint>

namespace OpenMWPS3::Input
{
    struct GameplaySidebandBinding
    {
        OpenMwActionFrame actions {};
        std::uint32_t configurationGeneration = 0;
        std::uint64_t sequence = 0;
        bool published = false;
    };

    GameplaySidebandBinding gameplaySidebandBinding();

    // Input and the OpenMW render/mechanics consumers execute serially on the
    // main thread. Each Move sample replaces the complete presentation/combat
    // sideband so a failure frame cannot retain stale hand or block state.
    bool publishGameplaySideband(const OpenMwActionFrame& actions,
        std::uint32_t configurationGeneration);

    void clearGameplaySideband();
}

#endif
