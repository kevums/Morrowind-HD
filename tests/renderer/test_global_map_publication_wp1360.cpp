#include "platform/ps3/osg/OsgGlobalMapPublication.hpp"
#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/Texture2D>
#include <osg/Viewport>
#include <cassert>
#include <iostream>
#include <map>
#include <vector>

namespace R = OpenMWPS3::Renderer;
using OpenMWPS3::OSG::updateGlobalMapImage;

namespace
{
    osg::ref_ptr<osg::Image> makeImage(int width, int height, GLenum format = GL_RGBA)
    {
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(width, height, 1, format, GL_UNSIGNED_BYTE, 1);
        std::memset(image->data(), 0, image->getTotalSizeInBytes());
        return image;
    }

    struct Backend final : R::NativeResourceBackend
    {
        unsigned uploads = 0;
        R::NativeResourceHandle next = 1;
        std::map<R::NativeResourceHandle, std::vector<std::uint32_t>> textures;
        R::NativeDrawPacket last;
        bool uploadGeometry(const R::GeometryLoweringPlan&, std::span<const R::NativeWorldVertex>,
            std::span<const std::uint16_t>, R::NativeResourceHandle& handle) override
        { handle = next++; return true; }
        bool uploadTexture(const R::TextureLoweringPlan&, std::span<const std::uint32_t> pixels,
            R::NativeResourceHandle& handle) override
        { handle = next++; ++uploads; textures[handle] = {pixels.begin(), pixels.end()}; return true; }
        R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override { return 0; }
        bool submit(const R::NativeDrawPacket& packet) override { last = packet; return true; }
        void releaseGeometry(R::NativeResourceHandle) override {}
        void releaseTexture(R::NativeResourceHandle handle) override { textures.erase(handle); }
    };
}

int main()
{
    auto source = makeImage(2, 2);
    const unsigned char colors[] = { 0, 20, 40, 100, 60, 80, 100, 140,
        120, 140, 160, 180, 180, 200, 220, 220 };
    std::memcpy(source->data(), colors, sizeof(colors));
    auto destination = makeImage(5, 5);
    auto mask = makeImage(5, 5, GL_ALPHA);
    std::memset(mask->data(), 255, 25);
    // A top-left rectangle lands in the upper rows of the GL image, without
    // flipping the authored source or touching pixels outside the rectangle.
    const auto originalModified = destination->getModifiedCount();
    assert(updateGlobalMapImage(*destination, 1, 0, 2, 2, source, mask, false));
    assert(destination->getModifiedCount() == originalModified + 1);
    assert(std::memcmp(destination->data(1, 3), colors, 8) == 0);
    assert(std::memcmp(destination->data(1, 4), colors + 8, 8) == 0);
    assert(destination->data(1, 2)[3] == 0 && destination->data(0, 4)[3] == 0);

    // Nonintegral scaling, clamp at edges, overwrite alpha, and land masking.
    mask->data(2, 2)[0] = 128;
    assert(updateGlobalMapImage(*destination, 1, 1, 3, 3, source, mask, true));
    const auto* center = destination->data(2, 2);
    assert(center[0] == 90 && center[1] == 110 && center[2] == 130 && center[3] == 80);
    assert(std::memcmp(destination->data(1, 1), colors, 4) == 0);
    assert(std::memcmp(destination->data(3, 3), colors + 12, 4) == 0);
    assert(destination->data(1, 4)[3] == 0); // clear covers the whole overlay.

    // Crop the top-right source pixel using the same normalized top-left box
    // passed by GlobalMap::read when content bounds or cell resolution change.
    assert(updateGlobalMapImage(*destination, 0, 0, 1, 1, source, nullptr, true, .5f, 0.f, 1.f, .5f));
    assert(std::memcmp(destination->data(0, 4), colors + 12, 4) == 0);

    // Real save-sized placement: 756x846 source into 954x864, offset 198,0.
    auto largeSource = makeImage(756, 846);
    auto largeDestination = makeImage(954, 864);
    for (int y = 0; y < largeSource->t(); ++y)
        for (int x = 0; x < largeSource->s(); ++x)
        {
            auto* pixel = largeSource->data(x, y);
            pixel[0] = x % 251; pixel[1] = y % 241; pixel[2] = (x + y) % 239; pixel[3] = 255;
        }
    assert(updateGlobalMapImage(*largeDestination, 198, 0, 756, 846, largeSource, nullptr, true));
    for (int y = 0; y < 846; ++y)
        assert(std::memcmp(largeDestination->data(198, y + 18), largeSource->data(0, y), 756 * 4) == 0);
    assert(largeDestination->data(197, 18)[3] == 0 && largeDestination->data(198, 17)[3] == 0);

    // RGB rows and destination padding use their declared strides.
    osg::ref_ptr<osg::Image> rgb = new osg::Image;
    rgb->allocateImage(3, 2, 1, GL_RGB, GL_UNSIGNED_BYTE, 4);
    std::memset(rgb->data(), 99, rgb->getTotalSizeInBytes());
    std::vector<unsigned char> paddedBytes(32 * 2, 0xcc);
    osg::ref_ptr<osg::Image> padded = new osg::Image;
    padded->setImage(3, 2, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE, paddedBytes.data(), osg::Image::NO_DELETE, 8, 7);
    assert(updateGlobalMapImage(*padded, 0, 0, 3, 2, rgb, nullptr, true));
    for (int y = 0; y < 2; ++y)
    {
        for (int x = 0; x < 3; ++x)
        { assert(padded->data(x, y)[0] == 99); assert(padded->data(x, y)[3] == 255); }
        for (int i = 12; i < 32; ++i) assert(paddedBytes[y * 32 + i] == 0xcc);
    }

    // Invalid inputs must not clear, dirty or partially overwrite good data.
    const std::vector<unsigned char> saved(destination->data(), destination->data() + destination->getTotalSizeInBytes());
    const auto modified = destination->getModifiedCount();
    assert(!updateGlobalMapImage(*destination, 0, 0, 5, 5, destination, nullptr, true));
    assert(!updateGlobalMapImage(*destination, -1, 0, 1, 1, source, nullptr, true));
    assert(!updateGlobalMapImage(*destination, 4, 4, 2, 1, source, nullptr, true));
    assert(!updateGlobalMapImage(*destination, 0, 0, 0, 1, source, nullptr, true));
    assert(!updateGlobalMapImage(*destination, 0, 0, 1, 1, source, nullptr, true,
        std::numeric_limits<float>::quiet_NaN()));
    auto wrongMask = makeImage(2, 2, GL_ALPHA);
    assert(!updateGlobalMapImage(*destination, 0, 0, 1, 1, source, wrongMask, true));
    assert(!updateGlobalMapImage(*destination, 0, 0, 1, 1, nullptr, nullptr, false));
    auto unsupported = makeImage(2, 2, GL_LUMINANCE);
    assert(!updateGlobalMapImage(*destination, 0, 0, 1, 1, unsupported, nullptr, true));
    source->setRowLength(1);
    assert(!updateGlobalMapImage(*destination, 0, 0, 1, 1, source, nullptr, true));
    source->setRowLength(0);
    assert(std::memcmp(destination->data(), saved.data(), saved.size()) == 0 && destination->getModifiedCount() == modified);

    // Exercise the actual UI consumer: unchanged map frames hit the texture
    // cache; a changed explored region refreshes the same image exactly once.
    Backend backend;
    R::installNativeUiBackend(&backend);
    {
        OpenMWPS3::OSG::OsgMyGuiBridge bridge;
        osg::ref_ptr<osg::UByteArray> vertices = new osg::UByteArray(6 * sizeof(MyGUI::Vertex));
        auto* data = reinterpret_cast<MyGUI::Vertex*>(&(*vertices)[0]);
        for (int i = 0; i < 6; ++i) { data[i] = {}; data[i].colour = 0xffffffffU; }
        osg::ref_ptr<osg::Viewport> viewport = new osg::Viewport(0, 0, 1280, 720);
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(destination);
        texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR);
        texture->setFilter(osg::Texture::MAG_FILTER, osg::Texture::LINEAR);
        texture->setResizeNonPowerOfTwoHint(false);
        auto draw = [&] { assert(bridge.submit(data, 6, vertices, texture, nullptr, viewport)); };
        draw(); draw();
        assert(backend.uploads == 1 && bridge.stats().textureHits == 1);
        const auto before = backend.last.texture;
        assert(updateGlobalMapImage(*destination, 0, 0, 2, 2, source, nullptr, true));
        draw(); draw();
        assert(backend.uploads == 2 && bridge.stats().textureHits == 2 && backend.last.texture != before);
        const auto& pixels = backend.textures.at(backend.last.texture);
        assert(pixels.size() == 25 && pixels[15] == 0x64001428U && pixels[20] == 0xb4788ca0U);
        assert(updateGlobalMapImage(*destination, 0, 0, 5, 5, nullptr, nullptr, true));
        draw();
        for (auto pixel : backend.textures.at(backend.last.texture)) assert(pixel == 0);
        assert(backend.uploads == 3);

        // Match the observed failure: a legacy cell copy detached the global
        // overlay and replaced its dimensions. An unavailable local map must
        // preserve explored pixels and never route back through that copy.
        using OpenMWPS3::OSG::publishGlobalMapImage;
        using OpenMWPS3::OSG::GlobalMapPublication;
        osg::ref_ptr<osg::Texture2D> local = new osg::Texture2D;
        local->setTextureSize(18, 18);
        texture->setImage(nullptr);
        texture->setTextureSize(18, 18);
        auto revision = destination->getModifiedCount();
        assert(publishGlobalMapImage(*texture, *destination, 0, 0, 2, 2, local, nullptr, false)
            == GlobalMapPublication::AwaitingSourceImage);
        assert(texture->getImage() == destination.get() && texture->getTextureWidth() == 5
            && texture->getTextureHeight() == 5 && !texture->getUnRefImageDataAfterApply());
        assert(destination->getModifiedCount() == revision);
        draw();
        assert(backend.uploads == 3);
        local->setImage(source);
        assert(publishGlobalMapImage(*texture, *destination, 0, 0, 2, 2, local, nullptr, true)
            == GlobalMapPublication::Updated);
        assert(destination->getModifiedCount() == revision + 1);
        draw(); draw();
        assert(backend.uploads == 4);
        assert(backend.textures.at(backend.last.texture)[15] == 0x64001428U);
        const std::vector<unsigned char> explored(destination->data(), destination->data() + destination->getTotalSizeInBytes());
        revision = destination->getModifiedCount();
        local->setImage(nullptr);
        assert(publishGlobalMapImage(*texture, *destination, 0, 0, 2, 2, local, nullptr, true)
            == GlobalMapPublication::AwaitingSourceImage);
        assert(destination->getModifiedCount() == revision
            && std::memcmp(destination->data(), explored.data(), explored.size()) == 0);
        local->setImage(unsupported);
        assert(publishGlobalMapImage(*texture, *destination, 0, 0, 2, 2, local, nullptr, true)
            == GlobalMapPublication::InvalidImage);
        assert(destination->getModifiedCount() == revision
            && std::memcmp(destination->data(), explored.data(), explored.size()) == 0);
    }
    R::installNativeUiBackend(nullptr);
    std::cout << "WP1360_GLOBAL_MAP_PUBLICATION_PASS orientation=1 crop=1 linear=1 mask=1 large_save=1 "
        "deferred_preserves_pixels=1 detached_image_republished=1 padding=1 rejection_preserves_pixels=1 ui_cache_refresh=1 gpu_rendering_tested=0\n";
}
