#pragma once

#include "OsgGlobalMapImage.hpp"
#include <osg/Texture2D>

namespace OpenMWPS3::OSG
{
    enum class GlobalMapPublication { Updated, AwaitingSourceImage, InvalidImage };

    // The legacy RTT fallback calls copyTexImage2D on the destination, which
    // drops its CPU image and shrinks it to one cell. Keep CPU pixels
    // authoritative until the native local-map producer supplies its image.
    inline GlobalMapPublication publishGlobalMapImage(osg::Texture2D& texture,
        osg::Image& image, int x, int top, int width, int height,
        const osg::Texture2D* source, const osg::Image* landMask, bool clear,
        float left = 0.f, float sourceTop = 0.f, float right = 1.f, float bottom = 1.f)
    {
        texture.setUnRefImageDataAfterApply(false);
        if (texture.getImage() != &image)
            texture.setImage(&image);
        texture.setTextureSize(image.s(), image.t());
        if (source && !source->getImage())
            return GlobalMapPublication::AwaitingSourceImage;
        return updateGlobalMapImage(image, x, top, width, height,
                   source ? source->getImage() : nullptr, landMask, clear,
                   left, sourceTop, right, bottom)
            ? GlobalMapPublication::Updated : GlobalMapPublication::InvalidImage;
    }
}
