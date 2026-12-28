#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>

#include <osg/Program>

#include "../../common/hash/Sha256.hpp"
#include "../shader_pack/ShaderPermutationCatalog.hpp"

namespace osg
{
    class Shader;
    class State;
}

namespace OpenMWPS3::OSG
{
    enum class ShaderSourceMode : std::uint8_t
    {
        OsgGenerated,
        CapturedCompatibility,
    };

    enum class ProgramMapStatus : std::uint8_t
    {
        Mapped,
        NullProgram,
        NoShaders,
        TooManyShaders,
        NullShader,
        EmptySource,
        DynamicDisplayVariable,
        UnsupportedStage,
        UnknownPermutation,
        CacheFull,
        IncompatibleDraw,
    };

    struct ProgramMapping
    {
        ProgramMapStatus status = ProgramMapStatus::NullProgram;
        const ShaderPack::Permutation* permutation = nullptr;
        Hash::Sha256Hex openmwPermutationSha256 {};
        std::uint32_t attachedShaders = 0;
        bool cacheHit = false;
    };

    struct ProgramCacheStats
    {
        std::uint32_t entries = 0;
        std::uint64_t lookups = 0;
        std::uint64_t hits = 0;
        std::uint64_t misses = 0;
        std::uint64_t rejected = 0;
        std::uint64_t lookupSlots = 0;
        std::uint32_t lookupMaximumSpan = 0;
        std::uint64_t frontLookups = 0;
        std::uint64_t frontHits = 0;
    };

    class ProgramPermutationCache
    {
    public:
        static constexpr std::size_t MaxEntries = 256;
        static constexpr std::size_t MaxAttachedShaders = 8;
        static constexpr std::size_t FrontSlots = 512;

        explicit ProgramPermutationCache(
            ShaderSourceMode sourceMode = ShaderSourceMode::OsgGenerated)
            : mSourceMode(sourceMode)
        {
        }

        [[nodiscard]] ProgramMapping resolve(const osg::Program* program, osg::State& state);

        // OSG exposes no public shader-source generation counter. The live
        // OpenMW hot-reload/global-define seams must call clear() after they
        // mutate an existing osg::Shader in place.
        void clear();

        [[nodiscard]] const ProgramCacheStats& stats() const { return mStats; }

    private:
        struct Entry
        {
            bool occupied = false;
            osg::ref_ptr<const osg::Program> program;
            bool vertexAttributeAliasing = false;
            bool modelViewProjectionUniforms = false;
            std::uint32_t shaderCount = 0;
            std::array<const osg::Shader*, MaxAttachedShaders> shaders {};
            std::array<const char*, MaxAttachedShaders> sourceData {};
            std::array<std::size_t, MaxAttachedShaders> sourceBytes {};
            std::array<std::string, MaxAttachedShaders> defineStrings {};
            ProgramMapping mapping {};
        };

        [[nodiscard]] bool sameSignature(
            Entry& entry, const osg::Program& program, osg::State& state) const;

        ShaderSourceMode mSourceMode;
        std::array<Entry, MaxEntries> mEntries {};
        // Direct-mapped resident index + 1. Pointer collisions and stale
        // signatures fall through to the authoritative occupied-prefix scan.
        std::array<std::uint16_t, FrontSlots> mFront {};
        ProgramCacheStats mStats {};
    };
}
