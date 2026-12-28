#pragma once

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

    // Kernel availability excludes the reusable blocks owned by malloc. Probing
    // them with unrelated allocations can itself grow the arena and prevent all
    // progress. Discount fragmented free space by half, cap its contribution,
    // and resample for each actual object instead of allocating a dummy reserve.
    template <class Backend>
    class ExteriorHeapBudget
    {
    public:
        static constexpr std::uint32_t NearReserve = 8 * 1024 * 1024;
        static constexpr std::uint32_t KernelMinimum = 4 * 1024 * 1024;
        static constexpr std::uint32_t MaximumHeapCredit = 4 * 1024 * 1024;
        static constexpr unsigned PressureBatch = 1;
        enum class Rejection { None, Far, Query, Kernel, InvalidHeap, Budget };

        explicit ExteriorHeapBudget(Backend& backend) : mBackend(backend) {}

        bool admit(std::uint32_t floor)
        {
            mReason = Rejection::None;
            mCredit = 0;
            if (floor != NearReserve) return reject(Rejection::Far);
            const auto memory = mBackend.sample();
            if (memory.query != 0) return reject(Rejection::Query);
            if (memory.kernelFree < KernelMinimum) return reject(Rejection::Kernel);
            // Reject invalid/signed-overflow mallinfo values; keepcost is already
            // included in fordblks and must never be counted a second time.
            if (memory.free > memory.arena || memory.arena > 256ULL * 1024 * 1024)
                return reject(Rejection::InvalidHeap);
            const auto discounted = memory.free / 2;
            mCredit = discounted < MaximumHeapCredit ? discounted : MaximumHeapCredit;
            if (static_cast<std::uint64_t>(memory.kernelFree) + mCredit < NearReserve)
                return reject(Rejection::Budget);
            return true;
        }

        std::uint32_t creditBytes() const { return mCredit; }
        Rejection rejection() const { return mReason; }

    private:
        bool reject(Rejection reason) { mReason = reason; return false; }
        Backend& mBackend;
        std::uint32_t mCredit = 0;
        Rejection mReason = Rejection::None;
    };
}
