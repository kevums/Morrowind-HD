// Diagnostic of the shipped bridge, not an acceptance test for correct maps.
#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/Image>
#include <osg/Texture2D>
#include <osg/Viewport>
#include <cstdlib>
#include <iostream>
#include <map>
#include <utility>
#include <vector>

namespace R = OpenMWPS3::Renderer;

namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition) { std::cerr << message << '\n'; std::exit(1); }
    }

    struct Texture
    {
        R::TextureLoweringPlan plan;
        std::vector<std::uint32_t> pixels;
    };

    class Backend final : public R::NativeResourceBackend
    {
    public:
        R::NativeResourceHandle next = 1;
        std::map<R::NativeResourceHandle, Texture> textures;
        R::NativeDrawPacket last;
        bool uploadGeometry(const R::GeometryLoweringPlan&,
            std::span<const R::NativeWorldVertex>, std::span<const std::uint16_t>,
            R::NativeResourceHandle& handle) override { handle = next++; return true; }
        bool uploadTexture(const R::TextureLoweringPlan& plan,
            std::span<const std::uint32_t> pixels, R::NativeResourceHandle& handle) override
        {
            handle = next++;
            textures.emplace(handle, Texture { plan, { pixels.begin(), pixels.end() } });
            return true;
        }
        R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override
        { return R::InvalidNativeResource; }
        bool submit(const R::NativeDrawPacket& packet) override { last = packet; return true; }
        void releaseGeometry(R::NativeResourceHandle) override {}
        void releaseTexture(R::NativeResourceHandle handle) override { textures.erase(handle); }
    };
}

int main()
{
    Backend backend;
    R::installNativeUiBackend(&backend);
    {
        OpenMWPS3::OSG::OsgMyGuiBridge bridge;
        osg::ref_ptr<osg::UByteArray> vertices = new osg::UByteArray(6 * sizeof(MyGUI::Vertex));
        auto* data = reinterpret_cast<MyGUI::Vertex*>(&(*vertices)[0]);
        for (int i = 0; i < 6; ++i)
        {
            data[i] = {};
            data[i].x = (i % 2) ? 1.f : -1.f;
            data[i].y = (i < 3) ? 1.f : -1.f;
            data[i].colour = 0xffffffffU;
        }
        osg::ref_ptr<osg::Viewport> viewport = new osg::Viewport(0, 0, 1280, 720);
        const auto submit = [&](osg::Texture2D* texture) -> const Texture& {
            require(bridge.submit(data, 6, vertices, texture, nullptr, viewport), "UI submit rejected");
            return backend.textures.at(backend.last.texture);
        };
        for (const auto& dimensions : { std::pair {128, 128}, std::pair {954, 864} })
        {
            osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D;
            texture->setInternalFormat(GL_RGBA);
            texture->setTextureSize(dimensions.first, dimensions.second);
            texture->setResizeNonPowerOfTwoHint(false);
            texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR);
            texture->setFilter(osg::Texture::MAG_FILTER, osg::Texture::LINEAR);
            const auto& missing = submit(texture);
            require(missing.plan.width == 1 && missing.plan.height == 1
                && missing.pixels == std::vector<std::uint32_t> {0xff000000U},
                "Known missing-image behavior changed; reassess map transport");
            std::cout << "WP1354_MAP_TEXTURE_PROBE source_width=" << dimensions.first
                << " source_height=" << dimensions.second
                << " cpu_image=0 sampled_width=1 sampled_height=1 sampled_argb=ff000000\n";

            osg::ref_ptr<osg::Image> pixels = new osg::Image;
            pixels->allocateImage(dimensions.first, dimensions.second, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
            for (int y = 0; y < pixels->t(); ++y)
                for (int x = 0; x < pixels->s(); ++x)
                {
                    auto* pixel = pixels->data(x, y);
                    pixel[0] = 0x12; pixel[1] = 0x34; pixel[2] = 0x56; pixel[3] = 0x78;
                }
            texture->setImage(pixels);
            const auto& backed = submit(texture);
            require(backed.plan.width == dimensions.first && backed.plan.height == dimensions.second,
                "Image-backed map dimensions lost");
            require(backed.pixels.size() == static_cast<std::size_t>(dimensions.first * dimensions.second)
                && backed.pixels.front() == 0x78123456U && backed.pixels.back() == 0x78123456U,
                "Image-backed map color/alpha not delivered");
            std::cout << "WP1354_MAP_TEXTURE_PROBE source_width=" << dimensions.first
                << " source_height=" << dimensions.second
                << " cpu_image=1 sampled_argb=78123456\n";
        }
        require(bridge.stats().batchesSubmitted == 4 && bridge.stats().batchesRejected == 0,
            "Unexpected UI batch outcome");
    }
    R::installNativeUiBackend(nullptr);
    std::cout << "WP1354_MAP_TRANSPORT_GAP_REPRODUCED map_fixed=0 gpu_rendering_tested=0\n";
}
