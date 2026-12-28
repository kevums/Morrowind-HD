#include "PresentationFilterPolicy.hpp"

#include <cstdint>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    bool overlaps(const OpenMWPS3::Renderer::PresentationFilterRegion& region,
        std::uint16_t y, std::uint16_t height)
    {
        return region.y < y + height && y < region.y + region.height;
    }
}

int main()
{
    using namespace OpenMWPS3::Renderer;

    static_assert(presentationFilterName(PresentationFilterMode::Off)[0] == 'O');
    static_assert(adjacentPresentationFilter(
        PresentationFilterMode::Off, true) == PresentationFilterMode::Scanlines);
    static_assert(adjacentPresentationFilter(
        PresentationFilterMode::Off, false) == PresentationFilterMode::Crt);

    PresentationFilterPlan off;
    CHECK(makePresentationFilterPlan(
        PresentationFilterMode::Off, 1280, 720,
        DisplayProfile::Hd720p60, off));
    CHECK(off.passCount == 0 && off.drawCount == 0);
    CHECK(off.intermediateCopyCount == 0);
    CHECK(!off.samplesPresentedImage && off.preservesFixedUi);

    PresentationFilterPlan scanlines;
    CHECK(makePresentationFilterPlan(
        PresentationFilterMode::Scanlines, 1280, 720,
        DisplayProfile::Hd720p60, scanlines));
    CHECK(scanlines.passCount == 1 && scanlines.drawCount == 1);
    CHECK(scanlines.regions[0].x == 0 && scanlines.regions[0].y == 0);
    CHECK(scanlines.regions[0].width == 1280
        && scanlines.regions[0].height == 720);
    CHECK(scanlines.maximumAttenuation <= 0.25F);
    CHECK(scanlines.intermediateCopyCount == 0
        && !scanlines.samplesPresentedImage);

    PresentationFilterPlan crtStereo;
    CHECK(makePresentationFilterPlan(
        PresentationFilterMode::Crt, 1280, 1470,
        DisplayProfile::FramePacked720p30, crtStereo));
    CHECK(crtStereo.passCount == 2 && crtStereo.drawCount == 2);
    CHECK(crtStereo.regions[0].y == 0
        && crtStereo.regions[0].height == 720);
    CHECK(crtStereo.regions[1].y == 750
        && crtStereo.regions[1].height == 720);
    CHECK(!overlaps(crtStereo.regions[0], 720, 30));
    CHECK(!overlaps(crtStereo.regions[1], 720, 30));
    CHECK(crtStereo.maximumAttenuation <= 0.25F);
    CHECK(crtStereo.preservesFixedUi);
    CHECK(crtStereo.intermediateCopyCount == 0
        && !crtStereo.samplesPresentedImage);

    PresentationFilterPlan sequential;
    CHECK(makePresentationFilterPlan(
        PresentationFilterMode::Scanlines, 1280, 720,
        DisplayProfile::FrameSequential720p30, sequential));
    CHECK(sequential.stereoMode == StereoPresentationMode::FrameSequential);
    CHECK(sequential.passCount == 1 && sequential.drawCount == 1);
    CHECK(sequential.regions[0].x == 0 && sequential.regions[0].y == 0);
    CHECK(sequential.regions[0].width == 1280
        && sequential.regions[0].height == 720);

    PresentationFilterPlan sideBySide;
    CHECK(makePresentationFilterPlan(
        PresentationFilterMode::Crt, 1920, 1080,
        DisplayProfile::SideBySide1080p30, sideBySide));
    CHECK(sideBySide.stereoMode == StereoPresentationMode::SideBySide);
    CHECK(sideBySide.passCount == 2 && sideBySide.drawCount == 2);
    CHECK(sideBySide.regions[0].x == 0
        && sideBySide.regions[0].width == 960);
    CHECK(sideBySide.regions[1].x == 960
        && sideBySide.regions[1].width == 960);

    PresentationFilterPlan invalid;
    CHECK(!makePresentationFilterPlan(
        PresentationFilterMode::Crt, 1280, 720,
        DisplayProfile::FramePacked720p30, invalid));
    CHECK(!makePresentationFilterPlan(
        static_cast<PresentationFilterMode>(0xffU), 1280, 720,
        DisplayProfile::Hd720p60, invalid));
    CHECK(!makePresentationFilterPlan(
        PresentationFilterMode::Scanlines, 0, 720,
        DisplayProfile::Hd720p60, invalid));

    return 0;
}
