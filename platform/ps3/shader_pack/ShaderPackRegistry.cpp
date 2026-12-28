#include "ShaderPackRegistry.hpp"

#include <array>

#include <rsx/rsx_program.h>

extern "C"
{
    extern const std::uint8_t ui_textured_vpo[];
    extern const std::uint8_t ui_textured_vpo_end[];
    extern const std::uint8_t ui_textured_fpo[];
    extern const std::uint8_t ui_textured_fpo_end[];
    extern const std::uint8_t fullscreen_vpo[];
    extern const std::uint8_t fullscreen_vpo_end[];
    extern const std::uint8_t fullscreen_copy_fpo[];
    extern const std::uint8_t fullscreen_copy_fpo_end[];
    extern const std::uint8_t shadow_alpha_vpo[];
    extern const std::uint8_t shadow_alpha_vpo_end[];
    extern const std::uint8_t shadow_alpha_fpo[];
    extern const std::uint8_t shadow_alpha_fpo_end[];
    extern const std::uint8_t world_lit_vpo[];
    extern const std::uint8_t world_lit_vpo_end[];
    extern const std::uint8_t world_lit_fpo[];
    extern const std::uint8_t world_lit_fpo_end[];
    extern const std::uint8_t terrain_base_vpo[];
    extern const std::uint8_t terrain_base_vpo_end[];
    extern const std::uint8_t terrain_base_fpo[];
    extern const std::uint8_t terrain_base_fpo_end[];
    extern const std::uint8_t terrain_blend_vpo[];
    extern const std::uint8_t terrain_blend_vpo_end[];
    extern const std::uint8_t terrain_blend_fpo[];
    extern const std::uint8_t terrain_blend_fpo_end[];
    extern const std::uint8_t sky_vpo[];
    extern const std::uint8_t sky_vpo_end[];
    extern const std::uint8_t sky_fpo[];
    extern const std::uint8_t sky_fpo_end[];
    extern const std::uint8_t ripple_blobber_fpo[];
    extern const std::uint8_t ripple_blobber_fpo_end[];
    extern const std::uint8_t ripple_simulate_fpo[];
    extern const std::uint8_t ripple_simulate_fpo_end[];
}

namespace OpenMWPS3::ShaderPack
{
    namespace
    {
        constexpr std::size_t blobBytes(const std::uint8_t* begin, const std::uint8_t* end)
        {
            return static_cast<std::size_t>(end - begin);
        }

        const std::array<Program, 9> sPrograms = { {
            {
                Permutations[0].name.data(),
                Permutations[0].openmwPermutationSha256.data(),
                ui_textured_vpo,
                blobBytes(ui_textured_vpo, ui_textured_vpo_end),
                ui_textured_fpo,
                blobBytes(ui_textured_fpo, ui_textured_fpo_end),
            },
            {
                Permutations[1].name.data(),
                Permutations[1].openmwPermutationSha256.data(),
                fullscreen_vpo,
                blobBytes(fullscreen_vpo, fullscreen_vpo_end),
                fullscreen_copy_fpo,
                blobBytes(fullscreen_copy_fpo, fullscreen_copy_fpo_end),
            },
            {
                Permutations[2].name.data(),
                Permutations[2].openmwPermutationSha256.data(),
                shadow_alpha_vpo,
                blobBytes(shadow_alpha_vpo, shadow_alpha_vpo_end),
                shadow_alpha_fpo,
                blobBytes(shadow_alpha_fpo, shadow_alpha_fpo_end),
            },
            {
                Permutations[3].name.data(),
                Permutations[3].openmwPermutationSha256.data(),
                world_lit_vpo,
                blobBytes(world_lit_vpo, world_lit_vpo_end),
                world_lit_fpo,
                blobBytes(world_lit_fpo, world_lit_fpo_end),
            },
            {
                Permutations[4].name.data(),
                Permutations[4].openmwPermutationSha256.data(),
                terrain_base_vpo,
                blobBytes(terrain_base_vpo, terrain_base_vpo_end),
                terrain_base_fpo,
                blobBytes(terrain_base_fpo, terrain_base_fpo_end),
            },
            {
                Permutations[5].name.data(),
                Permutations[5].openmwPermutationSha256.data(),
                fullscreen_vpo,
                blobBytes(fullscreen_vpo, fullscreen_vpo_end),
                ripple_blobber_fpo,
                blobBytes(ripple_blobber_fpo, ripple_blobber_fpo_end),
            },
            {
                Permutations[6].name.data(),
                Permutations[6].openmwPermutationSha256.data(),
                fullscreen_vpo,
                blobBytes(fullscreen_vpo, fullscreen_vpo_end),
                ripple_simulate_fpo,
                blobBytes(ripple_simulate_fpo, ripple_simulate_fpo_end),
            },
            {
                Permutations[7].name.data(),
                Permutations[7].openmwPermutationSha256.data(),
                terrain_blend_vpo,
                blobBytes(terrain_blend_vpo, terrain_blend_vpo_end),
                terrain_blend_fpo,
                blobBytes(terrain_blend_fpo, terrain_blend_fpo_end),
            },
            {
                Permutations[8].name.data(),
                Permutations[8].openmwPermutationSha256.data(),
                sky_vpo,
                blobBytes(sky_vpo, sky_vpo_end),
                sky_fpo,
                blobBytes(sky_fpo, sky_fpo_end),
            },
        } };

        const std::array<std::pair<const std::uint8_t*, std::size_t>, 16> sArtifacts = { {
            { fullscreen_copy_fpo, blobBytes(fullscreen_copy_fpo, fullscreen_copy_fpo_end) },
            { ripple_blobber_fpo, blobBytes(ripple_blobber_fpo, ripple_blobber_fpo_end) },
            { ripple_simulate_fpo, blobBytes(ripple_simulate_fpo, ripple_simulate_fpo_end) },
            { shadow_alpha_fpo, blobBytes(shadow_alpha_fpo, shadow_alpha_fpo_end) },
            { sky_fpo, blobBytes(sky_fpo, sky_fpo_end) },
            { terrain_base_fpo, blobBytes(terrain_base_fpo, terrain_base_fpo_end) },
            { terrain_blend_fpo, blobBytes(terrain_blend_fpo, terrain_blend_fpo_end) },
            { ui_textured_fpo, blobBytes(ui_textured_fpo, ui_textured_fpo_end) },
            { world_lit_fpo, blobBytes(world_lit_fpo, world_lit_fpo_end) },
            { fullscreen_vpo, blobBytes(fullscreen_vpo, fullscreen_vpo_end) },
            { shadow_alpha_vpo, blobBytes(shadow_alpha_vpo, shadow_alpha_vpo_end) },
            { sky_vpo, blobBytes(sky_vpo, sky_vpo_end) },
            { terrain_base_vpo, blobBytes(terrain_base_vpo, terrain_base_vpo_end) },
            { terrain_blend_vpo, blobBytes(terrain_blend_vpo, terrain_blend_vpo_end) },
            { ui_textured_vpo, blobBytes(ui_textured_vpo, ui_textured_vpo_end) },
            { world_lit_vpo, blobBytes(world_lit_vpo, world_lit_vpo_end) },
        } };

        constexpr std::uint64_t FnvOffset = 14695981039346656037ULL;
        constexpr std::uint64_t FnvPrime = 1099511628211ULL;
        constexpr std::uint64_t ExpectedArtifactHash = 0x8e393eaa7869ecb7ULL;

        void hashBytes(std::uint64_t& value, const std::uint8_t* bytes, std::size_t count)
        {
            for (std::size_t index = 0; index < count; ++index)
            {
                value ^= bytes[index];
                value *= FnvPrime;
            }
        }

        bool validateVertex(const Program& program, ValidationResult& result)
        {
            const auto* vertex = reinterpret_cast<const rsxVertexProgram*>(program.vertexProgram);
            void* ucode = nullptr;
            std::uint32_t ucodeBytes = 0;
            rsxVertexProgramGetUCode(vertex, &ucode, &ucodeBytes);
            if (ucode == nullptr || ucodeBytes == 0 || program.vertexProgramBytes < ucodeBytes)
                return false;
            result.vertexUCodeBytes += ucodeBytes;
            result.vertexConstants += rsxVertexProgramGetNumConst(vertex);
            result.vertexAttributes += rsxVertexProgramGetNumAttrib(vertex);
            return rsxVertexProgramGetAttrib(vertex, "position") != nullptr;
        }

        bool validateFragment(const Program& program, ValidationResult& result)
        {
            const auto* fragment = reinterpret_cast<const rsxFragmentProgram*>(program.fragmentProgram);
            void* ucode = nullptr;
            std::uint32_t ucodeBytes = 0;
            rsxFragmentProgramGetUCode(fragment, &ucode, &ucodeBytes);
            if (ucode == nullptr || ucodeBytes == 0 || program.fragmentProgramBytes < ucodeBytes)
                return false;
            result.fragmentUCodeBytes += ucodeBytes;
            result.fragmentConstants += rsxFragmentProgramGetNumConst(fragment);
            result.fragmentSamplers += rsxFragmentProgramGetNumAttrib(fragment);
            return rsxFragmentProgramGetNumAttrib(fragment) != 0;
        }
    }

    const Program* findProgram(std::string_view openmwPermutationSha256)
    {
        for (const Program& program : sPrograms)
        {
            if (openmwPermutationSha256 == program.openmwPermutationSha256)
                return &program;
        }
        return nullptr;
    }

    bool validateEmbeddedPack(ValidationResult& result)
    {
        result = {};
        result.programs = sPrograms.size();
        result.artifacts = sArtifacts.size();
        result.fnv1a64 = FnvOffset;
        bool valid = true;
        for (const auto& [bytes, count] : sArtifacts)
        {
            result.embeddedBytes += count;
            hashBytes(result.fnv1a64, bytes, count);
        }
        for (const Program& program : sPrograms)
        {
            valid = validateVertex(program, result) && valid;
            valid = validateFragment(program, result) && valid;
            valid = findProgram(program.openmwPermutationSha256) == &program && valid;
        }
        result.unknownPermutationRejected
            = findProgram("ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff") == nullptr;
        result.passed = valid && result.unknownPermutationRejected
            && result.programs == 9 && result.artifacts == 16
            && result.embeddedBytes == 27744
            && result.fnv1a64 == ExpectedArtifactHash
            && result.vertexUCodeBytes == 5664
            && result.fragmentUCodeBytes == 8912
            && result.vertexConstants == 230
            && result.fragmentConstants == 38
            && result.vertexAttributes == 24
            && result.fragmentSamplers == 42;
        return result.passed;
    }
}
