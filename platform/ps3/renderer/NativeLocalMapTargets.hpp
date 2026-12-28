#pragma once

#include <cstddef>
#include <cstdint>
#include <span>

namespace OpenMWPS3::Renderer
{
    struct NativeLocalMapRequest
    {
        std::uint64_t textureIdentity = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        std::uint32_t clearDepthStencil = 0xffffffffU;

        bool operator==(const NativeLocalMapRequest&) const = default;
    };

    struct NativeLocalMapLayout
    {
        std::uint32_t pitch = 0;
        std::size_t surfaceBytes = 0;
        std::size_t rgbaBytes = 0;
        bool valid = false;
    };

    // One temporary color/depth pair serves a whole camera, including empty
    // cells. The largest admitted pair is 8 MiB; no per-eye copies are needed.
    constexpr NativeLocalMapLayout localMapLayout(std::uint32_t width, std::uint32_t height)
    {
        if (width == 0 || height == 0 || width > 1024 || height > 1024)
            return {};
        const auto pitch = (width * 4U + 63U) & ~63U;
        return {pitch, std::size_t(pitch) * height,
            std::size_t(width) * height * 4U, true};
    }

    // RSX storage is ARGB in top-to-bottom rows. OSG GL_RGBA images have their
    // first row at the bottom. Copy completed transfer bands without depending
    // on host endianness, and leave row padding outside the output untouched.
    inline bool copyLocalMapBand(std::span<const std::uint32_t> source,
        std::uint32_t pitchWords, std::uint32_t firstRow, std::uint32_t rows,
        std::uint32_t width, std::uint32_t height, std::span<std::uint8_t> rgba)
    {
        const auto layout = localMapLayout(width, height);
        if (!layout.valid || rows == 0 || pitchWords < width || firstRow >= height
            || rows > height - firstRow || rgba.size() != layout.rgbaBytes
            || source.size() < std::size_t(rows - 1U) * pitchWords + width)
            return false;
        for (std::uint32_t y = 0; y < rows; ++y)
            for (std::uint32_t x = 0; x < width; ++x)
            {
                const auto pixel = source[std::size_t(y) * pitchWords + x];
                auto* out = rgba.data() + (std::size_t(height - 1U - firstRow - y) * width + x) * 4U;
                out[0] = static_cast<std::uint8_t>(pixel >> 16);
                out[1] = static_cast<std::uint8_t>(pixel >> 8);
                out[2] = static_cast<std::uint8_t>(pixel);
                out[3] = static_cast<std::uint8_t>(pixel >> 24);
            }
        return true;
    }

    class NativeLocalMapTargets
    {
    public:
        virtual ~NativeLocalMapTargets() = default;
        virtual bool beginLocalMap(const NativeLocalMapRequest& request) = 0;
        virtual bool localMapActive(const NativeLocalMapRequest& request) const = 0;
        // A matching end always releases the temporary target and restores
        // scene rendering, including cancellation or a failed publication.
        virtual bool endLocalMap(const NativeLocalMapRequest& request,
            std::span<std::uint8_t> rgba, bool publish) = 0;
    };
}
