#include "StereoLayoutPolicy.hpp"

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

    constexpr StereoLayoutPlan framePacked
        = stereoLayoutPlan(DisplayProfile::FramePacked720p30);
    constexpr StereoLayoutPlan frameSequential
        = stereoLayoutPlan(DisplayProfile::FrameSequential720p30);
    constexpr StereoLayoutPlan sideBySide
        = stereoLayoutPlan(DisplayProfile::SideBySide1080p30);
    static_assert(isValid(framePacked));
    static_assert(isValid(frameSequential));
    static_assert(isValid(sideBySide));

    static_assert(framePacked.surfaceHeight == 1470
        && framePacked.blankingY == 720
        && framePacked.blankingHeight == 30
        && framePacked.eyes[1].y == 750);
    static_assert(frameSequential.presentationsPerPair == 2
        && frameSequential.eyes[0].presentationIndex == 0
        && frameSequential.eyes[1].presentationIndex == 1
        && frameSequential.eyes[0].x == frameSequential.eyes[1].x);
    static_assert(sideBySide.presentationsPerPair == 1
        && sideBySide.surfaceWidth == 1920
        && sideBySide.surfaceHeight == 1080
        && sideBySide.logicalWidth == 1920
        && sideBySide.logicalHeight == 1080
        && sideBySide.eyes[0].width == 960
        && sideBySide.eyes[0].height == 1080
        && sideBySide.eyes[1].x == 960
        && sideBySide.eyes[1].width == 960);

    CHECK(!isValid(stereoLayoutPlan(DisplayProfile::Hd720p60)));
    CHECK(!isValid(stereoLayoutPlan(DisplayProfile::FullHd1080p30)));
    StereoLayoutPlan invalid = sideBySide;
    invalid.eyes[1].x = 959;
    CHECK(!isValid(invalid));

    return gFailures == 0 ? 0 : 1;
}
