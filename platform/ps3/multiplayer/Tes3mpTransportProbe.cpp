#include "Tes3mpProtocol.hpp"
#include "Tes3mpGameplayBridge.hpp"
#include "Tes3mpRemoteActorMotion.hpp"
#include "Tes3mpRemotePlayerRegistry.hpp"
#include "Tes3mpSession.hpp"

#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <string>
#include <vector>

#include <MessageIdentifiers.h>
#include <PacketPriority.h>
#include <RakPeerInterface.h>
#include <RakSleep.h>
#include <components/openmw-mp/NetworkMessages.hpp>

#if defined(__PSL1GHT__)
#include <net/net.h>
#endif

#ifndef OPENMW_PS3_TES3MP_SERVER_HOST
#define OPENMW_PS3_TES3MP_SERVER_HOST "127.0.0.1"
#endif

#ifndef OPENMW_PS3_TES3MP_SERVER_PORT
#define OPENMW_PS3_TES3MP_SERVER_PORT 25565
#endif

namespace
{
    constexpr unsigned ServerTimeoutMilliseconds = 600000;
    constexpr unsigned PlayerStateGraceMilliseconds = 2000;
    constexpr std::uint64_t RemotePlayerGuid = 0x1020304050607080ULL;

    std::vector<OpenMWPS3::Tes3mp::DataFileChecksum> localProbeDataFiles()
    {
        return {
            { "Morrowind.esm", 0x7B6AF5B9U },
            { "Tribunal.esm", 0xF481F334U },
            { "Bloodmoon.esm", 0x43DD2132U },
        };
    }

    bool sameDataFiles(
        const std::vector<OpenMWPS3::Tes3mp::DataFileChecksum>& left,
        const std::vector<OpenMWPS3::Tes3mp::DataFileChecksum>& right)
    {
        if (left.size() != right.size())
            return false;
        for (std::size_t index = 0; index < left.size(); ++index)
        {
            if (left[index].name != right[index].name
                || left[index].checksum != right[index].checksum)
                return false;
        }
        return true;
    }

    int runAccountGuiCodecSelfTest()
    {
        constexpr char Password[] = "openmw-ps3-wp1051-diagnostic";
        constexpr char ExpectedResponse[]
            = "bd41fe582b3737d86c53ea8101725cf782827d4d0f42984d55bc68eb13a923d5";
        OpenMWPS3::Tes3mp::GuiMessage registration;
        registration.id = 2;
        registration.type
            = OpenMWPS3::Tes3mp::GuiMessageType::PasswordDialog;
        registration.label = "Create new password:";
        registration.note = "Use a unique password.";
        const std::string response
            = OpenMWPS3::Tes3mp::makeAccountPasswordResponse(Password);
        RakNet::RakNetGUID guid;
        guid.g = RemotePlayerGuid;
        RakNet::BitStream output;
        const bool encoded = OpenMWPS3::Tes3mp::writeGuiResponse(
            output, guid, registration, response);
        RakNet::BitStream input(
            output.GetData(), output.GetNumberOfBytesUsed(), false);
        OpenMWPS3::Tes3mp::GuiMessage decoded;
        const bool decodedOk
            = encoded && OpenMWPS3::Tes3mp::readGuiMessage(input, decoded);
        const bool passed = decodedOk && response == ExpectedResponse
            && decoded.header.guid.g == RemotePlayerGuid
            && decoded.id == registration.id
            && decoded.type == registration.type
            && decoded.label == registration.label
            && decoded.note == registration.note
            && decoded.data == ExpectedResponse
            && decoded.buttons.empty()
            && OpenMWPS3::Tes3mp::makeAccountPasswordResponse({}).empty();
        std::printf(
            "OPENMW_PS3_TES3MP_ACCOUNT_GUI_CODEC schema=1 encoded=%d "
            "decoded=%d hash_match=%d fields_match=%d passed=%d\n",
            encoded ? 1 : 0, decodedOk ? 1 : 0,
            response == ExpectedResponse ? 1 : 0,
            decodedOk && decoded.id == registration.id
                    && decoded.type == registration.type
                    && decoded.label == registration.label
                    && decoded.note == registration.note
                    && decoded.data == ExpectedResponse
                ? 1
                : 0,
            passed ? 1 : 0);
        std::fflush(stdout);
        return passed ? 0 : 1;
    }

    OpenMWPS3::Tes3mp::PlayerPosition localProbePosition()
    {
        OpenMWPS3::Tes3mp::PlayerPosition position;
        position.transform.position[0] = 10.25F;
        position.transform.position[1] = -20.5F;
        position.transform.position[2] = 30.75F;
        position.transform.rotation[0] = 0.125F;
        position.transform.rotation[1] = -0.25F;
        position.transform.rotation[2] = 0.5F;
        position.direction.position[0] = 1.0F;
        position.direction.position[1] = -1.0F;
        position.direction.position[2] = 0.5F;
        position.direction.rotation[0] = -0.75F;
        position.direction.rotation[1] = 0.25F;
        position.direction.rotation[2] = 0.875F;
        return position;
    }

    OpenMWPS3::Tes3mp::PlayerPosition remoteProbePosition()
    {
        OpenMWPS3::Tes3mp::PlayerPosition position;
        position.transform.position[0] = 101.5F;
        position.transform.position[1] = 202.25F;
        position.transform.position[2] = -303.75F;
        position.transform.rotation[0] = -0.5F;
        position.transform.rotation[1] = 1.0F;
        position.transform.rotation[2] = 1.5F;
        position.direction.position[0] = -2.0F;
        position.direction.position[1] = 3.0F;
        position.direction.position[2] = -4.0F;
        position.direction.rotation[0] = 0.0625F;
        position.direction.rotation[1] = 0.125F;
        position.direction.rotation[2] = 0.25F;
        return position;
    }

    OpenMWPS3::Tes3mp::PlayerBaseInfo remoteProbeBaseInfo()
    {
        OpenMWPS3::Tes3mp::PlayerBaseInfo baseInfo;
        baseInfo.name = "Remote Tester";
        baseInfo.race = "Dark Elf";
        baseInfo.hair = "b_n_dark elf_m_hair_01";
        baseInfo.head = "b_n_dark elf_m_head_01";
        baseInfo.flags = 1;
        baseInfo.birthsign = "The Lady";
        return baseInfo;
    }

    OpenMWPS3::Tes3mp::PlayerBaseInfo localLoadedBaseInfo()
    {
        OpenMWPS3::Tes3mp::PlayerBaseInfo baseInfo;
        baseInfo.name = "Cell Tester";
        baseInfo.model = "base_anim.nif";
        baseInfo.race = "Dark Elf";
        baseInfo.hair = "b_n_dark elf_f_hair_01";
        baseInfo.head = "b_n_dark elf_f_head_01";
        baseInfo.flags = 1;
        baseInfo.birthsign = "The Steed";
        return baseInfo;
    }

    OpenMWPS3::Tes3mp::PlayerBaseInfo nativeLoadedBaseInfo()
    {
        OpenMWPS3::Tes3mp::PlayerBaseInfo baseInfo;
        baseInfo.name = "Native Tester";
        baseInfo.model = "base_anim.nif";
        baseInfo.race = "Dark Elf";
        baseInfo.hair = "b_n_dark elf_m_hair_01";
        baseInfo.head = "b_n_dark elf_m_head_01";
        baseInfo.flags = 1;
        baseInfo.birthsign = "The Lady";
        return baseInfo;
    }

    OpenMWPS3::Tes3mp::PlayerBaseInfo worldAnchorBaseInfo(
        const bool lifecycle = false)
    {
        OpenMWPS3::Tes3mp::PlayerBaseInfo baseInfo = nativeLoadedBaseInfo();
        baseInfo.name = lifecycle
            ? "WP897 Remote Lifecycle" : "WP896 Remote Actor";
        return baseInfo;
    }

    OpenMWPS3::Tes3mp::PlayerStatsDynamic localProbeStatsDynamic()
    {
        OpenMWPS3::Tes3mp::PlayerStatsDynamic stats;
        stats.stats[0] = { 100.0F, 112.5F, 87.25F, 1.5F, 0.25F };
        stats.stats[1] = { 55.0F, 61.25F, 40.5F, 2.75F, 0.5F };
        stats.stats[2] = { 200.0F, 225.5F, 150.75F, 3.125F, 0.75F };
        return stats;
    }

    OpenMWPS3::Tes3mp::PlayerStatsDynamic nativeProbeStatsDynamic()
    {
        OpenMWPS3::Tes3mp::PlayerStatsDynamic stats;
        stats.stats[0] = { 125.0F, 131.5F, 99.25F, 4.5F, 0.125F };
        stats.stats[1] = { 80.0F, 95.25F, 72.5F, 5.75F, 0.375F };
        stats.stats[2] = { 240.0F, 260.5F, 210.75F, 6.125F, 0.625F };
        return stats;
    }

    OpenMWPS3::Tes3mp::PlayerCell localProbeCell()
    {
        OpenMWPS3::Tes3mp::PlayerCell cell;
        cell.data.flags = 0;
        cell.data.gridX = 2;
        cell.data.gridY = -3;
        cell.name = "Balmora";
        cell.region = "West Gash Region";
        return cell;
    }

    OpenMWPS3::Tes3mp::PlayerCellChange localProbeCellChange()
    {
        OpenMWPS3::Tes3mp::PlayerCellChange cellChange;
        cellChange.cell = localProbeCell();
        cellChange.changingRegion = true;
        return cellChange;
    }

    OpenMWPS3::Tes3mp::PlayerCellChange remoteProbeCellChange()
    {
        OpenMWPS3::Tes3mp::PlayerCellChange cellChange;
        cellChange.cell.data.flags = 0;
        cellChange.cell.data.gridX = 5;
        cellChange.cell.data.gridY = -6;
        cellChange.cell.region = "Ascadian Isles Region";
        cellChange.previousPosition.position[0] = -11.5F;
        cellChange.previousPosition.position[1] = 22.25F;
        cellChange.previousPosition.position[2] = -33.125F;
        cellChange.changingRegion = true;
        return cellChange;
    }

    bool samePosition(const OpenMWPS3::Tes3mp::PlayerPosition& left,
        const OpenMWPS3::Tes3mp::PlayerPosition& right)
    {
        return std::memcmp(&left, &right, sizeof(left)) == 0;
    }

    bool sameBaseInfo(const OpenMWPS3::Tes3mp::PlayerBaseInfo& left,
        const OpenMWPS3::Tes3mp::PlayerBaseInfo& right)
    {
        return left.name == right.name && left.model == right.model
            && left.race == right.race && left.hair == right.hair
            && left.head == right.head && left.flags == right.flags
            && left.birthsign == right.birthsign
            && left.resetStats == right.resetStats;
    }

    bool sameStatsDynamic(
        const OpenMWPS3::Tes3mp::PlayerStatsDynamic& left,
        const OpenMWPS3::Tes3mp::PlayerStatsDynamic& right)
    {
        return left.changedMask == 0x07U && right.changedMask == 0x07U
            && std::memcmp(left.stats.data(), right.stats.data(),
                   sizeof(left.stats))
                == 0;
    }

    bool sameCell(const OpenMWPS3::Tes3mp::PlayerCell& left,
        const OpenMWPS3::Tes3mp::PlayerCell& right)
    {
        return std::memcmp(
                   &left.data, &right.data, sizeof(left.data))
                == 0
            && left.name == right.name && left.region == right.region;
    }

    bool sameCellChange(
        const OpenMWPS3::Tes3mp::PlayerCellChange& left,
        const OpenMWPS3::Tes3mp::PlayerCellChange& right)
    {
        return std::memcmp(
                   &left.cell.data, &right.cell.data, sizeof(left.cell.data))
                == 0
            && left.cell.name == right.cell.name
            && left.cell.region == right.cell.region
            && std::memcmp(&left.previousPosition, &right.previousPosition,
                   sizeof(left.previousPosition))
                == 0
            && left.changingRegion == right.changingRegion;
    }

    bool remoteActorMotionPolicyPasses()
    {
        OpenMWPS3::Tes3mp::PlayerTransform current;
        OpenMWPS3::Tes3mp::PlayerTransform target;
        target.position[0] = 60.0F;
        target.rotation[0] = 0.25F;
        target.rotation[2] = -0.5F;
        const OpenMWPS3::Tes3mp::RemoteActorMotionStep interpolated
            = OpenMWPS3::Tes3mp::stepRemoteActorMotion(
                current, target, 1.0F / 30.0F);
        if (!interpolated.valid || interpolated.snapped
            || interpolated.transform.position[0] != 30.0F
            || interpolated.transform.rotation[0] != target.rotation[0]
            || interpolated.transform.rotation[2] != target.rotation[2])
            return false;

        target.position[0] = 100.0F;
        const OpenMWPS3::Tes3mp::RemoteActorMotionStep snapped
            = OpenMWPS3::Tes3mp::stepRemoteActorMotion(
                current, target, 1.0F / 60.0F);
        if (!snapped.valid || !snapped.snapped
            || snapped.transform.position[0] != target.position[0])
            return false;

        target.position[1] = std::numeric_limits<float>::quiet_NaN();
        return !OpenMWPS3::Tes3mp::stepRemoteActorMotion(
                    current, target, 1.0F / 60.0F)
                    .valid;
    }

    void emit(const char* text)
    {
        std::fputs(text, stdout);
        std::fflush(stdout);
    }

    bool sendStream(RakNet::RakPeerInterface& peer, RakNet::BitStream& stream,
        const RakNet::AddressOrGUID destination)
    {
        return peer.Send(&stream, HIGH_PRIORITY, RELIABLE_ORDERED,
                   CHANNEL_SYSTEM, destination, false)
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

    bool publishLoadedWithRetry(
        const OpenMWPS3::Tes3mp::PlayerBaseInfo& baseInfo)
    {
        const auto started = std::chrono::steady_clock::now();
        while (!timedOut(started, 1000))
        {
            if (OpenMWPS3::Tes3mp::publishLocalPlayerLoaded(
                    baseInfo))
                return true;
            RakSleep(1);
        }
        return false;
    }

    int runServer()
    {
        auto* peer = RakNet::RakPeerInterface::GetInstance();
        peer->SetIncomingPassword(OpenMWPS3::Tes3mp::ConnectionPassword,
            static_cast<int>(
                std::strlen(OpenMWPS3::Tes3mp::ConnectionPassword)));
        RakNet::SocketDescriptor descriptor(
            OPENMW_PS3_TES3MP_SERVER_PORT, "0.0.0.0");
        if (peer->Startup(1, &descriptor, 1) != RakNet::CRABNET_STARTED)
        {
            emit("OPENMW_PS3_TES3MP_SERVER_END failures=1 stage=startup\n");
            RakNet::RakPeerInterface::DestroyInstance(peer);
            return 1;
        }
        peer->SetMaximumIncomingConnections(1);
        emit("OPENMW_PS3_TES3MP_SERVER_READY protocol=10 crabnet=7\n");

        bool preInit = false;
        bool handshake = false;
        bool acknowledgementSent = false;
        bool remoteBaseInfoSent = false;
        bool initialBaseInfoReceived = false;
        bool loadedBaseInfoReceived = false;
        bool loadedReceived = false;
        bool positionPacketSeen = false;
        bool positionDecoded = false;
        bool positionGuidMatched = false;
        bool positionStateMatched = false;
        bool positionReceived = false;
        bool remotePositionSent = false;
        bool cellChangePacketSeen = false;
        bool cellChangeDecoded = false;
        bool cellChangeGuidMatched = false;
        bool cellChangeStateMatched = false;
        bool cellChangeReceived = false;
        bool remoteCellChangeSent = false;
        bool remoteDisconnectSent = false;
        const auto started = std::chrono::steady_clock::now();
        auto loadedReceivedAt = started;
        while (!timedOut(started, ServerTimeoutMilliseconds)
            && (!loadedReceived
                || (!(remotePositionSent && remoteCellChangeSent
                          && remoteDisconnectSent)
                    && !timedOut(loadedReceivedAt,
                        PlayerStateGraceMilliseconds))))
        {
            for (RakNet::Packet* packet = peer->Receive(); packet != nullptr;
                 peer->DeallocatePacket(packet), packet = peer->Receive())
            {
                if (packet->length == 0)
                    continue;
                if (packet->data[0] == ID_GAME_PREINIT)
                {
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::PreInit decoded;
                    preInit = OpenMWPS3::Tes3mp::readPreInit(input, decoded)
                        && decoded.header.guid
                            == RakNet::UNASSIGNED_CRABNET_GUID
                        && sameDataFiles(
                            decoded.dataFiles, localProbeDataFiles());
                    if (!preInit)
                        continue;

                    RakNet::BitStream response;
                    OpenMWPS3::Tes3mp::writeEmptyPreInit(
                        response, packet->guid);
                    sendStream(*peer, response, packet->systemAddress);

                    RakNet::BitStream request;
                    OpenMWPS3::Tes3mp::writeHeader(
                        request, ID_SYSTEM_HANDSHAKE, packet->guid);
                    sendStream(*peer, request, packet->guid);
                }
                else if (packet->data[0] == ID_SYSTEM_HANDSHAKE)
                {
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::Handshake decoded;
                    handshake = OpenMWPS3::Tes3mp::readHandshake(
                                    input, decoded)
                        && decoded.header.guid == packet->guid
                        && decoded.playerName
                            == OpenMWPS3::Tes3mp::DefaultPlayerName
                        && decoded.serverPassword
                            == OpenMWPS3::Tes3mp::DefaultServerPassword;
                    if (!handshake)
                        continue;

                }
                else if (packet->data[0] == ID_PLAYER_BASEINFO)
                {
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::RemotePlayerBaseInfo baseInfo;
                    const bool decoded
                        = OpenMWPS3::Tes3mp::readPlayerBaseInfo(
                              input, baseInfo)
                        && baseInfo.guid == packet->guid.g;
                    if (decoded && sameBaseInfo(
                            baseInfo.state, localLoadedBaseInfo()))
                        loadedBaseInfoReceived = true;
                }
                else if (packet->data[0] == ID_LOADED
                    && loadedBaseInfoReceived)
                {
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::Header header;
                    loadedReceived = packet->length
                            == 1U + RakNet::RakNetGUID::size()
                        && OpenMWPS3::Tes3mp::readPlayerLoaded(input, header)
                        && header.guid == packet->guid;
                    if (!loadedReceived)
                        continue;
                    loadedReceivedAt = std::chrono::steady_clock::now();

                    // A stock TES3MP server introduces normal peers only after
                    // the joining client publishes base info and ID_LOADED.
                    RakNet::RakNetGUID remoteGuid;
                    remoteGuid.g = RemotePlayerGuid;
                    RakNet::BitStream remoteBaseInfo;
                    OpenMWPS3::Tes3mp::writePlayerBaseInfo(remoteBaseInfo,
                        remoteGuid, remoteProbeBaseInfo());
                    remoteBaseInfoSent = peer->Send(&remoteBaseInfo,
                        HIGH_PRIORITY, RELIABLE_ORDERED, CHANNEL_PLAYER,
                        packet->guid, false)
                        != 0;
                }
                else if (packet->data[0] == ID_PLAYER_POSITION
                    && loadedReceived)
                {
                    positionPacketSeen = true;
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::RemotePlayerPosition decoded;
                    positionDecoded
                        = OpenMWPS3::Tes3mp::readPlayerPosition(input, decoded);
                    positionGuidMatched
                        = positionDecoded && decoded.guid == packet->guid.g;
                    positionStateMatched = positionDecoded
                        && samePosition(decoded.state, localProbePosition());
                    positionReceived = positionDecoded && positionGuidMatched
                        && positionStateMatched;
                    if (positionDecoded && !positionStateMatched)
                    {
                        std::printf(
                            "OPENMW_PS3_TES3MP_SERVER_POSITION first=%a expected=%a\n",
                            static_cast<double>(
                                decoded.state.transform.position[0]),
                            static_cast<double>(
                                localProbePosition().transform.position[0]));
                        std::fflush(stdout);
                    }
                }
                else if (packet->data[0] == ID_PLAYER_CELL_CHANGE
                    && loadedReceived)
                {
                    cellChangePacketSeen = true;
                    RakNet::BitStream input(
                        packet->data, packet->length, false);
                    OpenMWPS3::Tes3mp::RemotePlayerCellChange decoded;
                    cellChangeDecoded
                        = OpenMWPS3::Tes3mp::readPlayerCellChange(
                            input, decoded);
                    cellChangeGuidMatched
                        = cellChangeDecoded && decoded.guid == packet->guid.g;
                    cellChangeStateMatched = cellChangeDecoded
                        && sameCellChange(
                            decoded.state, localProbeCellChange());
                    cellChangeReceived = cellChangeDecoded
                        && cellChangeGuidMatched && cellChangeStateMatched;
                    if (!positionReceived || !cellChangeReceived)
                        continue;

                    RakNet::RakNetGUID remoteGuid;
                    remoteGuid.g = RemotePlayerGuid;
                    RakNet::BitStream positionResponse;
                    OpenMWPS3::Tes3mp::writePlayerPosition(positionResponse,
                        remoteGuid, remoteProbePosition());
                    remotePositionSent = peer->Send(&positionResponse,
                        MEDIUM_PRIORITY, RELIABLE_ORDERED, CHANNEL_PLAYER,
                        packet->guid, false)
                        != 0;

                    RakNet::BitStream cellResponse;
                    OpenMWPS3::Tes3mp::writePlayerCellChange(cellResponse,
                        remoteGuid, remoteProbeCellChange());
                    remoteCellChangeSent = peer->Send(&cellResponse,
                        IMMEDIATE_PRIORITY, RELIABLE_ORDERED, CHANNEL_PLAYER,
                        packet->guid, false)
                        != 0;

                    // Give the client time to consume the complete snapshot before
                    // exercising the independently ordered system disconnect.
                    RakSleep(2000);
                    RakNet::BitStream disconnectResponse;
                    OpenMWPS3::Tes3mp::writePlayerDisconnect(
                        disconnectResponse, remoteGuid);
                    remoteDisconnectSent = sendStream(
                        *peer, disconnectResponse, packet->guid);
                }
            }
            RakSleep(1);
        }

        if (loadedReceived)
            RakSleep(250);
        peer->Shutdown(100);
        RakNet::RakPeerInterface::DestroyInstance(peer);
        const bool passed = preInit && handshake && loadedBaseInfoReceived
            && loadedReceived && remoteBaseInfoSent
            && positionReceived && remotePositionSent
            && cellChangeReceived && remoteCellChangeSent
            && remoteDisconnectSent;
        std::printf(
            "OPENMW_PS3_TES3MP_SERVER_END failures=%d preinit=%d handshake=%d ack=%d initial_baseinfo=%d local_baseinfo=%d loaded=%d remote_baseinfo=%d position=%d remote=%d position_seen=%d position_decoded=%d position_guid=%d position_state=%d cell=%d remote_cell=%d cell_seen=%d cell_decoded=%d cell_guid=%d cell_state=%d remote_disconnect=%d\n",
            passed ? 0 : 1, preInit ? 1 : 0,
            handshake ? 1 : 0, acknowledgementSent ? 1 : 0,
            initialBaseInfoReceived ? 1 : 0,
            loadedBaseInfoReceived ? 1 : 0, loadedReceived ? 1 : 0,
            remoteBaseInfoSent ? 1 : 0,
            positionReceived ? 1 : 0,
            remotePositionSent ? 1 : 0, positionPacketSeen ? 1 : 0,
            positionDecoded ? 1 : 0, positionGuidMatched ? 1 : 0,
            positionStateMatched ? 1 : 0, cellChangeReceived ? 1 : 0,
            remoteCellChangeSent ? 1 : 0, cellChangePacketSeen ? 1 : 0,
            cellChangeDecoded ? 1 : 0, cellChangeGuidMatched ? 1 : 0,
            cellChangeStateMatched ? 1 : 0,
            remoteDisconnectSent ? 1 : 0);
        std::fflush(stdout);
        return passed ? 0 : 1;
    }

    int runClient()
    {
        emit("OPENMW_PS3_TES3MP_PROBE_BEGIN version=0.8.1 protocol=10 crabnet=7\n");
        const bool actorMotionPolicy = remoteActorMotionPolicyPasses();
        OpenMWPS3::Tes3mp::Endpoint endpoint;
        endpoint.host = OPENMW_PS3_TES3MP_SERVER_HOST;
        endpoint.port = OPENMW_PS3_TES3MP_SERVER_PORT;
        endpoint.dataFiles = localProbeDataFiles();
        OpenMWPS3::Tes3mp::Session session;
        const auto result = session.start(endpoint);
        std::printf(
            "OPENMW_PS3_TES3MP_PROBE_CONNECT host=%s port=%u result=%d startup=%d network=%d status=%s\n",
            endpoint.host.c_str(), static_cast<unsigned>(endpoint.port),
            result.connectResult, result.peerStartupResult,
            result.networkResult,
            OpenMWPS3::Tes3mp::startupStatusName(result.status));
        for (std::size_t index = 0; index < result.packetCount; ++index)
            std::printf("OPENMW_PS3_TES3MP_PROBE_PACKET id=%u\n",
                static_cast<unsigned>(result.packetIds[index]));
        OpenMWPS3::Tes3mp::bindGameplaySession(session);
        const auto localPosition = localProbePosition();
        const bool directionPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerDirection(
                localPosition.direction);
        const bool cellPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerCell(localProbeCell());
        const bool statsPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                localProbeStatsDynamic());
        const bool preLoadedFrameHealthy
            = OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                localPosition.transform, 0.016F);
        const auto preLoadedStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool preLoadedStateGated = preLoadedFrameHealthy
            && preLoadedStats.positionSendAttempts == 0
            && preLoadedStats.positionSends == 0
            && preLoadedStats.cellChangeSendAttempts == 0
            && preLoadedStats.cellChangeSends == 0;
        const bool loadedPublished
            = publishLoadedWithRetry(localLoadedBaseInfo());
        bool remotePositionReceived = false;
        bool remoteGuidMatched = false;
        bool remoteStateMatched = false;
        bool remoteCellChangeReceived = false;
        bool remoteCellGuidMatched = false;
        bool remoteCellStateMatched = false;
        bool remoteIdentityReady = false;
        const auto stateStarted = std::chrono::steady_clock::now();
        while (loadedPublished && directionPublished && cellPublished
            && statsPublished
            && !timedOut(stateStarted, 12000)
            && (!remotePositionReceived || !remoteCellChangeReceived))
        {
            static_cast<void>(OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                localPosition.transform, 0.016F));
            OpenMWPS3::Tes3mp::RemotePlayerPosition remotePosition;
            if (OpenMWPS3::Tes3mp::consumeRemotePlayerPosition(
                    remotePosition))
            {
                remotePositionReceived = true;
                remoteGuidMatched = remotePosition.guid == RemotePlayerGuid;
                remoteStateMatched = samePosition(
                    remotePosition.state, remoteProbePosition());
            }
            OpenMWPS3::Tes3mp::RemotePlayerCellChange remoteCellChange;
            if (OpenMWPS3::Tes3mp::consumeRemotePlayerCellChange(
                    remoteCellChange))
            {
                remoteCellChangeReceived = true;
                remoteCellGuidMatched
                    = remoteCellChange.guid == RemotePlayerGuid;
                remoteCellStateMatched = sameCellChange(
                    remoteCellChange.state, remoteProbeCellChange());
            }
            if (!session.active())
                break;
            if (!remotePositionReceived || !remoteCellChangeReceived)
                RakSleep(1);
        }
        OpenMWPS3::Tes3mp::RemotePlayerSnapshot remoteSnapshot;
        remoteIdentityReady
            = OpenMWPS3::Tes3mp::consumeRemotePlayerSnapshotUpdate(
                  remoteSnapshot)
            && remoteSnapshot.guid == RemotePlayerGuid
            && remoteSnapshot.hasBaseInfo && remoteSnapshot.hasPosition
            && remoteSnapshot.hasCell && remoteSnapshot.revision == 3
            && sameBaseInfo(
                remoteSnapshot.baseInfo, remoteProbeBaseInfo())
            && samePosition(
                remoteSnapshot.position, remoteProbePosition())
            && sameCell(remoteSnapshot.cell, remoteProbeCellChange().cell);
        OpenMWPS3::Tes3mp::RemotePlayerSnapshot unexpectedSnapshot;
        const bool registryDrained
            = !OpenMWPS3::Tes3mp::consumeRemotePlayerSnapshotUpdate(
                unexpectedSnapshot);
        bool remoteDisconnected = false;
        const auto disconnectStarted = std::chrono::steady_clock::now();
        while (!timedOut(disconnectStarted, 12000) && !remoteDisconnected)
        {
            static_cast<void>(OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                localPosition.transform, 0.016F));
            std::uint64_t disconnectedGuid = 0;
            if (OpenMWPS3::Tes3mp::consumeRemotePlayerDisconnect(
                    disconnectedGuid))
                remoteDisconnected = disconnectedGuid == RemotePlayerGuid;
            if (!session.active())
                break;
            if (!remoteDisconnected)
                RakSleep(1);
        }
        const auto registryStats
            = OpenMWPS3::Tes3mp::remotePlayerRegistryStats();
        const auto bridgeStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool positionSent = bridgeStats.positionSends == 1
            && bridgeStats.positionSendFailures == 0;
        const bool cellChangeSent = bridgeStats.cellChangeSends == 1
            && bridgeStats.cellChangeSendFailures == 0;
        const bool cellStateSent = bridgeStats.cellStateSends == 1
            && bridgeStats.cellStateSendFailures == 0;
        const bool loadedSent = bridgeStats.localBaseInfoPublished
            && bridgeStats.localPlayerLoaded
            && bridgeStats.baseInfoSendAttempts == 1
            && bridgeStats.baseInfoSends == 1
            && bridgeStats.baseInfoSendFailures == 0
            && bridgeStats.loadedSendAttempts == 1
            && bridgeStats.loadedSends == 1
            && bridgeStats.loadedSendFailures == 0;
        OpenMWPS3::Tes3mp::unbindGameplaySession();
        const bool passed = result.passed() && session.active()
            && preLoadedStateGated && loadedPublished && loadedSent
            && directionPublished && cellPublished && positionSent
            && cellChangeSent && cellStateSent && remotePositionReceived
            && remoteGuidMatched
            && remoteStateMatched && remoteCellChangeReceived
            && remoteCellGuidMatched && remoteCellStateMatched
            && remoteIdentityReady && registryDrained && remoteDisconnected
            && result.queuedPlayerEvents == 0
            && bridgeStats.positionReceives == 1
            && bridgeStats.cellChangeReceives == 1
            && bridgeStats.baseInfoReceives == 1
            && bridgeStats.remoteDisconnects == 1
            && bridgeStats.remotePlayers == 0
            && bridgeStats.remoteRegistryDrops == 0
            && registryStats.players == 0
            && registryStats.coalescedUpdates == 2
            && registryStats.disconnectEvents == 1
            && registryStats.unknownDisconnects == 0
            && registryStats.disconnectQueueDrops == 0
            && registryStats.capacityDrops == 0
            && actorMotionPolicy
            && bridgeStats.malformedPackets == 0
            && bridgeStats.connectionLosses == 0;
        std::printf(
            "OPENMW_PS3_TES3MP_PROBE_RESULT passed=%d connected=%d preinit=%d request=%d response=%d ack=%d initial_baseinfo=%d startup_queue_empty=%d preload_gated=%d local_baseinfo=%d loaded=%d position_sent=%d remote=%d remote_guid=%d state=%d cell_sent=%d remote_cell=%d remote_cell_guid=%d cell_state=%d identity=%d disconnect=%d actor_motion=%d bridge=%d\n",
            passed ? 1 : 0, result.connectionAccepted ? 1 : 0,
            result.preInitAccepted ? 1 : 0,
            result.handshakeRequested ? 1 : 0,
            result.handshakeSent ? 1 : 0,
            result.acknowledgement ? 1 : 0,
            result.baseInfoSent ? 1 : 0,
            result.queuedPlayerEvents == 0 ? 1 : 0,
            preLoadedStateGated ? 1 : 0,
            bridgeStats.localBaseInfoPublished ? 1 : 0,
            bridgeStats.localPlayerLoaded ? 1 : 0,
            positionSent ? 1 : 0,
            remotePositionReceived ? 1 : 0, remoteGuidMatched ? 1 : 0,
            remoteStateMatched ? 1 : 0, cellChangeSent ? 1 : 0,
            remoteCellChangeReceived ? 1 : 0,
            remoteCellGuidMatched ? 1 : 0,
            remoteCellStateMatched ? 1 : 0,
            remoteIdentityReady ? 1 : 0,
            remoteDisconnected ? 1 : 0,
            actorMotionPolicy ? 1 : 0,
            loadedPublished && loadedSent && directionPublished
                    && bridgeStats.positionSends == 1
                    && bridgeStats.positionReceives == 1
                    && bridgeStats.cellChangeSends == 1
                    && bridgeStats.cellStateSends == 1
                    && bridgeStats.cellChangeReceives == 1
                    && bridgeStats.baseInfoReceives == 1
                    && bridgeStats.remoteDisconnects == 1
                    && bridgeStats.remotePlayers == 0
                ? 1 : 0);
        std::printf("OPENMW_PS3_TES3MP_PROBE_END failures=%d\n",
            passed ? 0 : 1);
        std::fflush(stdout);
        return passed ? 0 : 1;
    }

    int runStockServerSmokeClient()
    {
        emit("OPENMW_PS3_TES3MP_STOCK_BEGIN version=0.8.1 protocol=10 crabnet=7 plugins=3\n");
        OpenMWPS3::Tes3mp::Endpoint endpoint;
        endpoint.host = OPENMW_PS3_TES3MP_SERVER_HOST;
        endpoint.port = OPENMW_PS3_TES3MP_SERVER_PORT;
        endpoint.dataFiles = localProbeDataFiles();
        OpenMWPS3::Tes3mp::Session session;
        const auto result = session.start(endpoint);
        std::printf(
            "OPENMW_PS3_TES3MP_STOCK_CONNECT host=%s port=%u result=%d startup=%d network=%d status=%s\n",
            endpoint.host.c_str(), static_cast<unsigned>(endpoint.port),
            result.connectResult, result.peerStartupResult,
            result.networkResult,
            OpenMWPS3::Tes3mp::startupStatusName(result.status));
        for (std::size_t index = 0; index < result.packetCount; ++index)
            std::printf("OPENMW_PS3_TES3MP_STOCK_PACKET id=%u\n",
                static_cast<unsigned>(result.packetIds[index]));

        // TES3MP has no explicit handshake acknowledgement. Its real client
        // naturally spends much longer than this entering the world before
        // publishing player packets, so keep the synthetic smoke from racing
        // the independently ordered player channel ahead of the handshake.
        if (result.passed())
            RakSleep(250);

        OpenMWPS3::Tes3mp::bindGameplaySession(session);
        const auto localPosition = localProbePosition();
        const bool directionPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerDirection(
                localPosition.direction);
        const bool cellPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerCell(localProbeCell());
        const bool statsPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                localProbeStatsDynamic());
        const bool preLoadedFrameHealthy
            = OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                localPosition.transform, 0.016F);
        const auto preLoadedStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool preLoadedStateGated = preLoadedFrameHealthy
            && preLoadedStats.positionSendAttempts == 0
            && preLoadedStats.cellChangeSendAttempts == 0;
        const bool loadedPublished
            = publishLoadedWithRetry(localLoadedBaseInfo());
        bool framesHealthy = loadedPublished;
        const auto smokeStarted = std::chrono::steady_clock::now();
        while (framesHealthy && session.active()
            && !timedOut(smokeStarted, 3000))
        {
            framesHealthy
                = OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                    localPosition.transform, 0.016F);
            if (framesHealthy)
                RakSleep(1);
        }
        const auto bridgeStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool loadedSent = bridgeStats.localBaseInfoPublished
            && bridgeStats.localPlayerLoaded
            && bridgeStats.baseInfoSendAttempts == 1
            && bridgeStats.baseInfoSends == 1
            && bridgeStats.baseInfoSendFailures == 0
            && bridgeStats.loadedSendAttempts == 1
            && bridgeStats.loadedSends == 1
            && bridgeStats.loadedSendFailures == 0;
        const bool playerStateSent = bridgeStats.positionSends == 1
            && bridgeStats.positionSendFailures == 0
            && bridgeStats.cellChangeSends == 1
            && bridgeStats.cellChangeSendFailures == 0
            && bridgeStats.cellStateSends == 1
            && bridgeStats.cellStateSendFailures == 0;
        const bool passed = result.passed() && session.active()
            && result.queuedPlayerEvents == 0
            && directionPublished && cellPublished && statsPublished
            && preLoadedStateGated && loadedPublished && loadedSent
            && framesHealthy && playerStateSent
            && bridgeStats.statsDynamicSends == 1
            && bridgeStats.statsDynamicSendFailures == 0
            && bridgeStats.localDataRequests == 4
            && bridgeStats.localDataResponses == 4
            && bridgeStats.localDataResponseFailures == 0
            && bridgeStats.malformedPackets == 0
            && bridgeStats.connectionLosses == 0;
        std::printf(
            "OPENMW_PS3_TES3MP_STOCK_RESULT passed=%d connected=%d preinit=%d request=%d response=%d ack=%d initial_baseinfo=%d preload_gated=%d local_baseinfo=%d loaded=%d stats=%d position=%d cell=%d cell_state=%d requests=%llu responses=%llu request_failures=%llu active=%d malformed=%u losses=%u\n",
            passed ? 1 : 0, result.connectionAccepted ? 1 : 0,
            result.preInitAccepted ? 1 : 0,
            result.handshakeRequested ? 1 : 0,
            result.handshakeSent ? 1 : 0,
            result.acknowledgement ? 1 : 0,
            result.baseInfoSent ? 1 : 0,
            preLoadedStateGated ? 1 : 0,
            bridgeStats.localBaseInfoPublished ? 1 : 0,
            bridgeStats.localPlayerLoaded ? 1 : 0,
            bridgeStats.statsDynamicSends == 1 ? 1 : 0,
            bridgeStats.positionSends == 1 ? 1 : 0,
            bridgeStats.cellChangeSends == 1 ? 1 : 0,
            bridgeStats.cellStateSends == 1 ? 1 : 0,
            static_cast<unsigned long long>(
                bridgeStats.localDataRequests),
            static_cast<unsigned long long>(
                bridgeStats.localDataResponses),
            static_cast<unsigned long long>(
                bridgeStats.localDataResponseFailures),
            session.active() ? 1 : 0,
            bridgeStats.malformedPackets,
            bridgeStats.connectionLosses);
        std::printf("OPENMW_PS3_TES3MP_STOCK_END failures=%d\n",
            passed ? 0 : 1);
        std::fflush(stdout);
        OpenMWPS3::Tes3mp::unbindGameplaySession();
        return passed ? 0 : 1;
    }

    int runStockServerInteropClient(const bool anchor)
    {
        const char* const role = anchor ? "anchor" : "peer";
        const OpenMWPS3::Tes3mp::PlayerBaseInfo localBaseInfo
            = anchor ? nativeLoadedBaseInfo() : localLoadedBaseInfo();
        const OpenMWPS3::Tes3mp::PlayerPosition localPosition
            = anchor ? remoteProbePosition() : localProbePosition();
        const OpenMWPS3::Tes3mp::PlayerStatsDynamic localStatsDynamic
            = anchor ? nativeProbeStatsDynamic() : localProbeStatsDynamic();
        OpenMWPS3::Tes3mp::PlayerStatsDynamic initialStatsDynamic
            = localStatsDynamic;
        if (!anchor)
        {
            initialStatsDynamic.stats[0].current -= 1.0F;
            initialStatsDynamic.stats[1].current -= 2.0F;
            initialStatsDynamic.stats[2].current -= 4.0F;
        }
        const OpenMWPS3::Tes3mp::PlayerBaseInfo expectedBaseInfo
            = anchor ? localLoadedBaseInfo() : nativeLoadedBaseInfo();
        const OpenMWPS3::Tes3mp::PlayerPosition expectedPosition
            = anchor ? localProbePosition() : remoteProbePosition();
        const OpenMWPS3::Tes3mp::PlayerStatsDynamic expectedStatsDynamic
            = anchor ? localProbeStatsDynamic() : nativeProbeStatsDynamic();
        const OpenMWPS3::Tes3mp::PlayerCell expectedCell = localProbeCell();
        std::printf(
            "OPENMW_PS3_TES3MP_INTEROP_BEGIN role=%s version=0.8.1 protocol=10 crabnet=7 plugins=3\n",
            role);

        OpenMWPS3::Tes3mp::Endpoint endpoint;
        endpoint.host = OPENMW_PS3_TES3MP_SERVER_HOST;
        endpoint.port = OPENMW_PS3_TES3MP_SERVER_PORT;
        endpoint.playerName = localBaseInfo.name;
        endpoint.dataFiles = localProbeDataFiles();
        OpenMWPS3::Tes3mp::Session session;
        const auto result = session.start(endpoint);
        std::printf(
            "OPENMW_PS3_TES3MP_INTEROP_CONNECT role=%s host=%s port=%u result=%d startup=%d network=%d status=%s\n",
            role, endpoint.host.c_str(), static_cast<unsigned>(endpoint.port),
            result.connectResult, result.peerStartupResult,
            result.networkResult,
            OpenMWPS3::Tes3mp::startupStatusName(result.status));
        for (std::size_t index = 0; index < result.packetCount; ++index)
            std::printf(
                "OPENMW_PS3_TES3MP_INTEROP_PACKET role=%s id=%u\n", role,
                static_cast<unsigned>(result.packetIds[index]));

        if (result.passed())
            RakSleep(250);
        OpenMWPS3::Tes3mp::bindGameplaySession(session);
        const bool directionPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerDirection(
                localPosition.direction);
        const bool cellPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerCell(localProbeCell());
        const bool statsPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                initialStatsDynamic);
        const bool preLoadedFrameHealthy
            = OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                localPosition.transform, 0.016F);
        const auto preLoadedStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool preLoadedStateGated = preLoadedFrameHealthy
            && preLoadedStats.positionSendAttempts == 0
            && preLoadedStats.cellChangeSendAttempts == 0;
        const bool loadedPublished = publishLoadedWithRetry(localBaseInfo);

        bool framesHealthy = loadedPublished;
        bool remoteIdentity = false;
        bool remotePosition = false;
        bool remoteStatsDynamic = false;
        bool remoteCell = false;
        bool remoteDisconnected = false;
        std::uint64_t remoteGuid = 0;
        bool finalStatsPublished = anchor;
        std::chrono::steady_clock::time_point remoteCompletedAt;
        const auto interopStarted = std::chrono::steady_clock::now();
        const unsigned interopTimeoutMilliseconds = anchor ? 90000 : 20000;
        while (framesHealthy && session.active()
            && !timedOut(interopStarted, interopTimeoutMilliseconds))
        {
            framesHealthy
                = OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                    localPosition.transform, 0.016F);

            if (!anchor && !finalStatsPublished
                && std::chrono::steady_clock::now() - interopStarted
                    >= std::chrono::milliseconds(500))
                finalStatsPublished
                    = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                        localStatsDynamic);

            OpenMWPS3::Tes3mp::RemotePlayerSnapshot update;
            while (OpenMWPS3::Tes3mp::consumeRemotePlayerSnapshotUpdate(
                update))
            {
                if (update.hasBaseInfo
                    && update.baseInfo.name == expectedBaseInfo.name)
                    remoteGuid = update.guid;
            }
            if (remoteGuid != 0)
            {
                OpenMWPS3::Tes3mp::RemotePlayerSnapshot snapshot;
                if (OpenMWPS3::Tes3mp::getRemotePlayerSnapshot(
                        remoteGuid, snapshot))
                {
                    remoteIdentity = snapshot.hasBaseInfo
                        && sameBaseInfo(
                            snapshot.baseInfo, expectedBaseInfo);
                    remotePosition = snapshot.hasPosition
                        && samePosition(
                            snapshot.position, expectedPosition);
                    remoteStatsDynamic = snapshot.hasStatsDynamic
                        && sameStatsDynamic(snapshot.statsDynamic,
                            expectedStatsDynamic);
                    remoteCell = snapshot.hasCell
                        && sameCell(snapshot.cell, expectedCell);
                }
            }

            if (remoteIdentity && remoteStatsDynamic && remotePosition
                && remoteCell
                && remoteCompletedAt
                    == std::chrono::steady_clock::time_point {})
                remoteCompletedAt = std::chrono::steady_clock::now();

            std::uint64_t disconnectedGuid = 0;
            while (OpenMWPS3::Tes3mp::consumeRemotePlayerDisconnect(
                disconnectedGuid))
            {
                if (remoteGuid != 0 && disconnectedGuid == remoteGuid)
                    remoteDisconnected = true;
            }

            if (anchor && remoteDisconnected)
                break;
            if (!anchor
                && remoteCompletedAt
                    != std::chrono::steady_clock::time_point {}
                && std::chrono::steady_clock::now() - remoteCompletedAt
                    >= std::chrono::milliseconds(3000))
                break;
            if (framesHealthy)
                RakSleep(1);
        }

        const auto bridgeStats
            = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const auto registryStats
            = OpenMWPS3::Tes3mp::remotePlayerRegistryStats();
        const bool localStateSent = bridgeStats.localBaseInfoPublished
            && bridgeStats.localPlayerLoaded
            && bridgeStats.baseInfoSends == 1
            && bridgeStats.loadedSends == 1
            && bridgeStats.positionSends == 1
            && bridgeStats.cellChangeSends == 1
            && bridgeStats.cellStateSends == 1
            && bridgeStats.statsDynamicSends == (anchor ? 1U : 2U)
            && bridgeStats.baseInfoSendFailures == 0
            && bridgeStats.loadedSendFailures == 0
            && bridgeStats.positionSendFailures == 0
            && bridgeStats.cellChangeSendFailures == 0
            && bridgeStats.cellStateSendFailures == 0;
        const bool requestsAnswered = bridgeStats.localDataRequests == 4
            && bridgeStats.localDataResponses == 4
            && bridgeStats.localDataResponseFailures == 0;
        const bool registryState = anchor
            ? registryStats.players == 0
                && registryStats.disconnectEvents == 1
                && registryStats.unknownDisconnects == 0
            : registryStats.players == 1
                && registryStats.disconnectEvents == 0;
        const bool activeBeforeStop = session.active();
        const bool passed = result.passed() && activeBeforeStop
            && result.queuedPlayerEvents == 0
            && directionPublished && cellPublished && statsPublished
            && finalStatsPublished && preLoadedStateGated && loadedPublished
            && framesHealthy
            && localStateSent && requestsAnswered
            && remoteGuid != 0 && remoteIdentity && remoteStatsDynamic
            && remotePosition && remoteCell
            && (!anchor || remoteDisconnected) && registryState
            && bridgeStats.baseInfoReceives >= 1
            && bridgeStats.statsDynamicReceives >= 1
            && bridgeStats.positionReceives >= 1
            && bridgeStats.cellChangeReceives >= 1
            && bridgeStats.remoteRegistryDrops == 0
            && bridgeStats.malformedPackets == 0
            && bridgeStats.connectionLosses == 0;

        // Close before publishing the peer result so the independently
        // running anchor can prove the official server's disconnect fanout
        // before an RPCS3 harness terminates the guest process.
        OpenMWPS3::Tes3mp::unbindGameplaySession();
        session.stop();
        RakSleep(250);
        std::printf(
            "OPENMW_PS3_TES3MP_INTEROP_RESULT passed=%d role=%s connected=%d preinit=%d request=%d response=%d preload_gated=%d local_baseinfo=%d loaded=%d stats=%d position=%d cell=%d cell_state=%d requests=%llu responses=%llu request_failures=%llu remote_guid=%d remote_identity=%d remote_stats=%d remote_position=%d remote_cell=%d remote_disconnect=%d registry=%llu base_receives=%llu stats_receives=%llu position_receives=%llu cell_receives=%llu active=%d malformed=%u losses=%u\n",
            passed ? 1 : 0, role,
            result.connectionAccepted ? 1 : 0,
            result.preInitAccepted ? 1 : 0,
            result.handshakeRequested ? 1 : 0,
            result.handshakeSent ? 1 : 0,
            preLoadedStateGated ? 1 : 0,
            bridgeStats.localBaseInfoPublished ? 1 : 0,
            bridgeStats.localPlayerLoaded ? 1 : 0,
            bridgeStats.statsDynamicSends == (anchor ? 1U : 2U) ? 1 : 0,
            bridgeStats.positionSends == 1 ? 1 : 0,
            bridgeStats.cellChangeSends == 1 ? 1 : 0,
            bridgeStats.cellStateSends == 1 ? 1 : 0,
            static_cast<unsigned long long>(
                bridgeStats.localDataRequests),
            static_cast<unsigned long long>(
                bridgeStats.localDataResponses),
            static_cast<unsigned long long>(
                bridgeStats.localDataResponseFailures),
            remoteGuid != 0 ? 1 : 0, remoteIdentity ? 1 : 0,
            remoteStatsDynamic ? 1 : 0, remotePosition ? 1 : 0,
            remoteCell ? 1 : 0,
            remoteDisconnected ? 1 : 0,
            static_cast<unsigned long long>(registryStats.players),
            static_cast<unsigned long long>(
                bridgeStats.baseInfoReceives),
            static_cast<unsigned long long>(
                bridgeStats.statsDynamicReceives),
            static_cast<unsigned long long>(
                bridgeStats.positionReceives),
            static_cast<unsigned long long>(
                bridgeStats.cellChangeReceives),
            activeBeforeStop ? 1 : 0,
            bridgeStats.malformedPackets,
            bridgeStats.connectionLosses);
        std::printf(
            "OPENMW_PS3_TES3MP_INTEROP_END role=%s failures=%d\n", role,
            passed ? 0 : 1);
        std::fflush(stdout);
        return passed ? 0 : 1;
    }

    int runStockWorldAnchorClient(
        const unsigned startupDelayMilliseconds = 0,
        const unsigned readyLingerMilliseconds = 0,
        const bool exerciseLifecycle = false,
        const bool requireExteriorCell = false,
        const unsigned lifecycleUpdateCount = 1,
        const unsigned lifecycleUpdateIntervalMilliseconds = 0)
    {
        constexpr unsigned WorldAnchorTimeoutMilliseconds = 600000;
        constexpr unsigned LifecycleActorSettleMilliseconds = 5000;
        constexpr float SustainedLifecycleDeltaY = 4.0F;
        const unsigned expectedLifecycleUpdates
            = exerciseLifecycle ? lifecycleUpdateCount : 0;
        std::printf(
            "OPENMW_PS3_TES3MP_WORLD_ANCHOR_BEGIN schema=1 "
            "version=0.8.1 protocol=10 crabnet=7 startup_delay_ms=%u "
            "ready_linger_ms=%u lifecycle=%d lifecycle_settle_ms=%u "
            "target_exterior=%d lifecycle_updates=%u "
            "lifecycle_interval_ms=%u\n",
            startupDelayMilliseconds, readyLingerMilliseconds,
            exerciseLifecycle ? 1 : 0,
            exerciseLifecycle ? LifecycleActorSettleMilliseconds : 0,
            requireExteriorCell ? 1 : 0, expectedLifecycleUpdates,
            lifecycleUpdateIntervalMilliseconds);
        std::fflush(stdout);
        if (startupDelayMilliseconds != 0)
            RakSleep(startupDelayMilliseconds);

        OpenMWPS3::Tes3mp::Endpoint endpoint;
        const OpenMWPS3::Tes3mp::PlayerBaseInfo anchorBaseInfo
            = worldAnchorBaseInfo(exerciseLifecycle);
        endpoint.host = OPENMW_PS3_TES3MP_SERVER_HOST;
        endpoint.port = OPENMW_PS3_TES3MP_SERVER_PORT;
        endpoint.playerName = anchorBaseInfo.name;
        endpoint.accountPassword = "openmw-ps3-wp1051-diagnostic";
        endpoint.dataFiles = localProbeDataFiles();
        OpenMWPS3::Tes3mp::Session session;
        const auto result = session.start(endpoint);
        std::printf(
            "OPENMW_PS3_TES3MP_WORLD_ANCHOR_CONNECT schema=1 host=%s "
            "port=%u connected=%d preinit=%d request=%d response=%d "
            "status=%s\n",
            endpoint.host.c_str(), static_cast<unsigned>(endpoint.port),
            result.connectionAccepted ? 1 : 0,
            result.preInitAccepted ? 1 : 0,
            result.handshakeRequested ? 1 : 0,
            result.handshakeSent ? 1 : 0,
            OpenMWPS3::Tes3mp::startupStatusName(result.status));
        std::fflush(stdout);
        if (!result.passed())
            return 1;

        RakSleep(250);
        OpenMWPS3::Tes3mp::bindGameplaySession(session);
        const bool statsPublished
            = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                nativeProbeStatsDynamic());
        const bool loadedPublished
            = publishLoadedWithRetry(anchorBaseInfo);

        bool healthy = statsPublished && loadedPublished;
        bool ready = false;
        bool remoteDisconnected = false;
        bool readyLingerStarted = false;
        bool lifecycleUpdateReady = !exerciseLifecycle;
        bool lifecycleUpdateInFlight = false;
        bool lifecycleUpdateWaitReported = false;
        bool lifecycleStatsPublished = !exerciseLifecycle;
        unsigned lifecycleUpdatesCompleted = 0;
        float lifecycleDeltaY = 0.0F;
        std::uint64_t remoteGuid = 0;
        std::uint64_t readyPositionSends = 0;
        std::uint64_t readyStatsSends = 0;
        OpenMWPS3::Tes3mp::PlayerPosition targetPosition;
        OpenMWPS3::Tes3mp::PlayerCell targetCell;
        bool targetCellReady = false;
        OpenMWPS3::Tes3mp::PlayerStatsDynamic lifecycleStats
            = nativeProbeStatsDynamic();
        lifecycleStats.stats[0].current = 73.25F;
        const auto started = std::chrono::steady_clock::now();
        std::chrono::steady_clock::time_point readyAt;
        std::chrono::steady_clock::time_point lifecycleUpdateStartedAt;
        while (healthy && session.active()
            && !timedOut(started, WorldAnchorTimeoutMilliseconds))
        {
            OpenMWPS3::Tes3mp::RemotePlayerSnapshot update;
            while (OpenMWPS3::Tes3mp::consumeRemotePlayerSnapshotUpdate(
                update))
            {
                if (update.hasBaseInfo
                    && update.baseInfo.name != anchorBaseInfo.name)
                    remoteGuid = update.guid;
            }

            if (!ready && remoteGuid != 0)
            {
                OpenMWPS3::Tes3mp::RemotePlayerSnapshot snapshot;
                if (OpenMWPS3::Tes3mp::getRemotePlayerSnapshot(
                        remoteGuid, snapshot)
                    && snapshot.hasBaseInfo && snapshot.hasPosition
                    && snapshot.hasCell
                    && (!requireExteriorCell
                        || (snapshot.cell.name.empty()
                            && snapshot.cell.data.gridX == 16
                            && snapshot.cell.data.gridY == 4)))
                {
                    targetPosition = snapshot.position;
                    targetPosition.transform.position[1] += 96.0F;
                    targetPosition.direction = {};
                    targetCell = snapshot.cell;
                    targetCellReady = true;
                    const bool directionPublished
                        = OpenMWPS3::Tes3mp::publishLocalPlayerDirection(
                            targetPosition.direction);
                    const bool cellPublished
                        = OpenMWPS3::Tes3mp::publishLocalPlayerCell(
                            targetCell);
                    healthy = directionPublished && cellPublished;
                }
            }

            const OpenMWPS3::Tes3mp::PlayerTransform& transform
                = ready || targetCellReady
                ? targetPosition.transform
                : OpenMWPS3::Tes3mp::PlayerTransform {};
            healthy = healthy
                && OpenMWPS3::Tes3mp::updateLocalPlayerTransform(
                    transform, 0.016F);
            const auto bridgeStats
                = OpenMWPS3::Tes3mp::gameplayBridgeStats();
            if (!ready && targetCellReady
                && bridgeStats.positionSends >= 1
                && bridgeStats.cellChangeSends >= 1
                && bridgeStats.cellStateSends >= 1)
            {
                ready = true;
                const std::string cellDescription = targetCell.name.empty()
                    ? std::to_string(targetCell.data.gridX) + ","
                        + std::to_string(targetCell.data.gridY)
                    : targetCell.name;
                std::printf(
                    "OPENMW_PS3_TES3MP_WORLD_ANCHOR_READY schema=1 "
                    "peer_guid=%llu cell=%s x=%.3f y=%.3f z=%.3f "
                    "position_sends=%llu cell_sends=%llu cell_state_sends=%llu\n",
                    static_cast<unsigned long long>(remoteGuid),
                    cellDescription.c_str(),
                    targetPosition.transform.position[0],
                    targetPosition.transform.position[1],
                    targetPosition.transform.position[2],
                    static_cast<unsigned long long>(bridgeStats.positionSends),
                    static_cast<unsigned long long>(bridgeStats.cellChangeSends),
                    static_cast<unsigned long long>(bridgeStats.cellStateSends));
                std::fflush(stdout);
                readyPositionSends = bridgeStats.positionSends;
                readyStatsSends = bridgeStats.statsDynamicSends;
                readyLingerStarted = !exerciseLifecycle
                    && readyLingerMilliseconds != 0;
                readyAt = std::chrono::steady_clock::now();
            }

            const unsigned lifecycleWaitMilliseconds
                = lifecycleUpdatesCompleted == 0
                ? LifecycleActorSettleMilliseconds
                : lifecycleUpdateIntervalMilliseconds;
            if (ready && exerciseLifecycle && !lifecycleUpdateInFlight
                && lifecycleUpdatesCompleted < expectedLifecycleUpdates
                && timedOut(readyAt, lifecycleWaitMilliseconds))
            {
                readyPositionSends = bridgeStats.positionSends;
                readyStatsSends = bridgeStats.statsDynamicSends;
                lifecycleDeltaY = expectedLifecycleUpdates > 1
                    ? SustainedLifecycleDeltaY : 24.0F;
                targetPosition.transform.position[1] += lifecycleDeltaY;
                targetPosition.direction = {};
                lifecycleStats.stats[0].current
                    = 73.25F
                    - static_cast<float>(lifecycleUpdatesCompleted) * 2.0F;
                lifecycleStatsPublished
                    = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                        lifecycleStats);
                healthy = healthy && lifecycleStatsPublished
                    && OpenMWPS3::Tes3mp::publishLocalPlayerDirection(
                        targetPosition.direction);
                lifecycleUpdateInFlight = healthy;
                lifecycleUpdateWaitReported = false;
                lifecycleUpdateStartedAt = std::chrono::steady_clock::now();
                std::printf(
                    "OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE_BEGIN "
                    "schema=1 epoch=%u delta_y=%.3f target_y=%.3f "
                    "health_current=%.3f position_sends=%llu "
                    "stats_sends=%llu healthy=%u\n",
                    lifecycleUpdatesCompleted + 1, lifecycleDeltaY,
                    targetPosition.transform.position[1],
                    lifecycleStats.stats[0].current,
                    static_cast<unsigned long long>(readyPositionSends),
                    static_cast<unsigned long long>(readyStatsSends),
                    healthy ? 1U : 0U);
                std::fflush(stdout);
            }

            if (ready && exerciseLifecycle && lifecycleUpdateInFlight
                && !lifecycleUpdateReady)
            {
                lifecycleStatsPublished
                    = OpenMWPS3::Tes3mp::publishLocalPlayerStatsDynamic(
                        lifecycleStats);
                healthy = healthy && lifecycleStatsPublished;
                const auto lifecycleBridgeStats
                    = OpenMWPS3::Tes3mp::gameplayBridgeStats();
                if (lifecycleBridgeStats.positionSends > readyPositionSends
                    && lifecycleBridgeStats.statsDynamicSends > readyStatsSends)
                {
                    ++lifecycleUpdatesCompleted;
                    lifecycleUpdateInFlight = false;
                    readyAt = std::chrono::steady_clock::now();
                    std::printf(
                        "OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE schema=1 "
                        "peer_guid=%llu delta_y=%.3f "
                        "health_current=%.3f position_sends=%llu "
                        "stats_sends=%llu passed=1 epoch=%u\n",
                        static_cast<unsigned long long>(remoteGuid),
                        lifecycleDeltaY,
                        lifecycleStats.stats[0].current,
                        static_cast<unsigned long long>(
                            lifecycleBridgeStats.positionSends),
                        static_cast<unsigned long long>(
                            lifecycleBridgeStats.statsDynamicSends),
                        lifecycleUpdatesCompleted);
                    std::fflush(stdout);
                    lifecycleUpdateReady = lifecycleUpdatesCompleted
                        == expectedLifecycleUpdates;
                    readyLingerStarted = lifecycleUpdateReady
                        && readyLingerMilliseconds != 0;
                }
                else if (!lifecycleUpdateWaitReported
                    && timedOut(lifecycleUpdateStartedAt, 2000))
                {
                    lifecycleUpdateWaitReported = true;
                    std::printf(
                        "OPENMW_PS3_TES3MP_WORLD_LIFECYCLE_UPDATE_WAIT "
                        "schema=1 epoch=%u baseline_position_sends=%llu "
                        "position_sends=%llu baseline_stats_sends=%llu "
                        "stats_sends=%llu healthy=%u active=%u\n",
                        lifecycleUpdatesCompleted + 1,
                        static_cast<unsigned long long>(readyPositionSends),
                        static_cast<unsigned long long>(
                            lifecycleBridgeStats.positionSends),
                        static_cast<unsigned long long>(readyStatsSends),
                        static_cast<unsigned long long>(
                            lifecycleBridgeStats.statsDynamicSends),
                        healthy ? 1U : 0U,
                        session.active() ? 1U : 0U);
                    std::fflush(stdout);
                }
            }

            std::uint64_t disconnectedGuid = 0;
            while (OpenMWPS3::Tes3mp::consumeRemotePlayerDisconnect(
                disconnectedGuid))
            {
                if (remoteGuid != 0 && disconnectedGuid == remoteGuid)
                    remoteDisconnected = true;
            }
            const bool lingerComplete = readyLingerStarted
                && timedOut(readyAt, readyLingerMilliseconds);
            if (ready && (remoteDisconnected || lingerComplete))
                break;
            if (healthy)
                RakSleep(1);
        }

        const auto bridgeStats = OpenMWPS3::Tes3mp::gameplayBridgeStats();
        const bool passed = result.passed() && healthy && ready
            && lifecycleUpdateReady
            && bridgeStats.malformedPackets == 0
            && bridgeStats.connectionLosses == 0;
        std::printf(
            "OPENMW_PS3_TES3MP_WORLD_ANCHOR_END schema=1 passed=%d "
            "ready=%d disconnected=%d remote_guid=%d base_receives=%llu "
            "position_receives=%llu cell_receives=%llu lifecycle=%d "
            "update_ready=%d updates_completed=%u updates_expected=%u "
            "malformed=%u losses=%u healthy=%u active=%u in_flight=%u\n",
            passed ? 1 : 0, ready ? 1 : 0,
            remoteDisconnected ? 1 : 0, remoteGuid != 0 ? 1 : 0,
            static_cast<unsigned long long>(bridgeStats.baseInfoReceives),
            static_cast<unsigned long long>(bridgeStats.positionReceives),
            static_cast<unsigned long long>(bridgeStats.cellChangeReceives),
            exerciseLifecycle ? 1 : 0, lifecycleUpdateReady ? 1 : 0,
            lifecycleUpdatesCompleted, expectedLifecycleUpdates,
            bridgeStats.malformedPackets, bridgeStats.connectionLosses,
            healthy ? 1U : 0U, session.active() ? 1U : 0U,
            lifecycleUpdateInFlight ? 1U : 0U);
        std::fflush(stdout);
        OpenMWPS3::Tes3mp::unbindGameplaySession();
        session.stop();
        return passed ? 0 : 1;
    }
}

int main(const int argc, char** argv)
{
    if (argc > 1 && std::strcmp(argv[1], "--account-gui-codec") == 0)
        return runAccountGuiCodecSelfTest();
    if (argc > 1 && std::strcmp(argv[1], "--server") == 0)
        return runServer();
    if (argc > 1 && std::strcmp(argv[1], "--stock-smoke") == 0)
        return runStockServerSmokeClient();
    if (argc > 1 && std::strcmp(argv[1], "--stock-anchor") == 0)
        return runStockServerInteropClient(true);
    if (argc > 1 && std::strcmp(argv[1], "--stock-interop") == 0)
        return runStockServerInteropClient(false);
    if (argc > 1 && std::strcmp(argv[1], "--stock-world-anchor") == 0)
        return runStockWorldAnchorClient();
    if (argc > 1
        && std::strcmp(argv[1], "--stock-world-anchor-delayed") == 0)
        return runStockWorldAnchorClient(150000, 15000);
    if (argc > 1
        && std::strcmp(argv[1], "--stock-world-lifecycle-delayed") == 0)
        return runStockWorldAnchorClient(150000, 15000, true);
    if (argc > 1
        && std::strcmp(
            argv[1], "--stock-world-lifecycle-current-delayed") == 0)
        return runStockWorldAnchorClient(120000, 15000, true);
    if (argc > 1
        && std::strcmp(
            argv[1], "--stock-world-lifecycle-exterior-settled") == 0)
        return runStockWorldAnchorClient(165000, 15000, true);
    if (argc > 1
        && std::strcmp(
            argv[1], "--stock-world-lifecycle-exterior-confirmed") == 0)
        return runStockWorldAnchorClient(165000, 15000, true, true);
    if (argc > 1
        && std::strcmp(
            argv[1], "--stock-world-lifecycle-exterior-sustained") == 0)
        return runStockWorldAnchorClient(
            165000, 15000, true, true, 6, 8000);
#if defined(OPENMW_PS3_TES3MP_STOCK_INTEROP_DEFAULT)
    if (argc == 1)
        return runStockServerInteropClient(false);
#endif
#if defined(OPENMW_PS3_TES3MP_STOCK_SMOKE_DEFAULT)
    if (argc == 1)
        return runStockServerSmokeClient();
#endif
    return runClient();
}
