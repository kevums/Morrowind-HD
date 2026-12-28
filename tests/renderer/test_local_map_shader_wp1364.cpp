#include "platform/ps3/osg/OsgProgramPermutation.hpp"
#include "LocalMapShaderFixture.hpp"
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
    require(argc == 2, "expected control or candidate");
    const bool candidate = std::string_view(argv[1]) == "candidate";
    require(candidate || std::string_view(argv[1]) == "control", "recognized expectation");
    osg::ref_ptr<osg::State> state = new osg::State;
    osg::ref_ptr<osg::Program> program = new osg::Program;
    for (const auto& source : WP1364::Shaders)
        program->addShader(new osg::Shader(source.type, source.text));
    OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
    auto mapping = cache.resolve(program, *state);
    require(std::string_view(mapping.openmwPermutationSha256.data()) == WP1364::MapSha,
        "actual OSG mapper reproduces closed runtime identity");
    require(candidate ? (mapping.status == OSG::ProgramMapStatus::Mapped && mapping.permutation
            && mapping.permutation->id == ShaderPack::ProgramId::TerrainBase)
        : (mapping.status == OSG::ProgramMapStatus::UnknownPermutation && !mapping.permutation),
        "only the candidate admits the exact map variant");
    require(cache.resolve(program, *state).cacheHit, "map result caches");
    // The only source difference is an unused normal attachment output.
    program->getShader(1)->setShaderSource(WP1364::ReferenceFragment);
    cache.clear();
    mapping = cache.resolve(program, *state);
    require(std::string_view(mapping.openmwPermutationSha256.data()) == WP1364::ReferenceSha
        && mapping.status == OSG::ProgramMapStatus::Mapped && mapping.permutation
        && mapping.permutation->id == ShaderPack::ProgramId::TerrainBase,
        "reconstructed certified reference still maps exactly");
    for (unsigned index = 0; index < WP1364::Shaders.size(); ++index)
    {
        for (unsigned j = 0; j < WP1364::Shaders.size(); ++j)
            program->getShader(j)->setShaderSource(WP1364::Shaders[j].text);
        program->getShader(index)->setShaderSource(std::string(WP1364::Shaders[index].text) + "\n// unreviewed\n");
        cache.clear();
        require(cache.resolve(program, *state).status == OSG::ProgramMapStatus::UnknownPermutation,
            "unreviewed mutation in every stage remains rejected");
    }
    std::printf("WP1364_MAP_SHADER_PASS mode=%s exact_identity=1 reference=1 unknown_rejected=1\n", argv[1]);
}
