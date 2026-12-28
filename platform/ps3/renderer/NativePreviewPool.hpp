#pragma once

#include "NativePreviewTargets.hpp"
#include <array>
#include <utility>

namespace OpenMWPS3::Renderer
{
    // Persistent GPU storage for DrawOnce previews. A frame reference survives
    // destruction of the widget until deferred stereo UI has been submitted.
    // The device supplies allocation/free/fence operations on its render thread.
    template<class Surface> class NativePreviewPool
    {
    public:
        static constexpr std::size_t Capacity = 4;
        static constexpr std::size_t Budget = 8U * 1024U * 1024U;
        struct Entry
        {
            Surface surface {};
            std::weak_ptr<const NativePreviewOwner> owner;
            NativePreviewLease frameOwner;
            std::size_t bytes = 0;
            bool ready = false;
        };

        static constexpr std::size_t bytesFor(unsigned width, unsigned height)
        {
            return validPreviewDimensions(width, height)
                ? std::size_t((width * 4U + 63U) & ~63U) * height * 2U : 0;
        }

        Entry* find(const NativePreviewLease& owner)
        {
            if (!owner) return nullptr;
            for (auto& entry : mEntries)
                if (entry.bytes && entry.owner.lock() == owner) return &entry;
            return nullptr;
        }

        template<class Allocate, class Release, class Fence>
        Entry* acquire(const NativePreviewLease& owner, Allocate allocate, Release release, Fence fence)
        {
            if (!owner || !owner->textureIdentity) return nullptr;
            const auto bytes = bytesFor(owner->width, owner->height);
            if (!bytes) return nullptr;
            if (auto* entry = find(owner))
            {
                entry->frameOwner = owner;
                entry->ready = false;
                return entry;
            }
            bool fenced = false;
            for (auto& entry : mEntries)
                if (entry.bytes && entry.owner.expired())
                {
                    if (!fenced) { fence(); fenced = true; }
                    release(entry.surface);
                    entry = {};
                }
            Entry* vacant = nullptr;
            std::size_t used = 0;
            for (auto& entry : mEntries)
            {
                used += entry.bytes;
                if (!entry.bytes && !vacant) vacant = &entry;
            }
            if (!vacant || bytes > Budget - used) return nullptr;
            if (!allocate(vacant->surface, owner->width, owner->height))
            {
                release(vacant->surface); // Allocation may have produced half a color/depth pair.
                *vacant = {};
                return nullptr;
            }
            vacant->owner = owner;
            vacant->frameOwner = owner;
            vacant->bytes = bytes;
            return vacant;
        }

        Entry* published(const NativePreviewLease& owner)
        {
            auto* entry = find(owner);
            if (!entry || !entry->ready) return nullptr;
            entry->frameOwner = owner;
            return entry;
        }

        // Call only after the backend has flushed deferred UI and discarded
        // all borrowed frame handles. Storage remains until a fenced reclaim.
        void endFrame()
        { for (auto& entry : mEntries) entry.frameOwner.reset(); }

        template<class Release, class Fence> void shutdown(Release release, Fence fence)
        {
            bool fenced = false;
            for (auto& entry : mEntries)
                if (entry.bytes)
                {
                    if (!fenced) { fence(); fenced = true; }
                    release(entry.surface);
                    entry = {};
                }
        }

    private:
        std::array<Entry, Capacity> mEntries {};
    };
}
