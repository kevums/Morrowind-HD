#pragma once

#include <array>
#include <cstdint>
#include <string>

namespace RakNet
{
    class BitStream;
    struct RakNetGUID;
}

namespace OpenMWPS3::Tes3mp
{
    struct PlayerBaseInfo
    {
        std::string name;
        std::string model;
        std::string race;
        std::string hair;
        std::string head;
        std::uint8_t flags = 0;
        std::string birthsign;
        bool resetStats = false;
    };

    struct RemotePlayerBaseInfo
    {
        std::uint64_t guid = 0;
        PlayerBaseInfo state;
    };

#pragma pack(push, 1)
    struct PlayerTransform
    {
        float position[3] {};
        float rotation[3] {};
    };
#pragma pack(pop)

    struct PlayerPosition
    {
        PlayerTransform transform;
        PlayerTransform direction;
    };

#pragma pack(push, 1)
    // Exact TES3MP 0.8.1 ESM::StatState<float> payload. Dynamic stats use
    // base, current-modified, and current; damage/progress remain zero in the
    // stock client but are retained for wire compatibility.
    struct PlayerDynamicStat
    {
        float base = 0.0F;
        float modifier = 0.0F;
        float current = 0.0F;
        float damage = 0.0F;
        float progress = 0.0F;
    };
#pragma pack(pop)

    struct PlayerStatsDynamic
    {
        std::array<PlayerDynamicStat, 3> stats {};
        std::uint8_t changedMask = 0x07U;
        bool exchangeFullInfo = false;
    };

#pragma pack(push, 1)
    struct PlayerCellData
    {
        std::int32_t flags = 0;
        std::int32_t gridX = 0;
        std::int32_t gridY = 0;
    };

    struct PlayerCellPreviousPosition
    {
        float position[3] {};
    };
#pragma pack(pop)

    struct PlayerCell
    {
        PlayerCellData data;
        std::string name;
        std::string region;
    };

    struct PlayerCellChange
    {
        PlayerCell cell;
        PlayerCellPreviousPosition previousPosition;
        bool changingRegion = false;
    };

    enum class PlayerCellStateAction : std::int32_t
    {
        Load = 0,
        Unload = 1,
    };

    struct PlayerCellStateChange
    {
        PlayerCell cell;
        PlayerCellStateAction action = PlayerCellStateAction::Load;
    };

    struct PlayerCellState
    {
        std::array<PlayerCellStateChange, 2> changes {};
        std::uint32_t count = 0;
    };

    struct RemotePlayerPosition
    {
        std::uint64_t guid = 0;
        PlayerPosition state;
    };

    struct RemotePlayerStatsDynamic
    {
        std::uint64_t guid = 0;
        PlayerStatsDynamic state;
    };

    struct RemotePlayerCellChange
    {
        std::uint64_t guid = 0;
        PlayerCellChange state;
    };

    struct RemotePlayerDisconnect
    {
        std::uint64_t guid = 0;
    };

    bool writePlayerBaseInfo(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const PlayerBaseInfo& baseInfo);
    bool readPlayerBaseInfo(RakNet::BitStream& stream,
        RemotePlayerBaseInfo& baseInfo);
    bool writePlayerPosition(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const PlayerPosition& position);
    bool readPlayerPosition(RakNet::BitStream& stream,
        RemotePlayerPosition& position);
    bool writePlayerStatsDynamic(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const PlayerStatsDynamic& stats);
    bool readPlayerStatsDynamic(RakNet::BitStream& stream,
        RemotePlayerStatsDynamic& stats);
    bool isFinitePlayerStatsDynamic(
        const PlayerStatsDynamic& stats) noexcept;
    bool writePlayerCellChange(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const PlayerCellChange& cellChange);
    bool readPlayerCellChange(RakNet::BitStream& stream,
        RemotePlayerCellChange& cellChange);
    bool writePlayerCellState(RakNet::BitStream& stream,
        RakNet::RakNetGUID guid, const PlayerCellState& cellState);
    bool writePlayerDisconnect(
        RakNet::BitStream& stream, RakNet::RakNetGUID guid);
    bool readPlayerDisconnect(
        RakNet::BitStream& stream, RemotePlayerDisconnect& disconnect);
}

static_assert(sizeof(OpenMWPS3::Tes3mp::PlayerTransform) == 24,
    "TES3MP 0.8.1 ESM::Position wire shape must remain 24 bytes");
static_assert(sizeof(OpenMWPS3::Tes3mp::PlayerPosition) == 48,
    "TES3MP 0.8.1 position packet state must remain 48 bytes");
static_assert(sizeof(OpenMWPS3::Tes3mp::PlayerDynamicStat) == 20,
    "TES3MP 0.8.1 ESM::StatState<float> wire shape must remain 20 bytes");
static_assert(sizeof(OpenMWPS3::Tes3mp::PlayerCellData) == 12,
    "TES3MP 0.8.1 cell DATA wire shape must remain 12 bytes");
static_assert(sizeof(OpenMWPS3::Tes3mp::PlayerCellPreviousPosition) == 12,
    "TES3MP 0.8.1 previous cell position wire shape must remain 12 bytes");
