#pragma once

#include <osg/Image>

#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace OpenMWPS3::OSG
{
    // Logical pixel spans, not allocator or RSX allocation sizes. Fixed storage
    // keeps this observer usable at the loading-memory boundary.
    template <std::size_t Capacity = 1024, std::size_t LargestCount = 8>
    struct CpuImageMemoryCensus
    {
        struct Span
        {
            std::uintptr_t begin = 0;
            std::uintptr_t end = 0;
        };
        struct Largest
        {
            std::array<char, 128> name {};
            std::uint64_t bytes = 0;
            int width = 0;
            int height = 0;
            int depth = 0;
            int references = 0;
            unsigned int format = 0;
            unsigned int type = 0;
            unsigned int mipmaps = 0;
        };

        std::array<const osg::Image*, Capacity> images {};
        std::array<Span, Capacity> spans {};
        std::array<Largest, LargestCount> largest {};
        std::size_t entries = 0;
        std::size_t nonImages = 0;
        std::size_t imageCount = 0;
        std::size_t duplicateImages = 0;
        std::size_t emptyImages = 0;
        std::size_t oneReferenceImages = 0;
        std::size_t multipleReferenceImages = 0;
        std::size_t spanCount = 0;
        std::size_t overlappingImages = 0;
        std::size_t truncatedImages = 0;
        std::size_t invalidSpans = 0;
        std::uint64_t logicalBytes = 0;
        std::uint64_t uniqueSpanBytes = 0;

        bool complete() const { return truncatedImages == 0 && invalidSpans == 0; }

        void add(const char* name, const osg::Image* image)
        {
            ++entries;
            if (image == nullptr)
            {
                ++nonImages;
                return;
            }
            for (std::size_t i = 0; i < imageCount; ++i)
            {
                if (images[i] == image)
                {
                    ++duplicateImages;
                    return;
                }
            }
            if (imageCount == Capacity)
            {
                ++truncatedImages;
                return;
            }
            images[imageCount++] = image;
            const int references = image->referenceCount();
            oneReferenceImages += references == 1 ? 1 : 0;
            multipleReferenceImages += references > 1 ? 1 : 0;
            if (image->data() == nullptr)
            {
                ++emptyImages;
                return;
            }
            const std::uint64_t bytes = image->getTotalSizeInBytesIncludingMipmaps();
            if (bytes == 0)
            {
                ++emptyImages;
                return;
            }
            const auto begin = reinterpret_cast<std::uintptr_t>(image->data());
            if (bytes > std::numeric_limits<std::uintptr_t>::max() - begin)
            {
                ++invalidSpans;
                return;
            }
            logicalBytes += bytes;
            Span merged { begin, begin + static_cast<std::uintptr_t>(bytes) };
            bool overlap = false;
            // Union intersecting spans; aliases and partial views must not be
            // presented as independently allocated pixel data.
            for (std::size_t i = 0; i < spanCount;)
            {
                const Span old = spans[i];
                if (merged.begin < old.end && old.begin < merged.end)
                {
                    overlap = true;
                    if (old.begin < merged.begin) merged.begin = old.begin;
                    if (old.end > merged.end) merged.end = old.end;
                    uniqueSpanBytes -= old.end - old.begin;
                    spans[i] = spans[--spanCount];
                    i = 0;
                }
                else
                    ++i;
            }
            spans[spanCount++] = merged;
            uniqueSpanBytes += merged.end - merged.begin;
            overlappingImages += overlap ? 1 : 0;
            for (std::size_t i = 0; i < LargestCount; ++i)
            {
                if (bytes <= largest[i].bytes) continue;
                for (std::size_t j = LargestCount - 1; j > i; --j)
                    largest[j] = largest[j - 1];
                Largest value;
                if (name != nullptr)
                {
                    std::size_t count = 0;
                    while (count + 1 < value.name.size() && name[count] != '\0') ++count;
                    std::memcpy(value.name.data(), name, count);
                }
                value.bytes = bytes;
                value.width = image->s();
                value.height = image->t();
                value.depth = image->r();
                value.references = references;
                value.format = image->getPixelFormat();
                value.type = image->getDataType();
                value.mipmaps = image->getNumMipmapLevels();
                largest[i] = value;
                break;
            }
        }
    };
}
