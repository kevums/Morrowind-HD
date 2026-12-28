#pragma once

#include "OsgResourceLowering.hpp"
#include "../renderer/NativeUiCursorImage.hpp"
#include <osg/Image>
#include <osg/Texture2D>

namespace OpenMWPS3::OSG
{
    inline bool registerCursorImage(std::string_view name, osg::Image* image,
        int width, int height, int hotspotX, int hotspotY, int rotation)
    {
        if (!image || image->s() <= 0 || image->t() <= 0 || image->s() > 256 || image->t() > 256)
            return false;
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(image);
        ResolvedDraw draw;
        draw.baseTexture = texture;
        draw.textureIdentity = reinterpret_cast<std::uintptr_t>(texture.get());
        TextureLoweringPlan plan;
        if (describeTexture(draw, plan) != ResourceLowerStatus::Ready
            || forceTexturePlanArgb8(plan) != ResourceLowerStatus::Ready)
            return false;
        std::vector<std::uint32_t> pixels(plan.nativeBytes / sizeof(std::uint32_t));
        if (writeTextureArgb8(draw, plan, pixels) != ResourceLowerStatus::Ready)
            return false;
        // Use the same byte-order-aware BC/RGBA decoder as native menu textures.
        // osg::Image::getColor is not the native DDS decoding contract.
        return Renderer::registerNativeUiCursorImage(name, width, height, hotspotX, hotspotY,
            rotation, plan.width, plan.height, [&](int x, int y) {
                return pixels[static_cast<std::size_t>(y) * plan.width + x];
            });
    }
}
