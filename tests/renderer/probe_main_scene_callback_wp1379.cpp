#include "platform/ps3/osg/OsgMainSceneClear.hpp"

#include <cassert>
#include <stdexcept>
#include <vector>

using OpenMWPS3::Renderer::MainSceneClearRequest;
std::optional<MainSceneClearRequest> consumeMainSceneClearAcrossTu();

namespace
{
    class Stage final : public osgUtil::RenderStage
    {
    public:
        std::vector<std::optional<MainSceneClearRequest>> observed;
        bool fail = false;
        void drawImplementation(osg::RenderInfo&, osgUtil::RenderLeaf*&) override
        {
            // The actual RenderStage implementation clears before traversing
            // any leaves. This empty stage probes callback ownership/order.
            observed.push_back(consumeMainSceneClearAcrossTu());
            observed.push_back(consumeMainSceneClearAcrossTu());
            if (fail) throw std::runtime_error("test unwind");
        }
    };
    class Existing final : public osgUtil::RenderBin::DrawCallback
    {
        void drawImplementation(osgUtil::RenderBin*,osg::RenderInfo&,osgUtil::RenderLeaf*&) override {}
    };
}

void runMainSceneCallbackTests()
{
    namespace R = OpenMWPS3::Renderer;
    using OpenMWPS3::OsgBridge::installMainSceneClear;
    osg::ref_ptr<osg::View> view = new osg::View;
    osg::ref_ptr<osg::State> state = new osg::State;
    osg::ref_ptr<osg::FrameStamp> stamp = new osg::FrameStamp;
    stamp->setFrameNumber(42);
    state->setFrameStamp(stamp);
    osg::RenderInfo info(state,view);
    osg::ref_ptr<Stage> stage = new Stage;
    stage->setCamera(view->getCamera());
    stage->setViewport(new osg::Viewport(0,0,640,720));
    stage->setClearMask(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT);
    osg::ref_ptr<osgUtil::CullVisitor> visitor = new osgUtil::CullVisitor;
    visitor->setFrameStamp(stamp);
    visitor->setRenderStage(stage);
    osgUtil::RenderLeaf* previous = nullptr;
    auto draw = [&] { stage->osgUtil::RenderBin::draw(info,previous); };
    for (unsigned eye=0;eye<2;++eye)
    {
        assert(installMainSceneClear(*visitor,eye));
        stage->observed.clear(); draw();
        assert(stage->observed.size()==2 && stage->observed[0] && !stage->observed[1]);
        const auto& r=*stage->observed[0];
        assert(r.eye==eye && r.camera==view->getCamera() && r.frameNumber==42);
        assert(r.sourceWidth==640 && r.sourceHeight==720 && r.sourceX==0 && r.sourceY==0);
        assert(r.mask==stage->getClearMask() && r.colorMask==R::ColorWriteAll);
        assert(!consumeMainSceneClearAcrossTu());
    }
    stage->setColorMask(new osg::ColorMask(true,false,true,false));
    stage->observed.clear(); draw();
    assert(stage->observed[0]->colorMask==(R::ColorWriteRed|R::ColorWriteBlue));
    stage->fail=true;
    try { draw(); assert(false); } catch (const std::runtime_error&) {}
    // RenderBin itself does not unwind its stack on an exception; the scope does.
    info.popRenderBin();
    assert(!consumeMainSceneClearAcrossTu());
    stage->fail=false;
    auto unowned = [&] {
        stage->observed.clear(); draw();
        assert(stage->observed.size()==2 && !stage->observed[0] && !stage->observed[1]);
    };
    stamp->setFrameNumber(43); unowned(); stamp->setFrameNumber(42);
    osg::ref_ptr<osg::Camera> foreign = new osg::Camera;
    stage->setCamera(foreign); unowned();
    assert(installMainSceneClear(*visitor,0)); unowned();
    stage->setCamera(view->getCamera());
    assert(installMainSceneClear(*visitor,0));
    stage->setClearMask(0); unowned();
    stage->setClearMask(GL_COLOR_BUFFER_BIT);
    stage->setViewport(new osg::Viewport(0,0,640.5,720)); unowned();
    stage->setViewport(new osg::Viewport(0,0,640,720));
    stage->setDrawCallback(new Existing);
    auto* retained=stage->getDrawCallback();
    assert(!installMainSceneClear(*visitor,0) && stage->getDrawCallback()==retained);
    assert(!installMainSceneClear(*visitor,2));

    R::MainSceneClearRequest outer; outer.mask=1; outer.camera=view->getCamera();
    {
        const R::MainSceneClearScope enclosing(outer);
        {
            R::MainSceneClearRequest inactive;
            const R::MainSceneClearScope hidden(inactive);
            assert(!consumeMainSceneClearAcrossTu());
        }
        assert(consumeMainSceneClearAcrossTu()->camera==outer.camera);
        assert(!consumeMainSceneClearAcrossTu());
    }
    assert(!R::mainSceneClearContext());
}
