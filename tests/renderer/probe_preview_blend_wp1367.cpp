#include "OsgRenderLeafBridge.hpp"
#include "OsgSingleTraversalCallback.hpp"
#include "OsgPreviewCapture.hpp"
#include <osg/BlendEquation>
#include <osg/BlendFunc>
#include <osg/Depth>
#include <osg/Geometry>
#include <osg/Program>
#include <osg/RenderInfo>
#include <osg/State>
#include <osgUtil/RenderLeaf>
#include <osgUtil/RenderStage>
#include <osgUtil/StateGraph>
#include <cassert>
#include <iostream>
#include <vector>

namespace O = OpenMWPS3::OSG;
namespace R = OpenMWPS3::Renderer;
namespace
{
    class Targets final : public R::NativeWorldFrameGraph, public R::NativePreviewTargets
    {
    public:
        R::NativePreviewLease active;
        bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool endShadowCascade(bool) override { std::abort(); }
        bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { std::abort(); }
        bool beginPreview(const R::NativePreviewLease& owner, std::uint32_t) override { active = owner; return true; }
        bool previewActive(const R::NativePreviewLease& owner) const override { return active && owner == active; }
        bool endPreview(const R::NativePreviewLease& owner, bool publish) override
        { assert(previewActive(owner)); active.reset(); return publish; }
        R::NativeResourceHandle resolvePreviewTexture(const R::NativePreviewLease&) override { std::abort(); }
    };
    struct Sink final : O::ResolvedDrawSink
    {
        std::vector<O::ResolvedDraw> draws;
        std::vector<O::Rejection> rejected;
        bool emit(const O::ResolvedDraw& draw) override { draws.push_back(draw); return true; }
        void reject(const O::Rejection& rejection) override { rejected.push_back(rejection); }
    };
    struct Fixture
    {
        Targets targets, foreign;
        osg::ref_ptr<osg::Camera> camera = new osg::Camera;
        osg::ref_ptr<osg::Texture2D> target = new osg::Texture2D;
        osg::ref_ptr<osgUtil::RenderStage> stage = new osgUtil::RenderStage;
        osg::ref_ptr<osgUtil::StateGraph> graph = new osgUtil::StateGraph;
        osg::ref_ptr<osg::StateSet> common = new osg::StateSet;
        osg::ref_ptr<osg::StateSet> local = new osg::StateSet;
        osg::ref_ptr<osg::BlendFunc> blend = new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        osg::ref_ptr<osg::RefMatrix> projection = new osg::RefMatrix, modelView = new osg::RefMatrix;
        osg::ref_ptr<O::PreviewCapture> capture;
        Fixture()
        {
            R::installNativeWorldBackend(nullptr, &targets);
            target->setTextureSize(256, 256);
            stage->setCamera(camera);
            stage->setViewport(new osg::Viewport(0, 0, 256, 256));
            common->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
            common->setAttribute(new osg::Depth(osg::Depth::LEQUAL));
            common->setAttribute(new osg::Program);
            common->setAttribute(new osg::Viewport(0, 0, 256, 256));
            osg::ref_ptr<osg::Image> image = new osg::Image;
            image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
            local->setTextureAttributeAndModes(0, new osg::Texture2D(image), osg::StateAttribute::ON);
            local->setMode(GL_BLEND, osg::StateAttribute::ON);
            local->setAttribute(blend);
            const osg::Vec3 positions[] {{0,0,0},{1,0,0},{0,1,0}};
            const osg::Vec3 normals[] {{0,0,1},{0,0,1},{0,0,1}};
            const osg::Vec2 uv[] {{0,0},{1,0},{0,1}};
            geometry->setVertexArray(new osg::Vec3Array(3, positions));
            geometry->setNormalArray(new osg::Vec3Array(3, normals), osg::Array::BIND_PER_VERTEX);
            geometry->setTexCoordArray(0, new osg::Vec2Array(3, uv));
            geometry->addPrimitiveSet(new osg::DrawArrays(GL_TRIANGLES, 0, 3));
            auto* parent = graph->find_or_insert(common)->find_or_insert(local);
            osg::ref_ptr<osgUtil::RenderLeaf> leaf = new osgUtil::RenderLeaf(geometry, projection, modelView, 0, 0);
            parent->addLeaf(leaf);
            auto* bin = stage->find_or_insert(10, "RenderBin");
            bin->setDrawCallback(new O::SingleTraversalCallback);
            bin->getRenderLeafList().push_back(leaf);
        }
        void tag() { capture = O::installPreviewCapture(*camera, *target); assert(capture); }
        bool run(R::NativeBlendMode expected = R::NativeBlendMode::Disabled)
        {
            osg::ref_ptr<osg::State> state = new osg::State;
            osgUtil::RenderLeaf* previous = nullptr;
            Sink sink;
            auto stats = O::extractRenderBin(*stage, *state, previous, sink);
            if (sink.draws.empty())
            {
                assert(!sink.rejected.empty() && sink.rejected.front().reason == O::RejectReason::UnsupportedBlendFunction);
                return false;
            }
            assert(stats.passed && sink.rejected.empty() && sink.draws.size() == 1);
            assert(sink.draws.front().blendMode == expected);
            return true;
        }
        ~Fixture() { R::installNativeWorldBackend(nullptr); }
    };
}
int main()
{
    constexpr bool candidate = WP1367_PREVIEW_CANDIDATE != 0;
    Fixture f;
    assert(f.run(R::NativeBlendMode::Alpha));
    f.blend->setFunction(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    assert(!f.run()); f.tag(); assert(!f.run());
    f.capture->begin(); assert(f.capture->drawing());
#if WP1367_PREVIEW_CANDIDATE
    assert(f.run(R::NativeBlendMode::PreviewAlpha));
#else
    assert(!f.run());
#endif
    f.blend->setFunction(GL_SRC_ALPHA, GL_ONE, GL_ZERO, GL_ONE);
#if WP1367_PREVIEW_CANDIDATE
    assert(f.run(R::NativeBlendMode::PreviewAdditive));
#else
    assert(!f.run());
#endif
    f.blend->setSourceRGB(GL_ONE); assert(!f.run());
    f.blend->setFunction(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    f.local->setAttribute(new osg::BlendEquation(osg::BlendEquation::FUNC_SUBTRACT)); assert(!f.run());
    f.local->removeAttribute(osg::StateAttribute::BLENDEQUATION);
    f.local->setMode(GL_BLEND, osg::StateAttribute::ON); // OSG removal also removes the attribute's associated mode.
    R::installNativeWorldBackend(nullptr, &f.foreign); assert(!f.run());
    R::installNativeWorldBackend(nullptr, &f.targets);
    // Changing the binding invalidates the old capture even if the device address returns.
    assert(!f.capture->drawing() && !f.run());
    f.targets.active.reset(); f.capture->begin();
    f.blend->setFunction(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    assert(f.run(R::NativeBlendMode::Alpha));
    f.capture->finish();
    f.blend->setFunction(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
    assert(!f.run());
    std::cout << "WP1367_PREVIEW_BLEND_PASS candidate=" << candidate
        << " actual_extractor=1 alpha=" << candidate << " additive=" << candidate
        << " world_unchanged=1 ownership=1 gpu_rendered=0\n";
}
