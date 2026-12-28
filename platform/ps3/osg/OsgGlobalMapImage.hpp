#pragma once

#include "OsgRgbaImageCopy.hpp"

#include <algorithm>
#include <cmath>

namespace OpenMWPS3::OSG
{
    namespace Detail
    {
        inline bool mapByteLayout(const osg::Image& image, unsigned channels,
            RgbaCopyLayout& layout) noexcept
        {
            if (!image.data() || image.s() <= 0 || image.t() <= 0 || image.r() != 1
                || image.getDataType() != GL_UNSIGNED_BYTE || !image.getMipmapLevels().empty())
                return false;
            const auto packing = image.getPacking();
            const auto rowLength = image.getRowLength();
            if ((packing != 1 && packing != 2 && packing != 4 && packing != 8)
                || (rowLength != 0 && rowLength < image.s()))
                return false;
            const auto pixels = static_cast<std::size_t>(rowLength == 0 ? image.s() : rowLength);
            constexpr auto maximum = std::numeric_limits<std::size_t>::max();
            if (pixels > (maximum - (packing - 1)) / channels)
                return false;
            layout.rowBytes = static_cast<std::size_t>(image.s()) * channels;
            layout.stride = (pixels * channels + packing - 1) & ~static_cast<std::size_t>(packing - 1);
            const auto height = static_cast<std::size_t>(image.t());
            if (height > maximum / layout.stride || layout.stride * height > std::numeric_limits<unsigned>::max()
                || image.getRowStepInBytes() != layout.stride)
                return false;
            layout.span = layout.stride * (height - 1) + layout.rowBytes;
            const auto address = reinterpret_cast<std::uintptr_t>(image.data());
            return layout.span <= std::numeric_limits<std::uintptr_t>::max() - address;
        }

        inline bool mapImagesOverlap(const osg::Image& a, std::size_t aSpan,
            const osg::Image& b, std::size_t bSpan) noexcept
        {
            const auto aBegin = reinterpret_cast<std::uintptr_t>(a.data());
            const auto bBegin = reinterpret_cast<std::uintptr_t>(b.data());
            return aBegin < bBegin + bSpan && bBegin < aBegin + aSpan;
        }

        inline void sampleMapRow(unsigned char* output, const unsigned char* maskRow, const osg::Image& source,
            const RgbaCopyLayout& src, unsigned channels, int width, int height, int row,
            float left, float sourceTop, float right, float bottom) noexcept
        {
            const double sy = (1.0 - bottom + (row + 0.5) * (bottom - sourceTop) / height) * source.t() - 0.5;
            const int iy = static_cast<int>(std::floor(sy));
            const double fy = sy - iy;
            const auto* row0 = source.data() + static_cast<std::size_t>(std::clamp(iy, 0, source.t() - 1)) * src.stride;
            const auto* row1 = source.data() + static_cast<std::size_t>(std::clamp(iy + 1, 0, source.t() - 1)) * src.stride;
            for (int column = 0; column < width; ++column)
            {
                const double sx = (left + (column + 0.5) * (right - left) / width) * source.s() - 0.5;
                const int ix = static_cast<int>(std::floor(sx));
                const double fx = sx - ix;
                const auto x0 = static_cast<std::size_t>(std::clamp(ix, 0, source.s() - 1)) * channels;
                const auto x1 = static_cast<std::size_t>(std::clamp(ix + 1, 0, source.s() - 1)) * channels;
                for (unsigned component = 0; component < 4; ++component)
                {
                    double value = 255.0;
                    if (component < channels)
                    {
                        const double a = row0[x0 + component] * (1.0 - fx) + row0[x1 + component] * fx;
                        const double b = row1[x0 + component] * (1.0 - fx) + row1[x1 + component] * fx;
                        value = a * (1.0 - fy) + b * fy;
                    }
                    if (component == 3 && maskRow != nullptr)
                        value *= maskRow[column] / 255.0;
                    output[column * 4U + component] = static_cast<unsigned char>(std::clamp(value + 0.5, 0.0, 255.0));
                }
            }
        }
    }

    // The global-map quad uses top-left rectangles, GL linear/clamp sampling,
    // overwrite (not alpha blending), and a destination-sized land alpha mask.
    // Keep CPU pixels authoritative for UI upload and saved-game PNGs. No GL
    // readback or temporary image is needed. False leaves the image untouched.
    inline bool updateGlobalMapImage(osg::Image& destination, int x, int top,
        int width, int height, const osg::Image* source, const osg::Image* landMask,
        bool clear, float left = 0.f, float sourceTop = 0.f,
        float right = 1.f, float bottom = 1.f) noexcept
    {
        Detail::RgbaCopyLayout dst {}, src {}, mask {};
        if (destination.getPixelFormat() != GL_RGBA || !Detail::mapByteLayout(destination, 4, dst)
            || x < 0 || top < 0 || width <= 0 || height <= 0
            || x >= destination.s() || top >= destination.t()
            || width > destination.s() - x || height > destination.t() - top)
            return false;
        unsigned channels = 0;
        if (source != nullptr)
        {
            channels = source->getPixelFormat() == GL_RGBA ? 4 : source->getPixelFormat() == GL_RGB ? 3 : 0;
            if (channels == 0 || !Detail::mapByteLayout(*source, channels, src)
                || Detail::mapImagesOverlap(destination, dst.span, *source, src.span)
                || !std::isfinite(left) || !std::isfinite(sourceTop) || !std::isfinite(right) || !std::isfinite(bottom)
                || left < 0.f || sourceTop < 0.f || right > 1.f || bottom > 1.f
                || left >= right || sourceTop >= bottom)
                return false;
            if (landMask != nullptr
                && (landMask->getPixelFormat() != GL_ALPHA
                    || landMask->s() != destination.s() || landMask->t() != destination.t()
                    || !Detail::mapByteLayout(*landMask, 1, mask)
                    || Detail::mapImagesOverlap(destination, dst.span, *landMask, mask.span)))
                return false;
        }
        else if (!clear)
            return false;

        if (clear)
            for (int row = 0; row < destination.t(); ++row)
                std::memset(destination.data() + static_cast<std::size_t>(row) * dst.stride, 0, dst.rowBytes);
        if (source != nullptr)
        {
            const int y = destination.t() - top - height;
            for (int row = 0; row < height; ++row)
            {
                auto* output = destination.data() + static_cast<std::size_t>(y + row) * dst.stride + x * 4U;
                const auto* maskRow = landMask != nullptr
                    ? landMask->data() + static_cast<std::size_t>(y + row) * mask.stride + x : nullptr;
                Detail::sampleMapRow(output, maskRow, *source, src, channels, width, height, row,
                    left, sourceTop, right, bottom);
            }
        }
        destination.dirty();
        return true;
    }
}
