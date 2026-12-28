#include "VideoModeTransitionPolicy.hpp"

#include <iostream>

namespace
{
    int gFailures = 0;

#define CHECK(condition)                                                        \
    do                                                                          \
    {                                                                           \
        if (!(condition))                                                       \
        {                                                                       \
            std::cerr << __FILE__ << ':' << __LINE__                            \
                      << ": check failed: " #condition << '\n';                \
            ++gFailures;                                                        \
        }                                                                       \
    } while (false)
}

int main()
{
    using namespace OpenMWPS3::Renderer;

    constexpr VideoModeShape sd480 { 720, 480, false };
    constexpr VideoModeShape hd720 { 1280, 720, false };
    constexpr VideoModeShape fullHd { 1920, 1080, false };
    constexpr VideoModeShape packed { 1280, 1470, true };
    constexpr DisplayBufferCapacity hdBuffers { 5120, 720, true };
    constexpr DisplayBufferCapacity fullHdBuffers { 7680, 1080, true };

    static_assert(videoModeHandoffStrategy(true, true)
        == VideoModeHandoffStrategy::RetainAdopted);
    static_assert(videoModeHandoffStrategy(true, false)
        == VideoModeHandoffStrategy::ConfigureThenRegisterAdopted);
    static_assert(videoModeHandoffStrategy(false, true)
        == VideoModeHandoffStrategy::RegisterThenConfigureRuntime);
    static_assert(videoModeHandoffStrategy(false, false)
        == VideoModeHandoffStrategy::RegisterThenConfigureRuntime);

    constexpr VideoModeTransitionPlan growTo1080
        = planVideoModeTransition(hd720, fullHd, hdBuffers);
    static_assert(growTo1080.valid && !growTo1080.reuseAdoptedBuffers);
    static_assert(growTo1080.runtimeBuffers.pitch == 7680
        && growTo1080.runtimeBuffers.height == 1080);
    static_assert(!growTo1080.requiresBaseline720p);

    constexpr VideoModeTransitionPlan shrinkTo720
        = planVideoModeTransition(fullHd, hd720, fullHdBuffers);
    static_assert(shrinkTo720.valid && shrinkTo720.reuseAdoptedBuffers);
    static_assert(shrinkTo720.runtimeBuffers.pitch == 7680
        && shrinkTo720.runtimeBuffers.height == 1080
        && shrinkTo720.runtimeBuffers.ready);

    constexpr VideoModeTransitionPlan packedFrom1080
        = planVideoModeTransition(fullHd, packed, fullHdBuffers);
    static_assert(packedFrom1080.valid
        && !packedFrom1080.reuseAdoptedBuffers);
    static_assert(packedFrom1080.requiresBaseline720p);
    static_assert(packedFrom1080.baselineSource
        == VideoModeTransitionBufferSource::Adopted);
    static_assert(packedFrom1080.runtimeBuffers.pitch == 5120
        && packedFrom1080.runtimeBuffers.height == 1470);

    constexpr VideoModeTransitionPlan packedFrom1080WithoutAdopted
        = planVideoModeTransition(fullHd, packed, {});
    static_assert(packedFrom1080WithoutAdopted.valid);
    static_assert(packedFrom1080WithoutAdopted.baselineSource
        == VideoModeTransitionBufferSource::Runtime);
    static_assert(packedFrom1080WithoutAdopted.runtimeBuffers.pitch == 7680
        && packedFrom1080WithoutAdopted.runtimeBuffers.height == 1470);

    constexpr VideoModeTransitionPlan packedFrom480
        = planVideoModeTransition(sd480, packed, {});
    static_assert(packedFrom480.valid
        && packedFrom480.requiresBaseline720p);
    static_assert(packedFrom480.baselineSource
        == VideoModeTransitionBufferSource::Runtime);
    static_assert(packedFrom480.runtimeBuffers.pitch == 5120
        && packedFrom480.runtimeBuffers.height == 1470);

    constexpr VideoModeTransitionPlan alreadyPacked
        = planVideoModeTransition(packed, packed, {});
    static_assert(alreadyPacked.valid
        && !alreadyPacked.requiresBaseline720p);

    CHECK(!planVideoModeTransition({}, hd720, hdBuffers).valid);
    CHECK(!planVideoModeTransition(hd720, {}, hdBuffers).valid);
    return gFailures == 0 ? 0 : 1;
}
