#include "PresentationFilterPolicy.hpp"

#include "StereoLayoutPolicy.hpp"

namespace OpenMWPS3::Renderer
{
    bool makePresentationFilterPlan(PresentationFilterMode mode,
        std::uint16_t surfaceWidth, std::uint16_t surfaceHeight,
        DisplayProfile displayProfile, PresentationFilterPlan& result)
    {
        result = {};
        const DisplayProfilePlan display = displayProfilePlan(displayProfile);
        if (!isValid(mode) || !isValid(display)
            || surfaceWidth != display.surfaceWidth
            || surfaceHeight != display.surfaceHeight)
            return false;

        result.mode = mode;
        result.displayProfile = displayProfile;
        result.stereoMode = display.stereoMode;
        result.framePacked = display.framePacked;
        if (mode == PresentationFilterMode::Off)
            return true;

        // Both styles are translucent geometry overlays. Even where a CRT edge
        // strip crosses a scanline, at least 77% of the source luminance remains.
        result.maximumAttenuation
            = mode == PresentationFilterMode::Crt ? 0.23F : 0.08F;
        result.samplesPresentedImage = false;
        result.intermediateCopyCount = 0;
        result.preservesFixedUi = result.maximumAttenuation <= 0.25F;

        if (!isStereo(displayProfile)
            || display.stereoMode == StereoPresentationMode::FrameSequential)
        {
            result.regions[0]
                = { 0, 0, surfaceWidth, surfaceHeight };
            result.passCount = 1;
            result.drawCount = 1;
            return true;
        }

        const StereoLayoutPlan layout = stereoLayoutPlan(displayProfile);
        if (!isValid(layout) || layout.presentationsPerPair != 1)
            return false;

        for (std::size_t index = 0; index < layout.eyes.size(); ++index)
        {
            const StereoEyePresentation& eye = layout.eyes[index];
            result.regions[index]
                = { eye.x, eye.y, eye.width, eye.height };
        }
        result.passCount = 2;
        result.drawCount = 2;
        return true;
    }
}
