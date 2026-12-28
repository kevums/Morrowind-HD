#pragma once

#include <osg/Image>
#include <osg/Material>
#include <osg/Texture2D>

#include "OsgRenderLeafBridge.hpp"

namespace OpenMWPS3::OSG
{
    // WP1321 captured an untextured WorldLit program whose diffuse factor is
    // vec4(1). A white 1x1 image with native edge clamping gives that same
    // factor through the existing shader, including its material alpha.
    [[nodiscard]] inline bool hasConstantWhiteDiffuseTexture(const osg::Texture2D* texture)
    {
        const osg::Image* image = texture != nullptr ? texture->getImage() : nullptr;
        if (image == nullptr || !image->valid() || image->s() != 1 || image->t() != 1
            || image->r() != 1 || image->getPixelFormat() != GL_RGBA
            || image->getDataType() != GL_UNSIGNED_BYTE || image->getTotalSizeInBytes() < 4
            || image->getNumMipmapLevels() != 1)
            return false;
        for (const auto axis : { osg::Texture::WRAP_S, osg::Texture::WRAP_T })
        {
            const auto wrap = texture->getWrap(axis);
            if (wrap != osg::Texture::CLAMP && wrap != osg::Texture::CLAMP_TO_EDGE)
                return false;
        }
        const auto* pixel = image->data();
        return pixel[0] == 255 && pixel[1] == 255 && pixel[2] == 255 && pixel[3] == 255;
    }

    [[nodiscard]] inline bool hasConstantWhiteDiffuseInputs(const ResolvedDraw& draw)
    {
        static constexpr std::array<float, 16> Identity = {
            1.f, 0.f, 0.f, 0.f, 0.f, 1.f, 0.f, 0.f,
            0.f, 0.f, 1.f, 0.f, 0.f, 0.f, 0.f, 1.f };
        return draw.environmentRoute == EnvironmentRouteCategory::None
            && !draw.simpleWater && !draw.particle && draw.texCoords == nullptr
            // The captured colorMode=0 path ignores passColor. Native WorldLit
            // multiplies vertex color, so only its default white is equivalent.
            && draw.colors == nullptr
            && draw.blendMode == Renderer::NativeBlendMode::Disabled
            && !draw.alphaTest && draw.shadowBindingCount == 0
            && draw.material != nullptr && draw.material->getColorMode() == osg::Material::OFF
            && draw.textureMatrix == Identity && hasConstantWhiteDiffuseTexture(draw.baseTexture);
    }
}
