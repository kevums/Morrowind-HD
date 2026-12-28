#pragma once
#include <array>
#include <cstddef>

namespace OpenMWPS3::World
{
    // Keep just the references that can be processed this update. Stable ties
    // preserve the scene's registration order without allocating or sorting the
    // entire eligible population.
    template <class T, std::size_t Capacity, class Less>
    class ExteriorCandidateQueue
    {
    public:
        explicit ExteriorCandidateQueue(Less less) : mLess(less) { static_assert(Capacity > 0); }
        void push(const T& value)
        {
            ++mEligible;
            std::size_t at = 0;
            while (at < mSize && !mLess(value, mItems[at])) ++at;
            if (at == Capacity) return;
            if (mSize < Capacity) ++mSize;
            for (std::size_t i = mSize - 1; i > at; --i) mItems[i] = mItems[i - 1];
            mItems[at] = value;
        }
        const T* begin() const { return mItems.data(); }
        const T* end() const { return mItems.data() + mSize; }
        std::size_t size() const { return mSize; }
        std::size_t eligible() const { return mEligible; }
    private:
        std::array<T, Capacity> mItems {};
        Less mLess;
        std::size_t mSize = 0;
        std::size_t mEligible = 0;
    };

    struct ExteriorStreamingRetry
    {
        static constexpr float BlockedSeconds = 0.5F;
        static constexpr float WakeDistance = 64.0F;
        static bool moved(float dx, float dy)
        { return dx * dx + dy * dy >= WakeDistance * WakeDistance; }
        static float elapsedAfter(bool blocked, unsigned activated, unsigned retired, float interval)
        { return blocked && activated == 0 && retired == 0 ? interval - BlockedSeconds : 0.0F; }
    };
}
