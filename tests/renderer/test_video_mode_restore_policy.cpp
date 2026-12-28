#include "VideoModeRestorePolicy.hpp"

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

    constexpr VideoModeShape hd720 { 1280, 720, false };
    constexpr VideoModeShape fullHd { 1920, 1080, false };
    constexpr VideoModeShape packed { 1280, 1470, true };
    constexpr VideoModeShape sd480 { 720, 480, false };
    constexpr DisplayBufferCapacity hdBuffers { 5120, 720, true };
    constexpr DisplayBufferCapacity fullHdBuffers { 7680, 1080, true };
    constexpr DisplayBufferCapacity packedBuffers { 5120, 1470, true };

    static_assert(canRepresent(hdBuffers, hd720));
    static_assert(!canRepresent(hdBuffers, fullHd));
    static_assert(canRepresent(packedBuffers, hd720));
    static_assert(!canRepresent({ 5000, 1470, true }, hd720));

    constexpr VideoModeRestorePlan unchanged
        = planVideoModeRestore(false, hd720, hd720, hdBuffers);
    static_assert(unchanged.valid && !unchanged.requiresAction);

    constexpr VideoModeRestorePlan from1080
        = planVideoModeRestore(true, hd720, fullHd, fullHdBuffers);
    static_assert(from1080.valid && from1080.requiresAction);
    static_assert(from1080.target == VideoModeRestoreTarget::Original);
    static_assert(from1080.shape.width == 1280
        && from1080.shape.height == 720);

    constexpr VideoModeRestorePlan keepOrdinary720
        = planVideoModeRestore(true, fullHd, hd720, hdBuffers);
    static_assert(keepOrdinary720.valid
        && !keepOrdinary720.requiresAction);
    static_assert(keepOrdinary720.target == VideoModeRestoreTarget::None);

    constexpr VideoModeRestorePlan packedToSafe720
        = planVideoModeRestore(true, fullHd, packed, packedBuffers);
    static_assert(packedToSafe720.valid
        && packedToSafe720.requiresAction);
    static_assert(
        packedToSafe720.target == VideoModeRestoreTarget::Safe720p);
    static_assert(packedToSafe720.shape == hd720);

    constexpr VideoModeRestorePlan packedToOriginalSd
        = planVideoModeRestore(true, sd480, packed, packedBuffers);
    static_assert(packedToOriginalSd.valid
        && packedToOriginalSd.requiresAction);
    static_assert(
        packedToOriginalSd.target == VideoModeRestoreTarget::Original);
    static_assert(packedToOriginalSd.shape == sd480);

    constexpr VideoModeRestorePlan failedInitUsesAdopted1080
        = planVideoModeRestore(true, fullHd, packed, fullHdBuffers);
    static_assert(failedInitUsesAdopted1080.valid
        && failedInitUsesAdopted1080.requiresAction);
    static_assert(failedInitUsesAdopted1080.target
        == VideoModeRestoreTarget::Original);

    CHECK(!planVideoModeRestore(
        true, fullHd, packed, {}).valid);
    CHECK(!planVideoModeRestore(
        true, {}, hd720, hdBuffers).valid);

    return gFailures == 0 ? 0 : 1;
}
