#pragma once

#include <osg/Image>

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>

namespace OpenMWPS3::OSG
{
    namespace Detail
    {
        struct RgbaCopyLayout
        {
            std::size_t rowBytes;
            std::size_t stride;
            std::size_t span;
        };

        inline bool rgbaCopyLayout(const osg::Image& image, RgbaCopyLayout& layout) noexcept
        {
            if (!image.data() || image.s() <= 0 || image.t() <= 0 || image.r() != 1
                || image.getPixelFormat() != GL_RGBA || image.getDataType() != GL_UNSIGNED_BYTE
                || !image.getMipmapLevels().empty())
                return false;
            const auto packing = image.getPacking();
            const auto rowLength = image.getRowLength();
            if ((packing != 1 && packing != 2 && packing != 4 && packing != 8)
                || (rowLength != 0 && rowLength < image.s()))
                return false;
            const auto pixels = static_cast<std::size_t>(rowLength == 0 ? image.s() : rowLength);
            constexpr auto maximum = std::numeric_limits<std::size_t>::max();
            if (pixels > (maximum - (packing - 1)) / 4)
                return false;
            layout.rowBytes = static_cast<std::size_t>(image.s()) * 4;
            layout.stride = (pixels * 4 + packing - 1) & ~static_cast<std::size_t>(packing - 1);
            const auto height = static_cast<std::size_t>(image.t());
            if (height > maximum / layout.stride || layout.stride * height > std::numeric_limits<unsigned int>::max()
                || image.getRowStepInBytes() != layout.stride)
                return false;
            layout.span = layout.stride * (height - 1) + layout.rowBytes;
            return true;
        }
    }

    // Match Image::copySubImage for an in-bounds, non-aliasing RGBA byte copy.
    // False leaves both images untouched so the caller can retain OSG's general
    // conversion/allocation path for other formats and layouts.
    inline bool copyRgbaImageRectangle(osg::Image& destination, int x, int y,
        const osg::Image& source) noexcept
    {
        Detail::RgbaCopyLayout src {}, dst {};
        if (!Detail::rgbaCopyLayout(source, src) || !Detail::rgbaCopyLayout(destination, dst)
            || x < 0 || y < 0 || x >= destination.s() || y >= destination.t()
            || source.s() > destination.s() - x || source.t() > destination.t() - y)
            return false;
        const auto sourceAddress = reinterpret_cast<std::uintptr_t>(source.data());
        const auto destinationAddress = reinterpret_cast<std::uintptr_t>(destination.data());
        constexpr auto maximumAddress = std::numeric_limits<std::uintptr_t>::max();
        if (src.span > maximumAddress - sourceAddress || dst.span > maximumAddress - destinationAddress)
            return false;
        if (sourceAddress < destinationAddress + dst.span && destinationAddress < sourceAddress + src.span)
            return false;
        auto* output = destination.data() + static_cast<std::size_t>(y) * dst.stride
            + static_cast<std::size_t>(x) * 4;
        const auto* input = source.data();
        for (int row = 0; row < source.t(); ++row)
        {
            std::memcpy(output, input, src.rowBytes);
            if (row + 1 != source.t())
            {
                output += dst.stride;
                input += src.stride;
            }
        }
        return true;
    }
}
