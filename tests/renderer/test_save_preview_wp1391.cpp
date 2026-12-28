#include "platform/ps3/renderer/SavePreview.hpp"
#include "platform/ps3/renderer/SavePreviewMemory.hpp"
#include "platform/ps3/osg/SavePreviewJpeg.hpp"

#include <array>
#include <cassert>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>

using namespace OpenMWPS3;

int main(int argc, char** argv)
{
    assert(argc == 2);
    const std::string directory = argv[1];
    std::array<unsigned char, 4 * 2 * 3> small {};
    std::array<std::uint32_t, 10 * 8> source {};
    for (unsigned y = 0; y < 8; ++y)
        for (unsigned x = 0; x < 8; ++x)
            source[y * 10 + x] = 0xff00007fU | (x << 16) | (y << 8);
    assert(Renderer::copySavePreviewBand(source, 10, 8, 8, 0, 3, small, 4, 2));
    assert(Renderer::copySavePreviewBand(std::span(source).subspan(30), 10, 8, 8, 3, 2, small, 4, 2));
    assert(Renderer::copySavePreviewBand(std::span(source).subspan(50), 10, 8, 8, 5, 3, small, 4, 2));
    for (unsigned x = 0; x < 4; ++x)
    {
        assert(small[x * 3] == x * 2 + 1 && small[x * 3 + 1] == 5 && small[x * 3 + 2] == 127);
        assert(small[12 + x * 3] == x * 2 + 1 && small[12 + x * 3 + 1] == 3);
    }
    const auto before = small;
    assert(!Renderer::copySavePreviewBand(source, 7, 8, 8, 0, 8, small, 4, 2));
    assert(!Renderer::copySavePreviewBand(source, 10, 8, 8, 7, 2, small, 4, 2));
    assert(!Renderer::copySavePreviewBand(std::span(source).first(12), 10, 8, 8, 0, 8, small, 4, 2));
    assert(small == before);
    assert(!Renderer::validSavePreview(small, 0, 2));
    assert(!Renderer::validSavePreview(small, 519, 266));
    assert(!Renderer::captureNativeSavePreview(small, 4, 2));
    unsigned called = 0;
    Renderer::nativeSavePreviewBinding() = { &called,
        [](void* context, std::span<unsigned char>, std::uint32_t, std::uint32_t)
        { ++*static_cast<unsigned*>(context); return true; } };
    assert(Renderer::captureNativeSavePreview(small, 4, 2) && called == 1);
    assert(!Renderer::captureNativeSavePreview(small, 4, 3) && called == 1);
    Renderer::nativeSavePreviewBinding() = {};
    assert(!Renderer::captureNativeSavePreview(small, 4, 2));
    assert(!Renderer::admitSavePreviewMemory(-1, 0xffffffffU, 0));
    assert(!Renderer::admitSavePreviewMemory(0, 8*1024*1024-1, 0));
    assert(!Renderer::admitSavePreviewMemory(0, 9*1024*1024-1, 1024*1024));
    assert(Renderer::admitSavePreviewMemory(0, 9*1024*1024, 1024*1024));
    assert(!Renderer::admitSavePreviewMemory(0, 0xffffffffU, 0xffffffffU));
    constexpr auto Width = Renderer::SavePreviewDisplayWidth;
    constexpr auto Height = Renderer::SavePreviewDisplayHeight;
    std::vector<unsigned char> guarded(Width * Height * 3 + 32, 0xa7);
    auto output = std::span(guarded).subspan(16, Width * Height * 3);
    const auto read = [&](const char* name)
    {
        std::ifstream stream(directory + "/" + name, std::ios::binary);
        assert(stream);
        return std::vector<char>(std::istreambuf_iterator<char>(stream), {});
    };
    for (const char* name : { "native.jpg", "legacy.jpg", "hd.jpg", "square.jpg", "tiny.jpg" })
    {
        const auto jpeg = read(name);
        assert(OSG::decodeSavePreviewJpeg(jpeg, output));
        // Input top half is red, bottom half blue. Bottom-up output must retain
        // orientation and RGB order, including when upscaling a tiny image.
        const auto bottom = ((Height / 4) * Width + Width / 2) * 3;
        const auto top = ((Height * 3 / 4) * Width + Width / 2) * 3;
        assert(output[bottom] < 12 && output[bottom+2] > 240);
        assert(output[top] > 240 && output[top+2] < 12);
        assert(!OSG::decodeSavePreviewJpeg(std::span(jpeg).first(jpeg.size()/2), output));
    }
    assert(OSG::decodeSavePreviewJpeg(read("gray.jpg"), output));
    assert(OSG::decodeSavePreviewJpeg(read("black-legacy.jpg"), output));
    assert(std::all_of(output.begin(), output.end(), [](auto value) { return value == 0; }));
    for (const char* name : { "progressive.jpg", "cmyk.jpg", "too-wide.jpg", "too-tall.jpg" })
        assert(!OSG::decodeSavePreviewJpeg(read(name), output));
    const auto jpeg = read("legacy.jpg");
    for (std::size_t size = 0; size < 200; ++size)
        assert(!OSG::decodeSavePreviewJpeg(std::span(jpeg).first(size), output));
    assert(!OSG::decodeSavePreviewJpeg(jpeg, output.first(50)));
    const std::vector<char> oversized(4 * 1024 * 1024 + 1);
    assert(!OSG::decodeSavePreviewJpeg(oversized, output));
    for (unsigned i = 0; i < 16; ++i)
        assert(guarded[i] == 0xa7 && guarded[guarded.size()-1-i] == 0xa7);
    std::puts("WP1391_SAVE_PREVIEW_HELPERS_PASS crop_rgb_orientation_bands_jpeg_errors_memory_binding");
}
