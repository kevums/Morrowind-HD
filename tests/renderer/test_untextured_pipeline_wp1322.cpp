// Reuse the real backend recorder and run the existing resource/lifetime
// regressions before testing the captured shader through all three stages.
#define main resourceRegressionMain
#include "test_osg_resource_lowering.cpp"
#undef main

#include "UntexturedShaderFixture.hpp"
#include "ParticleShaderFixture.hpp"
#include "OsgConstantDiffuse.hpp"
#include <osg/ColorMask>
#include <osg/Fog>
#include <osg/LightModel>
#include <osg/State>
#include <osg/TexGen>
#include <osg/TexMat>
#include <osg/Viewport>
#include <osgUtil/RenderLeaf>
#include <osgUtil/StateGraph>

namespace
{
    template <class Sources>
    osg::ref_ptr<osg::Program> makeCapturedProgram(const Sources& sources)
    {
        osg::ref_ptr<osg::Program> result = new osg::Program;
        for (const auto& source : sources)
            result->addShader(new osg::Shader(source.type, source.text));
        return result;
    }

    class CaptureResolved final : public OpenMWPS3::OSG::ResolvedDrawSink
    {
    public:
        explicit CaptureResolved(OpenMWPS3::OSG::ResolvedDrawSink& next) : mNext(next) {}
        bool emit(const OpenMWPS3::OSG::ResolvedDraw& draw) override
        {
            last = draw;
            return mNext.emit(draw);
        }
        void reject(const OpenMWPS3::OSG::Rejection& r) override { mNext.reject(r); }
        OpenMWPS3::OSG::ResolvedDraw last;
        OpenMWPS3::OSG::ResolvedDrawSink& mNext;
    };

    void testCapturedPipeline()
    {
        using namespace OpenMWPS3;
        GeometryFixture fixture;
        fixture.geometry->setName("Tri Box02");
        fixture.geometry->setTexCoordArray(0, nullptr);
        fixture.geometry->setColorArray(nullptr);
        auto untextured = makeCapturedProgram(WP1321::Shaders);
        auto textured = makeCapturedProgram(WP1319::Programs[1].shaders);
        osg::ref_ptr<osg::State> state = new osg::State;
        auto cache = std::make_unique<OSG::ProgramPermutationCache>(OSG::ShaderSourceMode::CapturedCompatibility);
        const auto mapping = cache->resolve(untextured, *state);
        require(mapping.status == OSG::ProgramMapStatus::Mapped
                && std::string_view(mapping.openmwPermutationSha256.data()) == WP1321::ExpectedSha,
            "exact captured untextured program maps through actual OSG objects");
        require(std::string_view(cache->resolve(textured, *state).openmwPermutationSha256.data())
                == "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2",
            "negative textured control is the verified ordinary program");

        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        std::fill_n(image->data(), 4, 255);
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(image);
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::CLAMP);
        texture->setWrap(osg::Texture::WRAP_T, osg::Texture::CLAMP);
        osg::ref_ptr<osg::Material> material = new osg::Material;
        material->setColorMode(osg::Material::OFF);
        material->setAmbient(osg::Material::FRONT_AND_BACK, { .181697547f, .064051658f, .172547311f, 1.f });
        material->setDiffuse(osg::Material::FRONT_AND_BACK, { .545098066f, .192156881f, .517647088f, 1.f });
        material->setEmission(osg::Material::FRONT_AND_BACK, { 0.f, 0.f, 0.f, 1.f });
        material->setSpecular(osg::Material::FRONT_AND_BACK, { 0.f, 0.f, 0.f, 0.f });
        osg::ref_ptr<osg::Fog> fog = new osg::Fog;
        fog->setMode(osg::Fog::LINEAR);
        fog->setColor({ .2f, .3f, .4f, 1.f }); fog->setStart(2048.f); fog->setEnd(4096.f);
        osg::ref_ptr<osg::StateSet> common = new osg::StateSet;
        common->setAttributeAndModes(untextured);
        common->setAttributeAndModes(material);
        common->addUniform(new osg::Uniform("colorMode", 0));
        common->setAttribute(fog);
        common->setAttribute(new osg::Viewport(0, 0, 1280, 720));
        common->setMode(GL_DEPTH_TEST, osg::StateAttribute::ON);
        common->setMode(GL_CULL_FACE, osg::StateAttribute::ON);
        common->setMode(GL_BLEND, osg::StateAttribute::OFF);
        common->setMode(GL_ALPHA_TEST, osg::StateAttribute::OFF);
        common->setTextureAttributeAndModes(0, texture);
        osg::ref_ptr<osgUtil::StateGraph> root = new osgUtil::StateGraph;
        auto* graph = root->find_or_insert(common);
        osg::ref_ptr<osg::RefMatrix> projection = new osg::RefMatrix(osg::Matrixd::perspective(60., 16./9., 1., 4096.));
        osg::ref_ptr<osg::RefMatrix> modelview = new osg::RefMatrix(osg::Matrixd::identity());
        osg::ref_ptr<osgUtil::RenderLeaf> leaf = new osgUtil::RenderLeaf(fixture.geometry, projection, modelview, 0.f, 1);
        graph->addLeaf(leaf);
        osg::ref_ptr<osgUtil::RenderBin> bin = new osgUtil::RenderBin;
        bin->getRenderLeafList().push_back(leaf);
        RecordingBackend backend;
        auto resources = std::make_unique<OSG::OsgNativeResourceSink>(backend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        OSG::FiniteShaderDrawSink finite(*state, *cache, *resources);
        CaptureResolved capture(finite);
        const auto run = [&] {
            while (state->getStateSetStackSize() != 0) state->popStateSet();
            osgUtil::RenderLeaf* previous = nullptr;
            return OSG::extractRenderBin(*bin, *state, previous, capture);
        };
        require(run().drawsEmitted == 1 && backend.packets.size() == 1,
            "captured missing-UV material reaches a native packet through extraction and finite mapping");
        const auto original = capture.last;
        require(!original.constantWhiteDiffuse && original.texCoords == nullptr,
            "extractor supplies only an unverified resource candidate");
        const auto& packet = backend.packets.back();
        for (unsigned c = 0; c < 4; ++c)
        {
            require(near(packet.material.ambient[c], material->getAmbient(osg::Material::FRONT)[c])
                && near(packet.material.diffuse[c], material->getDiffuse(osg::Material::FRONT)[c])
                && near(packet.material.emission[c], material->getEmission(osg::Material::FRONT)[c])
                && near(packet.material.specular[c], material->getSpecular(osg::Material::FRONT)[c]),
                "material lighting and alpha components survive native lowering");
        }
        require(packet.program == ShaderPack::ProgramId::WorldLit && packet.depthWrite && packet.depthTest
            && packet.blendMode == Renderer::NativeBlendMode::Disabled && !packet.alphaTest,
            "opaque raster and depth contract is preserved");
        require(original.frameState.fogColor == std::array<float, 4>({ .2f, .3f, .4f, 1.f })
            && near(original.frameState.fogStart, 2048.f) && near(original.frameState.fogScale, 1.f / 2048.f),
            "weather fog is preserved by extraction");
        require(backend.texturePixels == std::vector<std::uint32_t>({ 0xffffffffU })
            && backend.lastTexture.wrapS == Renderer::NativeWrapMode::ClampToEdge
            && backend.lastTexture.wrapT == Renderer::NativeWrapMode::ClampToEdge,
            "native diffuse sample is constant white including edges and alpha");
        for (const auto& vertex : backend.geometryVertices)
            require(vertex.texCoord[0] == 0.f && vertex.texCoord[1] == 0.f
                && vertex.color[0] == 1.f && vertex.color[3] == 1.f,
                "synthetic native UV and absent vertex color preserve the constant factor");
        require(run().drawsEmitted == 1 && backend.packets.size() == 2 && backend.geometryUploads == 1
            && backend.textureUploads == 1 && resources->stats().geometryFrontHits != 0,
            "untextured geometry uses the resident fast path without duplicate uploads");

        const auto reject = [&](const char* message) {
            const auto before = backend.packets.size(); run();
            require(backend.packets.size() == before, message);
        };
        common->setAttributeAndModes(textured);
        reject("textured shader with no UVs remains rejected even with a white 1x1 texture");
        require(finite.lastProgramMapping().status == OSG::ProgramMapStatus::IncompatibleDraw,
            "incompatible geometry is distinct from an unknown shader");
        common->setAttributeAndModes(untextured);
        image->data()[0] = 254; image->dirty();
        reject("changing a cached white texture cannot bypass the extractor");
        auto verified = original; verified.constantWhiteDiffuse = true;
        const auto before = backend.packets.size();
        require(resources->emit(verified, *mapping.permutation) && backend.packets.size() == before
            && resources->lastResourceStatus() == ResourceLowerStatus::InvalidGeometryData,
            "resource sink independently rejects changed diffuse inputs before cached reuse");
        OSG::GeometryLoweringPlan plan;
        require(OSG::describeGeometry(verified, plan) == ResourceLowerStatus::InvalidGeometryData,
            "standalone lowering independently rejects changed white pixels");
        image->data()[0] = 255; image->dirty();
        image->data()[3] = 0; image->dirty(); reject("transparent white is not a constant-one diffuse factor");
        image->data()[3] = 255; image->dirty();
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::CLAMP_TO_BORDER);
        reject("border sampling cannot darken the constant factor");
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::CLAMP);
        common->setTextureAttribute(0, new osg::TexMat);
        reject("unreviewed texture transforms remain rejected");
        common->removeTextureAttribute(0, osg::StateAttribute::TEXMAT);
        common->setTextureAttribute(0, new osg::TexGen);
        reject("unreviewed generated coordinates remain rejected");
        common->removeTextureAttribute(0, osg::StateAttribute::TEXGEN);
        fixture.geometry->setTexCoordArray(0, fixture.texCoords, osg::Array::BIND_PER_VERTEX);
        reject("untextured alias cannot enter the ordinary UV path without its explicit contract");
        common->setAttributeAndModes(textured);
        require(run().drawsEmitted == 1 && backend.packets.size() == before + 1,
            "valid textured mesh still submits after the rejected cases");
        fixture.geometry->setTexCoordArray(0, nullptr);
        common->setAttributeAndModes(untextured);
        auto unknown = makeCapturedProgram(WP1321::Shaders);
        unknown->getShader(0)->setShaderSource(std::string(WP1321::Shaders[0].text) + "\n// unreviewed\n");
        common->setAttributeAndModes(unknown);
        reject("unreviewed shader source never reaches native resources");
        require(finite.lastProgramMapping().status == OSG::ProgramMapStatus::UnknownPermutation,
            "unknown program guard remains active");
        common->setAttributeAndModes(untextured);
        require(finite.emit(verified) && backend.packets.size() == before + 1,
            "upstream callers cannot spoof the marker set by finite mapping");
        require(OSG::describeGeometry(original, plan) == ResourceLowerStatus::NullResource,
            "resource candidate alone cannot enable missing UV lowering");
        require(run().drawsEmitted == 1 && backend.packets.size() == before + 2,
            "valid untextured material still submits after all negative controls");
        fixture.geometry->setColorArray(fixture.colors, osg::Array::BIND_PER_VERTEX);
        reject("vertex colors cannot modulate an untextured material whose source ignores them");
        fixture.geometry->setColorArray(nullptr);
        common->removeUniform("colorMode");
        reject("an absent color-mode uniform is not an observed material-color contract");
        common->addUniform(new osg::Uniform("colorMode", 2));
        reject("nonzero color-mode uniform cannot override the guarded material path");
        common->addUniform(new osg::Uniform("colorMode", 0.f));
        reject("wrong-typed color-mode uniform remains rejected");
        common->addUniform(new osg::Uniform("colorMode", 0));
        material->setColorMode(osg::Material::AMBIENT_AND_DIFFUSE);
        reject("inconsistent material color mode remains rejected");
        material->setColorMode(osg::Material::OFF);

        // Exercise the real inherited stack without changing the draw record.
        // The source uniform is deliberately modified after it was pushed.
        while (state->getStateSetStackSize() != 0) state->popStateSet();
        osg::ref_ptr<osg::StateSet> parent = new osg::StateSet;
        osg::ref_ptr<osg::StateSet> child = new osg::StateSet;
        parent->addUniform(new osg::Uniform("colorMode", 0), osg::StateAttribute::OVERRIDE);
        child->addUniform(new osg::Uniform("colorMode", 2));
        state->pushStateSet(parent); state->pushStateSet(child);
        const auto inheritedBefore = backend.packets.size();
        require(finite.emit(original) && backend.packets.size() == inheritedBefore + 1,
            "parent OVERRIDE keeps material colors despite an unprotected child");
        child->addUniform(child->getUniform("colorMode"), osg::StateAttribute::PROTECTED);
        require(finite.emit(original) && backend.packets.size() == inheritedBefore + 1,
            "protected child mode is resolved live and rejected");
        child->getUniform("colorMode")->set(0);
        require(finite.emit(original) && backend.packets.size() == inheritedBefore + 2,
            "live protected zero restores the verified material-color path");
        parent->getUniform("colorMode")->set(2);
        require(finite.emit(original) && backend.packets.size() == inheritedBefore + 3,
            "protected zero overrides a conflicting inherited nonzero mode");
        child->addUniform(child->getUniform("colorMode"), osg::StateAttribute::ON);
        require(finite.emit(original) && backend.packets.size() == inheritedBefore + 3,
            "removing protection restores the inherited rejection");
        const auto recovery = backend.packets.size();
        require(run().drawsEmitted == 1 && backend.packets.size() == recovery + 1,
            "full extraction recovers after all color-mode negative controls");
        const auto colorControl = backend.packets.back();
        for (unsigned mask = 0; mask <= Renderer::ColorWriteAll; ++mask)
        {
            common->setAttribute(new osg::ColorMask(mask & 1, mask & 2, mask & 4, mask & 8));
            require(run().drawsEmitted == 1 && backend.packets.back().colorWriteMask == mask,
                "all source RGBA write masks reach the native resource packet");
            const auto& packet = backend.packets.back();
            require(packet.depthTest == colorControl.depthTest && packet.depthWrite == colorControl.depthWrite
                    && packet.depthCompare == colorControl.depthCompare && packet.blendMode == colorControl.blendMode
                    && packet.alphaTest == colorControl.alphaTest && packet.alphaRef == colorControl.alphaRef
                    && packet.material.diffuse == colorControl.material.diffuse
                    && packet.modelView == colorControl.modelView && packet.projection == colorControl.projection,
                "channel masks do not alter depth, material alpha, blending or matrices");
        }
        osg::ref_ptr<osg::StateSet> colorParent = new osg::StateSet;
        colorParent->setAttribute(new osg::ColorMask(false, false, false, false), osg::StateAttribute::OVERRIDE);
        bin->setStateSet(colorParent);
        common->setAttribute(new osg::ColorMask(true, true, true, true));
        require(run().drawsEmitted == 1 && backend.packets.back().colorWriteMask == 0,
            "inherited color-mask override is preserved");
        common->setAttribute(new osg::ColorMask(true, false, true, false), osg::StateAttribute::PROTECTED);
        require(run().drawsEmitted == 1 && backend.packets.back().colorWriteMask == 5,
            "protected child color mask overrides parent");
        bin->setStateSet(nullptr);
        common->removeAttribute(osg::StateAttribute::COLORMASK);
        require(run().drawsEmitted == 1 && backend.packets.back().colorWriteMask == Renderer::ColorWriteAll,
            "ordinary color output recovers after a depth-only draw");
        std::cout << "WP1325_COLOR_MASK_PIPELINE_PASS masks=16 inheritance=1 depth_alpha_unchanged=1 restoration=1\n";
        std::cout << "WP1323_UNTEXTURED_COLOR_CONTRACT_PASS no_vertex_colors=1 live_uniform=1 override_protection=1\n";
        std::cout << "WP1322_UNTEXTURED_PIPELINE_PASS extraction=1 mapping=1 lowering=1 cache=1 negative_controls=1\n";
    }
}

int main()
{
    resourceRegressionMain();
    testCapturedPipeline();
}
