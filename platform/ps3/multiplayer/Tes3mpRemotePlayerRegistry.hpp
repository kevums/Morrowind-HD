#pragma once

#include "Tes3mpPlayerState.hpp"

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Tes3mp
{
    constexpr std::size_t MaximumRemotePlayers = 32;

    struct RemotePlayerSnapshot
    {
        std::uint64_t guid = 0;
        PlayerBaseInfo baseInfo;
        PlayerStatsDynamic statsDynamic;
        PlayerPosition position;
        PlayerCell cell;
        bool hasBaseInfo = false;
        bool hasStatsDynamic = false;
        bool hasPosition = false;
        bool hasCell = false;
        std::uint64_t revision = 0;
    };

    struct RemotePlayerRegistryStats
    {
        std::size_t players = 0;
        std::uint64_t baseInfoEvents = 0;
        std::uint64_t statsDynamicEvents = 0;
        std::uint64_t positionEvents = 0;
        std::uint64_t cellChangeEvents = 0;
        std::uint64_t disconnectEvents = 0;
        std::uint64_t unknownDisconnects = 0;
        std::uint64_t disconnectQueueDrops = 0;
        std::uint64_t coalescedUpdates = 0;
        std::uint64_t capacityDrops = 0;
    };

    void resetRemotePlayerRegistry() noexcept;
    bool recordRemotePlayerBaseInfo(const RemotePlayerBaseInfo& baseInfo);
    bool recordRemotePlayerStatsDynamic(
        const RemotePlayerStatsDynamic& stats) noexcept;
    bool recordRemotePlayerPosition(
        const RemotePlayerPosition& position) noexcept;
    bool recordRemotePlayerCellChange(
        const RemotePlayerCellChange& cellChange);
    bool recordRemotePlayerDisconnect(
        const RemotePlayerDisconnect& disconnect) noexcept;
    bool getRemotePlayerSnapshot(
        std::uint64_t guid, RemotePlayerSnapshot& snapshot);
    bool consumeRemotePlayerSnapshotUpdate(RemotePlayerSnapshot& snapshot);
    bool consumeRemotePlayerDisconnect(std::uint64_t& guid) noexcept;
    RemotePlayerRegistryStats remotePlayerRegistryStats() noexcept;
}
