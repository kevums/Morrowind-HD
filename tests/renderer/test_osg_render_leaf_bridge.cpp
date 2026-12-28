#include "OsgRenderLeafBridge.hpp"
#include "OsgSingleTraversalCallback.hpp"
#include "OsgParticleGeometryProvider.hpp"

#include <chrono>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

#include <osg/Geometry>
#include <osg/BlendFunc>
#include <osg/BlendEquation>
#include <osg/CullFace>
#include <osg/Depth>
#include <osg/FrontFace>
#include <osg/FrameStamp>
#include <osg/Image>
#include <osg/Material>
#include <osg/Program>
#include <osg/RenderInfo>
#include <osg/State>
#include <osg/StateSet>
#include <osg/Texture2D>
#include <osg/TexMat>
#include <osg/Uniform>
#include <osg/Viewport>
#include <osg/Scissor>
#include <osgUtil/RenderLeaf>
#include <osgUtil/StateGraph>

namespace
{
    using OpenMWPS3::OSG::RejectReason;

    void require(bool condition, const char* message)
    {
        if (!condition)
        {
            std::cerr << "FAIL: " << message << '\n';
            std::exit(1);
        }
    }

    class CollectingSink final : public OpenMWPS3::OSG::ResolvedDrawSink
    {
    public:
        bool emit(const OpenMWPS3::OSG::ResolvedDraw& draw) override
        {
            names.emplace_back(draw.geometry->getName());
            draws.push_back(draw);
            return accept;
        }

        void reject(const OpenMWPS3::OSG::Rejection& rejection) override
        {
            rejections.push_back(rejection);
        }

        bool accept = true;
        std::vector<std::string> names;
        std::vector<OpenMWPS3::OSG::ResolvedDraw> draws;
        std::vector<OpenMWPS3::OSG::Rejection> rejections;
    };

    class HashingSink final : public OpenMWPS3::OSG::ResolvedDrawSink
    {
    public:
        void reset()
        {
            hash = 14695981039346656037ULL;
            draws = 0;
            rejections = 0;
        }

        bool emit(const OpenMWPS3::OSG::ResolvedDraw& draw) override
        {
            mix(draw.sequence);
            mix(draw.meshIdentity);
            mix(draw.materialIdentity);
            mix(draw.textureIdentity);
            mix(draw.programIdentity);
            mix(draw.count);
            ++draws;
            return true;
        }

        void reject(const OpenMWPS3::OSG::Rejection&) override { ++rejections; }

        std::uint64_t hash = 14695981039346656037ULL;
        std::uint32_t draws = 0;
        std::uint32_t rejections = 0;

    private:
        void mix(std::uint64_t value)
        {
            for (unsigned int byte = 0; byte < 8; ++byte)
            {
                hash ^= value & 0xffU;
                hash *= 1099511628211ULL;
                value >>= 8U;
            }
        }
    };

    osg::ref_ptr<osg::Texture2D> makeTexture()
    {
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(image);
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::REPEAT);
        texture->setWrap(osg::Texture::WRAP_T, osg::Texture::REPEAT);
        return texture;
    }

    osg::ref_ptr<osg::Geometry> makeGeometry(const std::string& name, bool invalidIndex = false)
    {
        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        geometry->setName(name);

        osg::ref_ptr<osg::Vec3Array> positions = new osg::Vec3Array;
        positions->push_back({ 0.f, 0.f, 0.f });
        positions->push_back({ 1.f, 0.f, 0.f });
        positions->push_back({ 0.f, 1.f, 0.f });
        geometry->setVertexArray(positions);

        osg::ref_ptr<osg::Vec3Array> normals = new osg::Vec3Array;
        normals->push_back({ 0.f, 0.f, 1.f });
        normals->push_back({ 0.f, 0.f, 1.f });
        normals->push_back({ 0.f, 0.f, 1.f });
        geometry->setNormalArray(normals, osg::Array::BIND_PER_VERTEX);

        osg::ref_ptr<osg::Vec2Array> texCoords = new osg::Vec2Array;
        texCoords->push_back({ 0.f, 0.f });
        texCoords->push_back({ 1.f, 0.f });
        texCoords->push_back({ 0.f, 1.f });
        geometry->setTexCoordArray(0, texCoords, osg::Array::BIND_PER_VERTEX);

        const unsigned short indices[] = { 0, 1, static_cast<unsigned short>(invalidIndex ? 3 : 2) };
        geometry->addPrimitiveSet(new osg::DrawElementsUShort(osg::PrimitiveSet::TRIANGLES, 3, indices));
        return geometry;
    }

    struct Scene
    {
        Scene()
        {
            commonState = new osg::StateSet;
            commonState->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
            commonState->setMode(GL_CULL_FACE, osg::StateAttribute::ON);
            commonState->setMode(GL_BLEND, osg::StateAttribute::OFF);
            rootGraph = new osgUtil::StateGraph;
            commonGraph = rootGraph->find_or_insert(commonState);
            projection = new osg::RefMatrix(osg::Matrixd::identity());
            modelView = new osg::RefMatrix(osg::Matrixd::identity());
            texture = makeTexture();
            texMat = new osg::TexMat(osg::Matrixd::scale(2.0, 3.0, 1.0));
            material = new osg::Material;
            depth = new osg::Depth(osg::Depth::GEQUAL, 0.25, 0.75, true);
            cull = new osg::CullFace(osg::CullFace::FRONT);
            frontFace = new osg::FrontFace(osg::FrontFace::CLOCKWISE);
            program = new osg::Program;
            commonState->setAttributeAndModes(depth, osg::StateAttribute::ON);
            commonState->setAttributeAndModes(cull, osg::StateAttribute::ON);
            commonState->setAttributeAndModes(frontFace, osg::StateAttribute::ON);
            commonState->setAttributeAndModes(program, osg::StateAttribute::ON);
        }

        osgUtil::RenderLeaf* addLeaf(const std::string& name,
            osg::StateAttribute::GLModeValue blend = osg::StateAttribute::OFF,
            bool invalidIndex = false)
        {
            osg::ref_ptr<osg::StateSet> leafState = new osg::StateSet;
            leafState->setMode(GL_BLEND, blend);
            leafState->setTextureAttributeAndModes(0, texture, osg::StateAttribute::ON);
            leafState->setTextureAttributeAndModes(0, texMat, osg::StateAttribute::ON);
            leafState->setAttributeAndModes(material, osg::StateAttribute::ON);
            osgUtil::StateGraph* leafGraph = commonGraph->find_or_insert(leafState);
            osg::ref_ptr<osgUtil::RenderLeaf> leaf
                = new osgUtil::RenderLeaf(makeGeometry(name, invalidIndex), projection, modelView, 0.f, nextOrder++);
            leafGraph->addLeaf(leaf);
            return leaf.get();
        }

        osg::ref_ptr<osg::StateSet> commonState;
        osg::ref_ptr<osgUtil::StateGraph> rootGraph;
        osgUtil::StateGraph* commonGraph = nullptr;
        osg::ref_ptr<osg::RefMatrix> projection;
        osg::ref_ptr<osg::RefMatrix> modelView;
        osg::ref_ptr<osg::Texture2D> texture;
        osg::ref_ptr<osg::TexMat> texMat;
        osg::ref_ptr<osg::Material> material;
        osg::ref_ptr<osg::Depth> depth;
        osg::ref_ptr<osg::CullFace> cull;
        osg::ref_ptr<osg::FrontFace> frontFace;
        osg::ref_ptr<osg::Program> program;
        unsigned int nextOrder = 1;
    };

    void clearStateStack(osg::State& state)
    {
        while (state.getStateSetStackSize() != 0)
            state.popStateSet();
    }

    void testExactRenderBinOrderAndResolvedState()
    {
        Scene scene;
        (*scene.projection)(2, 3) = -7.0;
        (*scene.modelView)(3, 0) = 11.0;
        osg::Matrixd textureMatrix = osg::Matrixd::scale(2.0, 3.0, 1.0);
        textureMatrix(3, 1) = 13.0;
        scene.texMat->setMatrix(textureMatrix);
        osg::Matrixf lightBuffer;
        float lightValue = 1.f;
        for (int row = 0; row < 4; ++row)
        {
            for (int column = 0; column < 4; ++column)
                lightBuffer(row, column) = lightValue++;
        }
        scene.commonState->addUniform(new osg::Uniform("PointLightCount", 1));
        scene.commonState->setAttribute(new osg::Viewport(640, 0, 640, 720));
        scene.commonState->setAttribute(new osg::Scissor(700, 20, 500, 600));
        osg::ref_ptr<osg::Uniform> lightBufferUniform
            = new osg::Uniform(osg::Uniform::FLOAT_MAT4, "LightBuffer", 8);
        lightBufferUniform->setElement(0, lightBuffer);
        scene.commonState->addUniform(lightBufferUniform);
        std::array<osg::ref_ptr<osg::Texture2D>, 3> shadowTextures;
        for (std::size_t cascade = 0; cascade < shadowTextures.size(); ++cascade)
        {
            const int unit = static_cast<int>(29 + cascade);
            shadowTextures[cascade] = makeTexture();
            scene.commonState->setTextureAttributeAndModes(
                static_cast<unsigned int>(unit), shadowTextures[cascade], osg::StateAttribute::ON);
            const std::string samplerName = "shadowTexture" + std::to_string(cascade);
            const std::string matrixName = "shadowSpaceMatrix" + std::to_string(cascade);
            scene.commonState->addUniform(new osg::Uniform(samplerName.c_str(), unit));
            scene.commonState->addUniform(new osg::Uniform(matrixName.c_str(),
                osg::Matrixf::scale(static_cast<float>(2 + cascade), 1.f, 1.f)));
        }
        osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
        osgUtil::RenderBin* negative = root->find_or_insert(-4, "RenderBin");
        osgUtil::RenderBin* positive = root->find_or_insert(7, "RenderBin");

        osgUtil::RenderLeaf* first = scene.addLeaf("negative");
        osgUtil::RenderLeaf* second = scene.addLeaf("ordered");
        osgUtil::RenderLeaf* third = scene.addLeaf("state-graph");
        osgUtil::RenderLeaf* fourth = scene.addLeaf("positive");
        negative->getRenderLeafList().push_back(first);
        root->getRenderLeafList().push_back(second);
        root->addStateGraph(third->_parent);
        positive->getRenderLeafList().push_back(fourth);

        CollectingSink sink;
        osg::ref_ptr<OpenMWPS3::OSG::RenderBinDrawCallback> callback
            = new OpenMWPS3::OSG::RenderBinDrawCallback(sink);
        negative->setDrawCallback(callback);
        positive->setDrawCallback(callback);
        root->setDrawCallback(callback);
        osg::ref_ptr<osg::State> state = new osg::State;
        osg::RenderInfo renderInfo(state, nullptr);
        osgUtil::RenderLeaf* previous = nullptr;
        root->draw(renderInfo, previous);

        require(callback->lastStats().passed, "exact-order extraction must pass");
        require(callback->lastStats().binsVisited == 3, "root and both child bins must be visited");
        require(callback->lastStats().routedCallbackBins == 2,
            "descendant bins routed through the same native callback must be traversed once");
        require(callback->lastStats().unsupportedBins == 0,
            "matching descendant callbacks must not be rejected as unsupported bins");
        require(callback->lastStats().leavesVisited == 4, "all four leaves must be visited");
        require(callback->lastStats().drawsEmitted == 4, "all four triangle draws must be emitted");
        require(sink.names == std::vector<std::string>({ "negative", "ordered", "state-graph", "positive" }),
            "bridge order must match RenderBin::drawImplementation");
        require(previous == fourth, "previous leaf must match OSG continuation semantics");
        require(state->getStateSetStackSize() == 1, "state must remain at the final leaf ancestor");
        require(sink.draws.front().baseTexture == scene.texture, "resolved base texture must be inherited");
        require(sink.draws.front().activeTextureUnitMask == 0xe0000001ULL,
            "resolved record must preserve auxiliary texture-unit occupancy");
        require(sink.draws.front().shadowBindingCount == 3
                && sink.draws.front().shadowBindings[0].sourceTextureUnit == 29
                && sink.draws.front().shadowBindings[2].sourceTextureUnit == 31
                && sink.draws.front().shadowBindings[0].texture == shadowTextures[0]
                && sink.draws.front().shadowBindings[2].matrix[0] == 4.f,
            "resolved record must classify ordered shadow textures and cascade matrices");
        require(sink.draws.front().material == scene.material, "resolved material must be inherited");
        require(sink.draws.front().program == scene.program, "resolved program identity must be inherited");
        require(sink.draws.front().depthTest, "resolved depth-test mode must be captured");
        require(sink.draws.front().depthWrite, "default depth write must be captured");
        require(sink.draws.front().depthCompare == OpenMWPS3::OSG::DepthCompare::GreaterOrEqual,
            "resolved depth comparison must be captured");
        require(sink.draws.front().cullFace
                && sink.draws.front().cullMode == OpenMWPS3::OSG::CullMode::Front,
            "resolved cull mode must be captured");
        require(sink.draws.front().frontWinding == OpenMWPS3::OSG::FrontWinding::Clockwise
                && sink.draws.front().depthNear == 0.25f
                && sink.draws.front().depthFar == 0.75f,
            "resolved front winding and depth range must be captured");
        require(sink.draws.front().viewport.enabled
                && sink.draws.front().viewport.x == 640
                && sink.draws.front().viewport.width == 640
                && sink.draws.front().viewport.height == 720
                && sink.draws.front().scissor.enabled
                && sink.draws.front().scissor.x == 700
                && sink.draws.front().scissor.y == 20
                && sink.draws.front().scissor.width == 500
                && sink.draws.front().scissor.height == 600,
            "resolved OSG viewport and scissor must retain stereo-stage routing state");
        require(sink.draws.front().projection[0] == 1.f
                && sink.draws.front().projection[14] == -7.f
                && sink.draws.front().modelView[3] == 11.f
                && sink.draws.front().modelView[15] == 1.f,
            "row-vector OSG leaf matrices must be transposed for the Cg ABI");
        require(sink.draws.front().textureMatrix[0] == 2.f
                && sink.draws.front().textureMatrix[5] == 3.f
                && sink.draws.front().textureMatrix[7] == 13.f,
            "row-vector OSG texture matrices must be transposed for the Cg ABI");
        require(sink.draws.front().lightCount == 1
                && sink.draws.front().lights[0].position
                    == std::array<float, 4> { 1.f, 2.f, 3.f, 0.f }
                && sink.draws.front().lights[0].ambient
                    == std::array<float, 4> { 5.f, 6.f, 7.f, 1.f }
                && sink.draws.front().lights[0].diffuse
                    == std::array<float, 4> { 9.f, 10.f, 11.f, 1.f }
                && sink.draws.front().lights[0].specular
                    == std::array<float, 4> { 13.f, 14.f, 15.f, 1.f }
                && sink.draws.front().lights[0].attenuation
                    == std::array<float, 4> { 4.f, 8.f, 12.f, 16.f },
            "OpenMW LightBuffer groups and attenuation column must match its OSG upload contract");
        clearStateStack(*state);
    }

    void testOverrideProtectedResolutionAndFailClosedIndex()
    {
        Scene scene;
        scene.commonState->setMode(GL_BLEND, osg::StateAttribute::ON | osg::StateAttribute::OVERRIDE);
        osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
        osgUtil::RenderLeaf* rejectedBlend = scene.addLeaf("override-keeps-blend", osg::StateAttribute::OFF);
        osgUtil::RenderLeaf* accepted
            = scene.addLeaf("protected-disables-blend", osg::StateAttribute::OFF | osg::StateAttribute::PROTECTED);
        osgUtil::RenderLeaf* rejectedIndex
            = scene.addLeaf("bad-index", osg::StateAttribute::OFF | osg::StateAttribute::PROTECTED, true);
        root->getRenderLeafList().push_back(rejectedBlend);
        root->getRenderLeafList().push_back(accepted);
        root->getRenderLeafList().push_back(rejectedIndex);

        CollectingSink sink;
        osg::ref_ptr<osg::State> state = new osg::State;
        osgUtil::RenderLeaf* previous = nullptr;
        const auto stats = OpenMWPS3::OSG::extractRenderBin(*root, *state, previous, sink);

        require(stats.passed, "unsupported leaves must be skipped without corrupting traversal");
        require(stats.leavesVisited == 3 && stats.leavesRejected == 2 && stats.drawsEmitted == 1,
            "fail-closed counters must distinguish accepted and rejected leaves");
        require(sink.names == std::vector<std::string>({ "protected-disables-blend" }),
            "OSG override/protected semantics must select the one opaque leaf");
        require(sink.rejections.size() == 2, "both unsupported leaves must report a reason");
        require(sink.rejections[0].reason == RejectReason::BlendingEnabled,
            "unprotected state must retain the ancestor blend override");
        require(sink.rejections[1].reason == RejectReason::IndexOutOfRange,
            "out-of-range geometry must fail closed before submission");
        clearStateStack(*state);
    }

    void testEnvironmentRouteCensus()
    {
        Scene skyScene;
        skyScene.commonState->setName(
            OpenMWPS3::OSG::SkyEnvironmentStateSetName);
        skyScene.depth->setFunction(osg::Depth::LEQUAL);
        skyScene.depth->setWriteMask(false);
        skyScene.commonState->setAttributeAndModes(
            new osg::BlendFunc(osg::BlendFunc::SRC_ALPHA,
                osg::BlendFunc::ONE_MINUS_SRC_ALPHA),
            osg::StateAttribute::ON);
        skyScene.commonState->addUniform(new osg::Uniform("pass", 2));
        skyScene.commonState->addUniform(new osg::Uniform("opacity", 0.625f));
        osg::ref_ptr<osgUtil::RenderBin> skyRoot = new osgUtil::RenderBin;
        skyRoot->getRenderLeafList().push_back(
            skyScene.addLeaf("sky-clouds", osg::StateAttribute::ON));
        CollectingSink skySink;
        osg::ref_ptr<osg::State> skyState = new osg::State;
        osgUtil::RenderLeaf* previous = nullptr;
        const auto skyStats = OpenMWPS3::OSG::extractRenderBin(
            *skyRoot, *skyState, previous, skySink);
        require(skyStats.passed && skyStats.skyLeavesVisited == 1
                && skyStats.skyLeavesRejected == 0
                && skyStats.skyDrawsEmitted == 1
                && skySink.draws.front().environmentRoute
                    == OpenMWPS3::OSG::EnvironmentRouteCategory::Sky
                && skySink.draws.front().skyPass == 2
                && skySink.draws.front().skyOpacity == 0.625f
                && skySink.draws.front().texCoords != nullptr
                && skySink.draws.front().blendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::Alpha
                && skySink.draws.front().depthTest
                && !skySink.draws.front().depthWrite
                && skySink.draws.front().depthCompare
                    == OpenMWPS3::OSG::DepthCompare::LessOrEqual,
            "sky cloud pass preserves exact opacity, UV, alpha-blend, and depth contracts");
        clearStateStack(*skyState);

        Scene waterScene;
        waterScene.commonState->setName(
            OpenMWPS3::OSG::WaterEnvironmentStateSetName);
        waterScene.depth->setFunction(osg::Depth::LEQUAL);
        waterScene.depth->setWriteMask(false);
        waterScene.commonState->setMode(
            GL_CULL_FACE, osg::StateAttribute::OFF);
        waterScene.commonState->setAttributeAndModes(
            new osg::BlendFunc(osg::BlendFunc::SRC_ALPHA,
                osg::BlendFunc::ONE_MINUS_SRC_ALPHA),
            osg::StateAttribute::ON);
        osg::ref_ptr<osgUtil::RenderBin> waterRoot = new osgUtil::RenderBin;
        waterRoot->getRenderLeafList().push_back(
            waterScene.addLeaf("simple-water", osg::StateAttribute::ON));
        CollectingSink waterSink;
        osg::ref_ptr<osg::State> waterState = new osg::State;
        previous = nullptr;
        const auto waterStats = OpenMWPS3::OSG::extractRenderBin(
            *waterRoot, *waterState, previous, waterSink);
        require(waterStats.passed && waterStats.leavesRejected == 0
                && waterStats.drawsEmitted == 1
                && waterSink.draws.size() == 1
                && waterSink.draws.front().simpleWater
                && waterSink.draws.front().blendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::Alpha
                && waterSink.draws.front().depthTest
                && !waterSink.draws.front().depthWrite
                && waterSink.draws.front().depthCompare
                    == OpenMWPS3::OSG::DepthCompare::LessOrEqual,
            "tagged simple water must retain alpha blending and read-only depth through extraction");
        clearStateStack(*waterState);

        Scene atmosphereScene;
        atmosphereScene.commonState->setName(
            OpenMWPS3::OSG::SkyEnvironmentStateSetName);
        atmosphereScene.depth->setFunction(osg::Depth::LEQUAL);
        atmosphereScene.depth->setWriteMask(false);
        atmosphereScene.commonState->setAttributeAndModes(
            new osg::BlendFunc(osg::BlendFunc::SRC_ALPHA,
                osg::BlendFunc::ONE_MINUS_SRC_ALPHA),
            osg::StateAttribute::ON);
        atmosphereScene.commonState->addUniform(new osg::Uniform("pass", 0));
        osg::ref_ptr<osg::Image> atmosphereImage = new osg::Image;
        atmosphereImage->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        atmosphereScene.texture->setImage(atmosphereImage);
        osgUtil::RenderLeaf* atmosphereLeaf = atmosphereScene.addLeaf(
            "sky-atmosphere", osg::StateAttribute::ON);
        atmosphereLeaf->_drawable->asGeometry()->setTexCoordArray(
            0, static_cast<osg::Array*>(nullptr));
        osg::ref_ptr<osgUtil::RenderBin> atmosphereRoot
            = new osgUtil::RenderBin;
        atmosphereRoot->getRenderLeafList().push_back(atmosphereLeaf);
        CollectingSink atmosphereSink;
        osg::ref_ptr<osg::State> atmosphereState = new osg::State;
        previous = nullptr;
        const auto atmosphereStats = OpenMWPS3::OSG::extractRenderBin(
            *atmosphereRoot, *atmosphereState, previous, atmosphereSink);
        require(atmosphereStats.passed
                && atmosphereStats.skyLeavesVisited == 1
                && atmosphereStats.skyLeavesRejected == 0
                && atmosphereStats.skyDrawsEmitted == 1
                && atmosphereSink.draws.front().skyPass == 0
                && atmosphereSink.draws.front().skyOpacity == 1.f
                && atmosphereSink.draws.front().texCoords == nullptr,
            "sky atmosphere pass accepts only the captured 1x1 constant-UV contract");
        clearStateStack(*atmosphereState);

        Scene unsupportedSkyScene;
        unsupportedSkyScene.commonState->setName(
            OpenMWPS3::OSG::SkyEnvironmentStateSetName);
        unsupportedSkyScene.commonState->addUniform(
            new osg::Uniform("pass", 1));
        osg::ref_ptr<osgUtil::RenderBin> unsupportedSkyRoot
            = new osgUtil::RenderBin;
        unsupportedSkyRoot->getRenderLeafList().push_back(
            unsupportedSkyScene.addLeaf("sky-night"));
        CollectingSink unsupportedSkySink;
        osg::ref_ptr<osg::State> unsupportedSkyState = new osg::State;
        previous = nullptr;
        const auto unsupportedSkyStats
            = OpenMWPS3::OSG::extractRenderBin(*unsupportedSkyRoot,
                *unsupportedSkyState, previous, unsupportedSkySink);
        require(unsupportedSkyStats.passed
                && unsupportedSkyStats.skyLeavesVisited == 1
                && unsupportedSkyStats.skyLeavesRejected == 1
                && unsupportedSkyStats.skyDrawsEmitted == 0
                && unsupportedSkyStats.skyLastReject
                    == RejectReason::UnsupportedSkyPass,
            "uncaptured sky night/moon/sun passes remain fail closed");
        clearStateStack(*unsupportedSkyState);

        Scene terrainBaseScene;
        terrainBaseScene.commonState->setName(
            OpenMWPS3::OSG::TerrainBaseEnvironmentStateSetName);
        terrainBaseScene.commonState->setMode(
            GL_BLEND, osg::StateAttribute::ON | osg::StateAttribute::OVERRIDE);
        osg::ref_ptr<osgUtil::RenderBin> terrainBaseRoot
            = new osgUtil::RenderBin;
        terrainBaseRoot->getRenderLeafList().push_back(
            terrainBaseScene.addLeaf("terrain-base"));
        CollectingSink terrainBaseSink;
        osg::ref_ptr<osg::State> terrainBaseState = new osg::State;
        previous = nullptr;
        const auto terrainBaseStats = OpenMWPS3::OSG::extractRenderBin(
            *terrainBaseRoot, *terrainBaseState, previous, terrainBaseSink);
        require(terrainBaseStats.passed
                && terrainBaseStats.terrainBaseLeavesVisited == 1
                && terrainBaseStats.terrainBaseLeavesRejected == 1
                && terrainBaseStats.terrainBaseDrawsEmitted == 0
                && terrainBaseStats.terrainBaseLastReject
                    == RejectReason::BlendingEnabled,
            "terrain base census must retain the exact bridge rejection");
        clearStateStack(*terrainBaseState);

        Scene terrainBlendScene;
        terrainBlendScene.commonState->setName(
            OpenMWPS3::OSG::TerrainBlendEnvironmentStateSetName);
        osg::ref_ptr<osgUtil::RenderBin> terrainBlendRoot
            = new osgUtil::RenderBin;
        terrainBlendRoot->getRenderLeafList().push_back(
            terrainBlendScene.addLeaf("terrain-blend"));
        CollectingSink terrainBlendSink;
        osg::ref_ptr<osg::State> terrainBlendState = new osg::State;
        previous = nullptr;
        const auto terrainBlendStats = OpenMWPS3::OSG::extractRenderBin(
            *terrainBlendRoot, *terrainBlendState, previous, terrainBlendSink);
        require(terrainBlendStats.passed
                && terrainBlendStats.terrainBlendLeavesVisited == 1
                && terrainBlendStats.terrainBlendLeavesRejected == 0
                && terrainBlendStats.terrainBlendDrawsEmitted == 1
                && terrainBlendSink.draws.front().environmentRoute
                    == OpenMWPS3::OSG::EnvironmentRouteCategory::TerrainBlend,
            "terrain blend provenance must survive accepted extraction");
        clearStateStack(*terrainBlendState);

        for (const char* const deepLayerName : {
                 OpenMWPS3::OSG::TerrainBlendThirdLayerEnvironmentStateSetName,
                 OpenMWPS3::OSG::TerrainBlendFourthLayerEnvironmentStateSetName })
        {
            Scene deepLayerScene;
            deepLayerScene.commonState->setName(deepLayerName);
            osg::ref_ptr<osgUtil::RenderBin> deepLayerRoot
                = new osgUtil::RenderBin;
            deepLayerRoot->getRenderLeafList().push_back(
                deepLayerScene.addLeaf(
                    "terrain-blend-deep", osg::StateAttribute::ON));
            CollectingSink deepLayerSink;
            osg::ref_ptr<osg::State> deepLayerState = new osg::State;
            previous = nullptr;
            const auto deepLayerStats = OpenMWPS3::OSG::extractRenderBin(
                *deepLayerRoot, *deepLayerState, previous, deepLayerSink);
            require(deepLayerStats.passed
                    && deepLayerStats.terrainBlendLeavesVisited == 1
                    && deepLayerStats.terrainBlendLeavesRejected == 1
                    && deepLayerStats.terrainBlendDrawsEmitted == 0
                    && deepLayerStats.terrainBlendLastReject
                        == RejectReason::MissingBlendTexture,
                "deep terrain layers without a blend map must retain provenance and reject the incomplete material");
            clearStateStack(*deepLayerState);
        }

        Scene terrainBlendContractScene;
        terrainBlendContractScene.commonState->setName(
            OpenMWPS3::OSG::TerrainBlendContractEnvironmentStateSetName);
        terrainBlendContractScene.depth->setFunction(osg::Depth::EQUAL);
        terrainBlendContractScene.commonState->setAttributeAndModes(
            new osg::BlendFunc(osg::BlendFunc::SRC_ALPHA,
                osg::BlendFunc::ONE),
            osg::StateAttribute::ON);
        terrainBlendContractScene.commonState->setTextureAttributeAndModes(
            1, makeTexture(), osg::StateAttribute::ON);
        osg::ref_ptr<osgUtil::RenderBin> terrainBlendContractRoot
            = new osgUtil::RenderBin;
        terrainBlendContractRoot->getRenderLeafList().push_back(
            terrainBlendContractScene.addLeaf(
                "terrain-blend-contract", osg::StateAttribute::ON));
        CollectingSink terrainBlendContractSink;
        osg::ref_ptr<osg::State> terrainBlendContractState = new osg::State;
        previous = nullptr;
        const auto terrainBlendContractStats
            = OpenMWPS3::OSG::extractRenderBin(*terrainBlendContractRoot,
                *terrainBlendContractState, previous,
                terrainBlendContractSink);
        require(terrainBlendContractStats.passed
                && terrainBlendContractStats.terrainBlendLeavesVisited == 1
                && terrainBlendContractStats.terrainBlendLeavesRejected == 0
                && terrainBlendContractStats.terrainBlendDrawsEmitted == 1
                && terrainBlendContractSink.draws.front().environmentRoute
                    == OpenMWPS3::OSG::EnvironmentRouteCategory::TerrainBlend
                && terrainBlendContractSink.draws.front().activeTextureUnitMask
                    == 0x3
                && terrainBlendContractSink.draws.front().blendTexture
                    != nullptr
                && terrainBlendContractSink.draws.front().blendTextureIdentity
                    != 0
                && terrainBlendContractSink.draws.front().blendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::Additive
                && terrainBlendContractSink.draws.front().depthCompare
                    == OpenMWPS3::OSG::DepthCompare::Equal,
            "WP969 terrain blend contract must preserve exact additive blend, blendmap, and equal-depth state");
        clearStateStack(*terrainBlendContractState);
    }

    void testDynamicLeafAndSinkAbort()
    {
        Scene scene;
        osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
        osgUtil::RenderLeaf* dynamicLeaf = scene.addLeaf("dynamic");
        dynamicLeaf->_dynamic = true;
        root->getRenderLeafList().push_back(dynamicLeaf);

        CollectingSink sink;
        osg::ref_ptr<osg::State> state = new osg::State;
        state->setDynamicObjectCount(1);
        osgUtil::RenderLeaf* previous = nullptr;
        const auto dynamicStats = OpenMWPS3::OSG::extractRenderBin(*root, *state, previous, sink);
        require(dynamicStats.passed && dynamicStats.leavesRejected == 1 && dynamicStats.drawsEmitted == 0,
            "dynamic geometry must be rejected while traversal remains valid");
        require(sink.rejections.front().reason == RejectReason::DynamicDrawable,
            "dynamic rejection must be explicit");
        require(state->getDynamicObjectCount() == 0, "dynamic completion count must mirror OSG rendering");
        clearStateStack(*state);

        Scene remoteActorScene;
        remoteActorScene.commonState->setName(
            OpenMWPS3::OSG::Tes3mpRemoteActorStateSetName);
        osg::ref_ptr<osgUtil::RenderBin> remoteActorRoot
            = new osgUtil::RenderBin;
        osgUtil::RenderLeaf* remoteActorLeaf
            = remoteActorScene.addLeaf("tes3mp-remote-actor");
        remoteActorLeaf->_dynamic = true;
        remoteActorRoot->getRenderLeafList().push_back(remoteActorLeaf);
        CollectingSink remoteActorSink;
        osg::ref_ptr<osg::State> remoteActorState = new osg::State;
        remoteActorState->setDynamicObjectCount(1);
        previous = nullptr;
        const auto remoteActorStats = OpenMWPS3::OSG::extractRenderBin(
            *remoteActorRoot, *remoteActorState, previous, remoteActorSink);
        require(remoteActorStats.passed
                && remoteActorStats.leavesRejected == 0
                && remoteActorStats.drawsEmitted == 1
                && remoteActorSink.draws.size() == 1
                && remoteActorSink.draws.front().tes3mpRemoteActor,
            "tagged TES3MP actor geometry must retain provenance through extraction");
        require(remoteActorState->getDynamicObjectCount() == 0,
            "tagged actor dynamic completion must mirror OSG rendering");
        clearStateStack(*remoteActorState);

        Scene updatedActorScene;
        updatedActorScene.commonState->setName(
            OpenMWPS3::OSG::Tes3mpRemoteActorUpdatedStateSetName);
        osg::ref_ptr<osgUtil::RenderBin> updatedActorRoot
            = new osgUtil::RenderBin;
        osgUtil::RenderLeaf* updatedActorLeaf
            = updatedActorScene.addLeaf("tes3mp-updated-remote-actor");
        updatedActorLeaf->_dynamic = true;
        updatedActorRoot->getRenderLeafList().push_back(updatedActorLeaf);
        CollectingSink updatedActorSink;
        osg::ref_ptr<osg::State> updatedActorState = new osg::State;
        updatedActorState->setDynamicObjectCount(1);
        previous = nullptr;
        const auto updatedActorStats = OpenMWPS3::OSG::extractRenderBin(
            *updatedActorRoot, *updatedActorState, previous,
            updatedActorSink);
        require(updatedActorStats.passed
                && updatedActorStats.drawsEmitted == 1
                && updatedActorSink.draws.size() == 1
                && updatedActorSink.draws.front().tes3mpRemoteActor
                && updatedActorSink.draws.front().tes3mpRemoteActorUpdated,
            "updated TES3MP actor provenance must be independently retained");
        require(updatedActorState->getDynamicObjectCount() == 0,
            "updated actor completion must mirror OSG rendering");
        const std::uint64_t updatedMatrixHash
            = OpenMWPS3::OSG::resolvedDrawMatrixHash(
                updatedActorSink.draws.front());
        const std::uint64_t updatedProjectionHash
            = OpenMWPS3::OSG::resolvedDrawProjectionHash(
                updatedActorSink.draws.front());
        OpenMWPS3::OSG::ResolvedDraw movedActor
            = updatedActorSink.draws.front();
        movedActor.modelView[12] += 1.f;
        require(updatedMatrixHash != 0
                && OpenMWPS3::OSG::resolvedDrawMatrixHash(movedActor)
                    != updatedMatrixHash
                && OpenMWPS3::OSG::resolvedDrawProjectionHash(movedActor)
                    == updatedProjectionHash,
            "projection control must ignore actor animation while the full hash detects it");
        movedActor.projection[0] += 1.f;
        require(OpenMWPS3::OSG::resolvedDrawProjectionHash(movedActor)
                != updatedProjectionHash,
            "projection control must detect camera projection drift");
        clearStateStack(*updatedActorState);

        Scene abortScene;
        osg::ref_ptr<osgUtil::RenderBin> abortRoot = new osgUtil::RenderBin;
        abortRoot->getRenderLeafList().push_back(abortScene.addLeaf("sink-abort"));
        CollectingSink abortSink;
        abortSink.accept = false;
        osg::ref_ptr<osg::State> abortState = new osg::State;
        previous = nullptr;
        const auto abortStats
            = OpenMWPS3::OSG::extractRenderBin(*abortRoot, *abortState, previous, abortSink);
        require(!abortStats.passed && abortStats.aborted, "sink refusal must abort extraction");
        require(abortSink.rejections.back().reason == RejectReason::SinkRejected,
            "sink refusal must be observable");
        clearStateStack(*abortState);
    }

    class UnknownBinCallback final : public osgUtil::RenderBin::DrawCallback
    {
    public:
        void drawImplementation(osgUtil::RenderBin*, osg::RenderInfo&, osgUtil::RenderLeaf*&) override
        {
            require(false, "native extraction must not invoke an unknown callback");
        }
    };

    void testSingleTraversalAndAlpha()
    {
        using OpenMWPS3::OSG::SingleTraversalCallback;
        Scene scene;
        osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
        auto* transparent = root->find_or_insert(10, "RenderBin");
        transparent->setDrawCallback(new SingleTraversalCallback);
        auto* nested = transparent->find_or_insert(11, "RenderBin");
        nested->setDrawCallback(new SingleTraversalCallback);
        auto* unknown = transparent->find_or_insert(12, "RenderBin");
        unknown->setDrawCallback(new UnknownBinCallback);
        auto* tail = root->find_or_insert(20, "RenderBin");
        root->getRenderLeafList().push_back(scene.addLeaf("opaque-before"));
        auto addAlpha = [&](osgUtil::RenderBin* bin, const char* name) {
            auto* leaf = scene.addLeaf(name, osg::StateAttribute::ON);
            auto* set = const_cast<osg::StateSet*>(leaf->_parent->getStateSet());
            set->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA));
            set->setAttributeAndModes(new osg::Depth(osg::Depth::LEQUAL, 0., 1., false));
            bin->getRenderLeafList().push_back(leaf);
            return leaf;
        };
        addAlpha(transparent, "far");
        addAlpha(transparent, "near");
        addAlpha(nested, "nested");
        addAlpha(unknown, "unknown");
        auto* last = scene.addLeaf("opaque-after");
        tail->getRenderLeafList().push_back(last);
        CollectingSink sink;
        osg::ref_ptr<osg::State> state = new osg::State;
        osgUtil::RenderLeaf* previous = nullptr;
        const auto stats = OpenMWPS3::OSG::extractRenderBin(*root, *state, previous, sink);
        require(stats.passed && stats.singleTraversalBins == 2 && stats.singleTraversalLeaves == 3,
            "nested single-traversal bins must count each leaf once");
        require(stats.unsupportedBins == 1 && sink.rejections.size() == 1
                && sink.rejections[0].reason == RejectReason::UnsupportedBinCallback,
            "an unknown child callback must remain rejected");
        require(sink.names == std::vector<std::string>({"opaque-before", "far", "near", "nested", "opaque-after"}),
            "single traversal must retain sorted leaf and child-bin order without duplication");
        for (std::size_t i = 0; i < sink.draws.size(); ++i)
        {
            const bool alpha = i > 0 && i < 4;
            const auto& draw = sink.draws[i];
            require(draw.singleTraversal == alpha && draw.depthWrite != alpha,
                "transparent provenance and depth state must not leak into later siblings");
            require(draw.blendMode == (alpha ? OpenMWPS3::Renderer::NativeBlendMode::Alpha
                                            : OpenMWPS3::Renderer::NativeBlendMode::Disabled),
                "ordinary alpha and opaque packets must retain their distinct blend state");
        }
        require(previous == last && state->getStateSetStackSize() == 1,
            "single-traversal continuation and state stack must match ordinary OSG traversal");
        clearStateStack(*state);

        for (int variant = 0; variant < 5; ++variant)
        {
            Scene invalid;
            osg::ref_ptr<osgUtil::RenderBin> bin = new osgUtil::RenderBin;
            bin->setDrawCallback(new SingleTraversalCallback);
            auto* leaf = invalid.addLeaf("invalid-alpha", osg::StateAttribute::ON);
            auto* set = const_cast<osg::StateSet*>(leaf->_parent->getStateSet());
            osg::ref_ptr<osg::BlendFunc> blend = new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
            if (variant != 0) set->setAttributeAndModes(blend);
            if (variant == 1) blend->setDestination(GL_ONE);
            if (variant == 2) blend->setSourceAlpha(GL_ONE);
            if (variant == 3) set->setAttributeAndModes(new osg::BlendEquation(osg::BlendEquation::FUNC_SUBTRACT));
            if (variant == 4) set->setMode(GL_DEPTH_TEST, osg::StateAttribute::OFF);
            bin->getRenderLeafList().push_back(leaf);
            CollectingSink rejected;
            osg::ref_ptr<osg::State> rejectedState = new osg::State;
            previous = nullptr;
            const auto invalidStats = OpenMWPS3::OSG::extractRenderBin(*bin, *rejectedState, previous, rejected);
            require(invalidStats.passed && rejected.draws.empty() && rejected.rejections.size() == 1,
                "unsupported transparent state must remain observable without a draw");
            require(rejected.rejections[0].reason == (variant == 4 ? RejectReason::UnsupportedDepthFunction
                                                                 : RejectReason::UnsupportedBlendFunction),
                "transparent state rejection must identify blend or depth failure");
            clearStateStack(*rejectedState);
        }
        std::cout << "WP1315_SINGLE_TRAVERSAL_ALPHA_PASS invalid_states=5\n";
    }

    class ParticleSnapshotDrawable final : public osg::Drawable, public OpenMWPS3::OSG::ParticleGeometryProvider
    {
    public:
        ParticleSnapshotDrawable() : snapshot(makeGeometry("particle-snapshot")) {}
        ParticleSnapshotDrawable(const ParticleSnapshotDrawable& other, const osg::CopyOp& copy)
            : osg::Drawable(other, copy), snapshot(other.snapshot), status(other.status) {}
        META_Object(Test, ParticleSnapshotDrawable)
        OpenMWPS3::OSG::ParticleGeometryResult prepareParticleGeometry(const osg::Matrix&, std::uint32_t frame) const override
        {
            ++calls;
            lastFrame = frame;
            return {status, snapshot.get()};
        }
        void drawImplementation(osg::RenderInfo&) const override { require(false, "native provider must not call GL drawing"); }
        osg::ref_ptr<osg::Geometry> snapshot;
        OpenMWPS3::OSG::ParticleGeometryStatus status = OpenMWPS3::OSG::ParticleGeometryStatus::Ready;
        mutable unsigned calls = 0, lastFrame = 0;
    };

    void testParticleProviderRouting()
    {
        using namespace OpenMWPS3::OSG;
        for (int variant = 0; variant < 7; ++variant)
        {
            Scene scene;
            osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
            auto* bin = root->find_or_insert(10, "RenderBin");
            const bool sorted = variant < 5;
            const bool additive = variant == 1 || variant == 6;
            if (sorted) bin->setDrawCallback(new SingleTraversalCallback);
            auto* leaf = scene.addLeaf("particle-leaf", osg::StateAttribute::ON);
            auto* set = const_cast<osg::StateSet*>(leaf->_parent->getStateSet());
            set->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA,
                additive ? GL_ONE : GL_ONE_MINUS_SRC_ALPHA));
            set->setAttributeAndModes(new osg::Depth(osg::Depth::LEQUAL, 0., 1., false));
            osg::ref_ptr<ParticleSnapshotDrawable> provider = new ParticleSnapshotDrawable;
            if (variant == 2) provider->status = ParticleGeometryStatus::Empty;
            if (variant == 3) provider->status = ParticleGeometryStatus::Unsupported;
            if (variant == 4) provider->snapshot = nullptr;
            leaf->_drawable = provider;
            leaf->_dynamic = true; // The provider returns a synchronized snapshot.
            bin->getRenderLeafList().push_back(leaf);
            root->find_or_insert(20, "RenderBin")->getRenderLeafList().push_back(scene.addLeaf("after-particles"));
            CollectingSink sink;
            osg::ref_ptr<osg::State> state = new osg::State;
            osg::ref_ptr<osg::FrameStamp> stamp = new osg::FrameStamp;
            stamp->setFrameNumber(41);
            state->setFrameStamp(stamp);
            osgUtil::RenderLeaf* previous = nullptr;
            const auto stats = extractRenderBin(*root, *state, previous, sink);
            require(stats.passed && stats.particleSystems == 1 && provider->calls == 1 && provider->lastFrame == 41,
                "particle provider is reached once with the real OSG frame number");
            require(!sink.draws.back().particle && !sink.draws.back().singleTraversal,
                "particle provenance does not leak to following opaque geometry");
            if (variant < 2 || !sorted)
            {
                require(sink.rejections.empty() && sink.draws.size() == 2 && sink.draws[0].particle
                    && sink.draws[0].singleTraversal == sorted && !sink.draws[0].depthWrite,
                    "particle snapshots retain order, provenance and depth state");
                require(sink.draws[0].blendMode == (additive ? OpenMWPS3::Renderer::NativeBlendMode::Additive
                    : OpenMWPS3::Renderer::NativeBlendMode::Alpha), "particle alpha and additive blend factors survive extraction");
            }
            else if (variant == 2)
                require(sink.draws.size() == 1 && sink.rejections.empty() && stats.emptyParticleSystems == 1,
                    "empty particle systems produce neither stale draws nor false rejections");
            else
                require(sink.draws.size() == 1 && sink.rejections.size() == 1
                    && sink.rejections[0].reason == RejectReason::UnsupportedParticleSystem,
                    "unsupported or invalid snapshots remain observable");
            clearStateStack(*state);
        }
        std::cout << "WP1316_PARTICLE_PROVIDER_ROUTING_PASS variants=7\n";
    }

    void testWorldBinRoutingHook()
    {
        CollectingSink sink;
        osg::ref_ptr<osgUtil::RenderBin> prototype
            = OpenMWPS3::OSG::installWorldRenderBinPrototype(sink);
        require(prototype->getDrawCallback() != nullptr,
            "installed world-bin prototype must own the extraction callback");
        osg::ref_ptr<osgUtil::RenderBin> instance
            = osgUtil::RenderBin::createRenderBin(OpenMWPS3::OSG::WorldRenderBinName);
        require(instance->getDrawCallback() != nullptr,
            "OSG must clone the extraction callback into culled world bins");

        osg::ref_ptr<osg::StateSet> stateSet = new osg::StateSet;
        OpenMWPS3::OSG::routeToWorldRenderBin(*stateSet);
        require(stateSet->useRenderBinDetails() && stateSet->getBinNumber() == 0
                && stateSet->getBinName() == OpenMWPS3::OSG::WorldRenderBinName,
            "scene-root routing must target the dedicated PS3 world bin");
        require(stateSet->getRenderBinMode() == osg::StateSet::USE_RENDERBIN_DETAILS,
            "world routing must not override explicit child bins");
        osgUtil::RenderBin::removeRenderBinPrototype(prototype);
    }

    void benchmarkResolvedLeafExtraction()
    {
        constexpr std::uint32_t leafCount = 38;
        constexpr std::uint32_t warmupIterations = 32;
        constexpr std::uint32_t measuredIterations = 4096;
        Scene scene;
        osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
        for (std::uint32_t index = 0; index < leafCount; ++index)
            root->getRenderLeafList().push_back(scene.addLeaf("benchmark-" + std::to_string(index)));

        osg::ref_ptr<osg::State> state = new osg::State;
        HashingSink sink;
        std::uint64_t expectedHash = 0;
        auto runOnce = [&]() {
            sink.reset();
            osgUtil::RenderLeaf* previous = nullptr;
            const auto stats = OpenMWPS3::OSG::extractRenderBin(*root, *state, previous, sink);
            require(stats.passed && stats.drawsEmitted == leafCount && sink.draws == leafCount
                    && sink.rejections == 0,
                "38-leaf extraction benchmark must remain semantically valid");
            clearStateStack(*state);
            return sink.hash;
        };

        for (std::uint32_t iteration = 0; iteration < warmupIterations; ++iteration)
            expectedHash = runOnce();
        const auto begin = std::chrono::steady_clock::now();
        for (std::uint32_t iteration = 0; iteration < measuredIterations; ++iteration)
            require(runOnce() == expectedHash, "resolved-record hash must remain stable across extraction iterations");
        const auto end = std::chrono::steady_clock::now();
        const auto elapsedUs = std::chrono::duration_cast<std::chrono::microseconds>(end - begin).count();
        const double perIterationUs = static_cast<double>(elapsedUs) / measuredIterations;
        std::cout << "OPENMW_PS3_OSG_BRIDGE_BENCH iterations=" << measuredIterations << " leaves=" << leafCount
                  << " draws=" << leafCount << " elapsed_us=" << elapsedUs << " per_iteration_us=" << std::fixed
                  << std::setprecision(3) << perIterationUs << " record_hash=0x" << std::hex << expectedHash
                  << std::dec << '\n';
    }
}

int main()
{
    testExactRenderBinOrderAndResolvedState();
    testOverrideProtectedResolutionAndFailClosedIndex();
    testEnvironmentRouteCensus();
    testDynamicLeafAndSinkAbort();
    testSingleTraversalAndAlpha();
    testParticleProviderRouting();
    testWorldBinRoutingHook();
    benchmarkResolvedLeafExtraction();
    std::cout << "osg_render_leaf_bridge_test passed\n";
    return 0;
}
