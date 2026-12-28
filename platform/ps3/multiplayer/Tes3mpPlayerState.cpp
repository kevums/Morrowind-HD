#include "Tes3mpPlayerState.hpp"

#include "Tes3mpConstants.hpp"
#include "Tes3mpProtocol.hpp"

#include <bit>
#include <cmath>

#include <BitStream.h>
#include <RakString.h>
#include <components/openmw-mp/NetworkMessages.hpp>

namespace OpenMWPS3::Tes3mp
{
    static_assert(ID_PLAYER_CELL_CHANGE == 152,
        "TES3MP 0.8.1 player cell-change message ID drifted");
    static_assert(ID_PLAYER_CELL_STATE == 153,
        "TES3MP 0.8.1 player cell-state message ID drifted");
    static_assert(ID_PLAYER_STATS_DYNAMIC == 177,
        "TES3MP 0.8.1 player dynamic-stats message ID drifted");
    static_assert(ID_USER_DISCONNECTED == 137,
        "TES3MP 0.8.1 player disconnect message ID drifted");
    static_assert(std::endian::native == std::endian::little
            || std::endian::native == std::endian::big,
        "TES3MP wire adaptation requires a conventional byte order");

    namespace
    {
        constexpr std::size_t MaximumPacketStringBytes = 64U * 1024U;

        void writeCompressedString(
            RakNet::BitStream& stream, const std::string& value)
        {
            const std::string bounded
                = value.substr(0, MaximumPacketStringBytes);
            RakNet::RakString::SerializeCompressed(bounded.c_str(), &stream);
        }

        bool readCompressedString(
            RakNet::BitStream& stream, std::string& value)
        {
            RakNet::RakString encoded;
            if (!encoded.DeserializeCompressed(&stream)
                || encoded.GetLength() > MaximumPacketStringBytes)
                return false;
            value = encoded.C_String();
            return true;
        }

        PlayerTransform adaptCompressedTransformEndian(
            const PlayerTransform& transform)
        {
            if constexpr (std::endian::native == std::endian::little)
                return transform;
            else
            {
                // CrabNet reverses an aggregate as one scalar on little-endian
                // hosts. Reverse the six members on Cell so its big-endian
                // aggregate produces and consumes the same TES3MP wire order.
                PlayerTransform adapted;
                adapted.position[0] = transform.rotation[2];
                adapted.position[1] = transform.rotation[1];
                adapted.position[2] = transform.rotation[0];
                adapted.rotation[0] = transform.position[2];
                adapted.rotation[1] = transform.position[1];
                adapted.rotation[2] = transform.position[0];
                return adapted;
            }
        }

        PlayerCellData adaptCompressedCellDataEndian(
            const PlayerCellData& data)
        {
            if constexpr (std::endian::native == std::endian::little)
                return data;
            else
                return { data.gridY, data.gridX, data.flags };
        }

        PlayerCellPreviousPosition adaptCompressedPreviousPositionEndian(
            const PlayerCellPreviousPosition& position)
        {
            if constexpr (std::endian::native == std::endian::little)
                return position;
            else
                return { { position.position[2], position.position[1],
                    position.position[0] } };
        }

        void writeReversedDynamicStat(RakNet::BitStream& stream,
            const PlayerDynamicStat& stat)
        {
            // The stock little-endian client passes ESM::StatState<float> to
            // BitStream::Write as one 20-byte aggregate. CrabNet reverses that
            // aggregate for network byte order, so its five floats appear in
            // reverse member order. Writing scalar floats in that order makes
            // the contract explicit and identical on little-endian and Cell.
            stream.Write(stat.progress);
            stream.Write(stat.damage);
            stream.Write(stat.current);
            stream.Write(stat.modifier);
            stream.Write(stat.base);
        }

        bool readReversedDynamicStat(
            RakNet::BitStream& stream, PlayerDynamicStat& stat)
        {
            return stream.Read(stat.progress) && stream.Read(stat.damage)
                && stream.Read(stat.current) && stream.Read(stat.modifier)
                && stream.Read(stat.base);
        }
    }

    bool writePlayerBaseInfo(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const PlayerBaseInfo& baseInfo)
    {
        writeHeader(stream, ID_PLAYER_BASEINFO, guid);
        writeCompressedString(stream, baseInfo.name);
        writeCompressedString(stream, baseInfo.model);
        writeCompressedString(stream, baseInfo.race);
        writeCompressedString(stream, baseInfo.hair);
        writeCompressedString(stream, baseInfo.head);
        stream.Write(baseInfo.flags);
        writeCompressedString(stream, baseInfo.birthsign);
        stream.Write(baseInfo.resetStats);
        return true;
    }

    bool readPlayerBaseInfo(
        RakNet::BitStream& stream, RemotePlayerBaseInfo& baseInfo)
    {
        Header header;
        if (!readHeader(stream, header)
            || header.messageId != ID_PLAYER_BASEINFO
            || !readCompressedString(stream, baseInfo.state.name)
            || !readCompressedString(stream, baseInfo.state.model)
            || !readCompressedString(stream, baseInfo.state.race)
            || !readCompressedString(stream, baseInfo.state.hair)
            || !readCompressedString(stream, baseInfo.state.head)
            || !stream.Read(baseInfo.state.flags)
            || !readCompressedString(stream, baseInfo.state.birthsign)
            || !stream.Read(baseInfo.state.resetStats))
            return false;
        baseInfo.guid = header.guid.g;
        return true;
    }

    bool writePlayerPosition(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const PlayerPosition& position)
    {
        writeHeader(stream, ID_PLAYER_POSITION, guid);
        const PlayerTransform transform
            = adaptCompressedTransformEndian(position.transform);
        const PlayerTransform direction
            = adaptCompressedTransformEndian(position.direction);
        stream.WriteCompressed(transform);
        stream.WriteCompressed(direction);
        return true;
    }

    bool readPlayerPosition(
        RakNet::BitStream& stream, RemotePlayerPosition& position)
    {
        Header header;
        PlayerTransform transform;
        PlayerTransform direction;
        if (!readHeader(stream, header)
            || header.messageId != ID_PLAYER_POSITION
            || !stream.ReadCompressed(transform)
            || !stream.ReadCompressed(direction))
            return false;
        position.guid = header.guid.g;
        position.state.transform = adaptCompressedTransformEndian(transform);
        position.state.direction = adaptCompressedTransformEndian(direction);
        return true;
    }

    bool writePlayerStatsDynamic(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const PlayerStatsDynamic& stats)
    {
        if (!isFinitePlayerStatsDynamic(stats)
            || (stats.changedMask & ~0x07U) != 0)
            return false;

        writeHeader(stream, ID_PLAYER_STATS_DYNAMIC, guid);
        stream.Write(stats.exchangeFullInfo);
        if (stats.exchangeFullInfo)
        {
            // PacketPlayerStatsDynamic writes the entire three-element array
            // as one aggregate, reversing all fifteen floats on the official
            // little-endian build.
            for (int index = 2; index >= 0; --index)
                writeReversedDynamicStat(stream, stats.stats[index]);
            return true;
        }

        std::uint32_t count = 0;
        for (unsigned index = 0; index < stats.stats.size(); ++index)
        {
            if ((stats.changedMask & (1U << index)) != 0)
                ++count;
        }
        stream.Write(count);
        for (std::uint8_t index = 0; index < stats.stats.size(); ++index)
        {
            if ((stats.changedMask & (1U << index)) == 0)
                continue;
            stream.Write(index);
            writeReversedDynamicStat(stream, stats.stats[index]);
        }
        return true;
    }

    bool readPlayerStatsDynamic(
        RakNet::BitStream& stream, RemotePlayerStatsDynamic& stats)
    {
        Header header;
        bool exchangeFullInfo = false;
        PlayerStatsDynamic decoded;
        if (!readHeader(stream, header)
            || header.messageId != ID_PLAYER_STATS_DYNAMIC
            || !stream.Read(exchangeFullInfo))
            return false;
        decoded.exchangeFullInfo = exchangeFullInfo;

        if (exchangeFullInfo)
        {
            for (int index = 2; index >= 0; --index)
            {
                if (!readReversedDynamicStat(stream, decoded.stats[index]))
                    return false;
            }
            decoded.changedMask = 0x07U;
        }
        else
        {
            std::uint32_t count = 0;
            if (!stream.Read(count) || count > decoded.stats.size())
                return false;
            decoded.changedMask = 0;
            for (std::uint32_t entry = 0; entry < count; ++entry)
            {
                std::uint8_t index = 0;
                if (!stream.Read(index) || index >= decoded.stats.size()
                    || (decoded.changedMask & (1U << index)) != 0
                    || !readReversedDynamicStat(
                        stream, decoded.stats[index]))
                    return false;
                decoded.changedMask |= static_cast<std::uint8_t>(1U << index);
            }
        }
        if (!isFinitePlayerStatsDynamic(decoded))
            return false;
        stats.guid = header.guid.g;
        stats.state = decoded;
        return true;
    }

    bool isFinitePlayerStatsDynamic(
        const PlayerStatsDynamic& stats) noexcept
    {
        const std::uint8_t mask
            = stats.exchangeFullInfo ? 0x07U : stats.changedMask;
        for (unsigned index = 0; index < stats.stats.size(); ++index)
        {
            if ((mask & (1U << index)) == 0)
                continue;
            const PlayerDynamicStat& stat = stats.stats[index];
            if (!std::isfinite(stat.base) || !std::isfinite(stat.modifier)
                || !std::isfinite(stat.current)
                || !std::isfinite(stat.damage)
                || !std::isfinite(stat.progress))
                return false;
        }
        return true;
    }

    bool writePlayerCellChange(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const PlayerCellChange& cellChange)
    {
        writeHeader(stream, ID_PLAYER_CELL_CHANGE, guid);
        const PlayerCellData data
            = adaptCompressedCellDataEndian(cellChange.cell.data);
        const PlayerCellPreviousPosition previousPosition
            = adaptCompressedPreviousPositionEndian(
                cellChange.previousPosition);
        stream.WriteCompressed(data);
        writeCompressedString(stream, cellChange.cell.name);
        stream.WriteCompressed(previousPosition);
        stream.Write(cellChange.changingRegion);
        if (cellChange.changingRegion)
            writeCompressedString(stream, cellChange.cell.region);
        return true;
    }

    bool readPlayerCellChange(
        RakNet::BitStream& stream, RemotePlayerCellChange& cellChange)
    {
        Header header;
        PlayerCellData data;
        PlayerCellPreviousPosition previousPosition;
        if (!readHeader(stream, header)
            || header.messageId != ID_PLAYER_CELL_CHANGE
            || !stream.ReadCompressed(data)
            || !readCompressedString(stream, cellChange.state.cell.name)
            || !stream.ReadCompressed(previousPosition)
            || !stream.Read(cellChange.state.changingRegion))
            return false;
        if (cellChange.state.changingRegion
            && !readCompressedString(stream, cellChange.state.cell.region))
            return false;
        if (!cellChange.state.changingRegion)
            cellChange.state.cell.region.clear();
        cellChange.guid = header.guid.g;
        cellChange.state.cell.data = adaptCompressedCellDataEndian(data);
        cellChange.state.previousPosition
            = adaptCompressedPreviousPositionEndian(previousPosition);
        return true;
    }

    bool writePlayerCellState(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid, const PlayerCellState& cellState)
    {
        if (cellState.count > cellState.changes.size())
            return false;
        writeHeader(stream, ID_PLAYER_CELL_STATE, guid);
        stream.Write(cellState.count);
        for (std::uint32_t index = 0; index < cellState.count; ++index)
        {
            const PlayerCellStateChange& change = cellState.changes[index];
            const std::int32_t action
                = static_cast<std::int32_t>(change.action);
            if (action < 0 || action > 1)
                return false;
            stream.Write(action);
            const PlayerCellData data
                = adaptCompressedCellDataEndian(change.cell.data);
            stream.WriteCompressed(data);
            writeCompressedString(stream, change.cell.name);
        }
        return true;
    }

    bool writePlayerDisconnect(RakNet::BitStream& stream,
        const RakNet::RakNetGUID guid)
    {
        return writeHeader(stream, ID_USER_DISCONNECTED, guid);
    }

    bool readPlayerDisconnect(
        RakNet::BitStream& stream, RemotePlayerDisconnect& disconnect)
    {
        Header header;
        if (!readHeader(stream, header)
            || header.messageId != ID_USER_DISCONNECTED)
            return false;
        disconnect.guid = header.guid.g;
        return true;
    }
}
