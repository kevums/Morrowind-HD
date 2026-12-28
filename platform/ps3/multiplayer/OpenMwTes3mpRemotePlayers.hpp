#pragma once

#include <cstdint>

namespace OpenMWPS3::Tes3mp
{
    struct OpenMwRemotePlayerStats
    {
        std::uint32_t trackedPlayers = 0;
        std::uint32_t engineReferences = 0;
        std::uint64_t snapshots = 0;
        std::uint64_t incompleteSnapshots = 0;
        std::uint64_t recordCreates = 0;
        std::uint64_t recordOverrides = 0;
        std::uint64_t actorCreates = 0;
        std::uint64_t actorDeletes = 0;
        std::uint64_t baseInfoReloads = 0;
        std::uint64_t cellMoves = 0;
        std::uint64_t interpolatedFrames = 0;
        std::uint64_t teleports = 0;
        std::uint64_t directionUpdates = 0;
        std::uint64_t statsDynamicUpdates = 0;
        std::uint64_t lifecycleUpdates = 0;
        std::uint64_t sustainedUpdates = 0;
        std::uint64_t lifecycleDisconnectRemovals = 0;
        std::uint64_t inactiveCellDeferrals = 0;
        std::uint64_t missingCellDeferrals = 0;
        std::uint64_t invalidSnapshots = 0;
        std::uint64_t disconnects = 0;
        std::uint64_t sessionClears = 0;
        std::uint64_t worldResets = 0;
        std::uint64_t applyFailures = 0;
    };

    void updateOpenMwRemotePlayers(float frameSeconds) noexcept;
    void resetOpenMwRemotePlayers() noexcept;
    OpenMwRemotePlayerStats openMwRemotePlayerStats() noexcept;
}
