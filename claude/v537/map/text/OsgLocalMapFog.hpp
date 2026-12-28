#pragma once

#include <cstdint>
#include <cstring>
#include <osg/Image>

namespace OpenMWPS3::OSG
{
    inline bool initializeLocalMapFog(osg::Image& image)
    {
        if (!image.data() || image.s() <= 0 || image.t() <= 0 || image.r() != 1
            || image.getPixelFormat() != GL_RGBA || image.getDataType() != GL_UNSIGNED_BYTE
            || image.getRowStepInBytes() < static_cast<unsigned>(image.s()) * 4U)
            return false;
        for (int y = 0; y < image.t(); ++y)
            for (int x = 0; x < image.s(); ++x)
            {
                auto* pixel = image.data(x, y);
                pixel[0] = pixel[1] = pixel[2] = 0;
                pixel[3] = 255;
            }
        image.dirty();
        return true;
    }

    // GL_RGBA/UNSIGNED_BYTE describes bytes, independent of PPU word order.
    inline std::uint8_t localMapFogAlpha(const unsigned char* pixel) { return pixel[3]; }

    inline bool revealLocalMapFog(unsigned char* pixel, std::uint8_t alpha)
    {
        const auto next = alpha < pixel[3] ? alpha : pixel[3];
        if (next == pixel[3]) return false;
        pixel[3] = next;
        return true;
    }
}
