#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::World
{
    struct ExteriorHeapSnapshot
    {
        int query = -1;
        std::uint32_t kernelFree = 0;
        std::uint64_t arena = 0;
        std::uint64_t mapped = 0;
        std::uint64_t free = 0;
    };

    // Validate reusable blocks by holding actual allocations throughout loading.
    // A fragmented arena need not contain a single multi-megabyte free block.
    template <class Backend>
    class ExteriorHeapReserve
    {
    public:
        static constexpr std::uint32_t NearReserve = 8 * 1024 * 1024;
        static constexpr std::uint32_t GuardBytes = 2 * 1024 * 1024;
        static constexpr std::uint32_t KernelMinimum = 4 * 1024 * 1024;
        static constexpr std::uint32_t SegmentBytes = 64 * 1024;
        static constexpr unsigned MaxSegments = (NearReserve - KernelMinimum) / SegmentBytes;
        static constexpr unsigned PressureBatch = 4;
        enum class Rejection { None, Far, Query, Kernel, FreeHeap, Allocation, HeapGrowth };

        explicit ExteriorHeapReserve(Backend& backend) : mBackend(backend) {}
        ExteriorHeapReserve(const ExteriorHeapReserve&) = delete;
        ExteriorHeapReserve& operator=(const ExteriorHeapReserve&) = delete;
        ~ExteriorHeapReserve() { release(); }

        bool admit(std::uint32_t floor)
        {
            mReason = Rejection::None;
            if (floor != NearReserve) return reject(Rejection::Far);
            const auto before = mBackend.sample();
            if (before.query != 0) return reject(Rejection::Query);
            if (before.kernelFree < KernelMinimum) return reject(Rejection::Kernel);
            const auto deficit = before.kernelFree < NearReserve ? NearReserve - before.kernelFree : 0;
            const auto needed = deficit > GuardBytes ? deficit : GuardBytes;
            const unsigned required = (needed + SegmentBytes - 1) / SegmentBytes;
            if (mCount >= required) return true;
            if (before.free < (required - mCount) * SegmentBytes + 1024 * 1024)
                return reject(Rejection::FreeHeap);
            while (mCount < required)
            {
                void* p = mBackend.allocate(SegmentBytes);
                if (!p) return reject(Rejection::Allocation);
                mBlocks[mCount++] = p;
                const auto after = mBackend.sample();
                if (after.query != 0) return reject(Rejection::Query);
                // Never create admission credit by taking memory from the kernel.
                if (after.kernelFree < before.kernelFree || after.arena > before.arena
                    || after.mapped > before.mapped)
                    return reject(Rejection::HeapGrowth);
            }
            return true;
        }

        bool held() const { return mCount != 0; }
        std::uint32_t bytesHeld() const { return mCount * SegmentBytes; }
        Rejection rejection() const { return mReason; }

    private:
        bool reject(Rejection reason) { mReason = reason; release(); return false; }
        void release()
        {
            while (mCount) mBackend.release(mBlocks[--mCount]);
        }
        Backend& mBackend;
        void* mBlocks[MaxSegments]{};
        unsigned mCount = 0;
        Rejection mReason = Rejection::None;
    };
}
