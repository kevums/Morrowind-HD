#include "StereoDrawRoutingPolicy.hpp"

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
                      << ": check failed: " #condition << '\n';                 \
            ++gFailures;                                                        \
        }                                                                       \
    } while (false)
}

int main()
{
    using namespace OpenMWPS3::Renderer;

    constexpr NativeViewport staleLeft { 0, 0, 960, 1080, true };
    constexpr NativeViewport rightStage { 960, 0, 960, 1080, true };
    static_assert(repairStaleStereoViewport(staleLeft, rightStage)
        == rightStage);
    CHECK(repairStaleStereoViewport(staleLeft, rightStage) == rightStage);

    constexpr NativeViewport fixedUi1080 { 0, 0, 1920, 1080, true };
    static_assert(repairStaleStereoViewport(fixedUi1080, rightStage)
        == fixedUi1080);
    CHECK(repairStaleStereoViewport(fixedUi1080, rightStage) == fixedUi1080);

    constexpr NativeViewport internalEyeStage { 0, 0, 960, 1080, true };
    constexpr NativeViewport taggedRight { 960, 0, 960, 1080, true };
    static_assert(routeTaggedStereoViewport(
        staleLeft, internalEyeStage, 1U) == taggedRight);
    CHECK(routeTaggedStereoViewport(staleLeft, internalEyeStage, 1U)
        == taggedRight);
    static_assert(routeTaggedStereoViewport(
        fixedUi1080, internalEyeStage, 1U) == fixedUi1080);
    CHECK(routeTaggedStereoViewport(fixedUi1080, internalEyeStage, 1U)
        == fixedUi1080);

    constexpr NativeViewport left { 0, 0, 640, 720, true };
    constexpr NativeViewport right { 640, 0, 640, 720, true };
    constexpr NativeViewport full { 0, 0, 1280, 720, true };

    constexpr NativeDrawRoutingPlan leftPlan = routeFramePackedDraw(
        StereoDrawKind::Perspective, left, {}, 1280, 720);
    static_assert(leftPlan.valid && leftPlan.routeCount == 1);
    static_assert(leftPlan.routes[0].target == NativeDrawTarget::LeftEye);
    static_assert(leftPlan.routes[0].viewport == full);

    constexpr NativeDrawRoutingPlan rightPlan = routeFramePackedDraw(
        StereoDrawKind::Perspective, right,
        { 700, 20, 500, 600, true }, 1280, 720);
    static_assert(rightPlan.valid && rightPlan.routeCount == 1);
    static_assert(rightPlan.routes[0].target == NativeDrawTarget::RightEye);
    static_assert(rightPlan.routes[0].viewport == full);
    static_assert(rightPlan.routes[0].scissor
        == NativeScissor { 120, 20, 1000, 600, true });

    constexpr NativeDrawRoutingPlan uiPlan = routeFramePackedDraw(
        StereoDrawKind::FixedUi, full,
        { 17, 23, 400, 200, true }, 1280, 720);
    static_assert(uiPlan.valid && uiPlan.routeCount == 2);
    static_assert(uiPlan.routes[0].target == NativeDrawTarget::LeftEye);
    static_assert(uiPlan.routes[1].target == NativeDrawTarget::RightEye);
    static_assert(uiPlan.routes[0].viewport == uiPlan.routes[1].viewport);
    static_assert(uiPlan.routes[0].scissor == uiPlan.routes[1].scissor);

    constexpr NativeDrawRoutingPlan leftUiPlan = routeFramePackedDraw(
        StereoDrawKind::FixedUi, left,
        { 20, 30, 500, 200, true }, 1280, 720);
    static_assert(leftUiPlan.valid && leftUiPlan.routeCount == 2);
    static_assert(
        leftUiPlan.routes[0].target == NativeDrawTarget::LeftEye);
    static_assert(
        leftUiPlan.routes[1].target == NativeDrawTarget::RightEye);
    static_assert(leftUiPlan.routes[0].viewport == full);
    static_assert(leftUiPlan.routes[1].viewport == full);
    static_assert(leftUiPlan.routes[0].scissor
        == NativeScissor { 40, 30, 1000, 200, true });
    static_assert(leftUiPlan.routes[0].scissor
        == leftUiPlan.routes[1].scissor);

    constexpr NativeDrawRoutingPlan redundantRightUiPlan
        = routeFramePackedDraw(
            StereoDrawKind::FixedUi, right,
            { 700, 20, 500, 600, true }, 1280, 720);
    static_assert(redundantRightUiPlan.valid
        && redundantRightUiPlan.routeCount == 0);

    constexpr NativeDrawRoutingPlan clippedAway = routeFramePackedDraw(
        StereoDrawKind::Perspective, left,
        { 900, 0, 100, 720, true }, 1280, 720);
    static_assert(clippedAway.valid && clippedAway.routeCount == 0);

    constexpr NativeViewport sideBySideLeft { 0, 0, 960, 1080, true };
    constexpr NativeViewport sideBySideRight { 960, 0, 960, 1080, true };
    constexpr NativeViewport sideBySideFull { 0, 0, 1920, 1080, true };
    constexpr NativeViewport sideBySideEyeTarget { 0, 0, 960, 1080, true };
    constexpr NativeDrawRoutingPlan sideBySideLeftPlan = routeStereoDraw(
        StereoDrawKind::Perspective, sideBySideLeft, {},
        1920, 1080, 960, 1080);
    static_assert(sideBySideLeftPlan.valid
        && sideBySideLeftPlan.routeCount == 1);
    static_assert(sideBySideLeftPlan.routes[0].target
        == NativeDrawTarget::LeftEye);
    static_assert(sideBySideLeftPlan.routes[0].viewport
        == sideBySideEyeTarget);

    constexpr NativeDrawRoutingPlan sideBySideRightPlan = routeStereoDraw(
        StereoDrawKind::Perspective, sideBySideRight,
        { 1000, 20, 500, 600, true }, 1920, 1080, 960, 1080);
    static_assert(sideBySideRightPlan.valid
        && sideBySideRightPlan.routeCount == 1);
    static_assert(sideBySideRightPlan.routes[0].target
        == NativeDrawTarget::RightEye);
    static_assert(sideBySideRightPlan.routes[0].viewport
        == sideBySideEyeTarget);
    static_assert(sideBySideRightPlan.routes[0].scissor
        == NativeScissor { 40, 20, 500, 600, true });

    constexpr NativeDrawRoutingPlan sideBySideUiPlan = routeStereoDraw(
        StereoDrawKind::FixedUi, sideBySideFull,
        { 17, 23, 400, 200, true }, 1920, 1080, 960, 1080);
    static_assert(sideBySideUiPlan.valid
        && sideBySideUiPlan.routeCount == 2);
    static_assert(sideBySideUiPlan.routes[0].viewport
        == sideBySideEyeTarget);
    static_assert(sideBySideUiPlan.routes[0].scissor
        == NativeScissor { 8, 23, 201, 200, true });
    static_assert(sideBySideUiPlan.routes[0].scissor
        == sideBySideUiPlan.routes[1].scissor);

    constexpr NativeDrawRoutingPlan sideBySideLeftUiPlan = routeStereoDraw(
        StereoDrawKind::FixedUi, sideBySideLeft,
        { 17, 23, 400, 200, true }, 1920, 1080, 960, 1080);
    static_assert(sideBySideLeftUiPlan.valid
        && sideBySideLeftUiPlan.routeCount == 2);
    static_assert(sideBySideLeftUiPlan.routes[0].target
        == NativeDrawTarget::LeftEye);
    static_assert(sideBySideLeftUiPlan.routes[1].target
        == NativeDrawTarget::RightEye);
    static_assert(sideBySideLeftUiPlan.routes[0].scissor
        == NativeScissor { 17, 23, 400, 200, true });
    static_assert(sideBySideLeftUiPlan.routes[0].scissor
        == sideBySideLeftUiPlan.routes[1].scissor);

    constexpr NativeDrawRoutingPlan sideBySideRedundantRightUiPlan
        = routeStereoDraw(StereoDrawKind::FixedUi, sideBySideRight,
            { 1000, 20, 500, 600, true }, 1920, 1080, 960, 1080);
    static_assert(sideBySideRedundantRightUiPlan.valid
        && sideBySideRedundantRightUiPlan.routeCount == 0);

    CHECK(!routeFramePackedDraw(
        StereoDrawKind::Perspective, full, {}, 1280, 720).valid);
    CHECK(!routeFramePackedDraw(
        StereoDrawKind::Perspective, left, {}, 1279, 720).valid);
    CHECK(!routeFramePackedDraw(
        StereoDrawKind::Perspective, left,
        { 1200, 0, 100, 720, true }, 1280, 720).valid);
    constexpr auto sharedSky = routeStereoDraw(StereoDrawKind::SharedSky,
        {0, 0, 960, 1080, true}, {}, 1920, 1080, 960, 1080);
    static_assert(sharedSky.valid && sharedSky.routeCount == 2
        && sharedSky.routes[0].viewport == sharedSky.routes[1].viewport);
    constexpr auto redundantSky = routeStereoDraw(StereoDrawKind::SharedSky,
        {960, 0, 960, 1080, true}, {}, 1920, 1080, 960, 1080);
    static_assert(redundantSky.valid && redundantSky.routeCount == 0);

    CHECK(!routeStereoDraw(
        StereoDrawKind::Perspective, sideBySideLeft, {},
        1920, 1080, 0, 1080).valid);

    return gFailures == 0 ? 0 : 1;
}
