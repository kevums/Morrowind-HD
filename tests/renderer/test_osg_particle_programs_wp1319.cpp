#include "OsgProgramPermutation.hpp"
#include "ParticleShaderFixture.hpp"

#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>

#include <osg/Program>
#include <osg/Shader>
#include <osg/State>

namespace
{
    void require(bool condition, const char* message)
    {
        if (!condition)
        {
            std::fprintf(stderr, "FAIL: %s\n", message);
            std::exit(1);
        }
    }
}

int main(int argc, char** argv)
{
    using namespace OpenMWPS3;
    const bool originalControl = argc == 2 && std::string_view(argv[1]) == "--expect-unmapped-fire";
    require(argc == 1 || originalControl, "recognized control mode");
    osg::ref_ptr<osg::State> state = new osg::State;
    OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
    for (const auto& fixture : WP1319::Programs)
    {
        osg::ref_ptr<osg::Program> program = new osg::Program;
        for (const auto& source : fixture.shaders)
            program->addShader(new osg::Shader(source.type, source.text));
        const bool fire = std::string_view(fixture.name) == "fire";
        const auto mapped = cache.resolve(program, *state);
        require(mapped.attachedShaders == 4 && std::string_view(mapped.openmwPermutationSha256.data()) == fixture.sha,
            "full live source reconstruction retains the native four-stage identity");
        if (fire && originalControl)
            require(mapped.status == OSG::ProgramMapStatus::UnknownPermutation && mapped.permutation == nullptr,
                "unchanged catalog reproduces the live fire mapping rejection");
        else
            require(mapped.status == OSG::ProgramMapStatus::Mapped && mapped.permutation != nullptr
                    && mapped.permutation->id == ShaderPack::ProgramId::WorldLit,
                "reviewed live particle source selects the native WorldLit program");
        const auto repeated = cache.resolve(program, *state);
        require(repeated.cacheHit && repeated.status == mapped.status, "cached mapping preserves the result");
        // Even an otherwise equivalent unreviewed source is not admitted by
        // the finite catalog; preserve the unknown-permutation guard.
        program->getShader(1)->setShaderSource(std::string(fixture.shaders[1].text) + "\n// unreviewed\n");
        cache.clear();
        require(cache.resolve(program, *state).status == OSG::ProgramMapStatus::UnknownPermutation,
            "unreviewed source mutations remain rejected");
    }
    std::puts(originalControl ? "WP1319_ORIGINAL_PARTICLE_PROGRAM_CONTROL_PASS" : "WP1319_PARTICLE_PROGRAM_MAPPING_PASS");
}
