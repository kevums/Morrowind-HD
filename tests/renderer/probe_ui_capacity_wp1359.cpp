#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include "platform/ps3/osg/OsgUiObservation.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/Image>
#include <osg/Texture2D>
#include <osg/Viewport>
#include <cstdlib>
#include <iostream>
#include <map>
#include <set>
#include <vector>

namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;
namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition) { std::cerr << message << '\n'; std::exit(1); }
    }
    struct Texture { R::TextureLoweringPlan plan; std::uint32_t first; };
    class Backend final : public R::NativeResourceBackend
    {
    public:
        R::NativeResourceHandle next = 1;
        std::set<R::NativeResourceHandle> geometry;
        std::map<R::NativeResourceHandle, Texture> textures;
        R::NativeDrawPacket last;
        unsigned submissions = 0;
        std::vector<R::NativeResourceHandle> submittedGeometry;
        bool uploadGeometry(const R::GeometryLoweringPlan&, std::span<const R::NativeWorldVertex>,
            std::span<const std::uint16_t>, R::NativeResourceHandle& handle) override
        { handle = next++; geometry.insert(handle); return true; }
        bool uploadTexture(const R::TextureLoweringPlan& plan, std::span<const std::uint32_t> pixels,
            R::NativeResourceHandle& handle) override
        { handle = next++; textures.emplace(handle, Texture { plan, pixels.front() }); return true; }
        R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override
        { return R::InvalidNativeResource; }
        bool submit(const R::NativeDrawPacket& packet) override
        {
            require(geometry.contains(packet.geometry) && textures.contains(packet.texture), "Draw references released resource");
            last = packet; submittedGeometry.push_back(packet.geometry); ++submissions; return true;
        }
        void releaseGeometry(R::NativeResourceHandle h) override
        { require(geometry.erase(h) == 1, "Geometry released twice"); }
        void releaseTexture(R::NativeResourceHandle h) override
        { require(textures.erase(h) == 1, "Texture released twice"); }
    };

    osg::ref_ptr<osg::UByteArray> quad()
    {
        osg::ref_ptr<osg::UByteArray> result = new osg::UByteArray(6 * sizeof(MyGUI::Vertex));
        auto* vertices = reinterpret_cast<MyGUI::Vertex*>(&(*result)[0]);
        for (unsigned i = 0; i < 6; ++i)
        {
            vertices[i] = {};
            vertices[i].x = (i % 2) ? .8f : -.8f;
            vertices[i].y = (i < 3) ? .8f : -.8f;
            vertices[i].colour = 0xffffffffU;
            vertices[i].u = i % 2 ? 1.f : 0.f;
            vertices[i].v = i < 3 ? 1.f : 0.f;
        }
        return result;
    }
}

int main()
{
    Backend backend;
    R::installNativeUiBackend(&backend);
    R::nearbyRenderDiagnostic.reset(true);
    R::RenderWorkTiming::enabled = true;
    {
        O::OsgMyGuiBridge bridge;
        std::vector<osg::ref_ptr<osg::UByteArray>> arrays;
        for (unsigned i = 0; i < 535; ++i) arrays.push_back(quad());
        osg::ref_ptr<osg::Viewport> viewport = new osg::Viewport(0, 0, 1280, 720);
        auto submit = [&](unsigned index, osg::Texture2D* texture = nullptr) {
            auto* data = reinterpret_cast<MyGUI::Vertex*>(&(*arrays[index])[0]);
            require(bridge.submit(data, 6, arrays[index], texture, nullptr, viewport), "UI submit failed");
        };
        R::nearbyRenderDiagnostic.beginFrame(100);
        for (unsigned i = 0; i < 89; ++i) submit(i);
        auto before = bridge.stats();
        R::nearbyRenderDiagnostic.beginFrame(101);
        for (unsigned i = 0; i < 89; ++i) submit(i);
        require(bridge.stats().geometryHits - before.geometryHits == 89
            && bridge.stats().geometryUploads == before.geometryUploads, "Small stable traversal did not stay resident");
        R::nearbyRenderDiagnostic.beginFrame(102);
        backend.submittedGeometry.clear();
        for (unsigned i = 0; i < 535; ++i) submit(i);
        const bool completeTraversalResident = std::all_of(backend.submittedGeometry.begin(),
            backend.submittedGeometry.end(), [&](auto h) { return backend.geometry.contains(h); });
        require(completeTraversalResident == (O::OsgMyGuiBridge::MaxGeometryResidents >= 535),
            "Deferred traversal residency did not match capacity");
        before = bridge.stats();
        R::nearbyRenderDiagnostic.beginFrame(103);
        for (unsigned i = 0; i < 535; ++i) submit(i);
        if constexpr (O::OsgMyGuiBridge::MaxGeometryResidents >= 535)
            require(bridge.stats().geometryUploads == before.geometryUploads
                && bridge.stats().geometryHits - before.geometryHits == 535, "Full stable menu was reuploaded");
        else
            require(bridge.stats().geometryUploads - before.geometryUploads == 535
                && bridge.stats().geometryHits == before.geometryHits, "Control did not reproduce churn");
        require(backend.geometry.size() == std::min<std::size_t>(535, O::OsgMyGuiBridge::MaxGeometryResidents),
            "Resident bound changed");
        R::nearbyRenderDiagnostic.beginFrame(104);
        // Metadata mismatch is real OSG behavior, but the native texture
        // bridge itself derives dimensions from the image. It is not proof
        // that the zero declaration causes the global map's black screen.
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(954, 864, 1, GL_RGB, GL_UNSIGNED_BYTE, 1);
        std::fill(image->data(), image->data() + image->getTotalSizeInBytes(), 0x78);
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D;
        texture->setImage(image);
        texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR);
        texture->setFilter(osg::Texture::MAG_FILTER, osg::Texture::LINEAR);
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::CLAMP_TO_EDGE);
        texture->setWrap(osg::Texture::WRAP_T, osg::Texture::CLAMP_TO_EDGE);
        texture->setResizeNonPowerOfTwoHint(false);
        require(texture->getTextureWidth() == 0 && texture->getTextureHeight() == 0, "OSG dimension assumption changed");
        submit(0, texture);
        require(backend.textures.at(backend.last.texture).plan.width == 954
            && backend.textures.at(backend.last.texture).plan.height == 864
            && backend.textures.at(backend.last.texture).first == 0xff787878U, "Image dimensions/color lost in bridge");
        // A dirty array is an update, not a capacity eviction.
        R::nearbyRenderDiagnostic.beginFrame(105);
        arrays[0]->dirty(); submit(0, texture);
        R::nearbyRenderDiagnostic.beginFrame(106); submit(0, texture);
        require(bridge.stats().batchesRejected == 0 && bridge.stats().batchesSubmitted == backend.submissions,
            "Observer changed draw results");
    }
    require(backend.geometry.empty() && backend.textures.empty(), "UI resources leaked");
    R::installNativeUiBackend(nullptr);
    R::RenderWorkTiming::enabled = false;
    std::cout << "WP1359_UI_CAPACITY_HOST_PASS slots=" << O::OsgMyGuiBridge::MaxGeometryResidents
        << " deferred_traversal_residency_checked=1 gpu_rendering_tested=0\n";
}
