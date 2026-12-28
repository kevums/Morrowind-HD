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

    // The kernel query excludes reusable malloc blocks. Under near-object
    // pressure, reserve a real contiguous block from the EXISTING heap, and
    // keep it allocated throughout the insertion batch. Fragmented totals alone
    // never admit work. Far scenery still requires its original kernel reserve.
    template <class Backend>
    class ExteriorHeapReserve
    {
    public:
        static constexpr std::uint32_t NearReserve = 8 * 1024 * 1024;
        static constexpr std::uint32_t GuardBytes = 2 * 1024 * 1024;
        static constexpr std::uint32_t KernelMinimum = NearReserve - GuardBytes;
        static constexpr unsigned PressureBatch = 4;

        explicit ExteriorHeapReserve(Backend& backend) : mBackend(backend) {}
        ExteriorHeapReserve(const ExteriorHeapReserve&) = delete;
        ExteriorHeapReserve& operator=(const ExteriorHeapReserve&) = delete;
        ~ExteriorHeapReserve() { release(); }

        bool admit(std::uint32_t floor)
        {
            if (floor != NearReserve)
                return false;
            const auto before = mBackend.sample();
            if (before.query != 0 || before.kernelFree < KernelMinimum)
                return false;
            if (mGuard)
                return true;
            // Leave at least a MiB of other reusable blocks for actual work.
            if (before.free < GuardBytes + 1024 * 1024)
                return false;
            mGuard = mBackend.allocate(GuardBytes);
            if (!mGuard)
                return false;
            const auto after = mBackend.sample();
            if (after.query != 0 || after.kernelFree < KernelMinimum
                || after.kernelFree < before.kernelFree || after.arena > before.arena
                || after.mapped > before.mapped)
            {
                // Growing the heap to manufacture a reserve cannot earn credit.
                release();
                return false;
            }
            return true;
        }

        bool held() const { return mGuard != nullptr; }

    private:
        void release()
        {
            if (mGuard)
            {
                mBackend.release(mGuard);
                mGuard = nullptr;
            }
        }
        Backend& mBackend;
        void* mGuard = nullptr;
    };
}
