#pragma once

#include "NativePreviewTargets.hpp"

namespace OpenMWPS3::Renderer
{
    // Preserve GL-origin packet coordinates. The RSX world submitter already
    // converts viewport/scissor Y using its current (offscreen) frame height.
    // Converting here as well would place cropped inventory previews wrongly.
    inline bool validPreviewRaster(const NativePreviewOwner& owner, const NativeViewport& viewport, const NativeScissor& scissor)
    {
        const auto fits = [&](const auto& box) {
            return !box.enabled || (box.width && box.height
                && unsigned(box.x) + box.width <= owner.width
                && unsigned(box.y) + box.height <= owner.height);
        };
        return validPreviewDimensions(owner.width, owner.height) && fits(viewport) && fits(scissor);
    }
}
