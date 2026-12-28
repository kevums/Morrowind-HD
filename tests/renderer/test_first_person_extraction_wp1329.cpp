#include "OsgRenderLeafBridge.hpp"
#include "OsgFirstPersonCallback.hpp"
#include "OsgFirstPersonStage.hpp"
#include "OsgSingleTraversalCallback.hpp"
#include "OsgResourceLowering.hpp"

#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#include <osg/BlendFunc>
#include <osg/Camera>
#include <osg/ColorMask>
#include <osg/FrameStamp>
#include <osg/Geometry>
#include <osg/Image>
#include <osg/Program>
#include <osg/RenderInfo>
#include <osg/State>
#include <osg/Texture2D>
#include <osg/Uniform>
#include <osgUtil/RenderLeaf>
#include <osgUtil/StateGraph>

namespace
{
    namespace Bridge = OpenMWPS3::OSG;
    namespace Renderer = OpenMWPS3::Renderer;
    using View = Renderer::FirstPersonView;
    using Phase = Renderer::FirstPersonPhase;
    using Operation = Bridge::FirstPersonBinOperation;
    void require(bool ok, const char* message)
    {
        if (!ok) { std::cerr << "FAIL: " << message << '\n'; std::exit(1); }
    }

    struct Targets final : Renderer::NativeFirstPersonTargets
    {
        Phase phase = Phase::Idle;
        std::vector<std::string> events;
        Renderer::FirstPersonViewRequest snapshot;
        int profile = 0;
        std::string fail;
        unsigned int ends = 0;
        bool describeFirstPersonView(View view, std::uint64_t camera, std::uint32_t frame,
            Renderer::FirstPersonViewRequest& request) const override
        {
            request = {};
            if (fail == "describe" || (profile == 0) != (view == View::Mono)) return false;
            request = { view, std::uint16_t(profile == 4 ? 960 : 1280),
                std::uint16_t(profile == 4 ? 1080 : 720), camera, frame };
            return true;
        }
        bool captureOpaqueDepth(const Renderer::FirstPersonViewRequest& request) override
        {
            events.push_back("snapshot");
            if (fail == "snapshot") return false;
            snapshot = request;
            return true;
        }
        bool beginFirstPersonColor(const Renderer::FirstPersonViewRequest& request, std::uint32_t clear) override
        {
            events.push_back("begin-color");
            require(clear == 0xffffff00U, "clear must contain conventional depth and zero stencil");
            if (request != snapshot || fail == "color") return false;
            phase = Phase::Color;
            return true;
        }
        bool beginFirstPersonDepth() override
        {
            events.push_back("begin-depth");
            require(phase == Phase::Color, "second pass follows first pass");
            if (fail == "depth") return false;
            phase = Phase::OpaqueDepth;
            return true;
        }
        bool endFirstPersonPasses() override
        {
            events.push_back("restore");
            ++ends;
            phase = Phase::Idle;
            return fail != "restore";
        }
    };

    struct Callback final : Bridge::FirstPersonBinCallback
    {
        Operation operation;
        osg::ref_ptr<osg::StateSet> depthState = new osg::StateSet;
        osg::ref_ptr<osg::Depth> initialDepth = new osg::Depth(osg::Depth::LEQUAL);
        explicit Callback(Operation op) : operation(op)
        {
            depthState->setAttributeAndModes(new osg::ColorMask(false, false, false, false), osg::StateAttribute::ON);
        }
        Bridge::FirstPersonBinPlan firstPersonPlan(const osgUtil::RenderBin&, osg::RenderInfo&) const override
        {
            return { operation, depthState, initialDepth, 0xffffff00U };
        }
    };

    struct Completed final : osg::State::DynamicObjectRenderingCompletedCallback
    {
        Targets& targets;
        unsigned int calls = 0;
        explicit Completed(Targets& t) : targets(t) {}
        void completed(osg::State*) override
        {
            require(targets.phase == Phase::Idle, "completion must wait for target restoration");
            ++calls;
        }
    };

    struct Sink final : Bridge::ResolvedDrawSink
    {
        Targets& targets;
        osg::State& state;
        std::vector<Bridge::ResolvedDraw> draws;
        std::vector<Phase> phases;
        std::vector<Bridge::Rejection> rejections;
        std::string fail;
        explicit Sink(Targets& t, osg::State& s) : targets(t), state(s) {}
        bool emit(const Bridge::ResolvedDraw& draw) override
        {
            const auto name = draw.geometry->getName();
            targets.events.push_back(name);
            draws.push_back(draw);
            phases.push_back(targets.phase);
            if (targets.phase != Phase::Idle)
                require(state.getDynamicObjectCount() == 2, "neither hand traversal may complete dynamic leaves early");
            if (fail == "throw" && targets.phase == Phase::OpaqueDepth)
                throw std::runtime_error("injected sink failure");
            return !((fail == "color" && targets.phase == Phase::Color)
                || (fail == "depth" && targets.phase == Phase::OpaqueDepth));
        }
        void reject(const Bridge::Rejection& rejection) override { rejections.push_back(rejection); }
    };

    struct Fixture
    {
        Targets targets;
        osg::ref_ptr<osg::State> state = new osg::State;
        osg::RenderInfo info;
        osg::ref_ptr<osg::Camera> camera = new osg::Camera;
        osg::ref_ptr<osgUtil::RenderStage> stage = new osgUtil::RenderStage;
        osg::ref_ptr<osgUtil::StateGraph> graph = new osgUtil::StateGraph;
        osg::ref_ptr<osg::StateSet> common = new osg::StateSet;
        osg::ref_ptr<osg::RefMatrix> projection = new osg::RefMatrix;
        osg::ref_ptr<osg::RefMatrix> modelView = new osg::RefMatrix;
        osg::ref_ptr<osg::Texture2D> texture;
        osg::ref_ptr<Callback> transparent = new Callback(Operation::OpaqueSnapshot);
        osg::ref_ptr<Callback> hands = new Callback(Operation::Hands);
        osg::ref_ptr<Completed> completed = new Completed(targets);
        osgUtil::RenderBin* transparentBin;
        osgUtil::RenderBin* handBin;
        osgUtil::RenderLeaf* firstHand;
        osgUtil::RenderLeaf* secondHand;
        osgUtil::RenderLeaf* previous = nullptr;
        Sink sink { targets, *state };

        Fixture(int profile = 0, int eye = -1) : info(state, nullptr)
        {
            targets.profile = profile;
            info.pushCamera(camera);
            stage->setCamera(camera);
            stage->setViewport(new osg::Viewport(0, 0, profile == 4 ? 1920 : 1280, profile == 4 ? 1080 : 720));
            osg::ref_ptr<osg::FrameStamp> stamp = new osg::FrameStamp;
            stamp->setFrameNumber(73);
            state->setFrameStamp(stamp);
            state->setDynamicObjectCount(2);
            state->setDynamicObjectRenderingCompletedCallback(completed);
            common->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
            common->setMode(GL_BLEND, osg::StateAttribute::OFF);
            common->setAttribute(new osg::Depth(osg::Depth::LEQUAL));
            common->setAttribute(new osg::Program);
            if (eye >= 0) common->addUniform(new osg::Uniform("openmwPs3StereoEye", eye));
            common->setAttribute(new osg::Viewport(0, 0, profile == 0 ? 1280 : profile == 4 ? 960 : 640,
                profile == 4 ? 1080 : 720));
            osg::ref_ptr<osg::Image> image = new osg::Image;
            image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
            texture = new osg::Texture2D(image);
            (*projection)(2, 3) = -7.0;
            (*modelView)(3, 0) = 12.0;
            stage->getRenderLeafList().push_back(leaf("opaque"));
            transparentBin = stage->find_or_insert(10, "RenderBin");
            transparentBin->setDrawCallback(transparent);
            transparentBin->getRenderLeafList().push_back(leaf("transparent", true));
            handBin = stage->find_or_insert(12, "RenderBin");
            handBin->setDrawCallback(hands);
            osg::ref_ptr<osg::StateSet> binState = new osg::StateSet;
            binState->setAttribute(new osg::ColorMask(true, false, true, false));
            handBin->setStateSet(binState);
            firstHand = leaf("hand-left");
            firstHand->_dynamic = true;
            secondHand = leaf("hand-right", true);
            secondHand->_dynamic = true;
            auto* rightState = const_cast<osg::StateSet*>(secondHand->_parent->getStateSet());
            rightState->setAttribute(new osg::Depth(osg::Depth::GEQUAL, 0.25, 0.75, false), osg::StateAttribute::PROTECTED);
            rightState->setAttribute(new osg::ColorMask(true, true, true, true), osg::StateAttribute::PROTECTED);
            rightState->addUniform(new osg::Uniform("alphaRef", 0.5f));
            handBin->getRenderLeafList().push_back(firstHand);
            // Mix ordered leaves and StateGraph leaves, like OSG's actual walk.
            handBin->getStateGraphList().push_back(secondHand->_parent);
            stage->find_or_insert(13, "RenderBin")->getRenderLeafList().push_back(leaf("after"));
        }

        osgUtil::RenderLeaf* leaf(const std::string& name, bool alpha = false)
        {
            osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
            geometry->setName(name);
            const osg::Vec3 vertexData[] = { {0, 0, 0}, {1, 0, 0}, {0, 1, 0} };
            const osg::Vec3 normalData[] = { {0, 0, 1}, {0, 0, 1}, {0, 0, 1} };
            const osg::Vec2 uvData[] = { {0, 0}, {1, 0}, {0, 1} };
            auto* positions = new osg::Vec3Array(3, vertexData);
            auto* normals = new osg::Vec3Array(3, normalData);
            auto* uv = new osg::Vec2Array(3, uvData);
            geometry->setVertexArray(positions);
            geometry->setNormalArray(normals, osg::Array::BIND_PER_VERTEX);
            geometry->setTexCoordArray(0, uv);
            geometry->addPrimitiveSet(new osg::DrawArrays(GL_TRIANGLES, 0, 3));
            osg::ref_ptr<osg::StateSet> ss = new osg::StateSet;
            ss->setTextureAttributeAndModes(0, texture, osg::StateAttribute::ON);
            if (alpha)
            {
                ss->setMode(GL_BLEND, osg::StateAttribute::ON);
                ss->setAttribute(new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA));
                ss->setAttribute(new osg::Depth(osg::Depth::LEQUAL, 0, 1, false));
            }
            auto* leafGraph = graph->find_or_insert(common)->find_or_insert(ss);
            osg::ref_ptr<osgUtil::RenderLeaf> result = new osgUtil::RenderLeaf(geometry, projection, modelView, 0, 0);
            leafGraph->addLeaf(result);
            return result;
        }

        Bridge::ExtractionStats run(bool withTargets = true)
        {
            Bridge::FirstPersonExtractionContext context { &info, withTargets ? &targets : nullptr };
            return Bridge::extractRenderBin(*stage, *state, previous, sink, nullptr, &context);
        }
        void checkRestored(bool completion = true)
        {
            require(targets.phase == Phase::Idle, "scene target must be restored");
            require(handBin->getStateSet()->getAttribute(osg::StateAttribute::COLORMASK) != nullptr,
                "original hand bin state must survive");
            for (unsigned int i = 0; i < state->getStateSetStackSize(); ++i)
                require(state->getStateSetStack()[i] != hands->depthState.get()
                    && state->getStateSetStack()[i] != handBin->getStateSet(), "no temporary bin state may remain");
            if (completion)
                require(state->getDynamicObjectCount() == 0 && completed->calls == 1,
                    "OSG completes each dynamic hand exactly once");
        }
    };

    void testOrderedPasses()
    {
        for (const auto& [profile, eye] : std::vector<std::pair<int, int>>{{0,-1}, {2,0}, {2,1}, {4,0}, {4,1}})
        {
            Fixture f(profile, eye);
            const auto stats = f.run();
            require(stats.passed && !stats.aborted && stats.leavesRejected == 0 && stats.unsupportedBins == 0,
                "actual OSG extraction accepts supported hand state");
            require(f.targets.events == std::vector<std::string>{"opaque", "snapshot", "transparent", "begin-color",
                "hand-left", "hand-right", "begin-depth", "hand-left", "hand-right", "restore", "after"},
                "opaque snapshot, transparent, two ordered hand traversals, restoration, ordinary draw");
            require(stats.opaqueDepthSnapshots == 1 && stats.firstPersonBins == 1
                && stats.firstPersonColorLeaves == 2 && stats.firstPersonDepthLeaves == 2,
                "separate callback accounting");
            require(f.targets.snapshot.width == (profile == 4 ? 960 : 1280)
                && f.targets.snapshot.height == (profile == 4 ? 1080 : 720)
                && f.targets.snapshot.frameNumber == 73 && f.targets.snapshot.cameraIdentity != 0,
                "request uses physical eye extent and actual frame/camera");
            const auto& d = f.sink.draws;
            require(d[2].colorWriteMask == Renderer::colorWriteMask(true, false, true, false)
                && d[4].colorWriteMask == 0 && d[5].colorWriteMask == Renderer::ColorWriteAll,
                "second pass replaces bin color state and respects protected leaf color mask");
            require(d[3].depthCompare == Renderer::DepthCompare::GreaterOrEqual && !d[3].depthWrite
                && d[3].depthNear == .25f && d[3].depthFar == .75f && d[3].alphaRef == .5f
                && d[3].blendMode == Renderer::NativeBlendMode::Alpha
                && d[5].depthCompare == d[3].depthCompare && d[5].depthNear == d[3].depthNear
                && d[5].depthFar == d[3].depthFar && d[5].alphaRef == d[3].alphaRef
                && d[5].blendMode == d[3].blendMode, "both hand passes preserve leaf depth, alpha, blend");
            require(d[2].projection == d[4].projection && d[2].modelView == d[4].modelView
                && d[2].projection[14] == -7.f && d[2].modelView[3] == 12.f,
                "retain the already culled first-person matrices without another FOV adjustment");
            require(d.back().colorWriteMask == Renderer::ColorWriteAll && d.back().depthWrite,
                "ordinary draw state restored after both hand passes");
            f.checkRestored();
        }
    }

    void testFailures()
    {
        for (const auto& failure : {"color", "depth", "restore"})
        {
            Fixture f;
            f.targets.fail = failure;
            const auto stats = f.run();
            require(stats.aborted && !stats.passed, "target failures must be observable");
            f.checkRestored();
        }
        for (const auto& failure : {"color", "depth", "throw"})
        {
            Fixture f;
            f.sink.fail = failure;
            bool threw = false;
            try { require(f.run().aborted, "sink failure must abort extraction"); }
            catch (const std::runtime_error&) { threw = true; }
            require(threw == (std::string(failure) == "throw"), "exception propagation preserved");
            require(f.targets.ends == 1, "cleanup restores once after failed hand walk");
            f.checkRestored();
        }
        for (const auto& failure : {"describe", "snapshot"})
        {
            Fixture f;
            f.targets.fail = failure;
            require(f.run().aborted, "missing view/snapshot fails before hand draw");
            require(f.targets.ends == 0, "do not restore an attachment scope that never began");
            f.checkRestored();
        }
        Fixture missing;
        require(missing.run(false).aborted, "no renderer provider cannot invent a snapshot");
        Fixture stale;
        stale.transparent->operation = Operation::Ordinary;
        require(stale.run().aborted && stale.targets.ends == 0, "hand callback cannot reuse missing snapshot");
        stale.checkRestored();
    }

    void testEmptyHands()
    {
        for (const auto& [profile, eye] : std::vector<std::pair<int, int>>{{0,-1}, {2,0}, {2,1}, {4,0}, {4,1}})
        {
            Fixture f(profile, eye);
            f.handBin->getRenderLeafList().clear();
            f.handBin->getStateGraphList().clear();
            osg::ref_ptr<osgUtil::StateGraph> emptyGraph = new osgUtil::StateGraph;
            f.handBin->getStateGraphList().push_back(emptyGraph);
            f.handBin->getStateGraphList().push_back(nullptr);
            f.handBin->find_or_insert(-1, "RenderBin");
            f.handBin->find_or_insert(1, "RenderBin");
            f.state->setDynamicObjectCount(0);
            const auto completionCalls = f.completed->calls;
            const auto stats = f.run();
            require(stats.passed && stats.firstPersonBins == 0 && stats.firstPersonColorLeaves == 0
                && stats.firstPersonDepthLeaves == 0 && stats.opaqueDepthSnapshots == 1,
                "an empty hand subtree never starts attachment passes");
            if (f.targets.events != std::vector<std::string>{"opaque", "snapshot", "transparent", "after"}
                || f.targets.ends != 0)
            {
                std::cerr << "Empty hand profile=" << profile << " ends=" << f.targets.ends << " events=";
                for (const auto& event : f.targets.events) std::cerr << event << ',';
                std::cerr << '\n';
            }
            require(f.targets.events == std::vector<std::string>{"opaque", "snapshot", "transparent", "after"}
                && f.targets.ends == 0, "empty hands preserve the producer and later ordinary draw without target changes");
            require(f.sink.draws.back().colorWriteMask == Renderer::ColorWriteAll && f.sink.draws.back().depthWrite,
                "empty hand state does not leak into later draws");
            f.checkRestored(false);
            require(f.state->getDynamicObjectCount() == 0 && f.completed->calls == completionCalls,
                "empty hands do not complete a nonexistent dynamic leaf");
        }

        Fixture noTargets;
        noTargets.handBin->getRenderLeafList().clear();
        noTargets.handBin->getStateGraphList().clear();
        noTargets.stage->getRenderBinList().erase(10);
        noTargets.state->setDynamicObjectCount(0);
        require(noTargets.run(false).passed && noTargets.targets.events == std::vector<std::string>{"opaque", "after"},
            "empty hands do not require a renderer target provider");
        noTargets.checkRestored(false);

        Fixture rejectedDynamic;
        rejectedDynamic.handBin->getRenderLeafList().clear();
        rejectedDynamic.handBin->getStateGraphList().clear();
        rejectedDynamic.stage->getRenderLeafList().front()->_dynamic = true;
        rejectedDynamic.state->setDynamicObjectCount(1);
        const auto rejected = rejectedDynamic.run();
        require(rejected.passed && rejected.leavesRejected == 1 && rejected.firstPersonBins == 0
            && rejectedDynamic.targets.events == std::vector<std::string>{"snapshot", "transparent", "after"},
            "ordinary unadmitted dynamic content keeps its rejection and completion with empty hands");
        rejectedDynamic.checkRestored();

        Fixture descendants;
        descendants.handBin->getRenderLeafList().clear();
        descendants.handBin->getStateGraphList().clear();
        // Bin -1 has the existing sky-route meaning; use ordinary child bins.
        descendants.handBin->find_or_insert(1, "RenderBin")->getRenderLeafList().push_back(descendants.firstHand);
        descendants.handBin->find_or_insert(2, "RenderBin")->getStateGraphList().push_back(descendants.secondHand->_parent);
        const auto nested = descendants.run();
        if (!nested.passed || nested.firstPersonColorLeaves != 2 || nested.firstPersonDepthLeaves != 2)
        {
            std::cerr << "Nested hands passed=" << nested.passed << " aborted=" << nested.aborted
                << " color=" << nested.firstPersonColorLeaves << " depth=" << nested.firstPersonDepthLeaves << " events=";
            for (const auto& event : descendants.targets.events) std::cerr << event << ',';
            for (const auto& rejection : descendants.sink.rejections)
                std::cerr << " reason=" << static_cast<unsigned int>(rejection.reason);
            std::cerr << '\n';
        }
        require(nested.passed && nested.firstPersonColorLeaves == 2 && nested.firstPersonDepthLeaves == 2,
            "ordinary child bins with real hands still receive both passes");
        descendants.checkRestored();

        Fixture nestedCallback;
        nestedCallback.handBin->getRenderLeafList().clear();
        nestedCallback.handBin->getStateGraphList().clear();
        nestedCallback.state->setDynamicObjectCount(0);
        nestedCallback.handBin->find_or_insert(1, "RenderBin")->setDrawCallback(new Callback(Operation::Hands));
        require(nestedCallback.run().aborted && nestedCallback.targets.ends == 1,
            "an empty nested callback is not silently discarded");
        nestedCallback.checkRestored(false);

        Fixture malformed;
        malformed.handBin->getStateGraphList().clear();
        malformed.firstHand->_parent = nullptr;
        malformed.state->setDynamicObjectCount(1);
        require(malformed.run().aborted && malformed.targets.ends == 1,
            "a leaf without its state graph is not mistaken for empty content");
        malformed.checkRestored();
        std::cout << "WP1331_EMPTY_HANDS_PASS profiles=5 no_target_changes=1 nested_content=1 error_preservation=1\n";
    }

    void testEyeAndScopeGuards()
    {
        Fixture wrongEye(2, 0);
        const_cast<osg::StateSet*>(wrongEye.secondHand->_parent->getStateSet())
            ->addUniform(new osg::Uniform("openmwPs3StereoEye", 1));
        require(wrongEye.run().aborted, "hand leaves cannot cross eye attachments");
        wrongEye.checkRestored();
        Fixture invalidMonoEye;
        const_cast<osg::StateSet*>(invalidMonoEye.secondHand->_parent->getStateSet())
            ->addUniform(new osg::Uniform("openmwPs3StereoEye", 7));
        require(invalidMonoEye.run().aborted, "an invalid hand eye tag must not become untagged mono");
        invalidMonoEye.checkRestored();
        Fixture unknown;
        unknown.handBin->find_or_insert(2, "RenderBin")->setDrawCallback(new Callback(Operation::Hands));
        require(unknown.run().aborted, "nested attachment callbacks cannot enter an active hand scope");
        unknown.checkRestored();
        Fixture rejected;
        rejected.firstHand->_drawable->setDrawCallback(new osg::Drawable::DrawCallback);
        require(rejected.run().aborted, "unsupported hand leaf cannot silently lose its depth pass");
        rejected.checkRestored();
    }

    void testPrimaryStageIdentity()
    {
        osg::ref_ptr<osgUtil::RenderStage> stage = new osgUtil::RenderStage;
        osg::ref_ptr<osg::FrameBufferObject> primary = new osg::FrameBufferObject;
        osg::ref_ptr<osg::FrameBufferObject> msaa = new osg::FrameBufferObject;
        osg::ref_ptr<osg::FrameBufferObject> reflection = new osg::FrameBufferObject;
        require(!Bridge::firstPersonPrimaryStage(*stage, primary, msaa), "null stage attachment is not the scene");
        stage->setFrameBufferObject(reflection);
        require(!Bridge::firstPersonPrimaryStage(*stage, primary, msaa), "reflection attachment must not snapshot main depth");
        stage->setFrameBufferObject(primary);
        require(Bridge::firstPersonPrimaryStage(*stage, primary, msaa), "exact primary attachment accepted");
        stage->setFrameBufferObject(msaa);
        require(Bridge::firstPersonPrimaryStage(*stage, primary, msaa), "exact multisample attachment accepted");
        stage->setFrameBufferObject(reflection);
        stage->setMultisampleResolveFramebufferObject(primary);
        require(Bridge::firstPersonPrimaryStage(*stage, primary, msaa), "exact primary resolve accepted");
        require(!Bridge::firstPersonPrimaryStage(*stage, nullptr, nullptr), "missing primary is never accepted");
    }

    void testEmptyTransparentAndDynamicGeometry()
    {
        Fixture f;
        f.transparentBin->getRenderLeafList().clear();
        require(f.run().passed && f.targets.events[1] == "snapshot",
            "an empty transparent bin still snapshots the actual root view before hands");
        const auto& draw = f.sink.draws[1];
        Bridge::GeometryLoweringPlan before, after;
        require(Bridge::describeGeometry(draw, before) == Bridge::ResourceLowerStatus::Ready,
            "dynamic hand has a valid native geometry plan");
        auto* positions = const_cast<osg::Vec3Array*>(draw.positions);
        (*positions)[0].x() = 4.f;
        positions->dirty();
        require(Bridge::describeGeometry(draw, after) == Bridge::ResourceLowerStatus::Ready
            && after.positionsModifiedCount != before.positionsModifiedCount,
            "hand animation changes the geometry cache's dirty-count key");
        std::vector<Bridge::NativeWorldVertex> vertices(3);
        require(Bridge::writeGeometryVertices(draw, vertices) == Bridge::ResourceLowerStatus::Ready
            && vertices[0].position[0] == 4.f, "native lowering copies the current hand geometry");
        f.checkRestored();
    }
}

int main()
{
    testOrderedPasses();
    testFailures();
    testEmptyHands();
    testEyeAndScopeGuards();
    testPrimaryStageIdentity();
    testEmptyTransparentAndDynamicGeometry();
    std::cout << "WP1329_FIRST_PERSON_OSG_PASS profiles=5 ordered_passes=1 dynamic_completion=1 failure_cleanup=1\n";
}
