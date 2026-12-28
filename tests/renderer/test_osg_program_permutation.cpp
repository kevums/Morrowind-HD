#include "OsgProgramPermutation.hpp"
#include "OsgFiniteShaderSink.hpp"
#include "ShaderCorpusFixture.hpp"

#include <cstdlib>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

#include <osg/Program>
#include <osg/Shader>
#include <osg/State>

namespace
{
    class RecordingDownstream final : public OpenMWPS3::OSG::FiniteShaderDownstream
    {
    public:
        bool emit(const OpenMWPS3::OSG::ResolvedDraw&, const OpenMWPS3::ShaderPack::Permutation& permutation) override
        {
            ++mapped;
            lastId = permutation.id;
            return accept;
        }

        void reject(const OpenMWPS3::OSG::Rejection&) override { ++bridgeRejected; }

        void rejectProgram(
            const OpenMWPS3::OSG::ResolvedDraw&, const OpenMWPS3::OSG::ProgramMapping& mapping) override
        {
            ++programRejected;
            lastStatus = mapping.status;
        }

        bool accept = true;
        std::uint32_t mapped = 0;
        std::uint32_t bridgeRejected = 0;
        std::uint32_t programRejected = 0;
        OpenMWPS3::ShaderPack::ProgramId lastId = OpenMWPS3::ShaderPack::ProgramId::Unknown;
        OpenMWPS3::OSG::ProgramMapStatus lastStatus = OpenMWPS3::OSG::ProgramMapStatus::Mapped;
    };

    void require(bool condition, const char* message)
    {
        if (!condition)
        {
            std::cerr << "requirement failed: " << message << '\n';
            std::exit(1);
        }
    }

    void testSha256Vectors()
    {
        using OpenMWPS3::Hash::sha256LowerHex;
        require(std::string_view(sha256LowerHex("").data(), 64)
                == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "SHA-256 empty-string vector");
        require(std::string_view(sha256LowerHex("abc").data(), 64)
                == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            "SHA-256 abc vector");
        require(std::string_view(sha256LowerHex(
                    "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")
                                     .data(),
                    64)
                == "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
            "SHA-256 multi-block vector");
    }

    void testPinnedCorpusMappings()
    {
        using namespace OpenMWPS3;
        OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
        osg::ref_ptr<osg::State> state = new osg::State;
        std::vector<osg::ref_ptr<osg::Program>> retainedPrograms;
        std::vector<std::vector<osg::ref_ptr<osg::Shader>>> retainedProgramShaders;
        for (const TestFixture::Program& fixture : TestFixture::Programs)
        {
            osg::ref_ptr<osg::Program> program = new osg::Program;
            std::vector<osg::ref_ptr<osg::Shader>> retainedShaders;
            for (std::uint32_t index = 0; index < fixture.shaderCount; ++index)
            {
                const TestFixture::ShaderSource& source = TestFixture::Shaders[fixture.shaders[index]];
                retainedShaders.emplace_back(new osg::Shader(source.type,
                    std::string(reinterpret_cast<const char*>(source.bytes), source.size)));
                require(program->addShader(retainedShaders.back()), "attach corpus shader");
            }

            const OSG::ProgramMapping first = cache.resolve(program, *state);
            if (first.status != OSG::ProgramMapStatus::Mapped)
                std::cerr << "unmapped corpus permutation expected=" << fixture.sha256
                          << " actual="
                          << std::string_view(first.openmwPermutationSha256.data(), 64)
                          << " shaders=" << fixture.shaderCount
                          << '\n';
            require(first.status == OSG::ProgramMapStatus::Mapped, "corpus permutation mapped");
            require(first.permutation != nullptr && first.permutation->id == fixture.id,
                "corpus permutation selected expected finite-pack program");
            require(std::string_view(first.openmwPermutationSha256.data(), 64) == fixture.sha256,
                "computed permutation SHA equals desktop trace");
            require(!first.cacheHit, "first mapping is a cache miss");

            const OSG::ProgramMapping second = cache.resolve(program, *state);
            require(second.status == OSG::ProgramMapStatus::Mapped && second.cacheHit,
                "second mapping is a successful cache hit");
            retainedPrograms.push_back(program);
            retainedProgramShaders.push_back(std::move(retainedShaders));
        }
        require(cache.stats().entries == TestFixture::Programs.size(), "one cache entry per corpus program");
        require(cache.stats().hits == TestFixture::Programs.size(), "one cache hit per corpus program");
        require(cache.stats().misses == TestFixture::Programs.size(), "one cache miss per corpus program");
        require(cache.stats().frontLookups == TestFixture::Programs.size() * 2,
            "every valid corpus lookup probes the bounded front index");
        require(cache.stats().frontHits == TestFixture::Programs.size(),
            "every repeated corpus lookup takes a strongly validated direct hit");
        const std::uint64_t slotsBefore = cache.stats().lookupSlots;
        const std::uint64_t frontHitsBefore = cache.stats().frontHits;
        require(cache.resolve(retainedPrograms.back(), *state).cacheHit,
            "deepest resident corpus program remains cached");
        require(cache.stats().lookupSlots - slotsBefore == 1
                && cache.stats().frontHits - frontHitsBefore == 1,
            "deepest resident program hit examines exactly one direct-map slot");
    }

    void testFailClosedInputsAndInvalidation()
    {
        using namespace OpenMWPS3;
        OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
        osg::ref_ptr<osg::State> state = new osg::State;
        require(cache.resolve(nullptr, *state).status == OSG::ProgramMapStatus::NullProgram,
            "null program rejected");

        osg::ref_ptr<osg::Program> empty = new osg::Program;
        require(cache.resolve(empty, *state).status == OSG::ProgramMapStatus::NoShaders,
            "empty program rejected");

        osg::ref_ptr<osg::Program> dynamic = new osg::Program;
        dynamic->addShader(new osg::Shader(osg::Shader::VERTEX, "void main(){float x=$DISPLAY_WIDTH;}"));
        require(cache.resolve(dynamic, *state).status == OSG::ProgramMapStatus::DynamicDisplayVariable,
            "display-variable source rejected");

        osg::ref_ptr<osg::Program> unknown = new osg::Program;
        unknown->addShader(new osg::Shader(osg::Shader::VERTEX, "void main(){}"));
        const OSG::ProgramMapping first = cache.resolve(unknown, *state);
        require(first.status == OSG::ProgramMapStatus::UnknownPermutation && !first.cacheHit,
            "unknown permutation rejected on first lookup");
        require(cache.resolve(unknown, *state).cacheHit, "unknown permutation rejection cached");

        cache.clear();
        require(cache.stats().entries == 0, "explicit hot-reload invalidation clears entries");
        const std::uint64_t frontHitsBefore = cache.stats().frontHits;
        require(!cache.resolve(unknown, *state).cacheHit, "lookup after invalidation recomputes mapping");
        require(cache.stats().frontHits == frontHitsBefore,
            "explicit invalidation clears the direct-map accelerator");
    }

    void testReviewedRuntimeAlias()
    {
        using namespace OpenMWPS3;
        const ShaderPack::Permutation* alias = ShaderPack::findPermutation(
            "cbb2c6f1be598104d0e226281e52c3c8455d8b39287d20eb53d8d5809988b761");
        require(alias != nullptr && alias->id == ShaderPack::ProgramId::WorldLit,
            "reviewed reverse-Z-off runtime hash selects world_lit");
        const ShaderPack::Permutation* noShadowAlias = ShaderPack::findPermutation(
            "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2");
        require(noShadowAlias != nullptr
                && noShadowAlias->id == ShaderPack::ProgramId::WorldLit,
            "reviewed no-shadow reverse-Z-off runtime hash selects world_lit");
        const ShaderPack::Permutation* terrainBase = ShaderPack::findPermutation(
            "0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180");
        require(terrainBase != nullptr
                && terrainBase->id == ShaderPack::ProgramId::TerrainBase,
            "reviewed WP968 terrain-base runtime hash selects its dedicated program");
        const ShaderPack::Permutation* terrainBlend = ShaderPack::findPermutation(
            "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8");
        require(terrainBlend != nullptr
                && terrainBlend->id == ShaderPack::ProgramId::TerrainBlend,
            "reviewed WP970 terrain-blend runtime hash selects its dedicated program");
        const ShaderPack::Permutation* terrainBlendWriteNormals
            = ShaderPack::findPermutation(
                "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7");
        require(terrainBlendWriteNormals != nullptr
                && terrainBlendWriteNormals->id
                    == ShaderPack::ProgramId::TerrainBlend,
            "reviewed WP975 writeNormals terrain hash selects terrain_blend");
        const ShaderPack::Permutation* sky = ShaderPack::findPermutation(
            "3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a");
        require(sky != nullptr && sky->id == ShaderPack::ProgramId::Sky,
            "reviewed WP999 atmosphere/cloud runtime hash selects sky");
        require(ShaderPack::findPermutation(
                    "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff")
                == nullptr,
            "unreviewed runtime hash remains fail-closed");
    }

    void testFiniteShaderSinkBoundary()
    {
        using namespace OpenMWPS3;
        osg::ref_ptr<osg::State> state = new osg::State;
        OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
        RecordingDownstream downstream;
        OSG::FiniteShaderDrawSink sink(*state, cache, downstream);

        const TestFixture::Program& fixture = TestFixture::Programs[3];
        require(fixture.id == ShaderPack::ProgramId::WorldLit, "fixture order retains world-lit entry");
        osg::ref_ptr<osg::Program> worldProgram = new osg::Program;
        std::vector<osg::ref_ptr<osg::Shader>> retainedShaders;
        for (std::uint32_t index = 0; index < fixture.shaderCount; ++index)
        {
            const TestFixture::ShaderSource& source = TestFixture::Shaders[fixture.shaders[index]];
            retainedShaders.emplace_back(new osg::Shader(source.type,
                std::string(reinterpret_cast<const char*>(source.bytes), source.size)));
            worldProgram->addShader(retainedShaders.back());
        }

        OSG::ResolvedDraw draw;
        draw.program = worldProgram;
        osg::ref_ptr<osg::Vec2Array> texCoords = new osg::Vec2Array;
        draw.texCoords = texCoords;
        require(sink.emit(draw), "mapped draw accepted by downstream");
        require(downstream.mapped == 1 && downstream.lastId == ShaderPack::ProgramId::WorldLit,
            "mapped draw reaches downstream with finite program id");

        osg::ref_ptr<osg::Program> unknown = new osg::Program;
        unknown->addShader(new osg::Shader(osg::Shader::VERTEX, "void main(){}"));
        draw.program = unknown;
        require(sink.emit(draw), "unknown program is skipped without aborting sibling draws");
        require(downstream.mapped == 1 && downstream.programRejected == 1
                && downstream.lastStatus == OSG::ProgramMapStatus::UnknownPermutation,
            "unknown program never reaches downstream emit");
        require(sink.stats().drawsVisited == 2 && sink.stats().drawsMapped == 1
                && sink.stats().drawsSkipped == 1,
            "finite shader sink accounts mapped and skipped draws");

        downstream.accept = false;
        draw.program = worldProgram;
        require(!sink.emit(draw), "downstream refusal aborts extraction");
        require(sink.stats().downstreamRejected == 1, "downstream refusal accounted");
    }

    void benchmarkCachedWorldMapping()
    {
        using namespace OpenMWPS3;
        const TestFixture::Program& fixture = TestFixture::Programs[3];
        osg::ref_ptr<osg::State> state = new osg::State;
        osg::ref_ptr<osg::Program> program = new osg::Program;
        std::vector<osg::ref_ptr<osg::Shader>> retainedShaders;
        for (std::uint32_t index = 0; index < fixture.shaderCount; ++index)
        {
            const TestFixture::ShaderSource& source = TestFixture::Shaders[fixture.shaders[index]];
            retainedShaders.emplace_back(new osg::Shader(source.type,
                std::string(reinterpret_cast<const char*>(source.bytes), source.size)));
            program->addShader(retainedShaders.back());
        }

        OSG::ProgramPermutationCache cache(OSG::ShaderSourceMode::CapturedCompatibility);
        require(cache.resolve(program, *state).status == OSG::ProgramMapStatus::Mapped,
            "world benchmark warmup mapping");
        constexpr std::uint32_t Iterations = 262144;
        std::uint64_t checksum = 0;
        const auto begin = std::chrono::steady_clock::now();
        for (std::uint32_t iteration = 0; iteration < Iterations; ++iteration)
        {
            const OSG::ProgramMapping mapping = cache.resolve(program, *state);
            checksum += static_cast<std::uint8_t>(mapping.permutation->id) + mapping.attachedShaders;
        }
        const auto end = std::chrono::steady_clock::now();
        const auto elapsedNs = std::chrono::duration_cast<std::chrono::nanoseconds>(end - begin).count();
        require(checksum != 0 && cache.stats().hits == Iterations, "cached benchmark stayed on hit path");
        require(cache.stats().frontHits == Iterations
                && cache.stats().lookupSlots == Iterations + 1,
            "cached benchmark uses one strongly validated slot per hot lookup");
        std::cout << "OPENMW_PS3_OSG_PROGRAM_CACHE_BENCH iterations=" << Iterations
                  << " attached_shaders=" << fixture.shaderCount << " elapsed_ns=" << elapsedNs
                  << " per_lookup_ns=" << std::fixed << std::setprecision(3)
                  << static_cast<double>(elapsedNs) / Iterations << " checksum=" << checksum << '\n';
    }
}

int main()
{
    testSha256Vectors();
    testPinnedCorpusMappings();
    testFailClosedInputsAndInvalidation();
    testReviewedRuntimeAlias();
    testFiniteShaderSinkBoundary();
    benchmarkCachedWorldMapping();
    std::cout << "osg_program_permutation_test passed\n";
    return 0;
}
