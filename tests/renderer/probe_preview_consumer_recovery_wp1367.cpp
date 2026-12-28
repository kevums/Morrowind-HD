#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include "platform/ps3/osg/OsgPreviewTexture.hpp"
#include "platform/ps3/renderer/NativeWorldBackendBinding.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/BlendFunc>
#include <osg/Image>
#include <osg/StateSet>
#include <osg/Viewport>
#include <cassert>
#include <iostream>
#include <map>
#include <vector>

namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;
namespace
{
    // Only the borrowed-texture boundary is simulated. The actual OSG objects,
    // MyGUI vertices, UI bridge, clipping and resource lowering execute here.
    class Backend final : public R::NativeResourceBackend, public R::NativeWorldFrameGraph,
                          public R::NativePreviewTargets
    {
    public:
        R::NativeResourceHandle next = 1, previewHandle = 0;
        std::weak_ptr<const R::NativePreviewOwner> published;
        unsigned textureUploads = 0, resolves = 0, submitted = 0;
        std::map<R::NativeResourceHandle, std::vector<R::NativeWorldVertex>> geometry;
        std::map<R::NativeResourceHandle, std::vector<std::uint32_t>> textures;
        R::NativeDrawPacket last;
        bool uploadGeometry(const R::GeometryLoweringPlan&, std::span<const R::NativeWorldVertex> data,
            std::span<const std::uint16_t>, R::NativeResourceHandle& handle) override
        { handle = next++; geometry[handle] = {data.begin(), data.end()}; return true; }
        bool uploadTexture(const R::TextureLoweringPlan&, std::span<const std::uint32_t> data,
            R::NativeResourceHandle& handle) override
        { handle = next++; textures[handle] = {data.begin(), data.end()}; ++textureUploads; return true; }
        R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override { return 0; }
        bool submit(const R::NativeDrawPacket& packet) override
        {
            assert(geometry.contains(packet.geometry));
            assert(textures.contains(packet.texture) || (previewHandle && packet.texture == previewHandle));
            ++submitted; last = packet; return true;
        }
        void releaseGeometry(R::NativeResourceHandle handle) override { assert(geometry.erase(handle) == 1); }
        void releaseTexture(R::NativeResourceHandle handle) override
        { assert(handle != previewHandle && textures.erase(handle) == 1); }
        bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool endShadowCascade(bool) override { std::abort(); }
        bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { std::abort(); }
        bool beginPreview(const R::NativePreviewLease&, std::uint32_t) override { std::abort(); }
        bool previewActive(const R::NativePreviewLease&) const override { std::abort(); }
        bool endPreview(const R::NativePreviewLease&, bool) override { std::abort(); }
        R::NativeResourceHandle resolvePreviewTexture(const R::NativePreviewLease& owner) override
        { ++resolves; return owner && owner == published.lock() ? previewHandle : 0; }
    };
}

int main()
{
    constexpr bool candidate = WP1367_PREVIEW_CANDIDATE != 0;
    Backend backend, foreign;
    R::installNativeUiBackend(&backend);
    R::installNativeWorldBackend(&backend, &backend);
    std::weak_ptr<const R::NativePreviewOwner> lifetime;
    {
        O::OsgMyGuiBridge bridge;
        osg::ref_ptr<osg::UByteArray> array = new osg::UByteArray(6 * sizeof(MyGUI::Vertex));
        auto* vertices = reinterpret_cast<MyGUI::Vertex*>(&(*array)[0]);
        for (int i = 0; i < 6; ++i)
        {
            vertices[i] = {}; vertices[i].x = (i % 2) ? .5f : -.5f;
            vertices[i].y = i < 3 ? .5f : -.5f;
            vertices[i].u = (i % 2) ? .5f : 0.f;
            vertices[i].v = i < 3 ? .75f : 0.f;
            vertices[i].colour = 0x80402010U;
        }
        osg::ref_ptr<osg::Viewport> viewport = new osg::Viewport(0, 0, 1280, 720);
        osg::ref_ptr<osg::StateSet> state = new osg::StateSet;
        state->setAttribute(new osg::BlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA));
        auto draw = [&](osg::Texture2D* texture) { return bridge.submit(vertices, 6, array, texture, state, viewport); };
        osg::ref_ptr<osg::Texture2D> preview = new osg::Texture2D;
        preview->setTextureSize(512, 1024);
        auto tag = O::installPreviewTexture(*preview); assert(tag && O::previewTextureMatches(*tag, *preview));
        lifetime = tag->owner; backend.published = tag->owner;

        // An unfinished GPU target skips its quad without aborting MyGUI or uploading a fallback.
        assert(draw(preview));
        assert(backend.submitted == (candidate ? 0U : 1U));
        if (candidate) assert(backend.geometry.empty());
        assert(backend.textureUploads == (candidate ? 0U : 1U));
        backend.previewHandle = 100001;
        assert(draw(preview));
        assert(backend.last.blendMode == R::NativeBlendMode::PremultipliedAlpha);
        assert(backend.geometry.at(backend.last.geometry).front().texCoord[1] == (candidate ? .25f : .75f));
        if (candidate) assert(backend.last.texture == 100001 && backend.textureUploads == 0);
        else assert(backend.textures.at(backend.last.texture).front() == 0xff000000U);
        const auto uploadedGeometry = backend.last.geometry;
        backend.previewHandle = 100002; assert(draw(preview));
        assert(backend.last.geometry == uploadedGeometry);
        if (candidate) assert(backend.last.texture == 100002);

        // A normal texture sharing this vertex array uses its original UVs.
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
        image->data()[0] = 0x12; image->data()[1] = 0x34; image->data()[2] = 0x56; image->data()[3] = 0x78;
        osg::ref_ptr<osg::Texture2D> cpu = new osg::Texture2D(image);
        assert(draw(cpu));
        assert(backend.geometry.at(backend.last.geometry).front().texCoord[1] == .75f);
        assert(backend.textures.at(backend.last.texture).front() == 0x78123456U);
        assert(draw(preview));
        assert(backend.geometry.at(backend.last.geometry).front().texCoord[1] == (candidate ? .25f : .75f));

        preview->setTextureSize(256, 256); assert(draw(preview) == !candidate);
        preview->setTextureSize(512, 1024);
        osg::ref_ptr<osg::Texture2D> clone = new osg::Texture2D(*preview);
        assert(!O::previewTextureMatches(*tag, *clone)); assert(draw(clone) == !candidate);
        R::installNativeWorldBackend(&foreign, &foreign); assert(draw(preview) == !candidate);
        R::installNativeWorldBackend(&backend, &backend);
        const auto submittedBeforePending = backend.submitted;
        const auto uploadsBeforePending = backend.textureUploads;
        backend.published.reset(); assert(draw(preview));
        if (candidate) assert(backend.submitted == submittedBeforePending
            && backend.textureUploads == uploadsBeforePending);
        backend.published = tag->owner; assert(draw(preview));

        // Unknown imageless textures retain the old fallback; this change only
        // admits explicitly tagged previews with a matching native owner.
        osg::ref_ptr<osg::Texture2D> unknown = new osg::Texture2D;
        unknown->setTextureSize(128, 128); assert(draw(unknown));
        assert(backend.textures.at(backend.last.texture).front() == 0xff000000U);
        unknown->setTextureSize(1025, 128); assert(!O::installPreviewTexture(*unknown));
        clone = nullptr; tag = nullptr; preview = nullptr;
        assert(lifetime.expired());
    }
    assert(backend.geometry.empty() && backend.textures.empty());
    R::installNativeUiBackend(nullptr); R::installNativeWorldBackend(nullptr);
    std::cout << "WP1367_PREVIEW_CONSUMER_PASS candidate=" << candidate
        << " borrowed_texture=" << candidate << " uv_origin=" << candidate
        << " pending_preview_nonfatal=" << candidate << " ownership_rejection=" << candidate << " gpu_rendered=0\n";
}
