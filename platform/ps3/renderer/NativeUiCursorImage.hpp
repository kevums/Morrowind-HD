#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <string>
#include <string_view>
#include <vector>

namespace OpenMWPS3::Renderer
{
    struct NativeUiCursorImage
    {
        int width = 0;
        int height = 0;
        int hotspotX = 0;
        int hotspotY = 0;
        std::vector<std::uint32_t> pixels;
    };

    // Small CPU copies survive native backend resets; only the selected image
    // occupies RSX memory. std::map keeps the selected address stable.
    inline auto& nativeUiCursorImages()
    {
        static std::map<std::string, NativeUiCursorImage, std::less<>> images;
        return images;
    }

    inline const NativeUiCursorImage*& nativeUiCursorImageStorage()
    {
        static const NativeUiCursorImage* image = nullptr;
        return image;
    }

    inline void selectNativeUiCursorImage(std::string_view name)
    {
        const auto& images = nativeUiCursorImages();
        auto it = images.find(name);
        if (it == images.end())
            it = images.find("arrow");
        nativeUiCursorImageStorage() = it == images.end() ? nullptr : &it->second;
    }

    // Sampling in image coordinates avoids SDL surface byte-order assumptions
    // on the big-endian PPU. Rotation follows OpenMW's -rotation SDL convention.
    template <class Sample>
    bool registerNativeUiCursorImage(std::string_view name, int width, int height,
        int hotspotX, int hotspotY, int rotation, int sourceWidth, int sourceHeight, Sample sample)
    {
        if (width <= 0 || height <= 0 || width > 128 || height > 128
            || sourceWidth <= 0 || sourceHeight <= 0)
            return false;
        auto& images = nativeUiCursorImages();
        if (images.find(name) != images.end())
            return true;
        NativeUiCursorImage image{width, height, hotspotX, hotspotY, {}};
        image.pixels.resize(static_cast<std::size_t>(width) * height);
        const double angle = rotation * 3.14159265358979323846 / 180.0;
        const double c = std::cos(angle), s = std::sin(angle);
        for (int y = 0; y < height; ++y)
            for (int x = 0; x < width; ++x)
            {
                const double dx = x + 0.5 - width * 0.5;
                const double dy = y + 0.5 - height * 0.5;
                const double sx = (c * dx - s * dy + width * 0.5) * sourceWidth / width;
                const double sy = (s * dx + c * dy + height * 0.5) * sourceHeight / height;
                if (sx >= 0 && sy >= 0 && sx < sourceWidth && sy < sourceHeight)
                    image.pixels[static_cast<std::size_t>(y) * width + x] = sample(int(sx), int(sy));
            }
        images.emplace(std::string(name), std::move(image));
        return true;
    }
}
