// Reuse the native packet recorder and geometry fixture; dead sections from
// the older regression main are not linked into this focused probe.
#define main unusedResourceRegressionMain
#include "test_osg_resource_lowering.cpp"
#undef main
#include "OpaquePreviewShaderFixture.hpp"
#include "platform/ps3/renderer/WorldFragmentState.hpp"
#include <osg/State>
#include <string_view>

int main()
{
    using namespace OpenMWPS3;
    GeometryFixture fixture;
    osg::ref_ptr<osg::Image> image = new osg::Image;
    image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
    std::fill_n(image->data(), 16, 127);
    auto texture = makeTextureDraw(image);
    fixture.draw.baseTexture = texture.baseTexture;
    fixture.draw.textureIdentity = texture.textureIdentity;
    fixture.draw.alphaTest = true;
    fixture.draw.alphaRef = .4f;
    fixture.draw.blendMode = Renderer::NativeBlendMode::PreviewAlpha;
    osg::ref_ptr<osg::Program> program = new osg::Program;
    for (const auto& source : WP1368::Shaders)
        program->addShader(new osg::Shader(source.type, source.text));
    fixture.draw.program = program;
    osg::ref_ptr<osg::State> state = new osg::State;
    auto cache = std::make_unique<OSG::ProgramPermutationCache>(OSG::ShaderSourceMode::CapturedCompatibility);
    RecordingBackend backend;
    auto resources = std::make_unique<OSG::OsgNativeResourceSink>(backend,
        OSG::NativeResourceBudget{1024U * 1024U, 1024U * 1024U});
    OSG::FiniteShaderDrawSink finite(*state, *cache, *resources);
    require(finite.emit(fixture.draw) && backend.packets.size() == 1,
        "ordinary captured world program reaches native packet");
    require(std::string_view(finite.lastProgramMapping().openmwPermutationSha256.data()) == WP1368::WorldSha,
        "ordinary program has its certified identity");
    const auto ordinary = backend.packets.back();
    require(ordinary.alphaTest && ordinary.alphaRef == .4f
        && ordinary.blendMode == Renderer::NativeBlendMode::PreviewAlpha,
        "original alpha test and preview blending preserved");
#if WP1368_CANDIDATE
    require(!ordinary.forceOpaque, "ordinary output alpha is unchanged");
#endif
    osg::ref_ptr<osg::StateSet> defines = new osg::StateSet;
    defines->setDefine("FORCE_OPAQUE", "1");
    state->pushStateSet(defines);
    require(finite.emit(fixture.draw), "finite mapping completes with inherited define");
    require(std::string_view(finite.lastProgramMapping().openmwPermutationSha256.data()) == WP1368::OpaqueSha,
        "actual OSG state reconstructs the closed preview identity");
#if WP1368_CANDIDATE
    require(backend.packets.size() == 2 && backend.packets.back().forceOpaque,
        "only reviewed preview identity propagates forced alpha into native packet");
    const auto opaque = backend.packets.back();
    require(opaque.alphaTest == ordinary.alphaTest && opaque.alphaRef == ordinary.alphaRef
        && opaque.blendMode == ordinary.blendMode && opaque.material.diffuse == ordinary.material.diffuse,
        "forced output alpha preserves prior alpha test, blending and material");
    require(Renderer::worldFragmentKey(opaque) != Renderer::worldFragmentKey(ordinary),
        "ordinary and opaque fragment cache entries cannot alias");
    auto forged = fixture.draw;
    forged.forceOpaque = true;
    require(finite.emit(forged) && backend.packets.size() == 2
        && finite.lastProgramMapping().status == OSG::ProgramMapStatus::IncompatibleDraw,
        "upstream caller cannot forge trusted forced-alpha flag");
    require(resources->emit(forged, *ShaderPack::findPermutation(ShaderPack::ProgramId::TerrainBase))
        && backend.packets.size() == 2, "forced alpha is rejected for another native program");
#else
    require(backend.packets.size() == 1
        && finite.lastProgramMapping().status == OSG::ProgramMapStatus::UnknownPermutation,
        "old implementation reproduces the observed preview rejection");
#endif
    const auto before = backend.packets.size();
    state->popStateSet();
    require(finite.emit(fixture.draw) && backend.packets.size() == before + 1,
        "same OSG program returns to ordinary state after preview define removal");
#if WP1368_CANDIDATE
    require(!backend.packets.back().forceOpaque
        && Renderer::worldFragmentKey(backend.packets.back()) == Renderer::worldFragmentKey(ordinary),
        "ordinary alpha and cache identity restore after preview");
#endif
    state->pushStateSet(defines);
    const auto accepted = backend.packets.size();
    for (unsigned stage = 0; stage < WP1368::Shaders.size(); ++stage)
    {
        for (unsigned index = 0; index < WP1368::Shaders.size(); ++index)
            program->getShader(index)->setShaderSource(WP1368::Shaders[index].text);
        program->getShader(stage)->setShaderSource(std::string(WP1368::Shaders[stage].text) + "\n// unreviewed\n");
        cache->clear();
        require(finite.emit(fixture.draw) && backend.packets.size() == accepted
            && finite.lastProgramMapping().status == OSG::ProgramMapStatus::UnknownPermutation,
            "unreviewed changes in all four stages remain rejected");
    }
    require(backend.geometryUploads == 1 && backend.textureUploads == 1,
        "shader switching retains geometry and texture residency");
    state->popStateSet();
    releaseTextureDraw(texture);
    std::printf("WP1368_OPAQUE_PIPELINE_PASS candidate=%d exact_state=1 alpha_test=1 ordinary_return=1\n", WP1368_CANDIDATE);
}
