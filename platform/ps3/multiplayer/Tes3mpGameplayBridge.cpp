#include "Tes3mpGameplayBridge.hpp"

#include "Tes3mpRemotePlayerRegistry.hpp"
#include "Tes3mpSession.hpp"

#include <chrono>
#include <cstdio>
#include <cstring>

namespace OpenMWPS3::Tes3mp
{
    namespace
    {
        constexpr float MinimumPositionSendIntervalSeconds = 0.015F;
        constexpr auto MinimumBaseInfoLeadTime
            = std::chrono::milliseconds(100);
        constexpr unsigned MaximumPollPacketsPerFrame = 32;

        Session* sSession = nullptr;
        PlayerTransform sDirection;
        PlayerBaseInfo sLocalBaseInfo;
        PlayerStatsDynamic sLocalStatsDynamic;
        PlayerStatsDynamic sLastSentStatsDynamic;
        PlayerPosition sLastSent;
        PlayerCell sLastCell;
        PlayerCellChange sLastCellChange;
        PlayerCell sPendingCell;
        PlayerCellPreviousPosition sPendingPreviousPosition;
        RemotePlayerPosition sLatestRemote;
        RemotePlayerCellChange sLatestRemoteCellChange;
        GameplayBridgeStats sStats;
        float sSendElapsedSeconds = 0.0F;
        bool sHasLastSent = false;
        bool sHasLastCell = false;
        bool sCellPending = false;
        bool sPendingChangingRegion = false;
        bool sLocalBaseInfoPublished = false;
        bool sLocalPlayerLoaded = false;
        bool sHasLocalStatsDynamic = false;
        bool sHasLastSentStatsDynamic = false;
        std::chrono::steady_clock::time_point sLocalBaseInfoPublishedAt;

        bool samePosition(
            const PlayerPosition& left, const PlayerPosition& right)
        {
            return std::memcmp(&left, &right, sizeof(left)) == 0;
        }

        bool sameCell(const PlayerCell& left, const PlayerCell& right)
        {
            return std::memcmp(
                       &left.data, &right.data, sizeof(left.data))
                    == 0
                && left.name == right.name && left.region == right.region;
        }

        std::uint8_t changedDynamicStats(const PlayerStatsDynamic& left,
            const PlayerStatsDynamic& right) noexcept
        {
            std::uint8_t mask = 0;
            for (unsigned index = 0; index < left.stats.size(); ++index)
            {
                if (std::memcmp(&left.stats[index], &right.stats[index],
                        sizeof(PlayerDynamicStat))
                    != 0)
                    mask |= static_cast<std::uint8_t>(1U << index);
            }
            return mask;
        }

        bool sendLocalStatsDynamic(PlayerStatsDynamic stats)
        {
            ++sStats.statsDynamicSendAttempts;
            stats.exchangeFullInfo = false;
            if (!sSession->sendPlayerStatsDynamic(stats))
            {
                ++sStats.statsDynamicSendFailures;
                return false;
            }
            sLastSentStatsDynamic = sLocalStatsDynamic;
            sLastSentStatsDynamic.changedMask = 0x07U;
            sLastSentStatsDynamic.exchangeFullInfo = false;
            sHasLastSentStatsDynamic = true;
            ++sStats.statsDynamicSends;
            return true;
        }

        bool pollRemotePlayerEvents()
        {
            for (unsigned packet = 0; packet < MaximumPollPacketsPerFrame;
                 ++packet)
            {
                PlayerEvent event;
                const PlayerEventPollStatus status
                    = sSession->pollPlayerEvent(event);
                switch (status)
                {
                    case PlayerEventPollStatus::NoPacket:
                        return true;
                    case PlayerEventPollStatus::BaseInfoRequested:
                    case PlayerEventPollStatus::StatsDynamicRequested:
                    case PlayerEventPollStatus::PositionRequested:
                    case PlayerEventPollStatus::CellChangeRequested:
                    {
                        ++sStats.localDataRequests;
                        bool sent = false;
                        if (event.requestGuid == sSession->localGuid())
                        {
                            if (status
                                    == PlayerEventPollStatus::BaseInfoRequested
                                && sLocalBaseInfoPublished)
                                sent = sSession->sendPlayerBaseInfo(
                                    sLocalBaseInfo);
                            else if (status
                                    == PlayerEventPollStatus::StatsDynamicRequested
                                && sHasLocalStatsDynamic)
                            {
                                PlayerStatsDynamic response
                                    = sLocalStatsDynamic;
                                response.changedMask = 0x07U;
                                sent = sendLocalStatsDynamic(response);
                            }
                            else if (status
                                    == PlayerEventPollStatus::PositionRequested
                                && sHasLastSent)
                                sent = sSession->sendPlayerPosition(sLastSent);
                            else if (status
                                    == PlayerEventPollStatus::CellChangeRequested
                                && sHasLastCell)
                                sent = sSession->sendPlayerCellChange(
                                    sLastCellChange);
                        }
                        if (sent)
                            ++sStats.localDataResponses;
                        else
                            ++sStats.localDataResponseFailures;
                        break;
                    }
                    case PlayerEventPollStatus::BaseInfoReceived:
                        if (event.baseInfo.guid == sSession->localGuid())
                        {
                            ++sStats.localPlayerEventsIgnored;
                            break;
                        }
                        ++sStats.baseInfoReceives;
                        if (!recordRemotePlayerBaseInfo(event.baseInfo))
                            ++sStats.remoteRegistryDrops;
                        break;
                    case PlayerEventPollStatus::StatsDynamicReceived:
                        if (event.statsDynamic.guid == sSession->localGuid())
                        {
                            ++sStats.localPlayerEventsIgnored;
                            break;
                        }
                        ++sStats.statsDynamicReceives;
                        if (!recordRemotePlayerStatsDynamic(
                                event.statsDynamic))
                            ++sStats.remoteRegistryDrops;
                        break;
                    case PlayerEventPollStatus::PositionReceived:
                        if (event.position.guid == sSession->localGuid())
                        {
                            ++sStats.localPlayerEventsIgnored;
                            break;
                        }
                        if (sStats.remotePositionAvailable)
                            ++sStats.remotePositionReplacements;
                        sLatestRemote = event.position;
                        sStats.remotePositionAvailable = true;
                        ++sStats.positionReceives;
                        if (!recordRemotePlayerPosition(event.position))
                            ++sStats.remoteRegistryDrops;
                        break;
                    case PlayerEventPollStatus::CellChangeReceived:
                        if (event.cellChange.guid == sSession->localGuid())
                        {
                            ++sStats.localPlayerEventsIgnored;
                            break;
                        }
                        if (sStats.remoteCellChangeAvailable)
                            ++sStats.remoteCellChangeReplacements;
                        sLatestRemoteCellChange = event.cellChange;
                        sStats.remoteCellChangeAvailable = true;
                        ++sStats.cellChangeReceives;
                        if (!recordRemotePlayerCellChange(event.cellChange))
                            ++sStats.remoteRegistryDrops;
                        break;
                    case PlayerEventPollStatus::GuiMessageReceived:
                    {
                        ++sStats.guiMessages;
                        const bool stockAccountDialog
                            = event.guiMessage.type
                                == GuiMessageType::PasswordDialog
                            && (event.guiMessage.id == 1
                                || event.guiMessage.id == 2);
                        if (!stockAccountDialog
                            || !sSession->accountCredentialConfigured())
                        {
                            ++sStats.accountGuiDeferred;
                            break;
                        }
                        const bool sent
                            = sSession->respondToAccountGui(event.guiMessage);
                        if (sent)
                            ++sStats.accountGuiResponses;
                        else
                            ++sStats.accountGuiResponseFailures;
                        std::printf(
                            "OPENMW_PS3_TES3MP_ACCOUNT_GUI schema=1 "
                            "action=%s id=%d type=%d credential=1 sent=%d\n",
                            event.guiMessage.id == 1 ? "login" : "register",
                            event.guiMessage.id,
                            static_cast<int>(event.guiMessage.type),
                            sent ? 1 : 0);
                        std::fflush(stdout);
                        if (!sent)
                            return false;
                        break;
                    }
                    case PlayerEventPollStatus::PlayerDisconnected:
                        if (event.disconnect.guid == sSession->localGuid())
                        {
                            ++sStats.localPlayerEventsIgnored;
                            break;
                        }
                        ++sStats.remoteDisconnects;
                        if (!recordRemotePlayerDisconnect(event.disconnect))
                            ++sStats.remoteRegistryDrops;
                        break;
                    case PlayerEventPollStatus::MalformedPacket:
                        ++sStats.malformedPackets;
                        break;
                    case PlayerEventPollStatus::ConnectionLost:
                        ++sStats.connectionLosses;
                        sStats.bound = false;
                        sSession = nullptr;
                        return false;
                    case PlayerEventPollStatus::Inactive:
                        sStats.bound = false;
                        sSession = nullptr;
                        return false;
                }
            }
            ++sStats.pollBudgetExhaustions;
            return true;
        }
    }

    void bindGameplaySession(Session& session) noexcept
    {
        sSession = session.active() ? &session : nullptr;
        sDirection = {};
        sLocalBaseInfo = {};
        sLocalStatsDynamic = {};
        sLastSentStatsDynamic = {};
        sLastSent = {};
        sLastCell = {};
        sLastCellChange = {};
        sPendingCell = {};
        sPendingPreviousPosition = {};
        sLatestRemote = {};
        sLatestRemoteCellChange = {};
        sStats = {};
        resetRemotePlayerRegistry();
        sStats.bound = sSession != nullptr;
        sSendElapsedSeconds = 0.0F;
        sHasLastSent = false;
        sHasLastCell = false;
        sCellPending = false;
        sPendingChangingRegion = false;
        sLocalBaseInfoPublished = false;
        sLocalPlayerLoaded = false;
        sHasLocalStatsDynamic = false;
        sHasLastSentStatsDynamic = false;
        sLocalBaseInfoPublishedAt = {};
    }

    void unbindGameplaySession() noexcept
    {
        sSession = nullptr;
        sDirection = {};
        sStats.bound = false;
        sSendElapsedSeconds = 0.0F;
        sHasLastSent = false;
        sHasLastCell = false;
        sCellPending = false;
        sPendingChangingRegion = false;
        sLocalBaseInfoPublished = false;
        sLocalPlayerLoaded = false;
        sHasLocalStatsDynamic = false;
        sHasLastSentStatsDynamic = false;
        sLocalBaseInfoPublishedAt = {};
    }

    bool publishLocalPlayerLoaded(const PlayerBaseInfo& baseInfo)
    {
        if (sSession == nullptr || !sSession->active())
            return false;

        if (!sLocalBaseInfoPublished)
        {
            ++sStats.baseInfoSendAttempts;
            if (!sSession->sendPlayerBaseInfo(baseInfo))
            {
                ++sStats.baseInfoSendFailures;
                return false;
            }
            sLocalBaseInfo = baseInfo;
            sLocalBaseInfoPublished = true;
            sLocalBaseInfoPublishedAt = std::chrono::steady_clock::now();
            sStats.localBaseInfoPublished = true;
            ++sStats.baseInfoSends;
            return false;
        }

        if (!sLocalPlayerLoaded)
        {
            if (std::chrono::steady_clock::now()
                    - sLocalBaseInfoPublishedAt
                < MinimumBaseInfoLeadTime)
                return false;
            ++sStats.loadedSendAttempts;
            if (!sSession->sendPlayerLoaded())
            {
                ++sStats.loadedSendFailures;
                return false;
            }
            sLocalPlayerLoaded = true;
            sStats.localPlayerLoaded = true;
            ++sStats.loadedSends;
        }
        return true;
    }

    bool publishLocalPlayerDirection(
        const PlayerTransform& direction) noexcept
    {
        if (sSession == nullptr)
            return false;
        sDirection = direction;
        return true;
    }

    bool publishLocalPlayerStatsDynamic(
        const PlayerStatsDynamic& stats) noexcept
    {
        PlayerStatsDynamic fullState = stats;
        fullState.changedMask = 0x07U;
        if (sSession == nullptr || !isFinitePlayerStatsDynamic(fullState))
            return false;

        sLocalStatsDynamic = fullState;
        sLocalStatsDynamic.exchangeFullInfo = false;
        sHasLocalStatsDynamic = true;
        sStats.localStatsDynamicPublished = true;

        // The stock server requests the initial state after ID_LOADED. That
        // response establishes the baseline; later engine publications send
        // only stat slots whose exact state changed.
        if (!sLocalPlayerLoaded || !sHasLastSentStatsDynamic)
            return true;
        PlayerStatsDynamic update = sLocalStatsDynamic;
        update.changedMask
            = changedDynamicStats(update, sLastSentStatsDynamic);
        if (update.changedMask == 0)
            return true;
        return sendLocalStatsDynamic(update);
    }

    bool publishLocalPlayerCell(const PlayerCell& cell)
    {
        if (sSession == nullptr)
            return false;
        if ((sCellPending && sameCell(cell, sPendingCell))
            || (!sCellPending && sHasLastCell && sameCell(cell, sLastCell)))
            return true;

        sPendingCell = cell;
        sPendingPreviousPosition = {};
        if (sHasLastSent)
        {
            for (unsigned axis = 0; axis < 3; ++axis)
                sPendingPreviousPosition.position[axis]
                    = sLastSent.transform.position[axis];
        }
        sPendingChangingRegion = sHasLastCell
            ? sLastCell.region != cell.region
            : !cell.region.empty();
        sCellPending = true;
        return true;
    }

    bool updateLocalPlayerTransform(
        const PlayerTransform& transform, const float frameSeconds)
    {
        if (sSession == nullptr || !sSession->active())
            return false;

        ++sStats.frames;
        if (!sLocalPlayerLoaded)
            return pollRemotePlayerEvents();

        if (frameSeconds > 0.0F)
            sSendElapsedSeconds += frameSeconds < 1.0F ? frameSeconds : 1.0F;

        PlayerPosition current;
        current.transform = transform;
        current.direction = sDirection;
        const bool changed = !sHasLastSent || !samePosition(current, sLastSent);
        bool healthy = true;
        if (changed
            && (sCellPending
                || sSendElapsedSeconds >= MinimumPositionSendIntervalSeconds))
        {
            ++sStats.positionSendAttempts;
            if (sSession->sendPlayerPosition(current))
            {
                sLastSent = current;
                sHasLastSent = true;
                sSendElapsedSeconds = 0.0F;
                ++sStats.positionSends;
            }
            else
            {
                ++sStats.positionSendFailures;
                healthy = false;
            }
        }

        const bool currentPositionSent
            = sHasLastSent && samePosition(current, sLastSent);
        if (sCellPending && currentPositionSent && healthy)
        {
            PlayerCellChange cellChange;
            cellChange.cell = sPendingCell;
            cellChange.previousPosition = sPendingPreviousPosition;
            cellChange.changingRegion = sPendingChangingRegion;
            ++sStats.cellChangeSendAttempts;
            if (sSession->sendPlayerCellChange(cellChange))
            {
                ++sStats.cellChangeSends;
                PlayerCellState cellState;
                if (sHasLastCell)
                {
                    cellState.changes[cellState.count].cell = sLastCell;
                    cellState.changes[cellState.count].action
                        = PlayerCellStateAction::Unload;
                    ++cellState.count;
                }
                cellState.changes[cellState.count].cell = sPendingCell;
                cellState.changes[cellState.count].action
                    = PlayerCellStateAction::Load;
                ++cellState.count;
                ++sStats.cellStateSendAttempts;
                if (sSession->sendPlayerCellState(cellState))
                {
                    sLastCell = sPendingCell;
                    sLastCellChange = cellChange;
                    sHasLastCell = true;
                    sCellPending = false;
                    ++sStats.cellStateSends;
                }
                else
                {
                    ++sStats.cellStateSendFailures;
                    healthy = false;
                }
            }
            else
            {
                ++sStats.cellChangeSendFailures;
                healthy = false;
            }
        }

        return pollRemotePlayerEvents() && healthy;
    }

    bool consumeRemotePlayerPosition(
        RemotePlayerPosition& position) noexcept
    {
        if (!sStats.remotePositionAvailable)
            return false;
        position = sLatestRemote;
        sStats.remotePositionAvailable = false;
        return true;
    }
    bool consumeRemotePlayerCellChange(
        RemotePlayerCellChange& cellChange) noexcept
    {
        if (!sStats.remoteCellChangeAvailable)
            return false;
        cellChange = sLatestRemoteCellChange;
        sStats.remoteCellChangeAvailable = false;
        return true;
    }

    GameplayBridgeStats gameplayBridgeStats() noexcept
    {
        GameplayBridgeStats stats = sStats;
        stats.remotePlayers = static_cast<std::uint32_t>(
            remotePlayerRegistryStats().players);
        return stats;
    }
}
