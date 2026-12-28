#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <osg/PrimitiveSet>
#include <osg/observer_ptr>

#include "OsgRenderLeafBridge.hpp"

namespace OpenMWPS3::OSG
{
    struct LeafPhaseTotals;
    struct PrimitiveValidationStats
    {
        std::uint64_t requests = 0;
        std::uint64_t hits = 0;
        std::uint64_t scans = 0;
        std::uint64_t requestedIndices = 0;
        std::uint64_t scannedIndices = 0;
        std::uint64_t rejected = 0;
        std::uint64_t replacements = 0;
    };

    // Owned by a draw callback, under its existing serialization. Observers
    // retain only lifetime metadata, not meshes. Geometry owns the current
    // primitive while it is inspected. Index edits must call dirty(), as for
    // OSG's own element-buffer uploads and the native geometry cache.
    class PrimitiveValidationCache
    {
    public:
        static constexpr std::size_t Sets = 64;
        static constexpr std::size_t Ways = 4;
        static constexpr std::size_t Capacity = Sets * Ways;

        bool inRange(const osg::DrawElementsUShort& elements, std::size_t vertexCount)
        {
            ++mStats.requests;
            mStats.requestedIndices += elements.size();
            const auto modified = elements.getModifiedCount();
            const auto* data = elements.empty() ? nullptr : &elements.front();
            auto value = reinterpret_cast<std::uintptr_t>(&elements) >> 4U;
            value ^= value >> 17U;
            value *= static_cast<std::uintptr_t>(0xed5ad4bbU);
            value ^= value >> 11U;
            const std::size_t set = value & (Sets - 1U);
            Entry* destination = nullptr;
            for (std::size_t way = 0; way < Ways; ++way)
            {
                Entry& entry = mEntries[set * Ways + way];
                const auto* current = entry.primitive.get();
                if (current == &elements)
                {
                    if (entry.modified == modified && entry.data == data
                        && entry.count == elements.size() && entry.vertices == vertexCount)
                    {
                        ++mStats.hits;
                        return true;
                    }
                    destination = &entry;
                    break;
                }
                if (current == nullptr && destination == nullptr)
                    destination = &entry;
            }
            ++mStats.scans;
            for (const unsigned short& index : elements)
            {
                if (index >= vertexCount)
                {
                    mStats.scannedIndices += static_cast<std::size_t>(&index - data) + 1U;
                    // Do not retain a previous successful version after a
                    // failed revalidation (including a changed vertex count).
                    if (destination != nullptr) *destination = {};
                    ++mStats.rejected;
                    return false;
                }
            }
            mStats.scannedIndices += elements.size();
            if (destination == nullptr)
            {
                destination = &mEntries[set * Ways + mNextWay[set]];
                mNextWay[set] = (mNextWay[set] + 1U) % Ways;
                ++mStats.replacements;
            }
            destination->primitive = &elements;
            destination->data = data;
            destination->count = elements.size();
            destination->vertices = vertexCount;
            destination->modified = modified;
            return true;
        }

        const PrimitiveValidationStats& stats() const { return mStats; }

    private:
        struct Entry
        {
            osg::observer_ptr<const osg::DrawElementsUShort> primitive;
            const unsigned short* data = nullptr;
            std::size_t count = 0;
            std::size_t vertices = 0;
            unsigned modified = 0;
        };
        std::array<Entry, Capacity> mEntries {};
        std::array<unsigned char, Sets> mNextWay {};
        PrimitiveValidationStats mStats;
    };

    ExtractionStats extractRenderBinCached(osgUtil::RenderBin& root, osg::State& state,
        osgUtil::RenderLeaf*& previous, ResolvedDrawSink& sink,
        PrimitiveValidationCache& validation,
        const osgUtil::RenderBin::DrawCallback* rootCallback = nullptr,
        const FirstPersonExtractionContext* firstPerson = nullptr,
        LeafPhaseTotals* phases = nullptr);
}
