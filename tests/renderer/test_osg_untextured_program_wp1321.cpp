#include "OsgProgramPermutation.hpp"
#include "UntexturedShaderFixture.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>
#include <osg/State>

namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition) { std::fprintf(stderr, "FAIL: %s\n", message); std::exit(1); }
    }
}

int main(int argc, char** argv)
{
    using namespace OpenMWPS3;
    require(argc == 2, "expected mapping argument");
    const std::string_view expectation(argv[1]);
    require(expectation == "unknown" || expectation == "world-lit", "recognized mapping expectation");
    osg::ref_ptr<osg::State> state = new osg::State;
    osg::ref_ptr<osg::Program> program = new osg::Program;
    for (const auto& source : WP1321::Shaders)
        program->addShader(new osg::Shader(source.type, source.text));
    OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
    const auto mapped = cache.resolve(program, *state);
    require(mapped.attachedShaders == WP1321::Shaders.size()
        && std::string_view(mapped.openmwPermutationSha256.data()) == WP1321::ExpectedSha,
        "actual OSG mapper reproduces the complete captured shader program identity");
    if (expectation == "unknown")
        require(mapped.status == OSG::ProgramMapStatus::UnknownPermutation && mapped.permutation == nullptr,
            "captured shader remains outside the current finite catalog");
    else
        require(mapped.status == OSG::ProgramMapStatus::Mapped && mapped.permutation != nullptr
            && mapped.permutation->id == ShaderPack::ProgramId::WorldLit, "captured shader maps to WorldLit");
    const auto repeated = cache.resolve(program, *state);
    require(repeated.cacheHit && repeated.status == mapped.status, "cached mapping retains the result");
    program->getShader(0)->setShaderSource(std::string(WP1321::Shaders[0].text) + "\n// unreviewed variant\n");
    cache.clear();
    require(cache.resolve(program, *state).status == OSG::ProgramMapStatus::UnknownPermutation,
        "unreviewed source remains rejected");
    std::printf("WP1321_HOST_PROGRAM_IDENTITY_PASS mapping=%s sha256=%s\n", argv[1], WP1321::ExpectedSha);
}
