#ifndef OPENMW_PS3_PLATFORM_PS3_RSX_UPLOAD_ARENA_HPP
#define OPENMW_PS3_PLATFORM_PS3_RSX_UPLOAD_ARENA_HPP

#include <array>
#include <cstddef>
#include <cstdint>

#include <rsx/rsx.h>

namespace OpenMWPS3::Rsx
{
    enum class UploadKind : std::uint32_t
    {
        Vertex = 0,
        Index = 1,
        Constant = 2,
        Count = 3,
    };

    struct UploadAllocation
    {
        void* address = nullptr;
        std::uint32_t rsxOffset = 0;
        std::size_t bytes = 0;
        std::uint32_t segment = 0;
    };

    struct UploadArenaStats
    {
        std::uint32_t allocations = 0;
        std::uint32_t segmentTransitions = 0;
        std::uint32_t wraps = 0;
        std::uint32_t fencesSubmitted = 0;
        std::uint32_t cpuStalls = 0;
        std::uint32_t explicitFinishes = 0;
        std::uint32_t preventedUnretiredReuses = 0;
        std::uint32_t unretiredReuseViolations = 0;
        std::size_t bytesUploaded = 0;
        std::size_t highWaterBytes = 0;
        std::array<std::uint32_t, static_cast<std::size_t>(UploadKind::Count)> allocationsByKind {};
        std::array<std::size_t, static_cast<std::size_t>(UploadKind::Count)> bytesByKind {};
        bool pendingFenceObservedBeforeFinish = false;
    };

    class RsxUploadArena
    {
    public:
        static constexpr std::uint32_t SegmentCount = 3;

        RsxUploadArena() = default;
        RsxUploadArena(const RsxUploadArena&) = delete;
        RsxUploadArena& operator=(const RsxUploadArena&) = delete;

        bool initialize(gcmContextData* context, std::size_t segmentBytes, std::uint8_t firstLabel);
        bool allocate(UploadKind kind, std::size_t bytes, std::size_t alignment,
            UploadAllocation& allocation);
        bool seal();
        bool allFencesRetired() const;
        std::uint32_t expectedLabel(std::uint32_t segment) const;
        std::uint32_t observedLabel(std::uint32_t segment) const;
        std::size_t segmentBytes() const;
        std::size_t totalBytes() const;
        const UploadArenaStats& stats() const;
        void shutdown();

    private:
        struct Segment
        {
            volatile std::uint32_t* labelAddress = nullptr;
            std::uint32_t expectedFence = 0;
            std::uint32_t nextFence = 1;
            bool inFlight = false;
        };

        bool advanceSegment();
        bool retireCurrentSegment();
        bool segmentRetired(std::uint32_t segment) const;

        gcmContextData* mContext = nullptr;
        unsigned char* mMemory = nullptr;
        std::uint32_t mBaseOffset = 0;
        std::size_t mSegmentBytes = 0;
        std::size_t mCursor = 0;
        std::uint32_t mCurrentSegment = 0;
        std::uint32_t mFinishReference = 0x10500001U;
        std::uint8_t mFirstLabel = 0;
        std::array<Segment, SegmentCount> mSegments {};
        UploadArenaStats mStats {};
        bool mCurrentSegmentUsed = false;
        bool mCurrentSegmentSealed = false;
    };
}

#endif
