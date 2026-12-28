#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <span>

namespace OpenMWPS3::Renderer
{
    constexpr std::uint32_t SavePreviewWidth = 518;
    constexpr std::uint32_t SavePreviewHeight = 266;
    constexpr std::uint32_t SavePreviewDisplayWidth = 259;
    constexpr std::uint32_t SavePreviewDisplayHeight = 133;

    inline bool validSavePreview(std::span<unsigned char> rgb,
        std::uint32_t width, std::uint32_t height)
    {
        return rgb.data() != nullptr && width != 0 && height != 0 && width <= SavePreviewWidth
            && height <= SavePreviewHeight && rgb.size() == std::size_t(width) * height * 3;
    }

    struct SavePreviewCrop
    {
        std::uint32_t x, y, width, height;
    };

    inline SavePreviewCrop savePreviewCrop(std::uint32_t sourceWidth,
        std::uint32_t sourceHeight, std::uint32_t width, std::uint32_t height)
    {
        if (!sourceWidth || !sourceHeight || !width || !height)
            return {};
        std::uint32_t cropWidth = sourceWidth, cropHeight = sourceHeight;
        if (std::uint64_t(sourceWidth) * height > std::uint64_t(sourceHeight) * width)
            cropWidth = std::max(1U, std::uint32_t(std::uint64_t(sourceHeight) * width / height));
        else
            cropHeight = std::max(1U, std::uint32_t(std::uint64_t(sourceWidth) * height / width));
        return { (sourceWidth - cropWidth) / 2, (sourceHeight - cropHeight) / 2,
            cropWidth, cropHeight };
    }

    // Pixel centres, including the last destination pixel, stay inside the crop.
    inline std::uint32_t savePreviewSample(std::uint32_t pixel,
        std::uint32_t extent, std::uint32_t destinationExtent)
    {
        return std::uint32_t((std::uint64_t(pixel) * 2 + 1) * extent / (2 * destinationExtent));
    }

    // RSX bands are top-down ARGB words. OSG images used by the save writer and
    // its inverted-UV preview widget are bottom-up RGB. No full-frame CPU image.
    inline bool copySavePreviewBand(std::span<const std::uint32_t> pixels,
        std::uint32_t pitchWords, std::uint32_t sourceWidth, std::uint32_t sourceHeight,
        std::uint32_t sourceY, std::uint32_t rows, std::span<unsigned char> rgb,
        std::uint32_t width, std::uint32_t height)
    {
        if (!validSavePreview(rgb, width, height) || !sourceWidth || !sourceHeight
            || pitchWords < sourceWidth || sourceY >= sourceHeight
            || !rows || rows > sourceHeight - sourceY
            || std::uint64_t(pitchWords) * rows > pixels.size())
            return false;
        const auto crop = savePreviewCrop(sourceWidth, sourceHeight, width, height);
        for (std::uint32_t y = 0; y < height; ++y)
        {
            const auto sy = crop.y + savePreviewSample(y, crop.height, height);
            if (sy < sourceY || sy - sourceY >= rows)
                continue;
            for (std::uint32_t x = 0; x < width; ++x)
            {
                const auto sx = crop.x + savePreviewSample(x, crop.width, width);
                const auto pixel = pixels[std::size_t(sy - sourceY) * pitchWords + sx];
                const auto dst = (std::size_t(height - 1 - y) * width + x) * 3;
                rgb[dst] = static_cast<unsigned char>(pixel >> 16);
                rgb[dst + 1] = static_cast<unsigned char>(pixel >> 8);
                rgb[dst + 2] = static_cast<unsigned char>(pixel);
            }
        }
        return true;
    }

    struct NativeSavePreviewBinding
    {
        void* owner = nullptr;
        bool (*capture)(void*, std::span<unsigned char>, std::uint32_t, std::uint32_t) = nullptr;
    };

    inline NativeSavePreviewBinding& nativeSavePreviewBinding()
    {
        static NativeSavePreviewBinding binding;
        return binding;
    }

    inline bool captureNativeSavePreview(std::span<unsigned char> rgb,
        std::uint32_t width, std::uint32_t height)
    {
        const auto binding = nativeSavePreviewBinding();
        return validSavePreview(rgb, width, height) && binding.owner && binding.capture
            && binding.capture(binding.owner, rgb, width, height);
    }
}
