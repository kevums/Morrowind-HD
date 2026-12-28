#include "DisplayProfilePolicy.hpp"

#include <cmath>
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

    constexpr DisplayProfilePlan hd
        = displayProfilePlan(DisplayProfile::Hd720p60);
    constexpr DisplayProfilePlan fullHd
        = displayProfilePlan(DisplayProfile::FullHd1080p30);
    constexpr DisplayProfilePlan framePacked
        = displayProfilePlan(DisplayProfile::FramePacked720p30);
    constexpr DisplayProfilePlan frameSequential
        = displayProfilePlan(DisplayProfile::FrameSequential720p30);
    constexpr DisplayProfilePlan sideBySide
        = displayProfilePlan(DisplayProfile::SideBySide1080p30);
    static_assert(isValid(hd) && isValid(fullHd) && isValid(framePacked)
        && isValid(frameSequential) && isValid(sideBySide));
    static_assert(hd.surfaceWidth == 1280 && hd.surfaceHeight == 720
        && hd.viewCount == 1 && hd.targetFramesPerSecond == 60);
    static_assert(fullHd.surfaceWidth == 1920 && fullHd.surfaceHeight == 1080
        && fullHd.viewCount == 1 && fullHd.targetFramesPerSecond == 30);
    static_assert(framePacked.surfaceWidth == 1280
        && framePacked.surfaceHeight == 1470
        && framePacked.viewWidth == 1280 && framePacked.viewHeight == 720
        && framePacked.viewCount == 2
        && framePacked.targetFramesPerSecond == 30
        && framePacked.targetPresentationsPerSecond == 30
        && framePacked.framePacked && framePacked.stereoDepthEnabled
        && framePacked.stereoMode == StereoPresentationMode::FramePacked);
    static_assert(frameSequential.surfaceWidth == 1280
        && frameSequential.surfaceHeight == 720
        && frameSequential.viewWidth == 1280
        && frameSequential.viewHeight == 720
        && frameSequential.targetFramesPerSecond == 30
        && frameSequential.targetPresentationsPerSecond == 60
        && !frameSequential.framePacked
        && frameSequential.stereoMode
            == StereoPresentationMode::FrameSequential);
    static_assert(sideBySide.surfaceWidth == 1920
        && sideBySide.surfaceHeight == 1080
        && sideBySide.viewWidth == 960 && sideBySide.viewHeight == 1080
        && sideBySide.targetFramesPerSecond == 30
        && sideBySide.targetPresentationsPerSecond == 30
        && !sideBySide.framePacked
        && sideBySide.stereoMode == StereoPresentationMode::SideBySide);

    CHECK(adjacentDisplayProfile(DisplayProfile::Hd720p60, true)
        == DisplayProfile::FullHd1080p30);
    CHECK(adjacentDisplayProfile(DisplayProfile::FullHd1080p30, true)
        == DisplayProfile::FramePacked720p30);
    CHECK(adjacentDisplayProfile(DisplayProfile::FramePacked720p30, true)
        == DisplayProfile::FrameSequential720p30);
    CHECK(adjacentDisplayProfile(DisplayProfile::FrameSequential720p30, true)
        == DisplayProfile::SideBySide1080p30);
    CHECK(adjacentDisplayProfile(DisplayProfile::SideBySide1080p30, true)
        == DisplayProfile::Hd720p60);
    CHECK(adjacentDisplayProfile(DisplayProfile::Hd720p60, false)
        == DisplayProfile::SideBySide1080p30);
    CHECK(!isValid(static_cast<DisplayProfile>(0xffU)));
    CHECK(displayProfileName(DisplayProfile::FramePacked720p30)[5] == '3');

    static_assert(isValidStereoDepthStep(StereoDepthMinimumStep));
    static_assert(isValidStereoDepthStep(StereoDepthDefaultStep));
    static_assert(isValidStereoDepthStep(StereoDepthMaximumStep));
    CHECK(!isValidStereoDepthStep(21));
    CHECK(adjacentStereoDepthStep(StereoDepthMinimumStep, false)
        == StereoDepthMinimumStep);
    CHECK(adjacentStereoDepthStep(StereoDepthMaximumStep, true)
        == StereoDepthMaximumStep);
    CHECK(adjacentStereoDepthStep(StereoDepthDefaultStep, true) == 11);
    CHECK(adjacentStereoDepthStep(StereoDepthDefaultStep, false) == 9);
    CHECK(std::fabs(stereoDepthScale(StereoDepthDefaultStep) - 1.0F)
        < 0.0001F);
    CHECK(std::fabs(stereoDepthScale(StereoDepthMaximumStep) - 2.0F)
        < 0.0001F);
    CHECK(stereoDepthScaleName(StereoDepthDefaultStep)[0] == '1');
    CHECK(stereoDepthScaleName(StereoDepthMaximumStep)[0] == '2');

    return gFailures == 0 ? 0 : 1;
}
