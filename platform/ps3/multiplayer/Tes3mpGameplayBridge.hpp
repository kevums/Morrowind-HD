#pragma once

#include "Tes3mpPlayerState.hpp"

#include <cstdint>

namespace OpenMWPS3::Tes3mp
{
    class Session;

    struct GameplayBridgeStats
    {
        bool bound = false;
        bool localBaseInfoPublished = false;
        bool localPlayerLoaded = false;
        bool localStatsDynamicPublished = false;
        bool remotePositionAvailable = false;
        bool remoteCellChangeAvailable = false;
        std::uint64_t frames = 0;
        std::uint64_t baseInfoSendAttempts = 0;
        std::uint64_t baseInfoSends = 0;
        std::uint64_t baseInfoSendFailures = 0;
        std::uint64_t loadedSendAttempts = 0;
        std::uint64_t loadedSends = 0;
        std::uint64_t loadedSendFailures = 0;
        std::uint64_t statsDynamicSendAttempts = 0;
        std::uint64_t statsDynamicSends = 0;
        std::uint64_t statsDynamicSendFailures = 0;
        std::uint64_t statsDynamicReceives = 0;
        std::uint64_t localDataRequests = 0;
        std::uint64_t localDataResponses = 0;
        std::uint64_t localDataResponseFailures = 0;
        std::uint64_t positionSendAttempts = 0;
        std::uint64_t positionSends = 0;
        std::uint64_t positionSendFailures = 0;
        std::uint64_t positionReceives = 0;
        std::uint64_t remotePositionReplacements = 0;
        std::uint64_t cellChangeSendAttempts = 0;
        std::uint64_t cellChangeSends = 0;
        std::uint64_t cellChangeSendFailures = 0;
        std::uint64_t cellChangeReceives = 0;
        std::uint64_t remoteCellChangeReplacements = 0;
        std::uint64_t cellStateSendAttempts = 0;
        std::uint64_t cellStateSends = 0;
        std::uint64_t cellStateSendFailures = 0;
        std::uint64_t baseInfoReceives = 0;
        std::uint64_t guiMessages = 0;
        std::uint64_t accountGuiResponses = 0;
        std::uint64_t accountGuiResponseFailures = 0;
        std::uint64_t accountGuiDeferred = 0;
        std::uint64_t localPlayerEventsIgnored = 0;
        std::uint64_t remoteDisconnects = 0;
        std::uint64_t remoteRegistryDrops = 0;
        std::uint32_t remotePlayers = 0;
        std::uint32_t malformedPackets = 0;
        std::uint32_t connectionLosses = 0;
        std::uint32_t pollBudgetExhaustions = 0;
    };

    void bindGameplaySession(Session& session) noexcept;
    void unbindGameplaySession() noexcept;
    // Returns true once ID_LOADED is sent. A successful first call publishes
    // base info and returns false while preserving a short cross-channel lead.
    bool publishLocalPlayerLoaded(const PlayerBaseInfo& baseInfo);
    bool publishLocalPlayerDirection(
        const PlayerTransform& direction) noexcept;
    bool publishLocalPlayerStatsDynamic(
        const PlayerStatsDynamic& stats) noexcept;
    bool publishLocalPlayerCell(const PlayerCell& cell);
    bool updateLocalPlayerTransform(
        const PlayerTransform& transform, float frameSeconds);
    bool consumeRemotePlayerPosition(
        RemotePlayerPosition& position) noexcept;
    bool consumeRemotePlayerCellChange(
        RemotePlayerCellChange& cellChange) noexcept;
    GameplayBridgeStats gameplayBridgeStats() noexcept;
}
