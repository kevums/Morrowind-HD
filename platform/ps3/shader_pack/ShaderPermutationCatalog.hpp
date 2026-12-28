#pragma once

#include <array>
#include <cstdint>
#include <string_view>

namespace OpenMWPS3::ShaderPack
{
    enum class ProgramId : std::uint8_t
    {
        UiTextured,
        FullscreenCopy,
        ShadowAlpha,
        WorldLit,
        TerrainBase,
        RippleBlobber,
        RippleSimulate,
        TerrainBlend,
        Sky,
        Unknown = 0xffU,
    };

    struct Permutation
    {
        ProgramId id;
        std::string_view name;
        std::string_view openmwPermutationSha256;
    };

    struct PermutationAlias
    {
        ProgramId id;
        std::string_view name;
        std::string_view openmwPermutationSha256;
    };

    inline constexpr std::array<Permutation, 9> Permutations = { {
        { ProgramId::UiTextured, "ui_textured",
            "63c115e4acca19179707ba74365b5e6527a36de690b85bf7660436da05f8ac3c" },
        { ProgramId::FullscreenCopy, "fullscreen_copy",
            "302333add533522554cef131bc88290f7f8a212b699748fb520563162ab3d783" },
        { ProgramId::ShadowAlpha, "shadow_alpha",
            "98760b9b321a7e24464e7ca23f0a236a55358a5dbfa55adec3c5d35252972a4e" },
        { ProgramId::WorldLit, "world_lit",
            "54d78f7d2f94ef9463448ef53e954a06b51c2684552aa15188997cb0d8890f9f" },
        // WP-968 captured this exact OpenMW compatibility permutation from
        // the opaque/diffuse-only terrain base pass.  Blend-map, normal-map,
        // specular-map, parallax, shadow, radial-fog, and exponential-fog
        // paths are all disabled; terrain blend layers remain fail-closed.
        { ProgramId::TerrainBase, "terrain_base",
            "0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180" },
        { ProgramId::RippleBlobber, "ripple_blobber",
            "2aa0197fc8a0d5ed2e36a3dd38f437e30e39ab1a63102320258107bcf76830b5" },
        { ProgramId::RippleSimulate, "ripple_simulate",
            "f4f0be45175cc483f3b8e780e39dad9704cdf3d3d10cfaae95522a8f788f5cb2" },
        // WP-970 lowers only the first captured terrain blend layer. It has
        // diffuse texture unit 0, blend-map unit 1, SRC_ALPHA/ONE blending,
        // depth EQUAL, and no normal/specular/shadow texture inputs.
        { ProgramId::TerrainBlend, "terrain_blend",
            "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8" },
        // WP-999 captured this exact compatibility sky permutation from the
        // exterior atmosphere and cloud passes. WP-1000 lowers only PASS 0
        // (atmosphere) and PASS 2 (clouds); all other sky passes fail closed.
        { ProgramId::Sky, "sky",
            "3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a" },
    } };

    // WP-785 captured this live PSL1GHT object program from the legal
    // triangle-cell fixture. Its four final GLSL stages differ from the
    // certified shadowed world_lit corpus only in five reverse-Z helper
    // branches (#if 1 -> #if 0); the active material/lighting path is exact.
    inline constexpr std::string_view UntexturedWorldLitSha256
        = "bb3a6146118341ad331946d657b8ade3224881c42371f3af3c4ad63311e37c29";

    inline constexpr std::array<PermutationAlias, 5> PermutationAliases = { {
        { ProgramId::WorldLit, "world_lit_reverse_z_off",
            "cbb2c6f1be598104d0e226281e52c3c8455d8b39287d20eb53d8d5809988b761" },
        // WP-805 captured this permutation from an owned Morrowind interior.
        // Its four final stages differ from world_lit_reverse_z_off only by
        // SHADOWS=0 and the generated removal of cascade-only declarations
        // and bodies. The material, texture, lighting, fog, and alpha paths
        // are exact, and the native packet represents this with zero shadow
        // bindings.
        { ProgramId::WorldLit, "world_lit_shadows_off_reverse_z_off",
            "99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2" },
        // WP-1318 reproduced all four live particle shader stages. The only
        // difference from the preceding alias enables ADDITIVE_BLENDING:
        // RGB fades toward black under linear fog. WP-1319 represents that
        // with a distinct WorldLit fragment-cache entry for additive packets.
        // Radial/exponential fog and sky blending are disabled in this hash.
        { ProgramId::WorldLit, "world_lit_additive_shadows_off_reverse_z_off",
            "f12d9124144400869208e8e94f51552e2220f873221b8a94da9eab1575e571dd" },
        // WP1321 captured exactly four changes disabling diffuse UV/sampling.
        // The finite sink requires the constant-white input contract before
        // forwarding this alias to the unchanged material/lighting/fog shader.
        { ProgramId::WorldLit, "world_lit_untextured_shadows_off_reverse_z_off",
            UntexturedWorldLitSha256 },
        // WP-974 proves this writeNormals=1 terrain variant has the same
        // diffuse/blend inputs, color path, material, raster state, and
        // texture matrices as the WP-970 TerrainBlend program. The only GLSL
        // difference publishes viewNormal to gl_FragData[1], but the native
        // PS3 path exposes no normal MRT and consumes only gl_FragData[0].
        { ProgramId::TerrainBlend, "terrain_blend_write_normals",
            "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7" },
    } };

    [[nodiscard]] constexpr const Permutation* findPermutation(std::string_view sha256)
    {
        for (const Permutation& permutation : Permutations)
        {
            if (permutation.openmwPermutationSha256 == sha256)
                return &permutation;
        }
        for (const PermutationAlias& alias : PermutationAliases)
        {
            if (alias.openmwPermutationSha256 != sha256)
                continue;
            for (const Permutation& permutation : Permutations)
            {
                if (permutation.id == alias.id)
                    return &permutation;
            }
        }
        return nullptr;
    }

    [[nodiscard]] constexpr const Permutation* findPermutation(ProgramId id)
    {
        for (const Permutation& permutation : Permutations)
        {
            if (permutation.id == id)
                return &permutation;
        }
        return nullptr;
    }
}
