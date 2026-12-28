#include "OsgRenderLeafBridge.hpp"

#include <cstdio>
#include <string_view>
#include <osg/BlendFunc>
#include <osg/Depth>
#include <osg/Geometry>
#include <osg/Program>
#include <osg/State>
#include <osg/Texture2D>
#include <osg/Uniform>
#include <osgUtil/RenderLeaf>
#include <osgUtil/StateGraph>

namespace
{
    class Sink final : public OpenMWPS3::OSG::ResolvedDrawSink
    {
    public:
        bool emit(const OpenMWPS3::OSG::ResolvedDraw& draw) override
        {
            ++draws;
            mask = draw.activeTextureUnitMask;
            base = draw.baseTexture;
            blend = draw.blendTexture;
            blendMode = draw.blendMode;
            depthCompare = draw.depthCompare;
            route = draw.environmentRoute;
            return true;
        }
        void reject(const OpenMWPS3::OSG::Rejection& rejection) override
        {
            ++rejections;
            reason = rejection.reason;
        }
        unsigned int draws = 0, rejections = 0;
        std::uint64_t mask = 0;
        const osg::Texture2D* base = nullptr;
        const osg::Texture2D* blend = nullptr;
        OpenMWPS3::Renderer::NativeBlendMode blendMode {};
        OpenMWPS3::Renderer::DepthCompare depthCompare {};
        OpenMWPS3::OSG::EnvironmentRouteCategory route {};
        OpenMWPS3::OSG::RejectReason reason = OpenMWPS3::OSG::RejectReason::None;
    };

    osg::ref_ptr<osg::Texture2D> materialTexture()
    {
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        return new osg::Texture2D(image);
    }

    bool check(const char* name, bool extraDepth, int publishedUnit, bool unknownMaterial, bool expectedDraw,
        bool weightedBase = false, GLenum destination = GL_ONE, GLenum depthFunction = GL_EQUAL,
        GLenum alphaDestination = GL_ONE,
        OpenMWPS3::OSG::RejectReason expectedReason = OpenMWPS3::OSG::RejectReason::ExtraTextureUnit,
        const char* layerName = nullptr)
    {
        osg::ref_ptr<osg::StateSet> view = new osg::StateSet;
        if (extraDepth)
        {
            osg::ref_ptr<osg::Texture2D> depth = new osg::Texture2D;
            depth->setTextureSize(1280, 720);
            depth->setInternalFormat(GL_DEPTH_COMPONENT24);
            // Match PerViewUniformStateUpdater: attribute binding without a texture mode.
            view->setTextureAttribute(15, depth, osg::StateAttribute::ON);
        }
        if (publishedUnit >= 0)
            view->addUniform(new osg::Uniform("ps3OpaqueDepthTextureUnit", publishedUnit));
        osg::ref_ptr<osg::StateSet> material = new osg::StateSet;
        material->setName(layerName != nullptr ? layerName : weightedBase ? OpenMWPS3::OSG::TerrainWeightedBaseEnvironmentStateSetName
            : OpenMWPS3::OSG::TerrainBlendContractEnvironmentStateSetName);
        material->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
        material->setAttributeAndModes(new osg::Depth(static_cast<osg::Depth::Function>(depthFunction)), osg::StateAttribute::ON);
        material->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA, destination, GL_SRC_ALPHA, alphaDestination), osg::StateAttribute::ON);
        material->setAttributeAndModes(new osg::Program, osg::StateAttribute::ON);
        material->setTextureAttributeAndModes(0, materialTexture(), osg::StateAttribute::ON);
        material->setTextureAttributeAndModes(1, materialTexture(), osg::StateAttribute::ON);
        if (unknownMaterial)
            material->setTextureAttributeAndModes(2, materialTexture(), osg::StateAttribute::ON);

        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        osg::ref_ptr<osg::Vec3Array> positions = new osg::Vec3Array;
        positions->push_back({0, 0, 0}); positions->push_back({1, 0, 0}); positions->push_back({0, 1, 0});
        geometry->setVertexArray(positions);
        osg::ref_ptr<osg::Vec3Array> normals = new osg::Vec3Array(3);
        for (auto& normal : *normals) normal.set(0, 0, 1);
        geometry->setNormalArray(normals, osg::Array::BIND_PER_VERTEX);
        osg::ref_ptr<osg::Vec2Array> uv = new osg::Vec2Array(3);
        geometry->setTexCoordArray(0, uv, osg::Array::BIND_PER_VERTEX);
        geometry->addPrimitiveSet(new osg::DrawArrays(GL_TRIANGLES, 0, 3));
        osg::ref_ptr<osgUtil::StateGraph> graph = new osgUtil::StateGraph;
        auto* parent = graph->find_or_insert(view)->find_or_insert(material);
        // The extractor expects a leaf state below its material ancestor.
        osg::ref_ptr<osg::StateSet> leafState = new osg::StateSet;
        auto* leafGraph = parent->find_or_insert(leafState);
        osg::ref_ptr<osg::RefMatrix> matrix = new osg::RefMatrix(osg::Matrixd::identity());
        osg::ref_ptr<osgUtil::RenderLeaf> leaf = new osgUtil::RenderLeaf(geometry, matrix, matrix, 0.f, 1);
        leafGraph->addLeaf(leaf);
        osg::ref_ptr<osgUtil::RenderBin> bin = new osgUtil::RenderBin;
        bin->getRenderLeafList().push_back(leaf);
        osg::ref_ptr<osg::State> state = new osg::State;
        osgUtil::RenderLeaf* previous = nullptr;
        Sink sink;
        const auto* sourceDepth = view->getTextureAttribute(15, osg::StateAttribute::TEXTURE);
        const auto stats = OpenMWPS3::OSG::extractRenderBin(*bin, *state, previous, sink);
        const bool sourceUnchanged = sourceDepth == view->getTextureAttribute(15, osg::StateAttribute::TEXTURE);
        const bool passed = stats.passed && sourceUnchanged && (expectedDraw
            ? sink.draws == 1 && sink.rejections == 0 && sink.mask == 3
                && sink.base == material->getTextureAttribute(0, osg::StateAttribute::TEXTURE)
                && sink.blend == material->getTextureAttribute(1, osg::StateAttribute::TEXTURE)
                && sink.blendMode == (weightedBase ? OpenMWPS3::Renderer::NativeBlendMode::WeightedReplace
                    : OpenMWPS3::Renderer::NativeBlendMode::Additive)
                && sink.depthCompare == (weightedBase ? OpenMWPS3::Renderer::DepthCompare::LessOrEqual
                    : OpenMWPS3::Renderer::DepthCompare::Equal)
                && sink.route == (weightedBase ? OpenMWPS3::OSG::EnvironmentRouteCategory::TerrainBase
                    : OpenMWPS3::OSG::EnvironmentRouteCategory::TerrainBlend)
            : sink.draws == 0 && sink.rejections == 1 && sink.reason == expectedReason);
        while (state->getStateSetStackSize() != 0)
            state->popStateSet();
        std::printf("WP1300_TERRAIN_GLOBAL_TEXTURE case=%s draws=%u rejected=%u reason=%u expected_draw=%u source_unchanged=%u passed=%u\n",
            name, sink.draws, sink.rejections, static_cast<unsigned int>(sink.reason), expectedDraw ? 1U : 0U,
            sourceUnchanged ? 1U : 0U, passed ? 1U : 0U);
        return passed;
    }
}

int main(int argc, char** argv)
{
    const bool control = argc == 2 && std::string_view(argv[1]) == "--expect-current-rejection";
    bool passed = check("two_material_units", false, -1, false, true);
    passed = check("untagged_depth", true, -1, false, false) && passed;
    passed = check("published_depth", true, 15, false, !control) && passed;
    passed = check("unknown_material_map", true, 15, true, false) && passed;
    passed = check("wrong_published_unit", true, 14, false, false) && passed;
    passed = check("overlapping_material_unit", true, 0, false, false) && passed;
    passed = check("out_of_range_unit", true, 64, false, false) && passed;
    using Reason = OpenMWPS3::OSG::RejectReason;
    passed = check("weighted_base", false, -1, false, true, true, GL_ZERO, GL_LEQUAL, GL_ZERO) && passed;
    passed = check("weighted_base_depth_binding", true, 15, false, true, true, GL_ZERO, GL_LEQUAL, GL_ZERO) && passed;
    passed = check("weighted_base_unknown_map", true, 15, true, false, true, GL_ZERO, GL_LEQUAL, GL_ZERO) && passed;
    passed = check("weighted_base_additive_rejected", false, -1, false, false, true, GL_ONE, GL_LEQUAL,
        GL_ONE, Reason::UnsupportedBlendFunction) && passed;
    passed = check("weighted_base_alpha_mismatch", false, -1, false, false, true, GL_ZERO, GL_LEQUAL,
        GL_ONE, Reason::UnsupportedBlendFunction) && passed;
    passed = check("weighted_base_equal_rejected", false, -1, false, false, true, GL_ZERO, GL_EQUAL,
        GL_ZERO, Reason::UnsupportedDepthFunction) && passed;
    passed = check("later_layer_replace_rejected", false, -1, false, false, false, GL_ZERO, GL_EQUAL,
        GL_ZERO, Reason::UnsupportedBlendFunction) && passed;
    for (const char* layer : {OpenMWPS3::OSG::TerrainBlendThirdLayerEnvironmentStateSetName,
             OpenMWPS3::OSG::TerrainBlendFourthLayerEnvironmentStateSetName,
             OpenMWPS3::OSG::TerrainBlendEnvironmentStateSetName})
    {
        passed = check(layer, true, 15, false, true, false, GL_ONE, GL_EQUAL,
            GL_ONE, Reason::None, layer) && passed;
        passed = check("deep_layer_unknown_map", true, 15, true, false, false, GL_ONE, GL_EQUAL,
            GL_ONE, Reason::ExtraTextureUnit, layer) && passed;
        passed = check("deep_layer_replace_rejected", true, 15, false, false, false, GL_ZERO, GL_EQUAL,
            GL_ZERO, Reason::UnsupportedBlendFunction, layer) && passed;
        passed = check("deep_layer_alpha_mismatch", true, 15, false, false, false, GL_ONE, GL_EQUAL,
            GL_ZERO, Reason::UnsupportedBlendFunction, layer) && passed;
        passed = check("deep_layer_wrong_depth", true, 15, false, false, false, GL_ONE, GL_LEQUAL,
            GL_ONE, Reason::UnsupportedDepthFunction, layer) && passed;
    }
    return passed ? 0 : 1;
}
