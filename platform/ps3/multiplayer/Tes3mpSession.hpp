#pragma once

#include "Tes3mpEndpoint.hpp"
#include "Tes3mpPlayerState.hpp"
#include "Tes3mpProtocol.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace RakNet
{
    class RakPeerInterface;
}

namespace OpenMWPS3::Tes3mp
{
    enum class StartupStatus : std::uint8_t
    {
        Ready = 0,
        InvalidEndpoint,
        NetworkInitializationFailed,
        PeerStartupFailed,
        ConnectNotStarted,
        TimedOut,
        Rejected,
        ConnectionLost,
        ProtocolFailure,
    };

    struct StartupResult
    {
        StartupStatus status = StartupStatus::InvalidEndpoint;
        int networkResult = 0;
        int peerStartupResult = -1;
        int connectResult = -1;
        std::uint8_t rejectionPacketId = 0;
        bool connectionAccepted = false;
        bool preInitAccepted = false;
        bool handshakeRequested = false;
        bool handshakeSent = false;
        bool acknowledgement = false;
        bool baseInfoRequested = false;
        bool baseInfoSent = false;
        std::size_t queuedPlayerEvents = 0;
        std::array<std::uint8_t, 16> packetIds {};
        std::size_t packetCount = 0;

        bool passed() const noexcept;
    };

    enum class PlayerEventPollStatus : std::uint8_t
    {
        NoPacket = 0,
        BaseInfoRequested,
        StatsDynamicRequested,
        PositionRequested,
        CellChangeRequested,
        BaseInfoReceived,
        StatsDynamicReceived,
        PositionReceived,
        CellChangeReceived,
        GuiMessageReceived,
        PlayerDisconnected,
        MalformedPacket,
        ConnectionLost,
        Inactive,
    };

    struct PlayerEvent
    {
        std::uint64_t requestGuid = 0;
        RemotePlayerBaseInfo baseInfo;
        RemotePlayerStatsDynamic statsDynamic;
        RemotePlayerPosition position;
        RemotePlayerCellChange cellChange;
        GuiMessage guiMessage;
        RemotePlayerDisconnect disconnect;
    };

    class Session
    {
    public:
        Session() = default;
        ~Session();

        Session(const Session&) = delete;
        Session& operator=(const Session&) = delete;

        StartupResult start(
            const Endpoint& endpoint, unsigned timeoutMilliseconds = 12000);
        bool sendPlayerBaseInfo(const PlayerBaseInfo& baseInfo);
        bool sendPlayerLoaded();
        bool sendPlayerStatsDynamic(const PlayerStatsDynamic& stats);
        bool sendPlayerPosition(const PlayerPosition& position);
        bool sendPlayerCellChange(const PlayerCellChange& cellChange);
        bool sendPlayerCellState(const PlayerCellState& cellState);
        bool accountCredentialConfigured() const noexcept;
        bool respondToAccountGui(const GuiMessage& message);
        PlayerEventPollStatus pollPlayerEvent(PlayerEvent& event);
        void stop() noexcept;
        bool active() const noexcept;
        std::uint64_t localGuid() const noexcept;

    private:
        static constexpr std::size_t MaximumPendingPlayerEvents = 64;

        struct PendingPlayerEvent
        {
            PlayerEventPollStatus status = PlayerEventPollStatus::NoPacket;
            PlayerEvent event;
        };

        bool queuePlayerEvent(
            PlayerEventPollStatus status, const PlayerEvent& event);
        bool popPlayerEvent(
            PlayerEventPollStatus& status, PlayerEvent& event);

        RakNet::RakPeerInterface* mPeer = nullptr;
        bool mPeerStarted = false;
        bool mNetworkInitialized = false;
        bool mActive = false;
        std::array<PendingPlayerEvent, MaximumPendingPlayerEvents>
            mPendingEvents;
        std::size_t mPendingEventHead = 0;
        std::size_t mPendingEventCount = 0;
        std::string mAccountPasswordResponse;
    };

    const char* startupStatusName(StartupStatus status) noexcept;
}
