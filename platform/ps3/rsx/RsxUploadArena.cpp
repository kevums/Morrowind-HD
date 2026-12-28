#include "RsxUploadArena.hpp"

#include <cstring>
#include <limits>

namespace OpenMWPS3::Rsx
{
    namespace
    {
        bool isPowerOfTwo(std::size_t value)
        {
            return value != 0 && (value & (value - 1)) == 0;
        }
    }

    bool RsxUploadArena::initialize(
        gcmContextData* context, std::size_t segmentBytes, std::uint8_t firstLabel)
    {
        if (mMemory != nullptr || context == nullptr || segmentBytes == 0
            || segmentBytes % 128 != 0
            || firstLabel > std::numeric_limits<std::uint8_t>::max() - SegmentCount)
            return false;

        const std::size_t bytes = segmentBytes * SegmentCount;
        if (bytes / SegmentCount != segmentBytes)
            return false;

        mMemory = static_cast<unsigned char*>(rsxMemalign(128, bytes));
        if (mMemory == nullptr || rsxAddressToOffset(mMemory, &mBaseOffset) != 0)
        {
            if (mMemory != nullptr)
                rsxFree(mMemory);
            mMemory = nullptr;
            return false;
        }

        mContext = context;
        mSegmentBytes = segmentBytes;
        mFirstLabel = firstLabel;
        std::memset(mMemory, 0, bytes);
        for (std::uint32_t index = 0; index < SegmentCount; ++index)
        {
            volatile std::uint32_t* const label = reinterpret_cast<volatile std::uint32_t*>(
                gcmGetLabelAddress(static_cast<std::uint8_t>(firstLabel + index)));
            if (label == nullptr)
            {
                shutdown();
                return false;
            }
            *label = 0;
            mSegments[index].labelAddress = label;
        }
        __asm__ volatile("sync" : : : "memory");
        return true;
    }

    bool RsxUploadArena::allocate(UploadKind kind, std::size_t bytes,
        std::size_t alignment, UploadAllocation& allocation)
    {
        allocation = {};
        const std::size_t kindIndex = static_cast<std::size_t>(kind);
        if (mMemory == nullptr || bytes == 0 || bytes > mSegmentBytes
            || !isPowerOfTwo(alignment) || alignment > 128
            || kindIndex >= static_cast<std::size_t>(UploadKind::Count))
            return false;

        if (mCurrentSegmentSealed && !advanceSegment())
            return false;

        std::size_t alignedCursor = (mCursor + alignment - 1) & ~(alignment - 1);
        if (alignedCursor > mSegmentBytes || bytes > mSegmentBytes - alignedCursor)
        {
            if (!advanceSegment())
                return false;
            alignedCursor = 0;
        }

        const std::size_t byteOffset
            = static_cast<std::size_t>(mCurrentSegment) * mSegmentBytes + alignedCursor;
        allocation.address = mMemory + byteOffset;
        allocation.rsxOffset = mBaseOffset + static_cast<std::uint32_t>(byteOffset);
        allocation.bytes = bytes;
        allocation.segment = mCurrentSegment;
        mCursor = alignedCursor + bytes;
        mCurrentSegmentUsed = true;
        ++mStats.allocations;
        mStats.bytesUploaded += bytes;
        ++mStats.allocationsByKind[kindIndex];
        mStats.bytesByKind[kindIndex] += bytes;
        if (mCursor > mStats.highWaterBytes)
            mStats.highWaterBytes = mCursor;
        return true;
    }

    bool RsxUploadArena::seal()
    {
        if (mMemory == nullptr)
            return false;
        return retireCurrentSegment();
    }

    bool RsxUploadArena::advanceSegment()
    {
        if (!mCurrentSegmentSealed && !retireCurrentSegment())
            return false;

        const std::uint32_t next = (mCurrentSegment + 1) % SegmentCount;
        ++mStats.segmentTransitions;
        if (next == 0)
            ++mStats.wraps;

        Segment& segment = mSegments[next];
        if (segment.inFlight)
        {
            if (!segmentRetired(next))
            {
                ++mStats.cpuStalls;
                ++mStats.preventedUnretiredReuses;
                mStats.pendingFenceObservedBeforeFinish = true;
                rsxFinish(mContext, mFinishReference++);
                ++mStats.explicitFinishes;
            }
            if (!segmentRetired(next))
            {
                ++mStats.unretiredReuseViolations;
                return false;
            }
            segment.inFlight = false;
        }

        mCurrentSegment = next;
        mCursor = 0;
        mCurrentSegmentUsed = false;
        mCurrentSegmentSealed = false;
        return true;
    }

    bool RsxUploadArena::retireCurrentSegment()
    {
        if (mCurrentSegmentSealed)
            return true;
        if (!mCurrentSegmentUsed)
            return false;

        Segment& segment = mSegments[mCurrentSegment];
        if (segment.inFlight)
            return false;
        std::uint32_t value = segment.nextFence++;
        if (value == 0)
            value = segment.nextFence++;
        segment.expectedFence = value;
        segment.inFlight = true;
        rsxSetWriteBackendLabel(mContext,
            static_cast<std::uint8_t>(mFirstLabel + mCurrentSegment), value);
        ++mStats.fencesSubmitted;
        mCurrentSegmentSealed = true;
        return true;
    }

    bool RsxUploadArena::segmentRetired(std::uint32_t segment) const
    {
        if (segment >= SegmentCount)
            return false;
        const Segment& state = mSegments[segment];
        return state.labelAddress != nullptr && *state.labelAddress == state.expectedFence;
    }

    bool RsxUploadArena::allFencesRetired() const
    {
        for (std::uint32_t index = 0; index < SegmentCount; ++index)
        {
            if (mSegments[index].inFlight && !segmentRetired(index))
                return false;
        }
        return true;
    }

    std::uint32_t RsxUploadArena::expectedLabel(std::uint32_t segment) const
    {
        return segment < SegmentCount ? mSegments[segment].expectedFence : 0;
    }

    std::uint32_t RsxUploadArena::observedLabel(std::uint32_t segment) const
    {
        if (segment >= SegmentCount || mSegments[segment].labelAddress == nullptr)
            return 0;
        return *mSegments[segment].labelAddress;
    }

    std::size_t RsxUploadArena::segmentBytes() const
    {
        return mSegmentBytes;
    }

    std::size_t RsxUploadArena::totalBytes() const
    {
        return mSegmentBytes * SegmentCount;
    }

    const UploadArenaStats& RsxUploadArena::stats() const
    {
        return mStats;
    }

    void RsxUploadArena::shutdown()
    {
        if (mMemory != nullptr)
            rsxFree(mMemory);
        mContext = nullptr;
        mMemory = nullptr;
        mBaseOffset = 0;
        mSegmentBytes = 0;
        mCursor = 0;
        mCurrentSegment = 0;
        mFinishReference = 0x10500001U;
        mFirstLabel = 0;
        mSegments = {};
        mStats = {};
        mCurrentSegmentUsed = false;
        mCurrentSegmentSealed = false;
    }
}
