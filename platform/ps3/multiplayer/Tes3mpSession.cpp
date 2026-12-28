#include "Tes3mpSession.hpp"

#include "Tes3mpProtocol.hpp"

#include <chrono>
#include <cstring>

#include <MessageIdentifiers.h>
#include <PacketPriority.h>
#include <RakPeerInterface.h>
#include <RakSleep.h>
#include <components/openmw-mp/NetworkMessages.hpp>

#if defined(__PSL1GHT__)
#include <net/net.h>
#endif

namespace OpenMWPS3::Tes3mp
{
    namespace
    {
        bool sendStream(RakNet::RakPeerInterface& peer,
            RakNet::BitStream& stream,
            const RakNet::AddressOrGUID destination,
            const PacketPriority priority = HIGH_PRIORITY,
            const unsigned char orderingChannel = CHANNEL_SYSTEM)
        {
            return peer.Send(&stream, priority, RELIABLE_ORDERED,
                       orderingChannel, destination, false)
                != 0;
        }

        bool timedOut(const std::chrono::steady_clock::time_point started,
            const unsigned timeoutMilliseconds)
        {
            return std::chrono::duration_cast<std::chrono::milliseconds>(
                       std::chrono::steady_clock::now() - started)
                       .count()
                >= timeoutMilliseconds;
        }

        void recordPacket(StartupResult& result, const std::uint8_t id)
        {
            if (result.packetCount < result.packetIds.size())
                result.packetIds[result.packetCount++] = id;
        }

        PlayerEventPollStatus decodePlayerEvent(const std::uint8_t id,
            unsigned char* data, const unsigned length, PlayerEvent& event)
        {
            RakNet::BitStream input(data, length, false);
            if (length == 1U + RakNet::RakNetGUID::size()
                && (id == ID_PLAYER_BASEINFO
                    || id == ID_PLAYER_STATS_DYNAMIC
                    || id == ID_PLAYER_POSITION
                    || id == ID_PLAYER_CELL_CHANGE))
            {
                Header header;
                if (!readHeader(input, header) || header.messageId != id)
                    return PlayerEventPollStatus::MalformedPacket;
                event.requestGuid = header.guid.g;
                if (id == ID_PLAYER_BASEINFO)
                    return PlayerEventPollStatus::BaseInfoRequested;
                if (id == ID_PLAYER_STATS_DYNAMIC)
                    return PlayerEventPollStatus::StatsDynamicRequested;
                if (id == ID_PLAYER_POSITION)
                    return PlayerEventPollStatus::PositionRequested;
                return PlayerEventPollStatus::CellChangeRequested;
            }
            switch (id)
            {
                case ID_PLAYER_BASEINFO:
                    return readPlayerBaseInfo(input, event.baseInfo)
                        ? PlayerEventPollStatus::BaseInfoReceived
                        : PlayerEventPollStatus::MalformedPacket;
                case ID_PLAYER_STATS_DYNAMIC:
                    return readPlayerStatsDynamic(input, event.statsDynamic)
                        ? PlayerEventPollStatus::StatsDynamicReceived
                        : PlayerEventPollStatus::MalformedPacket;
                case ID_PLAYER_POSITION:
                    return readPlayerPosition(input, event.position)
                        ? PlayerEventPollStatus::PositionReceived
                        : PlayerEventPollStatus::MalformedPacket;
                case ID_PLAYER_CELL_CHANGE:
                    return readPlayerCellChange(input, event.cellChange)
                        ? PlayerEventPollStatus::CellChangeReceived
                        : PlayerEventPollStatus::MalformedPacket;
                case ID_GUI_MESSAGEBOX:
                    return readGuiMessage(input, event.guiMessage)
                        ? PlayerEventPollStatus::GuiMessageReceived
                        : PlayerEventPollStatus::MalformedPacket;
                case ID_USER_DISCONNECTED:
                    return readPlayerDisconnect(input, event.disconnect)
                        ? PlayerEventPollStatus::PlayerDisconnected
                        : PlayerEventPollStatus::MalformedPacket;
                default: return PlayerEventPollStatus::NoPacket;
            }
        }
    }

    bool StartupResult::passed() const noexcept
    {
        return status == StartupStatus::Ready && connectionAccepted
            && preInitAccepted && handshakeRequested && handshakeSent;
    }

    Session::~Session()
    {
        stop();
    }

    StartupResult Session::start(
        const Endpoint& endpoint, const unsigned timeoutMilliseconds)
    {
        stop();
        StartupResult result;
        if (!isValid(endpoint))
            return result;
        mAccountPasswordResponse
            = makeAccountPasswordResponse(endpoint.accountPassword);

#if defined(__PSL1GHT__)
        result.networkResult = netInitialize();
        if (result.networkResult != 0)
        {
            result.status = StartupStatus::NetworkInitializationFailed;
            return result;
        }
        mNetworkInitialized = true;
#endif

        mPeer = RakNet::RakPeerInterface::GetInstance();
        RakNet::SocketDescriptor descriptor(0, nullptr);
        const auto startupResult = mPeer->Startup(1, &descriptor, 1);
        result.peerStartupResult = static_cast<int>(startupResult);
        if (startupResult != RakNet::CRABNET_STARTED)
        {
            result.status = StartupStatus::PeerStartupFailed;
            stop();
            return result;
        }
        mPeerStarted = true;

        const auto connectResult = mPeer->Connect(endpoint.host.c_str(),
            endpoint.port, ConnectionPassword,
            static_cast<int>(std::strlen(ConnectionPassword)));
        result.connectResult = static_cast<int>(connectResult);
        if (connectResult != RakNet::CONNECTION_ATTEMPT_STARTED)
        {
            result.status = StartupStatus::ConnectNotStarted;
            stop();
            return result;
        }

        result.status = StartupStatus::TimedOut;
        bool running = true;
        RakNet::SystemAddress serverAddress;
        const auto began = std::chrono::steady_clock::now();
        while (running && !timedOut(began, timeoutMilliseconds)
            && !result.handshakeSent)
        {
            for (RakNet::Packet* packet = mPeer->Receive(); packet != nullptr;
                 mPeer->DeallocatePacket(packet), packet = mPeer->Receive())
            {
                if (packet->length == 0)
                    continue;
                const std::uint8_t id = packet->data[0];
                recordPacket(result, id);
                switch (id)
                {
                    case ID_CONNECTION_REQUEST_ACCEPTED:
                    {
                        result.connectionAccepted = true;
                        serverAddress = packet->systemAddress;
                        RakNet::BitStream preInit;
                        if (!writePreInit(preInit,
                                RakNet::UNASSIGNED_CRABNET_GUID,
                                endpoint.dataFiles)
                            || !sendStream(*mPeer, preInit, serverAddress))
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                        }
                        break;
                    }
                    case ID_GAME_PREINIT:
                    {
                        RakNet::BitStream input(
                            packet->data, packet->length, false);
                        Header header;
                        result.preInitAccepted
                            = readEmptyPreInit(input, header);
                        if (!result.preInitAccepted)
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                        }
                        break;
                    }
                    case ID_SYSTEM_HANDSHAKE:
                    {
                        RakNet::BitStream input(
                            packet->data, packet->length, false);
                        Header header;
                        result.handshakeRequested = readHeader(input, header)
                            && header.messageId == ID_SYSTEM_HANDSHAKE;
                        if (!result.handshakeRequested)
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                            break;
                        }
                        RakNet::BitStream response;
                        writeHandshake(response, mPeer->GetMyGUID(),
                            endpoint.playerName, endpoint.serverPassword);
                        result.handshakeSent
                            = sendStream(*mPeer, response, serverAddress);
                        if (!result.handshakeSent)
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                        }
                        break;
                    }
                    case ID_PLAYER_BASEINFO:
                    {
                        PlayerEvent event;
                        const PlayerEventPollStatus eventStatus
                            = decodePlayerEvent(id, packet->data,
                                packet->length, event);
                        if (eventStatus
                                != PlayerEventPollStatus::BaseInfoReceived
                            || !queuePlayerEvent(eventStatus, event))
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                        }
                        else
                            ++result.queuedPlayerEvents;
                        break;
                    }
                    case ID_PLAYER_STATS_DYNAMIC:
                    case ID_PLAYER_POSITION:
                    case ID_PLAYER_CELL_CHANGE:
                    case ID_GUI_MESSAGEBOX:
                    case ID_USER_DISCONNECTED:
                    {
                        PlayerEvent event;
                        const PlayerEventPollStatus eventStatus
                            = decodePlayerEvent(id, packet->data,
                                packet->length, event);
                        if (eventStatus == PlayerEventPollStatus::MalformedPacket
                            || !queuePlayerEvent(eventStatus, event))
                        {
                            result.status = StartupStatus::ProtocolFailure;
                            running = false;
                        }
                        else
                            ++result.queuedPlayerEvents;
                        break;
                    }
                    case ID_DISCONNECTION_NOTIFICATION:
                    case ID_CONNECTION_LOST:
                        result.status = StartupStatus::ConnectionLost;
                        result.rejectionPacketId = id;
                        running = false;
                        break;
                    case ID_CONNECTION_BANNED:
                    case ID_NO_FREE_INCOMING_CONNECTIONS:
                    case ID_INVALID_PASSWORD:
                    case ID_INCOMPATIBLE_PROTOCOL_VERSION:
                    case ID_IP_RECENTLY_CONNECTED:
                    case ID_CONNECTION_ATTEMPT_FAILED:
                        result.status = StartupStatus::Rejected;
                        result.rejectionPacketId = id;
                        running = false;
                        break;
                    default:
                        break;
                }
            }
            if (running && !result.handshakeSent)
                RakSleep(1);
        }

        if (running && result.connectionAccepted && result.preInitAccepted
            && result.handshakeRequested && result.handshakeSent)
        {
            result.status = StartupStatus::Ready;
            mActive = true;
        }
        else
            stop();
        return result;
    }

    bool Session::sendPlayerBaseInfo(const PlayerBaseInfo& baseInfo)
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        writePlayerBaseInfo(stream, mPeer->GetMyGUID(), baseInfo);
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            HIGH_PRIORITY, CHANNEL_PLAYER);
    }

    bool Session::sendPlayerLoaded()
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        writePlayerLoaded(stream, mPeer->GetMyGUID());
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            HIGH_PRIORITY, CHANNEL_SYSTEM);
    }

    bool Session::sendPlayerStatsDynamic(const PlayerStatsDynamic& stats)
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        if (!writePlayerStatsDynamic(stream, mPeer->GetMyGUID(), stats))
            return false;
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            HIGH_PRIORITY, CHANNEL_PLAYER);
    }

    bool Session::sendPlayerPosition(const PlayerPosition& position)
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        writePlayerPosition(stream, mPeer->GetMyGUID(), position);
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            MEDIUM_PRIORITY, CHANNEL_PLAYER);
    }

    bool Session::sendPlayerCellChange(const PlayerCellChange& cellChange)
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        writePlayerCellChange(stream, mPeer->GetMyGUID(), cellChange);
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            IMMEDIATE_PRIORITY, CHANNEL_PLAYER);
    }

    bool Session::sendPlayerCellState(const PlayerCellState& cellState)
    {
        if (!mActive || mPeer == nullptr)
            return false;
        RakNet::BitStream stream;
        if (!writePlayerCellState(stream, mPeer->GetMyGUID(), cellState))
            return false;
        return sendStream(*mPeer, stream, mPeer->GetSystemAddressFromIndex(0),
            IMMEDIATE_PRIORITY, CHANNEL_PLAYER);
    }

    bool Session::respondToAccountGui(const GuiMessage& message)
    {
        if (!mActive || mPeer == nullptr
            || mAccountPasswordResponse.empty()
            || message.type != GuiMessageType::PasswordDialog
            || (message.id != 1 && message.id != 2))
            return false;
        RakNet::BitStream stream;
        if (!writeGuiResponse(stream, mPeer->GetMyGUID(), message,
                mAccountPasswordResponse))
            return false;
        return sendStream(*mPeer, stream,
            mPeer->GetSystemAddressFromIndex(0), HIGH_PRIORITY,
            CHANNEL_SYSTEM);
    }

    bool Session::accountCredentialConfigured() const noexcept
    {
        return !mAccountPasswordResponse.empty();
    }

    PlayerEventPollStatus Session::pollPlayerEvent(PlayerEvent& event)
    {
        if (!mActive || mPeer == nullptr)
            return PlayerEventPollStatus::Inactive;

        PlayerEventPollStatus pendingStatus;
        if (popPlayerEvent(pendingStatus, event))
            return pendingStatus;

        for (RakNet::Packet* packet = mPeer->Receive(); packet != nullptr;
             mPeer->DeallocatePacket(packet), packet = mPeer->Receive())
        {
            if (packet->length == 0)
                continue;
            const std::uint8_t id = packet->data[0];
            if (id == ID_DISCONNECTION_NOTIFICATION || id == ID_CONNECTION_LOST)
            {
                mActive = false;
                mPeer->DeallocatePacket(packet);
                return PlayerEventPollStatus::ConnectionLost;
            }
            if (id != ID_PLAYER_BASEINFO && id != ID_PLAYER_STATS_DYNAMIC
                && id != ID_PLAYER_POSITION && id != ID_PLAYER_CELL_CHANGE
                && id != ID_GUI_MESSAGEBOX
                && id != ID_USER_DISCONNECTED)
                continue;

            const PlayerEventPollStatus eventStatus = decodePlayerEvent(
                id, packet->data, packet->length, event);
            mPeer->DeallocatePacket(packet);
            return eventStatus;
        }
        return PlayerEventPollStatus::NoPacket;
    }

    bool Session::queuePlayerEvent(
        const PlayerEventPollStatus status, const PlayerEvent& event)
    {
        if (status == PlayerEventPollStatus::NoPacket
            || status == PlayerEventPollStatus::MalformedPacket
            || mPendingEventCount >= mPendingEvents.size())
            return false;
        const std::size_t tail
            = (mPendingEventHead + mPendingEventCount) % mPendingEvents.size();
        mPendingEvents[tail].status = status;
        mPendingEvents[tail].event = event;
        ++mPendingEventCount;
        return true;
    }

    bool Session::popPlayerEvent(
        PlayerEventPollStatus& status, PlayerEvent& event)
    {
        if (mPendingEventCount == 0)
            return false;
        status = mPendingEvents[mPendingEventHead].status;
        event = mPendingEvents[mPendingEventHead].event;
        mPendingEvents[mPendingEventHead] = {};
        mPendingEventHead = (mPendingEventHead + 1) % mPendingEvents.size();
        --mPendingEventCount;
        return true;
    }

    void Session::stop() noexcept
    {
        mActive = false;
        mPendingEvents = {};
        mPendingEventHead = 0;
        mPendingEventCount = 0;
        mAccountPasswordResponse.clear();
        if (mPeer != nullptr)
        {
            if (mPeerStarted)
                mPeer->Shutdown(100);
            RakNet::RakPeerInterface::DestroyInstance(mPeer);
            mPeer = nullptr;
            mPeerStarted = false;
        }
#if defined(__PSL1GHT__)
        if (mNetworkInitialized)
            netDeinitialize();
#endif
        mNetworkInitialized = false;
    }

    bool Session::active() const noexcept
    {
        return mActive;
    }

    std::uint64_t Session::localGuid() const noexcept
    {
        return mPeer != nullptr ? mPeer->GetMyGUID().g : 0;
    }

    const char* startupStatusName(const StartupStatus status) noexcept
    {
        switch (status)
        {
            case StartupStatus::Ready: return "ready";
            case StartupStatus::InvalidEndpoint: return "invalid_endpoint";
            case StartupStatus::NetworkInitializationFailed:
                return "network_initialization_failed";
            case StartupStatus::PeerStartupFailed:
                return "peer_startup_failed";
            case StartupStatus::ConnectNotStarted:
                return "connect_not_started";
            case StartupStatus::TimedOut: return "timed_out";
            case StartupStatus::Rejected: return "rejected";
            case StartupStatus::ConnectionLost: return "connection_lost";
            case StartupStatus::ProtocolFailure: return "protocol_failure";
        }
        return "invalid_status";
    }
}
