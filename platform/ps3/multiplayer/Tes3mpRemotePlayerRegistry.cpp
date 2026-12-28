#include "Tes3mpRemotePlayerRegistry.hpp"

#include <array>

namespace OpenMWPS3::Tes3mp
{
    namespace
    {
        struct RegistryEntry
        {
            RemotePlayerSnapshot snapshot;
            bool occupied = false;
            bool dirty = false;
        };

        std::array<RegistryEntry, MaximumRemotePlayers> sEntries;
        RemotePlayerRegistryStats sStats;
        std::size_t sConsumeCursor = 0;
        std::array<std::uint64_t, MaximumRemotePlayers> sDisconnects;
        std::size_t sDisconnectHead = 0;
        std::size_t sDisconnectCount = 0;

        RegistryEntry* findEntry(const std::uint64_t guid)
        {
            for (RegistryEntry& entry : sEntries)
            {
                if (entry.occupied && entry.snapshot.guid == guid)
                    return &entry;
            }
            return nullptr;
        }

        RegistryEntry* findOrCreateEntry(const std::uint64_t guid)
        {
            if (RegistryEntry* entry = findEntry(guid))
                return entry;
            for (RegistryEntry& entry : sEntries)
            {
                if (entry.occupied)
                    continue;
                entry = {};
                entry.occupied = true;
                entry.snapshot.guid = guid;
                ++sStats.players;
                return &entry;
            }
            ++sStats.capacityDrops;
            return nullptr;
        }

        void markUpdated(RegistryEntry& entry)
        {
            if (entry.dirty)
                ++sStats.coalescedUpdates;
            entry.dirty = true;
            ++entry.snapshot.revision;
        }
    }

    void resetRemotePlayerRegistry() noexcept
    {
        sEntries = {};
        sStats = {};
        sConsumeCursor = 0;
        sDisconnects = {};
        sDisconnectHead = 0;
        sDisconnectCount = 0;
    }

    bool recordRemotePlayerBaseInfo(const RemotePlayerBaseInfo& baseInfo)
    {
        RegistryEntry* entry = findOrCreateEntry(baseInfo.guid);
        if (entry == nullptr)
            return false;
        entry->snapshot.baseInfo = baseInfo.state;
        entry->snapshot.hasBaseInfo = true;
        ++sStats.baseInfoEvents;
        markUpdated(*entry);
        return true;
    }

    bool recordRemotePlayerStatsDynamic(
        const RemotePlayerStatsDynamic& stats) noexcept
    {
        RegistryEntry* entry = findOrCreateEntry(stats.guid);
        if (entry == nullptr)
            return false;
        for (unsigned index = 0; index < stats.state.stats.size(); ++index)
        {
            if ((stats.state.changedMask & (1U << index)) != 0)
                entry->snapshot.statsDynamic.stats[index]
                    = stats.state.stats[index];
        }
        entry->snapshot.statsDynamic.changedMask |= stats.state.changedMask;
        entry->snapshot.statsDynamic.exchangeFullInfo
            = stats.state.exchangeFullInfo;
        entry->snapshot.hasStatsDynamic
            = entry->snapshot.statsDynamic.changedMask == 0x07U;
        ++sStats.statsDynamicEvents;
        markUpdated(*entry);
        return true;
    }

    bool recordRemotePlayerPosition(
        const RemotePlayerPosition& position) noexcept
    {
        RegistryEntry* entry = findOrCreateEntry(position.guid);
        if (entry == nullptr)
            return false;
        entry->snapshot.position = position.state;
        entry->snapshot.hasPosition = true;
        ++sStats.positionEvents;
        markUpdated(*entry);
        return true;
    }

    bool recordRemotePlayerCellChange(
        const RemotePlayerCellChange& cellChange)
    {
        RegistryEntry* entry = findOrCreateEntry(cellChange.guid);
        if (entry == nullptr)
            return false;
        const std::string previousRegion = entry->snapshot.cell.region;
        entry->snapshot.cell = cellChange.state.cell;
        if (!cellChange.state.changingRegion && entry->snapshot.hasCell)
            entry->snapshot.cell.region = previousRegion;
        entry->snapshot.hasCell = true;
        ++sStats.cellChangeEvents;
        markUpdated(*entry);
        return true;
    }

    bool recordRemotePlayerDisconnect(
        const RemotePlayerDisconnect& disconnect) noexcept
    {
        ++sStats.disconnectEvents;
        RegistryEntry* entry = findEntry(disconnect.guid);
        if (entry != nullptr)
        {
            *entry = {};
            --sStats.players;
        }
        else
            ++sStats.unknownDisconnects;

        if (sDisconnectCount >= sDisconnects.size())
        {
            ++sStats.disconnectQueueDrops;
            return false;
        }
        const std::size_t tail
            = (sDisconnectHead + sDisconnectCount) % sDisconnects.size();
        sDisconnects[tail] = disconnect.guid;
        ++sDisconnectCount;
        return true;
    }

    bool getRemotePlayerSnapshot(
        const std::uint64_t guid, RemotePlayerSnapshot& snapshot)
    {
        const RegistryEntry* entry = findEntry(guid);
        if (entry == nullptr)
            return false;
        snapshot = entry->snapshot;
        return true;
    }

    bool consumeRemotePlayerSnapshotUpdate(RemotePlayerSnapshot& snapshot)
    {
        for (std::size_t offset = 0; offset < sEntries.size(); ++offset)
        {
            const std::size_t index
                = (sConsumeCursor + offset) % sEntries.size();
            RegistryEntry& entry = sEntries[index];
            if (!entry.occupied || !entry.dirty)
                continue;
            snapshot = entry.snapshot;
            entry.dirty = false;
            sConsumeCursor = (index + 1) % sEntries.size();
            return true;
        }
        return false;
    }

    bool consumeRemotePlayerDisconnect(std::uint64_t& guid) noexcept
    {
        if (sDisconnectCount == 0)
            return false;
        guid = sDisconnects[sDisconnectHead];
        sDisconnects[sDisconnectHead] = 0;
        sDisconnectHead = (sDisconnectHead + 1) % sDisconnects.size();
        --sDisconnectCount;
        return true;
    }

    RemotePlayerRegistryStats remotePlayerRegistryStats() noexcept
    {
        return sStats;
    }
}
