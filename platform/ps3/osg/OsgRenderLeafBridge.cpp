#include "OsgRenderLeafBridge.hpp"
#include "OsgPrimitiveValidationCache.hpp"
#include "OsgLeafPhaseTiming.hpp"
#include "OsgConstantDiffuse.hpp"
#include "OsgSingleTraversalCallback.hpp"
#include "OsgFirstPersonCallback.hpp"
#include "OsgParticleGeometryProvider.hpp"
#if defined(__PSL1GHT__)
#include "OsgProgramPermutation.hpp"
#include "../renderer/NearbyRenderDiagnostic.hpp"
#endif

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <string>

#include <osg/Array>
#include <osg/BlendFunc>
#include <osg/BlendEquation>
#include <osg/BufferIndexBinding>
#include <osg/ColorMask>
#include <osg/Camera>
#include <osg/Depth>
#include <osg/CullFace>
#include <osg/Drawable>
#include <osg/FrontFace>
#include <osg/Fog>
#include <osg/FrameStamp>
#include <osg/Geometry>
#include <osg/Image>
#include <osg/LightModel>
#include <osg/Material>
#include <osg/PrimitiveSet>
#include <osg/Program>
#include <osg/RenderInfo>
#include <osg/Scissor>
#include <osg/State>
#include <osg/StateSet>
#include <osg/Texture2D>
#include <osg/TexMat>
#include <osg/Uniform>
#include <osg/Viewport>
#include <osgUtil/RenderLeaf>
#include <osgUtil/RenderStage>
#include <osgUtil/StateGraph>

#include "../renderer/StereoDrawRoutingPolicy.hpp"

#if defined(__PSL1GHT__)
namespace
{
    struct PublishedOpenMwSun
    {
        std::array<float, 16> matrix {};
        std::uint32_t traversal = 0;
        bool valid = false;
    };

    PublishedOpenMwSun gPublishedOpenMwSun;

    bool wp1099PerObjectSunHandoffEnabled()
    {
        static const bool Enabled = []
        {
            std::FILE* const sentinel = std::fopen(
                "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1099-per-object-sun-handoff.enabled", "rb");
            if (sentinel == nullptr)
                return false;
            static_cast<void>(std::fclose(sentinel));
            return true;
        }();
        return Enabled;
    }
}

extern "C" void openmwPs3PublishOpenMwSunLight(
    const float* const matrix, const unsigned int traversal)
{
    if (!wp1099PerObjectSunHandoffEnabled() || matrix == nullptr)
        return;
    std::copy(matrix, matrix + gPublishedOpenMwSun.matrix.size(),
        gPublishedOpenMwSun.matrix.begin());
    gPublishedOpenMwSun.traversal = traversal;
    gPublishedOpenMwSun.valid = true;
}
#endif

namespace OpenMWPS3::OSG
{
    namespace
    {
        template <class F> struct ScopeExit
        {
            F restore;
            ~ScopeExit() { restore(); }
        };
        constexpr const char* Wp1128TargetTreeStateSetName
            = "OpenMW PS3 WP1128 target flora_bc_tree_02 refnum 266883";

        template <class T>
        std::uint64_t pointerIdentity(const T* value)
        {
            return static_cast<std::uint64_t>(reinterpret_cast<std::uintptr_t>(value));
        }

        bool modeEnabled(const osg::State& state, osg::StateAttribute::GLMode mode, bool defaultValue)
        {
            const auto found = state.getModeMap().find(mode);
            if (found == state.getModeMap().end() || found->second.valueVec.empty())
                return defaultValue;
            return (found->second.valueVec.back() & osg::StateAttribute::ON) != 0;
        }

        const osg::StateAttribute* resolvedAttribute(
            const osg::State::AttributeMap& attributes, osg::StateAttribute::Type type, unsigned int member = 0)
        {
            const auto found = attributes.find(osg::StateAttribute::TypeMemberPair(type, member));
            if (found == attributes.end() || found->second.attributeVec.empty())
                return nullptr;
            return found->second.attributeVec.back().first;
        }

        template <class T>
        const T* resolvedAttributeAs(
            const osg::State::AttributeMap& attributes, osg::StateAttribute::Type type, unsigned int member = 0)
        {
            return dynamic_cast<const T*>(resolvedAttribute(attributes, type, member));
        }

        const osg::StateAttribute* resolvedStateSetAttribute(osg::State& state,
            const osg::StateAttribute::Type type, const unsigned int member)
        {
            const osg::StateAttribute* resolved = nullptr;
            osg::StateAttribute::OverrideValue resolvedValue = 0;
            for (const osg::StateSet* stateSet : state.getStateSetStack())
            {
                if (stateSet == nullptr)
                    continue;
                const osg::StateSet::RefAttributePair* pair
                    = stateSet->getAttributePair(type, member);
                if (pair == nullptr)
                    continue;
                if (resolved != nullptr
                    && (resolvedValue & osg::StateAttribute::OVERRIDE) != 0
                    && (pair->second & osg::StateAttribute::PROTECTED) == 0)
                {
                    continue;
                }
                resolved = pair->first;
                resolvedValue = pair->second;
            }
            return resolved;
        }

        // Construct a string query once per lookup, not once for every inherited StateSet.
        struct UniformQueryNames
        {
            const std::string pass { "pass" };
            const std::string opacity { "opacity" };
            const std::string pointLightIndex { "PointLightIndex" };
            const std::string pointLightCount { "PointLightCount" };
            const std::string lightBuffer { "LightBuffer" };
            const std::string maximumShadowMapDistance { "maximumShadowMapDistance" };
            const std::string shadowFadeStart { "shadowFadeStart" };
            const std::string emissiveMult { "emissiveMult" };
            const std::string specStrength { "specStrength" };
            const std::string alphaRef { "alphaRef" };
            const std::string stereoEye { "openmwPs3StereoEye" };
            const std::string opaqueDepthTextureUnit { "ps3OpaqueDepthTextureUnit" };
            const std::array<std::string, 3> shadowSamplers {
                "shadowTexture0", "shadowTexture1", "shadowTexture2"
            };
            const std::array<std::string, 3> shadowMatrices {
                "shadowSpaceMatrix0", "shadowSpaceMatrix1", "shadowSpaceMatrix2"
            };
        };

        const UniformQueryNames& uniformQueryNames()
        {
            // Lazy construction keeps query-name allocation out of both
            // process startup and subsequent per-leaf state resolution.
            static const UniformQueryNames names;
            return names;
        }

        const osg::Uniform* resolvedUniform(osg::State& state, const std::string& name)
        {
            const osg::Uniform* resolved = nullptr;
            osg::StateAttribute::OverrideValue resolvedValue = 0;
            for (const osg::StateSet* stateSet : state.getStateSetStack())
            {
                if (stateSet == nullptr)
                    continue;
                const osg::StateSet::RefUniformPair* pair = stateSet->getUniformPair(name);
                if (pair == nullptr)
                    continue;
                if (resolved != nullptr && (resolvedValue & osg::StateAttribute::OVERRIDE) != 0
                    && (pair->second & osg::StateAttribute::PROTECTED) == 0)
                    continue;
                resolved = pair->first;
                resolvedValue = pair->second;
            }
            return resolved;
        }

        void copyMatrix(const osg::Matrixd& source, std::array<float, 16>& destination)
        {
            // OSG composes row vectors (v * M); the finite RSX shader ABI uses
            // Cg column vectors (mul(M, v)). Transpose at the bridge boundary
            // so translation and perspective occupy the shader's last column.
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t column = 0; column < 4; ++column)
                {
                    destination[row * 4 + column]
                        = static_cast<float>(source(column, row));
                }
            }
        }

        void copyMatrix(const osg::Matrixf& source, std::array<float, 16>& destination)
        {
            for (std::size_t row = 0; row < 4; ++row)
            {
                for (std::size_t column = 0; column < 4; ++column)
                    destination[row * 4 + column] = source(column, row);
            }
        }

        bool resolvedFloat(osg::State& state, const std::string& name, float& value)
        {
            const osg::Uniform* uniform = resolvedUniform(state, name);
            return uniform != nullptr && uniform->get(value);
        }

        bool resolvedInt(osg::State& state, const std::string& name, int& value)
        {
            const osg::Uniform* uniform = resolvedUniform(state, name);
            return uniform != nullptr && uniform->get(value);
        }

#if defined(__PSL1GHT__)
        void traceTerrainGlobalDepthRouting(std::uint64_t sourceMask, int depthUnit)
        {
            auto& diagnostic = Renderer::nearbyRenderDiagnostic;
            if (!diagnostic.enabled.load() || !diagnostic.active.load() || diagnostic.mainTerrainFrames.load() == 0)
                return;
            static std::atomic<std::uint32_t> samples { 0 };
            if (diagnostic.reserve(samples, 8) == 0)
                return;
            std::printf("OPENMW_PS3_WP1300_TERRAIN_TEXTURE_ROUTE schema=1 frame=%u "
                "source_mask=0x%llx native_mask=0x3 depth_unit=%d\n", diagnostic.frame.load(),
                static_cast<unsigned long long>(sourceMask), depthUnit);
        }
#endif

        bool hasNamedStateSet(osg::State& state, const char* const name)
        {
            for (const osg::StateSet* stateSet : state.getStateSetStack())
            {
                if (stateSet != nullptr
                    && stateSet->getName() == name)
                    return true;
            }
            return false;
        }

        EnvironmentRouteCategory resolvedEnvironmentRoute(
            osg::State& state, const osgUtil::RenderBin& bin)
        {
            if (hasNamedStateSet(state, TerrainBaseEnvironmentStateSetName)
                || hasNamedStateSet(state, TerrainWeightedBaseEnvironmentStateSetName))
                return EnvironmentRouteCategory::TerrainBase;
            if (hasNamedStateSet(state, TerrainBlendEnvironmentStateSetName)
                || hasNamedStateSet(
                    state, TerrainBlendContractEnvironmentStateSetName)
                || hasNamedStateSet(
                    state, TerrainBlendThirdLayerEnvironmentStateSetName)
                || hasNamedStateSet(
                    state, TerrainBlendFourthLayerEnvironmentStateSetName))
                return EnvironmentRouteCategory::TerrainBlend;
            if (hasNamedStateSet(state, SkyEnvironmentStateSetName)
                || bin.getBinNum() == -1)
                return EnvironmentRouteCategory::Sky;
            return EnvironmentRouteCategory::None;
        }

        unsigned int resolvedTerrainBlendDeepLayerOrdinal(osg::State& state)
        {
            if (hasNamedStateSet(
                    state, TerrainBlendThirdLayerEnvironmentStateSetName))
                return 3;
            if (hasNamedStateSet(
                    state, TerrainBlendFourthLayerEnvironmentStateSetName))
                return 4;
            return 0;
        }

        bool ps3Wp967RouteSuppressed(EnvironmentRouteCategory category)
        {
#if defined(__PSL1GHT__)
            static const bool censusEnabled = [] {
                std::FILE* const file = std::fopen(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp967-environment-census.enabled", "rb");
                if (file == nullptr)
                    return false;
                std::fclose(file);
                return true;
            }();
            if (!censusEnabled || category == EnvironmentRouteCategory::None)
                return false;
            const auto exists = [](const char* path) {
                std::FILE* const file = std::fopen(path, "rb");
                if (file == nullptr)
                    return false;
                std::fclose(file);
                return true;
            };
            static const bool skyEnabled
                = exists("/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp967-route-sky.enabled");
            static const bool terrainEnabled
                = exists("/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp967-route-terrain.enabled");
            if (category == EnvironmentRouteCategory::Sky)
                return !skyEnabled;
            return !terrainEnabled;
#else
            static_cast<void>(category);
            return false;
#endif
        }

#if defined(__PSL1GHT__)
        ProgramPermutationCache* wp1063LegacyDiagnosticProgramCache()
        {
            // The WP974/WP977/WP999 probes are sentinel-gated historical
            // diagnostics. Three function-local cache objects nevertheless
            // reserved about 426 KiB in every production PPU image. Share one
            // cache and allocate it only if a legacy probe is actually used.
            static ProgramPermutationCache* const cache
                = new (std::nothrow) ProgramPermutationCache(
                    ShaderSourceMode::CapturedCompatibility);
            return cache;
        }

        enum class Wp1134ThirdLayerProgramSelection : std::uint8_t
        {
            Disabled,
            Exact,
            WriteNormals,
            Invalid,
        };

        Wp1134ThirdLayerProgramSelection wp1134ThirdLayerProgramSelection()
        {
            static const Wp1134ThirdLayerProgramSelection Selection = []
            {
                const auto sentinelPresent = [](const char* const path)
                {
                    std::FILE* const sentinel = std::fopen(path, "rb");
                    if (sentinel == nullptr)
                        return false;
                    static_cast<void>(std::fclose(sentinel));
                    return true;
                };
                const bool exact = sentinelPresent(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                    "wp1134-terrain-blend-third-exact.enabled");
                const bool writeNormals = sentinelPresent(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"
                    "wp1134-terrain-blend-third-write-normals.enabled");
                const Wp1134ThirdLayerProgramSelection selection
                    = exact && writeNormals
                    ? Wp1134ThirdLayerProgramSelection::Invalid
                    : (exact ? Wp1134ThirdLayerProgramSelection::Exact
                             : (writeNormals
                                     ? Wp1134ThirdLayerProgramSelection::WriteNormals
                                     : Wp1134ThirdLayerProgramSelection::Disabled));
                std::printf(
                    "OPENMW_PS3_WP1134_TERRAIN_BLEND_THIRD_PROGRAM_CONFIG "
                    "schema=1 exact=%u write_normals=%u valid=%u\n",
                    exact ? 1U : 0U, writeNormals ? 1U : 0U,
                    selection != Wp1134ThirdLayerProgramSelection::Invalid
                        ? 1U : 0U);
                std::fflush(stdout);
                return selection;
            }();
            return Selection;
        }

        bool wp1134ThirdLayerProgramSelected(
            osg::State& state, const osg::Program* const program)
        {
            constexpr char ExactSha256[]
                = "a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8";
            constexpr char WriteNormalsSha256[]
                = "8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7";
            const Wp1134ThirdLayerProgramSelection selection
                = wp1134ThirdLayerProgramSelection();
            if (selection == Wp1134ThirdLayerProgramSelection::Disabled
                || selection == Wp1134ThirdLayerProgramSelection::Invalid)
            {
                return false;
            }
            ProgramPermutationCache* const cache
                = wp1063LegacyDiagnosticProgramCache();
            if (cache == nullptr)
                return false;
            const ProgramMapping mapping = cache->resolve(program, state);
            const char* const expected
                = selection == Wp1134ThirdLayerProgramSelection::Exact
                ? ExactSha256 : WriteNormalsSha256;
            return std::memcmp(mapping.openmwPermutationSha256.data(),
                       expected, 64)
                == 0;
        }

        constexpr const char* Wp999SkyLeafContractSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp999-sky-leaf-contract.enabled";
        constexpr const char* Wp999SkyLeafContractTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp999_sky_leaf_contract.txt";

        bool wp999SkyLeafContractEnabled()
        {
            static const bool enabled = [] {
                std::FILE* const sentinel
                    = std::fopen(Wp999SkyLeafContractSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                std::printf(
                    "OPENMW_PS3_WP999_SKY_LEAF_CONTRACT schema=1 enabled=1 "
                    "capacity=16\n");
                std::fflush(stdout);
                return true;
            }();
            return enabled;
        }

        void traceWp999SkyLeafContract(osg::State& state,
            const osgUtil::RenderLeaf& leaf, const osgUtil::RenderBin& bin,
            EnvironmentRouteCategory route)
        {
            if (route != EnvironmentRouteCategory::Sky
                || !wp999SkyLeafContractEnabled())
            {
                return;
            }

            const osg::Geometry* const geometry
                = leaf._drawable.valid() ? leaf._drawable->asGeometry() : nullptr;
            const std::uint64_t identity = pointerIdentity(geometry);
            static std::array<std::uint64_t, 16> identities {};
            static unsigned int identityCount = 0;
            for (unsigned int index = 0; index < identityCount; ++index)
            {
                if (identities[index] == identity)
                    return;
            }
            if (identityCount >= identities.size())
                return;
            identities[identityCount++] = identity;

            const osg::Array* const positions
                = geometry == nullptr ? nullptr : geometry->getVertexArray();
            const osg::Array* const normals
                = geometry == nullptr ? nullptr : geometry->getNormalArray();
            const osg::Array* const texCoords
                = geometry == nullptr ? nullptr : geometry->getTexCoordArray(0);
            const osg::Array* const colors
                = geometry == nullptr ? nullptr : geometry->getColorArray();
            const unsigned int positionKind
                = dynamic_cast<const osg::Vec3Array*>(positions) != nullptr ? 1U : 0U;
            const unsigned int normalKind
                = dynamic_cast<const osg::Vec3Array*>(normals) != nullptr ? 1U : 0U;
            const unsigned int texCoordKind
                = dynamic_cast<const osg::Vec2Array*>(texCoords) != nullptr ? 1U : 0U;
            const unsigned int colorKind
                = dynamic_cast<const osg::Vec4Array*>(colors) != nullptr ? 1U
                : dynamic_cast<const osg::Vec4ubArray*>(colors) != nullptr ? 2U
                                                                          : 0U;

            const auto& textureMaps = state.getTextureAttributeMapList();
            const osg::Texture2D* const baseTexture = textureMaps.empty()
                ? nullptr
                : resolvedAttributeAs<osg::Texture2D>(
                    textureMaps[0], osg::StateAttribute::TEXTURE);
            const osg::Image* const image
                = baseTexture == nullptr ? nullptr : baseTexture->getImage();
            std::uint64_t textureMask = 0;
            for (std::size_t unit = 0; unit < textureMaps.size() && unit < 64;
                 ++unit)
            {
                if (resolvedAttribute(
                        textureMaps[unit], osg::StateAttribute::TEXTURE)
                    != nullptr)
                {
                    textureMask |= std::uint64_t { 1 } << unit;
                }
            }

            const osg::Program* const program = resolvedAttributeAs<osg::Program>(
                state.getAttributeMap(), osg::StateAttribute::PROGRAM);
            ProgramPermutationCache* const programCache
                = wp1063LegacyDiagnosticProgramCache();
            if (programCache == nullptr)
                return;
            const ProgramMapping programMapping
                = programCache->resolve(program, state);
            const char* const selectedProgram
                = programMapping.permutation != nullptr
                ? programMapping.permutation->name.data()
                : "none";
            const unsigned int selectedProgramId
                = programMapping.permutation != nullptr
                ? static_cast<unsigned int>(programMapping.permutation->id)
                : 255U;
            const osg::BlendFunc* const blend = resolvedAttributeAs<osg::BlendFunc>(
                state.getAttributeMap(), osg::StateAttribute::BLENDFUNC);
            const osg::Depth* const depth = resolvedAttributeAs<osg::Depth>(
                state.getAttributeMap(), osg::StateAttribute::DEPTH);
            const osg::Viewport* const viewport = resolvedAttributeAs<osg::Viewport>(
                state.getAttributeMap(), osg::StateAttribute::VIEWPORT);
            const osg::Scissor* const scissor = resolvedAttributeAs<osg::Scissor>(
                state.getAttributeMap(), osg::StateAttribute::SCISSOR);
            const osg::PrimitiveSet* const primitive
                = geometry != nullptr && geometry->getNumPrimitiveSets() != 0
                ? geometry->getPrimitiveSet(0)
                : nullptr;
            const unsigned int primitiveKind
                = dynamic_cast<const osg::DrawArrays*>(primitive) != nullptr ? 1U
                : dynamic_cast<const osg::DrawElementsUShort*>(primitive) != nullptr
                ? 2U
                : primitive != nullptr ? 3U : 0U;
            int skyPass = -1;
            float skyOpacity = 1.f;
            const bool skyPassUniform
                = resolvedInt(state, uniformQueryNames().pass, skyPass);
            const bool skyOpacityUniform
                = resolvedFloat(state, uniformQueryNames().opacity, skyOpacity);

            static unsigned int sequence = 0;
            std::FILE* const stream = std::fopen(Wp999SkyLeafContractTracePath,
                sequence == 0 ? "wb" : "ab");
            if (stream == nullptr)
                return;
            ++sequence;
            std::fprintf(stream,
                "OPENMW_PS3_WP999_SKY_LEAF schema=1 sequence=%u "
                "identity=%016llx traversal=%u bin=%d dynamic=%u "
                "drawable=%u geometry=%u callback=%u matrices=%u "
                "position_kind=%u position_count=%u position_binding=%u "
                "normal_kind=%u normal_count=%u normal_binding=%u "
                "texcoord_kind=%u texcoord_count=%u texcoord_binding=%u "
                "color_kind=%u color_count=%u color_binding=%u "
                "primitive_sets=%u primitive_kind=%u primitive_mode=%u "
                "primitive_count=%u texture_units=%u texture_mask=%016llx "
                "base_texture=%u base_image=%u image_width=%u "
                "image_height=%u image_format=%u image_type=%u "
                "program=%u shaders=%u program_status=%u "
                "program_sha256=%s selected_id=%u selected_name=%s "
                "blend_enabled=%u blend_func=%u "
                "blend_src_rgb=%u blend_dst_rgb=%u blend_src_alpha=%u "
                "blend_dst_alpha=%u alpha_test=%u depth=%u "
                "depth_write=%u depth_func=%u cull=%u viewport=%u "
                "viewport_width=%u viewport_height=%u scissor=%u "
                "scissor_width=%u scissor_height=%u material=%u "
                "texmat=%u sky_pass_uniform=%u sky_pass=%d "
                "sky_opacity_uniform=%u sky_opacity=%.9g states=%u\n",
                sequence, static_cast<unsigned long long>(identity),
                leaf._traversalOrderNumber, bin.getBinNum(),
                leaf._dynamic ? 1U : 0U, leaf._drawable.valid() ? 1U : 0U,
                geometry != nullptr ? 1U : 0U,
                leaf._drawable.valid()
                        && leaf._drawable->getDrawCallback() != nullptr
                    ? 1U
                    : 0U,
                leaf._projection.valid() && leaf._modelview.valid() ? 1U : 0U,
                positionKind, positions == nullptr ? 0U : positions->getNumElements(),
                positions == nullptr ? 0U : static_cast<unsigned>(positions->getBinding()),
                normalKind, normals == nullptr ? 0U : normals->getNumElements(),
                normals == nullptr ? 0U : static_cast<unsigned>(normals->getBinding()),
                texCoordKind, texCoords == nullptr ? 0U : texCoords->getNumElements(),
                texCoords == nullptr ? 0U : static_cast<unsigned>(texCoords->getBinding()),
                colorKind, colors == nullptr ? 0U : colors->getNumElements(),
                colors == nullptr ? 0U : static_cast<unsigned>(colors->getBinding()),
                geometry == nullptr ? 0U : geometry->getNumPrimitiveSets(),
                primitiveKind,
                primitive == nullptr ? 0U : static_cast<unsigned>(primitive->getMode()),
                primitive == nullptr ? 0U : primitive->getNumIndices(),
                static_cast<unsigned>(textureMaps.size()),
                static_cast<unsigned long long>(textureMask),
                baseTexture != nullptr ? 1U : 0U, image != nullptr ? 1U : 0U,
                image == nullptr ? 0U : static_cast<unsigned>(image->s()),
                image == nullptr ? 0U : static_cast<unsigned>(image->t()),
                image == nullptr ? 0U : static_cast<unsigned>(image->getPixelFormat()),
                image == nullptr ? 0U : static_cast<unsigned>(image->getDataType()),
                program != nullptr ? 1U : 0U,
                program == nullptr ? 0U : program->getNumShaders(),
                static_cast<unsigned int>(programMapping.status),
                programMapping.openmwPermutationSha256.data(),
                selectedProgramId, selectedProgram,
                modeEnabled(state, GL_BLEND, false) ? 1U : 0U,
                blend != nullptr ? 1U : 0U,
                blend == nullptr ? 0U : static_cast<unsigned>(blend->getSourceRGB()),
                blend == nullptr ? 0U : static_cast<unsigned>(blend->getDestinationRGB()),
                blend == nullptr ? 0U : static_cast<unsigned>(blend->getSourceAlpha()),
                blend == nullptr ? 0U : static_cast<unsigned>(blend->getDestinationAlpha()),
                modeEnabled(state, GL_ALPHA_TEST, false) ? 1U : 0U,
                depth != nullptr ? 1U : 0U,
                depth == nullptr || depth->getWriteMask() ? 1U : 0U,
                depth == nullptr ? 0U : static_cast<unsigned>(depth->getFunction()),
                modeEnabled(state, GL_CULL_FACE, false) ? 1U : 0U,
                viewport != nullptr ? 1U : 0U,
                viewport == nullptr ? 0U : static_cast<unsigned>(viewport->width()),
                viewport == nullptr ? 0U : static_cast<unsigned>(viewport->height()),
                scissor != nullptr ? 1U : 0U,
                scissor == nullptr ? 0U : static_cast<unsigned>(scissor->width()),
                scissor == nullptr ? 0U : static_cast<unsigned>(scissor->height()),
                resolvedAttribute(state.getAttributeMap(),
                    osg::StateAttribute::MATERIAL) != nullptr ? 1U : 0U,
                !textureMaps.empty()
                        && resolvedAttribute(textureMaps[0],
                            osg::StateAttribute::TEXMAT) != nullptr
                    ? 1U
                    : 0U,
                skyPassUniform ? 1U : 0U, skyPass,
                skyOpacityUniform ? 1U : 0U,
                static_cast<double>(skyOpacity),
                state.getStateSetStackSize());
            static_cast<void>(std::fclose(stream));
        }
#endif

#if defined(__PSL1GHT__)
        constexpr std::size_t Wp974MaximumUniqueBridgeRejections = 64;
        constexpr const char* Wp974TerrainBlendCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp974-terrain-blend-rejection-census.enabled";
        constexpr const char* Wp974TerrainBlendCensusTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp974_terrain_blend_rejection_census.txt";
        constexpr std::size_t Wp977MaximumUniqueDeepRejections = 4;
        constexpr const char* Wp977TerrainBlendDeepCensusSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp977-terrain-blend-deep-census.enabled";
        constexpr const char* Wp977TerrainBlendDeepCensusTracePath
            = "/dev_hdd0/tmp/openmw_ps3_wp977_terrain_blend_deep_census.txt";

        bool wp974TerrainBlendCensusEnabled()
        {
            static const bool Enabled = []
            {
                std::FILE* const sentinel
                    = std::fopen(Wp974TerrainBlendCensusSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
        }

        std::uint32_t floatBits(float value)
        {
            std::uint32_t bits = 0;
            static_assert(sizeof(bits) == sizeof(value));
            std::memcpy(&bits, &value, sizeof(bits));
            return bits;
        }

        void traceWp974Matrix(
            std::FILE* output, const char* name, const std::array<float, 16>& matrix)
        {
            std::fprintf(output, " %s=", name);
            for (std::size_t index = 0; index < matrix.size(); ++index)
            {
                std::fprintf(output, "%s0x%08x", index == 0 ? "" : ",",
                    floatBits(matrix[index]));
            }
        }

        void traceWp974Material(std::FILE* output, const osg::Material* material)
        {
            const auto writeColor = [output](const char* name, const osg::Vec4& color)
            {
                std::fprintf(output,
                    " %s=0x%08x,0x%08x,0x%08x,0x%08x", name,
                    floatBits(color[0]), floatBits(color[1]),
                    floatBits(color[2]), floatBits(color[3]));
            };
            if (material == nullptr)
            {
                std::fprintf(output, " material_present=0");
                return;
            }
            std::fprintf(output, " material_present=1");
            writeColor("material_ambient",
                material->getAmbient(osg::Material::FRONT));
            writeColor("material_diffuse",
                material->getDiffuse(osg::Material::FRONT));
            writeColor("material_emission",
                material->getEmission(osg::Material::FRONT));
            writeColor("material_specular",
                material->getSpecular(osg::Material::FRONT));
            std::fprintf(output, " material_shininess=0x%08x",
                floatBits(material->getShininess(osg::Material::FRONT)));
        }

        struct Wp974BridgeRejectionKey
        {
            std::uint64_t mesh = 0;
            std::uint64_t baseTexture = 0;
            std::uint64_t blendTexture = 0;
            Hash::Sha256Hex programSha256 {};
        };

        void traceWp974TerrainBlendBridgeRejection(osg::State& state,
            const osg::Geometry& geometry, const osgUtil::RenderLeaf& leaf,
            const osg::State::TextureAttributeMapList& textureMaps,
            const osg::Texture2D* baseTexture, const osg::Program* program,
            std::uint64_t activeTextureUnitMask)
        {
            if (!wp974TerrainBlendCensusEnabled())
                return;

            ProgramPermutationCache* const diagnosticProgramCache
                = wp1063LegacyDiagnosticProgramCache();
            if (diagnosticProgramCache == nullptr)
                return;
            const ProgramMapping mapping
                = diagnosticProgramCache->resolve(program, state);
            const osg::Texture2D* blendTexture = textureMaps.size() > 1
                ? resolvedAttributeAs<osg::Texture2D>(textureMaps[1],
                    osg::StateAttribute::TEXTURE)
                : nullptr;
            const Wp974BridgeRejectionKey key = {
                pointerIdentity(&geometry), pointerIdentity(baseTexture),
                pointerIdentity(blendTexture),
                mapping.openmwPermutationSha256,
            };
            static std::array<Wp974BridgeRejectionKey,
                Wp974MaximumUniqueBridgeRejections> observed {};
            static std::size_t observedCount = 0;
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.mesh == key.mesh
                        && candidate.baseTexture == key.baseTexture
                        && candidate.blendTexture == key.blendTexture
                        && candidate.programSha256 == key.programSha256;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            std::array<float, 16> baseMatrix {};
            std::array<float, 16> blendMatrix {};
            baseMatrix[0] = baseMatrix[5] = baseMatrix[10] = baseMatrix[15] = 1.f;
            blendMatrix[0] = blendMatrix[5] = blendMatrix[10] = blendMatrix[15] = 1.f;
            if (const auto* texMat = resolvedAttributeAs<osg::TexMat>(
                    textureMaps[0], osg::StateAttribute::TEXMAT))
                copyMatrix(texMat->getMatrix(), baseMatrix);
            if (textureMaps.size() > 1)
            {
                if (const auto* texMat = resolvedAttributeAs<osg::TexMat>(
                        textureMaps[1], osg::StateAttribute::TEXMAT))
                    copyMatrix(texMat->getMatrix(), blendMatrix);
            }
            const auto* blend = resolvedAttributeAs<osg::BlendFunc>(
                state.getAttributeMap(), osg::StateAttribute::BLENDFUNC);
            const auto* depth = resolvedAttributeAs<osg::Depth>(
                state.getAttributeMap(), osg::StateAttribute::DEPTH);
            const auto* material = resolvedAttributeAs<osg::Material>(
                state.getAttributeMap(), osg::StateAttribute::MATERIAL);
            const osg::Image* const baseImage
                = baseTexture != nullptr ? baseTexture->getImage() : nullptr;
            const osg::Image* const blendImage
                = blendTexture != nullptr ? blendTexture->getImage() : nullptr;
            const char* const selectedName = mapping.permutation != nullptr
                ? mapping.permutation->name.data() : "none";
            const unsigned int selectedId = mapping.permutation != nullptr
                ? static_cast<unsigned int>(mapping.permutation->id) : 255U;

            const auto write = [&](std::FILE* output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP974_TERRAIN_BLEND_BRIDGE_REJECTION schema=1 "
                    "ordinal=%u reason=blending_enabled submitted=0 traversal=%u "
                    "mesh=0x%llx program_status=%u program_sha256=%s "
                    "shader_count=%u selected_id=%u selected_name=%s "
                    "active_units=0x%llx texture0_role=diffuse texture0=0x%llx "
                    "texture0_width=%d texture0_height=%d "
                    "texture1_role=blend_map texture1=0x%llx texture1_width=%d "
                    "texture1_height=%d blend_enabled=1 blend_source=%u "
                    "blend_destination=%u depth_test=%u depth_function=%u "
                    "depth_write=%u material=0x%llx",
                    static_cast<unsigned int>(observedCount),
                    leaf._traversalOrderNumber,
                    static_cast<unsigned long long>(pointerIdentity(&geometry)),
                    static_cast<unsigned int>(mapping.status),
                    mapping.openmwPermutationSha256.data(),
                    mapping.attachedShaders, selectedId, selectedName,
                    static_cast<unsigned long long>(activeTextureUnitMask),
                    static_cast<unsigned long long>(pointerIdentity(baseTexture)),
                    baseImage != nullptr ? baseImage->s() : 0,
                    baseImage != nullptr ? baseImage->t() : 0,
                    static_cast<unsigned long long>(pointerIdentity(blendTexture)),
                    blendImage != nullptr ? blendImage->s() : 0,
                    blendImage != nullptr ? blendImage->t() : 0,
                    blend != nullptr
                        ? static_cast<unsigned int>(blend->getSourceRGB()) : 0U,
                    blend != nullptr
                        ? static_cast<unsigned int>(blend->getDestinationRGB()) : 0U,
                    modeEnabled(state, GL_DEPTH_TEST, false) ? 1U : 0U,
                    depth != nullptr
                        ? static_cast<unsigned int>(depth->getFunction()) : 0U,
                    depth == nullptr || depth->getWriteMask() ? 1U : 0U,
                    static_cast<unsigned long long>(pointerIdentity(material)));
                traceWp974Material(output, material);
                traceWp974Matrix(output, "texture0_matrix", baseMatrix);
                traceWp974Matrix(output, "texture1_matrix", blendMatrix);
                std::fprintf(output, "\n");
            };
            static bool traceStarted = false;
            std::FILE* const trace = std::fopen(
                Wp974TerrainBlendCensusTracePath,
                traceStarted ? "ab" : "wb");
            if (trace != nullptr)
                traceStarted = true;
            write(trace);
            if (trace != nullptr)
                static_cast<void>(std::fclose(trace));
            write(stdout);
            std::fflush(stdout);
        }

        struct Wp977DeepRejectionKey
        {
            unsigned int layerOrdinal = 0;
            std::uint64_t mesh = 0;
            std::uint64_t baseTexture = 0;
            std::uint64_t blendTexture = 0;
            Hash::Sha256Hex programSha256 {};
        };

        void traceWp977TerrainBlendDeepRejection(osg::State& state,
            const osg::Geometry& geometry, const osgUtil::RenderLeaf& leaf,
            const osg::State::TextureAttributeMapList& textureMaps,
            const osg::Texture2D* baseTexture, const osg::Program* program,
            std::uint64_t activeTextureUnitMask, unsigned int layerOrdinal)
        {
            static const bool enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    Wp977TerrainBlendDeepCensusSentinelPath, "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            if (!enabled || layerOrdinal == 0)
                return;

            ProgramPermutationCache* const diagnosticProgramCache
                = wp1063LegacyDiagnosticProgramCache();
            if (diagnosticProgramCache == nullptr)
                return;
            const ProgramMapping mapping
                = diagnosticProgramCache->resolve(program, state);
            const osg::Texture2D* const blendTexture = textureMaps.size() > 1
                ? resolvedAttributeAs<osg::Texture2D>(textureMaps[1],
                    osg::StateAttribute::TEXTURE)
                : nullptr;
            const Wp977DeepRejectionKey key = {
                layerOrdinal,
                pointerIdentity(&geometry),
                pointerIdentity(baseTexture),
                pointerIdentity(blendTexture),
                mapping.openmwPermutationSha256,
            };
            static std::array<Wp977DeepRejectionKey,
                Wp977MaximumUniqueDeepRejections> observed {};
            static std::size_t observedCount = 0;
            const bool duplicate = std::any_of(observed.begin(),
                observed.begin() + observedCount, [&key](const auto& candidate)
                {
                    return candidate.layerOrdinal == key.layerOrdinal
                        && candidate.mesh == key.mesh
                        && candidate.baseTexture == key.baseTexture
                        && candidate.blendTexture == key.blendTexture
                        && candidate.programSha256 == key.programSha256;
                });
            if (duplicate || observedCount == observed.size())
                return;
            observed[observedCount++] = key;

            const osg::Image* const baseImage
                = baseTexture != nullptr ? baseTexture->getImage() : nullptr;
            const osg::Image* const blendImage
                = blendTexture != nullptr ? blendTexture->getImage() : nullptr;
            const char* const selectedName = mapping.permutation != nullptr
                ? mapping.permutation->name.data() : "none";
            const unsigned int selectedId = mapping.permutation != nullptr
                ? static_cast<unsigned int>(mapping.permutation->id) : 255U;
            const auto write = [&](std::FILE* output)
            {
                if (output == nullptr)
                    return;
                std::fprintf(output,
                    "OPENMW_PS3_WP977_TERRAIN_BLEND_DEEP_REJECTION schema=1 "
                    "ordinal=%u layer_ordinal=%u reason=blending_enabled "
                    "submitted=0 traversal=%u mesh=0x%llx program_status=%u "
                    "program_sha256=%s shader_count=%u selected_id=%u "
                    "selected_name=%s active_units=0x%llx "
                    "texture0_role=diffuse texture0=0x%llx texture0_width=%d "
                    "texture0_height=%d texture1_role=blend_map "
                    "texture1=0x%llx texture1_width=%d texture1_height=%d\n",
                    static_cast<unsigned int>(observedCount), layerOrdinal,
                    leaf._traversalOrderNumber,
                    static_cast<unsigned long long>(pointerIdentity(&geometry)),
                    static_cast<unsigned int>(mapping.status),
                    mapping.openmwPermutationSha256.data(),
                    mapping.attachedShaders, selectedId, selectedName,
                    static_cast<unsigned long long>(activeTextureUnitMask),
                    static_cast<unsigned long long>(pointerIdentity(baseTexture)),
                    baseImage != nullptr ? baseImage->s() : 0,
                    baseImage != nullptr ? baseImage->t() : 0,
                    static_cast<unsigned long long>(pointerIdentity(blendTexture)),
                    blendImage != nullptr ? blendImage->s() : 0,
                    blendImage != nullptr ? blendImage->t() : 0);
            };
            static bool traceStarted = false;
            std::FILE* const trace = std::fopen(
                Wp977TerrainBlendDeepCensusTracePath,
                traceStarted ? "ab" : "wb");
            if (trace != nullptr)
                traceStarted = true;
            write(trace);
            if (trace != nullptr)
                static_cast<void>(std::fclose(trace));
            write(stdout);
            std::fflush(stdout);
        }
#else
        template <class TextureAttributeMapList>
        void traceWp974TerrainBlendBridgeRejection(osg::State&,
            const osg::Geometry&, const osgUtil::RenderLeaf&,
            const TextureAttributeMapList&, const osg::Texture2D*,
            const osg::Program*, std::uint64_t)
        {
        }

        template <class TextureAttributeMapList>
        void traceWp977TerrainBlendDeepRejection(osg::State&,
            const osg::Geometry&, const osgUtil::RenderLeaf&,
            const TextureAttributeMapList&, const osg::Texture2D*,
            const osg::Program*, std::uint64_t, unsigned int)
        {
        }
#endif

        bool wp1134ThirdLayerProgramSelectionEnabled()
        {
#if defined(__PSL1GHT__)
            const Wp1134ThirdLayerProgramSelection selection
                = wp1134ThirdLayerProgramSelection();
            return selection == Wp1134ThirdLayerProgramSelection::Exact
                || selection
                    == Wp1134ThirdLayerProgramSelection::WriteNormals;
#else
            return false;
#endif
        }

        template <class Source, class Destination>
        bool captureRectangle(const Source& source, Destination& destination)
        {
            const double x = source.x();
            const double y = source.y();
            const double width = source.width();
            const double height = source.height();
            constexpr double Maximum
                = static_cast<double>(std::numeric_limits<std::uint16_t>::max());
            if (!std::isfinite(x) || !std::isfinite(y)
                || !std::isfinite(width) || !std::isfinite(height)
                || x < 0.0 || y < 0.0 || width <= 0.0 || height <= 0.0
                || x > Maximum || y > Maximum
                || width > Maximum || height > Maximum
                || std::floor(x) != x || std::floor(y) != y
                || std::floor(width) != width || std::floor(height) != height)
                return false;
            destination = {
                static_cast<std::uint16_t>(x),
                static_cast<std::uint16_t>(y),
                static_cast<std::uint16_t>(width),
                static_cast<std::uint16_t>(height),
                true,
            };
            return true;
        }

        struct ResolvedWorldState
        {
            std::array<Renderer::NativeWorldLight, 8> lights {};
            Renderer::NativeWorldFrameState frame {};
            std::uint8_t lightCount = 0;
            float emissiveMultiplier = 1.f;
            float specularStrength = 1.f;
            float alphaRef = 0.f;
        };

        bool wp1096UboLightBridgeEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1096-ubo-light-bridge.enabled", "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool wp1097StateStackUboLightBridgeEnabled()
        {
#if defined(__PSL1GHT__)
            static const bool Enabled = []
            {
                std::FILE* const sentinel = std::fopen(
                    "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1097-state-stack-ubo-light-bridge.enabled", "rb");
                if (sentinel == nullptr)
                    return false;
                static_cast<void>(std::fclose(sentinel));
                return true;
            }();
            return Enabled;
#else
            return false;
#endif
        }

        bool decodeWp1096UboLight(const osg::FloatArray& buffer,
            const std::size_t baseFloat, const std::size_t lightIndex,
            Renderer::NativeWorldLight& light)
        {
            // OpenMW's SingleUBO LightData layout is three vec4 slots:
            // packed RGBA colors, view-space position, and attenuation/radius.
            // LightBuffer stores the packed colors so that their in-memory
            // byte order is always R,G,B,A on both Cell and little-endian hosts.
            constexpr std::size_t FloatsPerLight = 12;
            const std::size_t offset
                = baseFloat + lightIndex * FloatsPerLight;
            if (offset > buffer.size()
                || FloatsPerLight > buffer.size() - offset)
            {
                return false;
            }
            const auto unpackColor = [&](const std::size_t slot,
                                         std::array<float, 4>& destination)
            {
                const auto* const bytes = reinterpret_cast<const unsigned char*>(
                    &buffer[offset + slot]);
                for (std::size_t component = 0; component < 4; ++component)
                {
                    destination[component]
                        = static_cast<float>(bytes[component]) / 255.f;
                }
            };
            unpackColor(0, light.diffuse);
            unpackColor(1, light.ambient);
            unpackColor(2, light.specular);
            std::int32_t diffuseSign = 0;
            std::memcpy(&diffuseSign, &buffer[offset + 3], sizeof(diffuseSign));
            if (diffuseSign != 1 && diffuseSign != -1)
                return false;
            for (std::size_t component = 0; component < 3; ++component)
                light.diffuse[component] *= static_cast<float>(diffuseSign);
            for (std::size_t component = 0; component < 4; ++component)
            {
                light.position[component] = buffer[offset + 4 + component];
                light.attenuation[component] = buffer[offset + 8 + component];
            }
            return std::all_of(light.position.begin(), light.position.end(),
                       [](const float value) { return std::isfinite(value); })
                && std::all_of(light.attenuation.begin(),
                    light.attenuation.end(),
                    [](const float value) { return std::isfinite(value); });
        }

        bool resolveWp1096UboLights(osg::State& state,
            const int requestedPointLights, ResolvedWorldState& result)
        {
            if (!wp1096UboLightBridgeEnabled())
                return false;
            const auto* binding = resolvedAttributeAs<osg::UniformBufferBinding>(
                state.getAttributeMap(),
                osg::StateAttribute::UNIFORMBUFFERBINDING, 0);
            const bool attributeMapBinding = binding != nullptr;
            if (binding == nullptr && wp1097StateStackUboLightBridgeEnabled())
            {
                binding = dynamic_cast<const osg::UniformBufferBinding*>(
                    resolvedStateSetAttribute(state,
                        osg::StateAttribute::UNIFORMBUFFERBINDING, 0));
            }
            const bool stateStackBinding
                = !attributeMapBinding && binding != nullptr;
            const auto* const buffer = binding == nullptr ? nullptr
                : dynamic_cast<const osg::FloatArray*>(binding->getBufferData());
            if (wp1097StateStackUboLightBridgeEnabled())
            {
                static bool reported = false;
                if (!reported)
                {
                    std::printf(
                        "OPENMW_PS3_WP1097_UBO_LIGHT_LOOKUP schema=1 "
                        "attribute_map=%u state_stack=%u binding=%u index=%u "
                        "buffer_data=%u float_array=%u offset=%lld resolved=%u\n",
                        attributeMapBinding ? 1U : 0U,
                        stateStackBinding ? 1U : 0U,
                        binding != nullptr ? 1U : 0U,
                        binding != nullptr ? binding->getIndex() : 0U,
                        binding != nullptr && binding->getBufferData() != nullptr
                            ? 1U : 0U,
                        buffer != nullptr ? 1U : 0U,
                        binding != nullptr
                            ? static_cast<long long>(binding->getOffset()) : -1LL,
                        binding != nullptr && binding->getIndex() == 0
                                && buffer != nullptr && binding->getOffset() >= 0
                                && binding->getOffset() % sizeof(float) == 0
                            ? 1U : 0U);
                    std::fflush(stdout);
                    reported = true;
                }
            }
            if (binding == nullptr || binding->getIndex() != 0
                || binding->getBufferData() == nullptr
                || binding->getOffset() < 0
                || binding->getOffset() % sizeof(float) != 0)
            {
                return false;
            }
            if (buffer == nullptr)
                return false;
            const std::size_t baseFloat
                = static_cast<std::size_t>(binding->getOffset()) / sizeof(float);
            Renderer::NativeWorldLight sun;
            if (!decodeWp1096UboLight(*buffer, baseFloat, 0, sun))
                return false;
            result.lights[0] = sun;
            result.lightCount = 1;

            const osg::Uniform* const pointLightIndices
                = resolvedUniform(state, uniformQueryNames().pointLightIndex);
            const int retainedPointLights = std::clamp(requestedPointLights, 0,
                static_cast<int>(result.lights.size()) - 1);
            for (int point = 0; point < retainedPointLights; ++point)
            {
                int sourceIndex = -1;
                if (pointLightIndices == nullptr
                    || !pointLightIndices->getElement(
                        static_cast<unsigned int>(point), sourceIndex)
                    || sourceIndex <= 0)
                {
                    break;
                }
                Renderer::NativeWorldLight light;
                if (!decodeWp1096UboLight(*buffer, baseFloat,
                        static_cast<std::size_t>(sourceIndex), light))
                {
                    break;
                }
                result.lights[result.lightCount++] = light;
            }

            static bool reported = false;
            if (!reported)
            {
                std::printf(
                    "OPENMW_PS3_WP1096_UBO_LIGHT_BRIDGE schema=1 "
                    "binding=0 layout=light_data_3xvec4 "
                    "buffer_floats=%u base_float=%u requested_points=%u "
                    "retained_points=%u total_lights=%u "
                    "sun_position=%f,%f,%f,%f sun_diffuse=%f,%f,%f,%f "
                    "sun_ambient=%f,%f,%f,%f sun_specular=%f,%f,%f,%f\n",
                    static_cast<unsigned int>(buffer->size()),
                    static_cast<unsigned int>(baseFloat),
                    static_cast<unsigned int>(std::max(requestedPointLights, 0)),
                    static_cast<unsigned int>(result.lightCount - 1),
                    static_cast<unsigned int>(result.lightCount),
                    sun.position[0], sun.position[1], sun.position[2],
                    sun.position[3], sun.diffuse[0], sun.diffuse[1],
                    sun.diffuse[2], sun.diffuse[3], sun.ambient[0],
                    sun.ambient[1], sun.ambient[2], sun.ambient[3],
                    sun.specular[0], sun.specular[1], sun.specular[2],
                    sun.specular[3]);
                std::fflush(stdout);
                reported = true;
            }
            return true;
        }

        ResolvedWorldState resolveWorldState(osg::State& state)
        {
            ResolvedWorldState result;
            int requestedLights = 0;
            resolvedInt(state, uniformQueryNames().pointLightCount, requestedLights);
            const bool uboLightsResolved
                = resolveWp1096UboLights(state, requestedLights, result);
            requestedLights = std::clamp(requestedLights, 0,
                static_cast<int>(result.lights.size()));
            const osg::Uniform* lightBuffer
                = uboLightsResolved ? nullptr : resolvedUniform(state, uniformQueryNames().lightBuffer);
            for (int index = 0;
                 !uboLightsResolved && index < requestedLights; ++index)
            {
                osg::Matrixf matrix;
                if (lightBuffer == nullptr
                    || !lightBuffer->getElement(static_cast<unsigned int>(index), matrix))
                    break;
                Renderer::NativeWorldLight& light = result.lights[index];
                // osg::Uniform's Matrixf storage is already arranged for its
                // OpenGL upload convention: the rows returned here are the
                // position, ambient, diffuse, and specular groups observed by
                // OpenMW's GLSL LightBuffer accessors. The last column carries
                // attenuation/radius.
                light.position = { matrix(0, 0), matrix(0, 1), matrix(0, 2), 0.f };
                light.ambient = { matrix(1, 0), matrix(1, 1), matrix(1, 2), 1.f };
                light.diffuse = { matrix(2, 0), matrix(2, 1), matrix(2, 2), 1.f };
                light.specular = { matrix(3, 0), matrix(3, 1), matrix(3, 2), 1.f };
                light.attenuation = {
                    matrix(0, 3), matrix(1, 3), matrix(2, 3), matrix(3, 3)
                };
                ++result.lightCount;
            }
#if defined(__PSL1GHT__)
            if (result.lightCount == 0
                && wp1099PerObjectSunHandoffEnabled()
                && gPublishedOpenMwSun.valid)
            {
                const auto at = [](const std::size_t row,
                                    const std::size_t column)
                {
                    return gPublishedOpenMwSun.matrix[row * 4 + column];
                };
                Renderer::NativeWorldLight& sun = result.lights[0];
                sun.position = { at(0, 0), at(0, 1), at(0, 2), 0.f };
                sun.ambient = { at(1, 0), at(1, 1), at(1, 2), 1.f };
                sun.diffuse = { at(2, 0), at(2, 1), at(2, 2), 1.f };
                sun.specular = { at(3, 0), at(3, 1), at(3, 2), 1.f };
                sun.attenuation = { at(0, 3), at(1, 3), at(2, 3), at(3, 3) };
                result.lightCount = 1;

                static bool reported = false;
                if (!reported)
                {
                    std::printf(
                        "OPENMW_PS3_WP1099_SUN_HANDOFF schema=1 "
                        "traversal=%u light_count=1 "
                        "position=%f,%f,%f,%f ambient=%f,%f,%f,%f "
                        "diffuse=%f,%f,%f,%f specular=%f,%f,%f,%f\n",
                        gPublishedOpenMwSun.traversal,
                        sun.position[0], sun.position[1], sun.position[2],
                        sun.position[3], sun.ambient[0], sun.ambient[1],
                        sun.ambient[2], sun.ambient[3], sun.diffuse[0],
                        sun.diffuse[1], sun.diffuse[2], sun.diffuse[3],
                        sun.specular[0], sun.specular[1], sun.specular[2],
                        sun.specular[3]);
                    std::fflush(stdout);
                    reported = true;
                }
            }
#endif

            const auto* lightModel = resolvedAttributeAs<osg::LightModel>(
                state.getAttributeMap(), osg::StateAttribute::LIGHTMODEL);
            if (lightModel != nullptr)
            {
                const osg::Vec4& ambient = lightModel->getAmbientIntensity();
                std::copy(ambient.ptr(), ambient.ptr() + 4, result.frame.globalAmbient.begin());
            }
            const auto* fog = resolvedAttributeAs<osg::Fog>(
                state.getAttributeMap(), osg::StateAttribute::FOG);
            if (fog != nullptr)
            {
                const osg::Vec4& color = fog->getColor();
                std::copy(color.ptr(), color.ptr() + 4, result.frame.fogColor.begin());
                result.frame.fogStart = fog->getStart();
                const float range = fog->getEnd() - fog->getStart();
                result.frame.fogScale = range > 0.f ? 1.f / range : 0.f;
            }
            resolvedFloat(state, uniformQueryNames().maximumShadowMapDistance,
                result.frame.maximumShadowDistance);
            resolvedFloat(state, uniformQueryNames().shadowFadeStart, result.frame.shadowFadeStart);
            resolvedFloat(state, uniformQueryNames().emissiveMult, result.emissiveMultiplier);
            resolvedFloat(state, uniformQueryNames().specStrength, result.specularStrength);
            resolvedFloat(state, uniformQueryNames().alphaRef, result.alphaRef);
            return result;
        }

        class Extractor
        {
        public:
            Extractor(osg::State& state, ResolvedDrawSink& sink,
                const osgUtil::RenderBin::DrawCallback* rootCallback,
                const FirstPersonExtractionContext* firstPerson,
                PrimitiveValidationCache* validation = nullptr, LeafPhaseTotals* phases = nullptr)
                : mState(state)
                , mSink(sink)
                , mRootCallback(rootCallback)
                , mFirstPerson(firstPerson)
                , mPrimitiveValidation(validation)
                , mLeafPhases(phases)
            {
            }

            ExtractionStats run(osgUtil::RenderBin& root, osgUtil::RenderLeaf*& previous)
            {
                mRootBin = &root;
                // Own completion for the whole native callback. OSG counts
                // each leaf once, while a hand bin visits it twice. Releasing
                // here also covers aborts before the hand bin is reached.
                const auto dynamicCount = mState.getDynamicObjectCount() != 0 ? dynamicLeaves(root) : 0U;
                const ScopeExit complete { [&] {
                    for (unsigned int i = 0; i < dynamicCount; ++i)
                        mState.decrementDynamicObjectCount();
                } };
                mRenderStageViewport = nullptr;
                if (const osgUtil::RenderStage* const stage = root.getStage())
                    mRenderStageViewport = stage->getViewport();
#if defined(__PSL1GHT__)
                static std::uint32_t stageTraceOrdinal = 0;
                if (stageTraceOrdinal < 24U)
                {
                    ++stageTraceOrdinal;
                    std::printf(
                        "OPENMW_PS3_STEREO_RENDER_STAGE schema=1 ordinal=%u "
                        "bin=%d stage=%u viewport=%u,%u,%u,%u\n",
                        stageTraceOrdinal, root.getBinNum(),
                        mRenderStageViewport != nullptr ? 1U : 0U,
                        mRenderStageViewport != nullptr
                            ? static_cast<unsigned int>(mRenderStageViewport->x()) : 0U,
                        mRenderStageViewport != nullptr
                            ? static_cast<unsigned int>(mRenderStageViewport->y()) : 0U,
                        mRenderStageViewport != nullptr
                            ? static_cast<unsigned int>(mRenderStageViewport->width()) : 0U,
                        mRenderStageViewport != nullptr
                            ? static_cast<unsigned int>(mRenderStageViewport->height()) : 0U);
                    std::fflush(stdout);
                }
#endif
                mStats.passed = walkBin(root, previous, true) && !mStats.aborted;
                return mStats;
            }

        private:
            static unsigned int dynamicLeaves(const osgUtil::RenderBin& bin)
            {
                unsigned int count = 0;
                for (const auto& child : bin.getRenderBinList()) count += dynamicLeaves(*child.second);
                for (const auto* leaf : bin.getRenderLeafList())
                    if (leaf != nullptr && leaf->_dynamic) ++count;
                for (const auto* graph : bin.getStateGraphList())
                    if (graph != nullptr)
                        for (const auto& leaf : graph->_leaves)
                            if (leaf != nullptr && leaf->_dynamic) ++count;
                return count;
            }

            void reject(RejectReason reason, const osgUtil::RenderLeaf* leaf,
                const osgUtil::RenderBin* bin, std::uint32_t primitiveSet = 0,
                const bool wp1128TargetTree = false)
            {
                ++mStats.leavesRejected;
                mSink.reject(
                    { reason, leaf, bin, primitiveSet, wp1128TargetTree });
            }

            bool rejectBin(const osgUtil::RenderBin& bin)
            {
                ++mStats.unsupportedBins;
                mSink.reject({ RejectReason::UnsupportedBinCallback, nullptr, &bin, 0 });
                return true;
            }

            bool walkBin(osgUtil::RenderBin& bin, osgUtil::RenderLeaf*& previous, bool root)
            {
                ++mStats.binsVisited;
                if (const auto* callback = dynamic_cast<const FirstPersonBinCallback*>(bin.getDrawCallback()))
                    return walkFirstPerson(bin, previous, *callback);
                const bool singleTraversal = dynamic_cast<const SingleTraversalCallback*>(bin.getDrawCallback()) != nullptr;
                if (bin.getDrawCallback() != nullptr)
                {
                    if (bin.getDrawCallback() != mRootCallback && !singleTraversal)
                        return rejectBin(bin);
                    if (singleTraversal)
                        ++mStats.singleTraversalBins;
                    else if (!root)
                    {
                        ++mStats.routedCallbackBins;
#if defined(__PSL1GHT__)
                        static bool reportedRoutedCallbackBin = false;
                        if (!reportedRoutedCallbackBin)
                        {
                            std::printf(
                                "OPENMW_PS3_NATIVE_WORLD_ROUTED_BIN schema=1 "
                                "descendant_callback=1 accepted=1\n");
                            std::fflush(stdout);
                            reportedRoutedCallbackBin = true;
                        }
#endif
                    }
                }

                return walkContents(bin, previous, bin.getStateSet(), singleTraversal);
            }

            bool failFirstPerson(const osgUtil::RenderBin& bin, RejectReason reason)
            {
                mStats.aborted = true;
                mSink.reject({ reason, nullptr, &bin, 0 });
                return false;
            }

            static osgUtil::RenderLeaf* firstLeaf(osgUtil::RenderBin& bin)
            {
                auto child = bin.getRenderBinList().begin();
                for (; child != bin.getRenderBinList().end() && child->first < 0; ++child)
                    if (auto* leaf = firstLeaf(*child->second)) return leaf;
                for (auto* leaf : bin.getRenderLeafList())
                    if (leaf != nullptr && leaf->_parent != nullptr) return leaf;
                for (auto* graph : bin.getStateGraphList())
                    if (graph != nullptr)
                        for (const auto& leaf : graph->_leaves)
                            if (leaf != nullptr && leaf->_parent != nullptr) return leaf.get();
                for (; child != bin.getRenderBinList().end(); ++child)
                    if (auto* leaf = firstLeaf(*child->second)) return leaf;
                return nullptr;
            }

            static bool emptyHandContents(const osgUtil::RenderBin& bin)
            {
                // Presence, not drawable validity: malformed leaves must still
                // reach normal rejection, and nested callbacks may own work.
                if (!bin.getRenderLeafList().empty()) return false;
                for (const auto* graph : bin.getStateGraphList())
                    if (graph != nullptr && !graph->_leaves.empty()) return false;
                for (const auto& child : bin.getRenderBinList())
                    if (child.second == nullptr || child.second->getDrawCallback() != nullptr
                        || !emptyHandContents(*child.second)) return false;
                return true;
            }

            bool describeView(osgUtil::RenderBin& bin, osgUtil::RenderLeaf* previous,
                Renderer::FirstPersonViewRequest& request)
            {
                if (mFirstPerson == nullptr || mFirstPerson->renderInfo == nullptr
                    || mFirstPerson->targets == nullptr || mState.getFrameStamp() == nullptr)
                    return false;
                if (mFirstPerson->renderInfo->getState() != &mState) return false;
                const auto* stage = bin.getStage();
                const auto* camera = stage != nullptr && stage->getCamera() != nullptr
                    ? stage->getCamera() : mFirstPerson->renderInfo->getCurrentCamera();
                if (camera == nullptr) return false;
                // Inspect this culled view, never a stale eye tag left by the
                // preceding callback. No drawable is emitted or completed here.
                auto* leaf = firstLeaf(bin);
                if (leaf == nullptr && mRootBin != nullptr) leaf = firstLeaf(*mRootBin);
                if (leaf == nullptr) return false;
                unsigned int numToPop = previous ? osgUtil::StateGraph::numToPop(previous->_parent) : 0;
                if (numToPop > 1) --numToPop;
                if (mState.getStateSetStackSize() < numToPop) return false;
                const auto insertPosition = mState.getStateSetStackSize() - numToPop;
                if (bin.getStateSet() != nullptr) mState.insertStateSet(insertPosition, bin.getStateSet());
                const ScopeExit restoreBin { [&] {
                    if (bin.getStateSet() != nullptr) mState.removeStateSet(insertPosition);
                } };
                auto* oldAncestor = previous && previous->_parent ? previous->_parent->_parent : nullptr;
                auto* newAncestor = leaf->_parent->_parent;
                osgUtil::StateGraph::moveStateGraph(mState, oldAncestor, newAncestor);
                const auto* leafState = leaf->_parent->getStateSet();
                if (leafState != nullptr) mState.pushStateSet(leafState);
                const ScopeExit restore { [&] {
                    if (leafState != nullptr) mState.popStateSet();
                    osgUtil::StateGraph::moveStateGraph(mState, newAncestor, oldAncestor);
                } };
                int eye = -1;
                const bool tagged = resolvedInt(mState, uniformQueryNames().stereoEye, eye);
                if (tagged && eye != 0 && eye != 1) return false;
                using View = Renderer::FirstPersonView;
                const auto view = !tagged ? View::Mono : eye == 0 ? View::LeftEye : View::RightEye;
                return mFirstPerson->targets->describeFirstPersonView(view, pointerIdentity(camera),
                    mState.getFrameStamp()->getFrameNumber(), request);
            }

            bool walkFirstPerson(osgUtil::RenderBin& bin, osgUtil::RenderLeaf*& previous,
                const FirstPersonBinCallback& callback)
            {
                using Operation = FirstPersonBinOperation;
                using Phase = Renderer::FirstPersonPhase;
                if (mFirstPersonPhase != Phase::Idle)
                    return failFirstPerson(bin, RejectReason::FirstPersonTraversalFailed);
                if (mFirstPerson == nullptr || mFirstPerson->renderInfo == nullptr)
                    return rejectBin(bin);
                const auto plan = callback.firstPersonPlan(bin, *mFirstPerson->renderInfo);
                if (plan.operation == Operation::Unsupported) return rejectBin(bin);
                const bool oldTransparent = mInsideTransparent;
                mInsideTransparent = plan.operation != Operation::Hands;
                const ScopeExit restoreTransparent { [&] { mInsideTransparent = oldTransparent; } };
                if (plan.operation == Operation::Ordinary)
                    return walkContents(bin, previous, bin.getStateSet(), false);
                if (plan.operation == Operation::Hands && emptyHandContents(bin))
                {
                    // No color or depth can be produced. Keep the scene target
                    // and previous leaf intact; run() still owns completion of
                    // any dynamic leaves elsewhere in the root callback.
#if defined(__PSL1GHT__)
                    static unsigned int emptyHandTrace = 0;
                    if (emptyHandTrace < 8U)
                    {
                        std::printf("OPENMW_PS3_FIRST_PERSON_EMPTY_BIN schema=1 ordinal=%u frame=%u bin=%d skipped=1\n",
                            ++emptyHandTrace, mState.getFrameStamp() != nullptr
                                ? mState.getFrameStamp()->getFrameNumber() : 0U, bin.getBinNum());
                        std::fflush(stdout);
                    }
#endif
                    return true;
                }
                Renderer::FirstPersonViewRequest request;
                if (!describeView(bin, previous, request))
                    return failFirstPerson(bin, RejectReason::FirstPersonTargetUnavailable);
                auto& targets = *mFirstPerson->targets;
                if (plan.operation == Operation::OpaqueSnapshot)
                {
                    if (!targets.captureOpaqueDepth(request))
                        return failFirstPerson(bin, RejectReason::FirstPersonTargetUnavailable);
                    ++mStats.opaqueDepthSnapshots;
                    return walkContents(bin, previous, bin.getStateSet(), false);
                }
                if (plan.depthStateSet == nullptr || plan.initialDepth == nullptr
                    || !targets.beginFirstPersonColor(request, plan.clearDepthStencil))
                    return failFirstPerson(bin, RejectReason::FirstPersonTargetUnavailable);
                ++mStats.firstPersonBins;
                mFirstPersonPhase = Phase::Color;
                mFirstPersonView = request.view;
                mFirstPersonInitialDepth = plan.initialDepth;
                bool restored = false;
                const ScopeExit restoreTargets { [&] {
                    if (!restored) targets.endFirstPersonPasses();
                    mFirstPersonPhase = Phase::Idle;
                    mFirstPersonInitialDepth = nullptr;
                } };
                const auto rejected = mStats.leavesRejected;
                const auto unsupported = mStats.unsupportedBins;
                if (!walkContents(bin, previous, bin.getStateSet(), false)
                    || mStats.leavesRejected != rejected || mStats.unsupportedBins != unsupported)
                    return failFirstPerson(bin, RejectReason::FirstPersonTraversalFailed);
                if (!targets.beginFirstPersonDepth())
                    return failFirstPerson(bin, RejectReason::FirstPersonTargetUnavailable);
                mFirstPersonPhase = Phase::OpaqueDepth;
                // This replaces the bin state, exactly as DepthClearCallback
                // does; leaf OVERRIDE/PROTECTED rules still apply normally.
                if (!walkContents(bin, previous, plan.depthStateSet, false)
                    || mStats.leavesRejected != rejected || mStats.unsupportedBins != unsupported)
                    return failFirstPerson(bin, RejectReason::FirstPersonTraversalFailed);
                restored = true;
                if (!targets.endFirstPersonPasses())
                    return failFirstPerson(bin, RejectReason::FirstPersonTargetUnavailable);
                return true;
            }

            bool walkContents(osgUtil::RenderBin& bin, osgUtil::RenderLeaf*& previous,
                const osg::StateSet* binState, bool singleTraversal)
            {

                unsigned int numToPop = previous ? osgUtil::StateGraph::numToPop(previous->_parent) : 0;
                if (numToPop > 1)
                    --numToPop;
                if (mState.getStateSetStackSize() < numToPop)
                {
                    reject(RejectReason::InvalidStateStack, previous, &bin);
                    mStats.aborted = true;
                    return false;
                }

                const unsigned int insertPosition = mState.getStateSetStackSize() - numToPop;
                if (binState != nullptr)
                    mState.insertStateSet(insertPosition, binState);

                const bool previousSingleTraversal = mInsideSingleTraversal;
                mInsideSingleTraversal = mInsideSingleTraversal || singleTraversal;
                const ScopeExit cleanup { [&]() {
                    if (binState != nullptr)
                        mState.removeStateSet(insertPosition);
                    mInsideSingleTraversal = previousSingleTraversal;
                } };

                auto child = bin.getRenderBinList().begin();
                for (; child != bin.getRenderBinList().end() && child->first < 0; ++child)
                {
                    if (!walkBin(*child->second, previous, false))
                    {
                        return false;
                    }
                }

                for (osgUtil::RenderLeaf* leaf : bin.getRenderLeafList())
                {
                    if (!visitLeaf(leaf, bin, previous))
                    {
                        return false;
                    }
                }

                for (osgUtil::StateGraph* graph : bin.getStateGraphList())
                {
                    if (graph == nullptr)
                        continue;
                    for (const osg::ref_ptr<osgUtil::RenderLeaf>& leaf : graph->_leaves)
                    {
                        if (!visitLeaf(leaf.get(), bin, previous))
                        {
                            return false;
                        }
                    }
                }

                for (; child != bin.getRenderBinList().end(); ++child)
                {
                    if (!walkBin(*child->second, previous, false))
                    {
                        return false;
                    }
                }

                return true;
            }

            bool visitLeaf(
                osgUtil::RenderLeaf* leaf, osgUtil::RenderBin& bin, osgUtil::RenderLeaf*& previous)
            {
                LeafPhaseScope timing(mLeafPhases);
                ++mStats.leavesVisited;
                if (mInsideSingleTraversal)
                    ++mStats.singleTraversalLeaves;
                if (mFirstPersonPhase == Renderer::FirstPersonPhase::Color)
                    ++mStats.firstPersonColorLeaves;
                else if (mFirstPersonPhase == Renderer::FirstPersonPhase::OpaqueDepth)
                    ++mStats.firstPersonDepthLeaves;
                if (leaf == nullptr)
                {
                    reject(RejectReason::NullLeaf, nullptr, &bin);
                    previous = nullptr;
                    return true;
                }
                if (leaf->_parent == nullptr)
                {
                    reject(RejectReason::MissingStateGraph, leaf, &bin);
                    previous = leaf;
                    return true;
                }

                timing.mark(LeafPhase::StateEnter);
                osgUtil::StateGraph* oldAncestor = previous && previous->_parent ? previous->_parent->_parent : nullptr;
                osgUtil::StateGraph* newAncestor = leaf->_parent->_parent;
                osgUtil::StateGraph::moveStateGraph(mState, oldAncestor, newAncestor);

                const osg::StateSet* leafState = leaf->_parent->getStateSet();
                if (leafState != nullptr)
                    mState.pushStateSet(leafState);
                previous = leaf;
                bool accepted = false;
                {
                    const ScopeExit popLeaf { [&] { if (leafState != nullptr) mState.popStateSet(); } };
                    accepted = resolveLeaf(*leaf, bin, timing);
                    timing.mark(LeafPhase::StateExit);
                }

                previous = leaf;
                return accepted;
            }

            bool resolveLeaf(const osgUtil::RenderLeaf& leaf, const osgUtil::RenderBin& bin, LeafPhaseScope& timing)
            {
                timing.mark(LeafPhase::Route);
                mCurrentWp1128TargetTree
                    = hasNamedStateSet(mState, Wp1128TargetTreeStateSetName);
                mCurrentEnvironmentRoute = resolvedEnvironmentRoute(mState, bin);
                const bool simpleWater
                    = hasNamedStateSet(mState, WaterEnvironmentStateSetName);
#if defined(__PSL1GHT__)
                traceWp999SkyLeafContract(
                    mState, leaf, bin, mCurrentEnvironmentRoute);
#endif
                observeEnvironmentLeaf(mCurrentEnvironmentRoute);
                const unsigned int terrainBlendDeepLayerOrdinal
                    = resolvedTerrainBlendDeepLayerOrdinal(mState);
                const bool wp1134ThirdLayerCandidate
                    = terrainBlendDeepLayerOrdinal == 3
                    && wp1134ThirdLayerProgramSelectionEnabled();
                const bool terrainWeightedBase = hasNamedStateSet(
                    mState, TerrainWeightedBaseEnvironmentStateSetName);
                // Every additive terrain layer uses the same two-texture
                // material contract. Historical diagnostic names selected only
                // the first few layers, leaving holes in towns with more layers.
                // Keep the exact sampler, blend, depth and program validation
                // below; a terrain label alone does not make a draw supported.
                const bool additiveTerrainLayer
                    = mCurrentEnvironmentRoute == EnvironmentRouteCategory::TerrainBlend
                    && modeEnabled(mState, GL_BLEND, false);
                const bool terrainBlendContract = terrainWeightedBase || hasNamedStateSet(
                    mState, TerrainBlendContractEnvironmentStateSetName)
                    || wp1134ThirdLayerCandidate || additiveTerrainLayer;
                if (ps3Wp967RouteSuppressed(mCurrentEnvironmentRoute))
                {
                    return rejectLeaf(
                        RejectReason::DiagnosticRouteSuppressed, leaf, bin);
                }
                const bool tes3mpRemoteActorUpdated = hasNamedStateSet(
                    mState, Tes3mpRemoteActorUpdatedStateSetName);
                const bool tes3mpRemoteActor = tes3mpRemoteActorUpdated
                    || hasNamedStateSet(mState, Tes3mpRemoteActorStateSetName);
                const auto* particle = dynamic_cast<const ParticleGeometryProvider*>(leaf._drawable.get());
                // The hand callback owns completion across both traversals.
                // Resource keys still validate array pointers and dirty counts;
                // drawable callbacks and unsupported geometry remain rejected.
                if (leaf._dynamic && !tes3mpRemoteActor && particle == nullptr
                    && mFirstPersonPhase == Renderer::FirstPersonPhase::Idle)
                    return rejectLeaf(RejectReason::DynamicDrawable, leaf, bin);
                if (!leaf._drawable.valid() || (leaf._drawable->asGeometry() == nullptr && particle == nullptr))
                    return rejectLeaf(RejectReason::UnsupportedDrawable, leaf, bin);
                if (leaf._drawable->getDrawCallback() != nullptr)
                    return rejectLeaf(RejectReason::DrawableCallback, leaf, bin);
                if (!leaf._projection.valid() || !leaf._modelview.valid())
                    return rejectLeaf(RejectReason::MissingMatrices, leaf, bin);

                timing.mark(LeafPhase::Geometry);
                const osg::Geometry* sourceGeometry = leaf._drawable->asGeometry();
                if (particle != nullptr)
                {
                    ++mStats.particleSystems;
                    if (mCurrentEnvironmentRoute != EnvironmentRouteCategory::None)
                        return rejectLeaf(RejectReason::UnsupportedParticleSystem, leaf, bin);
                    const auto* stamp = mState.getFrameStamp();
                    const auto snapshot = particle->prepareParticleGeometry(*leaf._modelview,
                        stamp != nullptr ? stamp->getFrameNumber() : 0);
                    if (snapshot.status == ParticleGeometryStatus::Empty)
                    {
                        ++mStats.emptyParticleSystems;
                        return true;
                    }
                    if (snapshot.status != ParticleGeometryStatus::Ready || snapshot.geometry == nullptr)
                        return rejectLeaf(RejectReason::UnsupportedParticleSystem, leaf, bin);
                    sourceGeometry = snapshot.geometry;
                }
                const osg::Geometry& geometry = *sourceGeometry;
                const osg::Array* positionArray = geometry.getVertexArray();
                if (positionArray == nullptr)
                    return rejectLeaf(RejectReason::MissingPositions, leaf, bin);
                const auto* positions = dynamic_cast<const osg::Vec3Array*>(positionArray);
                if (positions == nullptr || positions->empty())
                    return rejectLeaf(RejectReason::UnsupportedPositionArray, leaf, bin);

                const osg::Array* normalArray = geometry.getNormalArray();
                if (normalArray == nullptr)
                    return rejectLeaf(RejectReason::MissingNormals, leaf, bin);
                const auto* normals = dynamic_cast<const osg::Vec3Array*>(normalArray);
                if (normals == nullptr || normalArray->getBinding() != osg::Array::BIND_PER_VERTEX
                    || normals->size() < positions->size())
                    return rejectLeaf(RejectReason::UnsupportedNormalArray, leaf, bin);

                const osg::Array* texCoordArray = geometry.getTexCoordArray(0);
                const bool skyRoute
                    = mCurrentEnvironmentRoute == EnvironmentRouteCategory::Sky;
                int resolvedSkyPass = -1;
                if (skyRoute && (!resolvedInt(mState, uniformQueryNames().pass, resolvedSkyPass)
                        || resolvedSkyPass < 0 || resolvedSkyPass > 6))
                    return rejectLeaf(RejectReason::UnsupportedSkyPass, leaf, bin);
                const bool moonSkyPass = resolvedSkyPass == 3;
                const bool glareSkyPass = resolvedSkyPass == 6;
                const bool skyOverlay = glareSkyPass
                    || (resolvedSkyPass == 4 && bin.getBinNum() == 13);
                const bool ordinaryRoute = mCurrentEnvironmentRoute == EnvironmentRouteCategory::None
                    && !simpleWater && particle == nullptr;
                if (texCoordArray == nullptr && !skyRoute && !ordinaryRoute)
                    return rejectLeaf(RejectReason::MissingTexCoords, leaf, bin);
                const auto* texCoords
                    = dynamic_cast<const osg::Vec2Array*>(texCoordArray);
                if (texCoordArray != nullptr
                    && (texCoords == nullptr
                        || texCoordArray->getBinding()
                            != osg::Array::BIND_PER_VERTEX
                        || texCoords->size() < positions->size()))
                    return rejectLeaf(RejectReason::UnsupportedTexCoordArray, leaf, bin);

                ColorArrayFormat colorFormat = ColorArrayFormat::None;
                const osg::Array* colors = geometry.getColorArray();
                if (colors != nullptr)
                {
                    if (colors->getBinding() != osg::Array::BIND_PER_VERTEX
                        || colors->getNumElements() < positions->size())
                        return rejectLeaf(RejectReason::UnsupportedColorArray, leaf, bin);
                    if (dynamic_cast<const osg::Vec4Array*>(colors) != nullptr)
                        colorFormat = ColorArrayFormat::Float4;
                    else if (dynamic_cast<const osg::Vec4ubArray*>(colors) != nullptr)
                        colorFormat = ColorArrayFormat::UnsignedByte4;
                    else
                        return rejectLeaf(RejectReason::UnsupportedColorArray, leaf, bin);
                }

                if (geometry.getNumPrimitiveSets() == 0)
                    return rejectLeaf(RejectReason::MissingPrimitives, leaf, bin);

                timing.mark(LeafPhase::Bindings);
                const auto& textureMaps = mState.getTextureAttributeMapList();
                if (textureMaps.empty())
                    return rejectLeaf(RejectReason::MissingBaseTexture, leaf, bin);
                const auto* baseTexture = resolvedAttributeAs<osg::Texture2D>(
                    textureMaps[0], osg::StateAttribute::TEXTURE);
                if (baseTexture == nullptr)
                    return rejectLeaf(RejectReason::UnsupportedBaseTexture, leaf, bin);
                if (baseTexture->getImage() == nullptr)
                    return rejectLeaf(RejectReason::MissingBaseTexture, leaf, bin);
                const bool constantDiffuseCandidate = texCoords == nullptr && ordinaryRoute
                    && hasConstantWhiteDiffuseTexture(baseTexture)
                    && resolvedAttribute(textureMaps[0], osg::StateAttribute::TEXMAT) == nullptr
                    && resolvedAttribute(textureMaps[0], osg::StateAttribute::TEXGEN) == nullptr;
                // This is only a resource candidate. The finite sink still
                // requires the exact untextured shader before native lowering.
                if (texCoords == nullptr && !constantDiffuseCandidate
                    && (!skyRoute || baseTexture->getImage()->s() != 1
                        || baseTexture->getImage()->t() != 1))
                {
                    return rejectLeaf(RejectReason::MissingTexCoords, leaf, bin);
                }
                std::uint64_t activeTextureUnitMask = 1;
                for (std::size_t unit = 1; unit < textureMaps.size(); ++unit)
                {
                    if (resolvedAttribute(textureMaps[unit], osg::StateAttribute::TEXTURE) == nullptr)
                        continue;
                    if (unit >= 64)
                        return rejectLeaf(RejectReason::ExtraTextureUnit, leaf, bin);
                    activeTextureUnitMask |= std::uint64_t { 1 } << unit;
                }
                // Source view state can include a depth texture which the finite
                // terrain blend program does not sample. Keep source bindings intact
                // and describe only the two native material samplers downstream.
                std::uint64_t nativeTextureUnitMask = activeTextureUnitMask;
                const osg::Texture2D* blendTexture = nullptr;
                if (terrainBlendContract)
                {
                    if (textureMaps.size() <= 1
                        || resolvedAttribute(textureMaps[1],
                               osg::StateAttribute::TEXTURE) == nullptr)
                        return rejectLeaf(
                            RejectReason::MissingBlendTexture, leaf, bin);
                    blendTexture = resolvedAttributeAs<osg::Texture2D>(
                        textureMaps[1], osg::StateAttribute::TEXTURE);
                    if (blendTexture == nullptr)
                        return rejectLeaf(
                            RejectReason::UnsupportedBlendTexture, leaf, bin);
                    if (blendTexture->getImage() == nullptr)
                        return rejectLeaf(
                            RejectReason::MissingBlendTexture, leaf, bin);
                    int depthUnit = -1;
                    if (activeTextureUnitMask != 0x3U
                        && resolvedInt(mState, uniformQueryNames().opaqueDepthTextureUnit, depthUnit)
                        && depthUnit > 1 && depthUnit < 64
                        && activeTextureUnitMask == (0x3ULL | (std::uint64_t { 1 } << depthUnit)))
                    {
                        nativeTextureUnitMask = 0x3U;
#if defined(__PSL1GHT__)
                        traceTerrainGlobalDepthRouting(activeTextureUnitMask, depthUnit);
#endif
                    }
                    if (nativeTextureUnitMask != 0x3U)
                        return rejectLeaf(RejectReason::ExtraTextureUnit, leaf, bin);
                }

                if (moonSkyPass)
                {
                    if (textureMaps.size() <= 1)
                        return rejectLeaf(RejectReason::MissingBlendTexture, leaf, bin);
                    blendTexture = resolvedAttributeAs<osg::Texture2D>(textureMaps[1], osg::StateAttribute::TEXTURE);
                    if (blendTexture == nullptr || blendTexture->getImage() == nullptr)
                        return rejectLeaf(RejectReason::MissingBlendTexture, leaf, bin);
                }

                const auto& ShadowSamplerNames = uniformQueryNames().shadowSamplers;
                const auto& ShadowMatrixNames = uniformQueryNames().shadowMatrices;
                std::array<ResolvedShadowBinding, 3> shadowBindings {};
                std::uint8_t shadowBindingCount = 0;
                std::uint8_t shadowSamplerUniformMask = 0;
                std::uint8_t shadowSamplerValueMask = 0;
                std::uint8_t shadowMatrixUniformMask = 0;
                std::uint8_t shadowMatrixValueMask = 0;
                std::uint8_t shadowTextureMask = 0;
                for (std::size_t cascade = 0; cascade < shadowBindings.size(); ++cascade)
                {
                    const osg::Uniform* sampler
                        = resolvedUniform(mState, ShadowSamplerNames[cascade]);
                    const osg::Uniform* matrix
                        = resolvedUniform(mState, ShadowMatrixNames[cascade]);
                    int sourceUnit = -1;
                    osg::Matrixf shadowMatrix;
                    const std::uint8_t bit = static_cast<std::uint8_t>(1U << cascade);
                    if (sampler != nullptr)
                        shadowSamplerUniformMask |= bit;
                    if (matrix != nullptr)
                        shadowMatrixUniformMask |= bit;
                    if (sampler == nullptr || !sampler->get(sourceUnit))
                        continue;
                    shadowSamplerValueMask |= bit;
                    if (sourceUnit <= 0 || static_cast<std::size_t>(sourceUnit) >= textureMaps.size())
                        continue;
                    const auto* texture = resolvedAttributeAs<osg::Texture2D>(
                        textureMaps[static_cast<std::size_t>(sourceUnit)], osg::StateAttribute::TEXTURE);
                    if (texture == nullptr)
                        continue;
                    shadowTextureMask |= bit;
                    ResolvedShadowBinding& binding = shadowBindings[cascade];
                    binding.textureIdentity = pointerIdentity(texture);
                    binding.sourceTextureUnit = static_cast<std::uint32_t>(sourceUnit);
                    binding.texture = texture;
                    ++shadowBindingCount;
                    if (matrix != nullptr && matrix->get(shadowMatrix))
                    {
                        shadowMatrixValueMask |= bit;
                        copyMatrix(shadowMatrix, binding.matrix);
                    }
                }

                const auto* program = resolvedAttributeAs<osg::Program>(
                    mState.getAttributeMap(), osg::StateAttribute::PROGRAM);
                if (program == nullptr)
                    return rejectLeaf(RejectReason::MissingProgram, leaf, bin);
#if defined(__PSL1GHT__)
                if (wp1134ThirdLayerCandidate
                    && !wp1134ThirdLayerProgramSelected(mState, program))
                {
                    traceWp977TerrainBlendDeepRejection(mState,
                        geometry, leaf, textureMaps, baseTexture, program,
                        activeTextureUnitMask, terrainBlendDeepLayerOrdinal);
                    return rejectLeaf(RejectReason::BlendingEnabled, leaf, bin);
                }
#endif

                std::uint8_t skyPass = 0xffU;
                float skyOpacity = 1.f;
                if (skyRoute)
                {
                    skyPass = static_cast<std::uint8_t>(resolvedSkyPass);
                    if ((skyPass == 1 || skyPass == 2)
                        && !resolvedFloat(mState, uniformQueryNames().opacity, skyOpacity))
                    {
                        return rejectLeaf(
                            RejectReason::MissingSkyOpacity, leaf, bin);
                    }
                    if (!std::isfinite(skyOpacity)
                        || skyOpacity < 0.f || skyOpacity > 1.f)
                    {
                        return rejectLeaf(
                            RejectReason::MissingSkyOpacity, leaf, bin);
                    }
                    if ((skyPass == 0) != (texCoords == nullptr))
                    {
                        return rejectLeaf(
                            RejectReason::UnsupportedSkyPass, leaf, bin);
                    }
                }

                osg::Vec4f moonBlend;
                osg::Vec4f atmosphereFade;
                if (moonSkyPass)
                {
                    static const std::string moonBlendName = "moonBlend";
                    static const std::string atmosphereFadeName = "atmosphereFade";
                    const auto* tint = resolvedUniform(mState, moonBlendName);
                    const auto* fade = resolvedUniform(mState, atmosphereFadeName);
                    if (!tint || !tint->get(moonBlend) || !fade || !fade->get(atmosphereFade)
                        || !moonBlend.valid() || !atmosphereFade.valid()
                        || atmosphereFade.a() < 0.f || atmosphereFade.a() > 1.f)
                        return rejectLeaf(RejectReason::MissingSkyOpacity, leaf, bin);
                }

                timing.mark(LeafPhase::Raster);
                const bool blendingEnabled
                    = modeEnabled(mState, GL_BLEND, false);
                // NIF NoSorter particles inherit the admitted parent bin.
                // Their provider contract does not depend on a sorting callback.
                const bool ordinaryAlpha = blendingEnabled && (mInsideSingleTraversal || mInsideTransparent
                    || mFirstPersonPhase != Renderer::FirstPersonPhase::Idle || particle != nullptr)
                    && mCurrentEnvironmentRoute == EnvironmentRouteCategory::None && !simpleWater;
                if (blendingEnabled && !terrainBlendContract && !skyRoute
                    && !simpleWater && !ordinaryAlpha)
                {
                    if (mCurrentEnvironmentRoute
                        == EnvironmentRouteCategory::TerrainBlend)
                    {
                        traceWp974TerrainBlendBridgeRejection(mState,
                            geometry, leaf, textureMaps, baseTexture, program,
                            activeTextureUnitMask);
                        traceWp977TerrainBlendDeepRejection(mState,
                            geometry, leaf, textureMaps, baseTexture, program,
                            activeTextureUnitMask,
                            terrainBlendDeepLayerOrdinal);
                    }
                    return rejectLeaf(RejectReason::BlendingEnabled, leaf, bin);
                }
                Renderer::NativeBlendMode blendMode
                    = Renderer::NativeBlendMode::Disabled;
                if (simpleWater)
                    blendMode = Renderer::NativeBlendMode::Alpha;
                else if (skyRoute || ordinaryAlpha)
                {
                    const auto* blend = resolvedAttributeAs<osg::BlendFunc>(
                        mState.getAttributeMap(), osg::StateAttribute::BLENDFUNC);
                    const bool particleAdditive = particle != nullptr && ordinaryAlpha && blend != nullptr
                        && blend->getDestinationRGB() == osg::BlendFunc::ONE
                        && blend->getDestinationAlpha() == osg::BlendFunc::ONE;
                    const auto destination = particleAdditive || glareSkyPass
                        ? osg::BlendFunc::ONE : osg::BlendFunc::ONE_MINUS_SRC_ALPHA;
                    const auto source = moonSkyPass ? osg::BlendFunc::ONE : osg::BlendFunc::SRC_ALPHA;
                    if (!blendingEnabled || blend == nullptr
                        || blend->getSourceRGB() != source
                        || blend->getDestinationRGB() != destination
                        || blend->getSourceAlpha() != source
                        || blend->getDestinationAlpha() != destination)
                    {
                        return rejectLeaf(
                            RejectReason::UnsupportedBlendFunction, leaf, bin);
                    }
                    blendMode = moonSkyPass ? Renderer::NativeBlendMode::PremultipliedAlpha
                        : particleAdditive || glareSkyPass
                            ? Renderer::NativeBlendMode::Additive : Renderer::NativeBlendMode::Alpha;
                    if (ordinaryAlpha)
                    {
                        const auto* equation = resolvedAttributeAs<osg::BlendEquation>(
                            mState.getAttributeMap(), osg::StateAttribute::BLENDEQUATION);
                        if (equation != nullptr && (equation->getEquationRGB() != osg::BlendEquation::FUNC_ADD
                                || equation->getEquationAlpha() != osg::BlendEquation::FUNC_ADD))
                            return rejectLeaf(RejectReason::UnsupportedBlendFunction, leaf, bin);
                    }
                }
                else if (terrainBlendContract)
                {
                    const auto* blend = resolvedAttributeAs<osg::BlendFunc>(
                        mState.getAttributeMap(), osg::StateAttribute::BLENDFUNC);
                    const auto destination = terrainWeightedBase
                        ? osg::BlendFunc::ZERO : osg::BlendFunc::ONE;
                    if (!blendingEnabled || blend == nullptr
                        || blend->getSourceRGB() != osg::BlendFunc::SRC_ALPHA
                        || blend->getSourceAlpha() != osg::BlendFunc::SRC_ALPHA
                        || blend->getDestinationRGB() != destination
                        || blend->getDestinationAlpha() != destination)
                    {
                        return rejectLeaf(
                            RejectReason::UnsupportedBlendFunction, leaf, bin);
                    }
                    blendMode = terrainWeightedBase
                        ? Renderer::NativeBlendMode::WeightedReplace
                        : Renderer::NativeBlendMode::Additive;
                }
                if (modeEnabled(mState, GL_ALPHA_TEST, false))
                    return rejectLeaf(RejectReason::AlphaTestEnabled, leaf, bin);

                const auto* depth = resolvedAttributeAs<osg::Depth>(
                    mState.getAttributeMap(), osg::StateAttribute::DEPTH);
                if (depth == nullptr && mFirstPersonInitialDepth != nullptr)
                {
                    depth = dynamic_cast<const osg::Depth*>(mState.getGlobalDefaultAttribute(osg::StateAttribute::DEPTH));
                    if (depth == nullptr) depth = mFirstPersonInitialDepth;
                }
                const bool depthWrite = depth == nullptr || depth->getWriteMask();
                if (terrainWeightedBase && (depth == nullptr || !depthWrite
                        || !modeEnabled(mState, GL_DEPTH_TEST, true)
                        || depth->getFunction() != osg::Depth::LEQUAL))
                    return rejectLeaf(RejectReason::UnsupportedDepthFunction, leaf, bin);
                if (terrainBlendContract && !terrainWeightedBase
                    && (depth == nullptr || !modeEnabled(mState, GL_DEPTH_TEST, true)
                        || depth->getFunction() != osg::Depth::EQUAL))
                    return rejectLeaf(RejectReason::UnsupportedDepthFunction, leaf, bin);
                if (!depthWrite && !skyRoute && !simpleWater && !ordinaryAlpha)
                    return rejectLeaf(RejectReason::DepthWriteDisabled, leaf, bin);
                if (ordinaryAlpha && !modeEnabled(mState, GL_DEPTH_TEST, true))
                    return rejectLeaf(RejectReason::UnsupportedDepthFunction, leaf, bin);
                if (skyRoute
                    && (depth == nullptr || depthWrite
                        || modeEnabled(mState, GL_DEPTH_TEST, false) == skyOverlay
                        || depth->getFunction() != osg::Depth::LEQUAL))
                {
                    return rejectLeaf(
                        RejectReason::UnsupportedDepthFunction, leaf, bin);
                }
                if (depth != nullptr && depth->getFunction() != osg::Depth::LESS
                    && depth->getFunction() != osg::Depth::LEQUAL
                    && depth->getFunction() != osg::Depth::GREATER
                    && depth->getFunction() != osg::Depth::GEQUAL
                    && !(terrainBlendContract
                        && depth->getFunction() == osg::Depth::EQUAL))
                    return rejectLeaf(RejectReason::UnsupportedDepthFunction, leaf, bin);

                DepthCompare depthCompare = DepthCompare::Less;
                float depthNear = 0.f;
                float depthFar = 1.f;
                if (depth != nullptr)
                {
                    switch (depth->getFunction())
                    {
                        case osg::Depth::LESS: depthCompare = DepthCompare::Less; break;
                        case osg::Depth::LEQUAL: depthCompare = DepthCompare::LessOrEqual; break;
                        case osg::Depth::GREATER: depthCompare = DepthCompare::Greater; break;
                        case osg::Depth::GEQUAL: depthCompare = DepthCompare::GreaterOrEqual; break;
                        case osg::Depth::EQUAL: depthCompare = DepthCompare::Equal; break;
                        default: break;
                    }
                    depthNear = static_cast<float>(std::clamp(depth->getZNear(), 0.0, 1.0));
                    depthFar = static_cast<float>(std::clamp(depth->getZFar(), 0.0, 1.0));
                }
                const bool cullFace = modeEnabled(mState, GL_CULL_FACE, false);
                CullMode cullMode = CullMode::None;
                if (cullFace)
                {
                    cullMode = CullMode::Back;
                    const auto* cull = resolvedAttributeAs<osg::CullFace>(
                        mState.getAttributeMap(), osg::StateAttribute::CULLFACE);
                    if (cull != nullptr)
                    {
                        switch (cull->getMode())
                        {
                            case osg::CullFace::FRONT: cullMode = CullMode::Front; break;
                            case osg::CullFace::BACK: cullMode = CullMode::Back; break;
                            case osg::CullFace::FRONT_AND_BACK: cullMode = CullMode::FrontAndBack; break;
                        }
                    }
                }
                FrontWinding frontWinding = FrontWinding::CounterClockwise;
                const auto* frontFace = resolvedAttributeAs<osg::FrontFace>(
                    mState.getAttributeMap(), osg::StateAttribute::FRONTFACE);
                if (frontFace != nullptr && frontFace->getMode() == osg::FrontFace::CLOCKWISE)
                    frontWinding = FrontWinding::Clockwise;

                timing.mark(LeafPhase::Lighting);
                const ResolvedWorldState worldState = resolveWorldState(mState);
                timing.mark(LeafPhase::View);
                int stereoEye = -1;
                const bool hasStereoEye = resolvedInt(mState, uniformQueryNames().stereoEye, stereoEye);
                const bool taggedStereoEye
                    = hasStereoEye && (stereoEye == 0 || stereoEye == 1);
                if (mFirstPersonPhase != Renderer::FirstPersonPhase::Idle)
                {
                    using View = Renderer::FirstPersonView;
                    const auto view = !taggedStereoEye ? View::Mono : stereoEye == 0 ? View::LeftEye : View::RightEye;
                    if ((hasStereoEye && !taggedStereoEye) || view != mFirstPersonView)
                        return failFirstPerson(bin, RejectReason::FirstPersonViewMismatch);
                }
                Renderer::NativeViewport viewport;
                const auto* osgViewport = resolvedAttributeAs<osg::Viewport>(
                    mState.getAttributeMap(), osg::StateAttribute::VIEWPORT);
                if (osgViewport != nullptr
                    && !captureRectangle(*osgViewport, viewport))
                    return rejectLeaf(RejectReason::InvalidViewport, leaf, bin);
                if (mRenderStageViewport != nullptr)
                {
                    Renderer::NativeViewport stageViewport;
                    if (!captureRectangle(*mRenderStageViewport, stageViewport))
                        return rejectLeaf(RejectReason::InvalidViewport, leaf, bin);
                    const Renderer::NativeViewport capturedViewport = viewport;
                    viewport = taggedStereoEye
                        ? Renderer::routeTaggedStereoViewport(capturedViewport,
                            stageViewport, static_cast<std::uint8_t>(stereoEye))
                        : Renderer::repairStaleStereoViewport(
                            capturedViewport, stageViewport);
#if defined(__PSL1GHT__)
                    if (viewport != capturedViewport)
                    {
                        static std::uint32_t repairOrdinal = 0;
                        if (repairOrdinal < 8U)
                        {
                            ++repairOrdinal;
                            std::printf(
                                "OPENMW_PS3_STEREO_VIEWPORT_REPAIR schema=1 "
                                "ordinal=%u captured=%u,%u,%u,%u "
                                "stage=%u,%u,%u,%u eye=%d tagged=%u applied=1\n",
                                repairOrdinal,
                                capturedViewport.x, capturedViewport.y,
                                capturedViewport.width, capturedViewport.height,
                                stageViewport.x, stageViewport.y,
                                stageViewport.width, stageViewport.height,
                                stereoEye, taggedStereoEye ? 1U : 0U);
                            std::fflush(stdout);
                        }
                    }
#endif
                }
                Renderer::NativeScissor scissor;
                const auto* osgScissor = resolvedAttributeAs<osg::Scissor>(
                    mState.getAttributeMap(), osg::StateAttribute::SCISSOR);
                if (osgScissor != nullptr
                    && !captureRectangle(*osgScissor, scissor))
                    return rejectLeaf(RejectReason::InvalidScissor, leaf, bin);

                timing.mark(LeafPhase::Indices);
                for (unsigned int primitiveIndex = 0; primitiveIndex < geometry.getNumPrimitiveSets(); ++primitiveIndex)
                {
                    const osg::PrimitiveSet* primitives = geometry.getPrimitiveSet(primitiveIndex);
                    const RejectReason reason = validatePrimitive(primitives, positions->size());
                    if (reason != RejectReason::None)
                        return rejectLeaf(reason, leaf, bin, primitiveIndex);
                }

                timing.mark(LeafPhase::DrawPrepare);
                const auto* material = resolvedAttributeAs<osg::Material>(
                    mState.getAttributeMap(), osg::StateAttribute::MATERIAL);
                std::array<float, 16> textureMatrix {};
                textureMatrix[0] = 1.f;
                textureMatrix[5] = 1.f;
                textureMatrix[10] = 1.f;
                textureMatrix[15] = 1.f;
                const auto* texMat = resolvedAttributeAs<osg::TexMat>(
                    textureMaps[0], osg::StateAttribute::TEXMAT);
                if (texMat != nullptr)
                    copyMatrix(texMat->getMatrix(), textureMatrix);
#if defined(__PSL1GHT__)
                if (simpleWater && texMat != nullptr)
                {
                    static bool waterUvDriftReported = false;
                    const float uOffset = textureMatrix[3];
                    const float vOffset = textureMatrix[7];
                    if (!waterUvDriftReported
                        && (std::fabs(uOffset) > 0.000001f
                            || std::fabs(vOffset) > 0.000001f))
                    {
                        waterUvDriftReported = true;
                        std::printf(
                            "OPENMW_PS3_WP1203_WATER_UV_DRIFT_NATIVE schema=1 "
                            "matrix_nonidentity=1 u_offset=%.8f v_offset=%.8f "
                            "packet_path=native_world extra_draws=0 extra_textures=0 rtt=0\n",
                            static_cast<double>(uOffset), static_cast<double>(vOffset));
                        std::fflush(stdout);
                    }
                }
#endif
                std::array<float, 16> blendTextureMatrix {};
                blendTextureMatrix[0] = 1.f;
                blendTextureMatrix[5] = 1.f;
                blendTextureMatrix[10] = 1.f;
                blendTextureMatrix[15] = 1.f;
                if (terrainBlendContract)
                {
                    const auto* blendTexMat = resolvedAttributeAs<osg::TexMat>(
                        textureMaps[1], osg::StateAttribute::TEXMAT);
                    if (blendTexMat != nullptr)
                        copyMatrix(blendTexMat->getMatrix(), blendTextureMatrix);
                }
                const auto* colorMask = dynamic_cast<const osg::ColorMask*>(
                    resolvedStateSetAttribute(mState, osg::StateAttribute::COLORMASK, 0));
                const auto resolvedColorMask = colorMask != nullptr
                    ? Renderer::colorWriteMask(colorMask->getRedMask(), colorMask->getGreenMask(),
                        colorMask->getBlueMask(), colorMask->getAlphaMask())
                    : Renderer::ColorWriteAll;

                for (unsigned int primitiveIndex = 0; primitiveIndex < geometry.getNumPrimitiveSets(); ++primitiveIndex)
                {
                    const osg::PrimitiveSet* primitives = geometry.getPrimitiveSet(primitiveIndex);
                    ResolvedDraw draw;
                    draw.sequence = mNextSequence++;
                    draw.meshIdentity = pointerIdentity(&geometry);
                    draw.materialIdentity = pointerIdentity(material);
                    draw.textureIdentity = pointerIdentity(baseTexture);
                    draw.blendTextureIdentity = pointerIdentity(blendTexture);
                    draw.programIdentity = pointerIdentity(program);
                    draw.traversalOrder = leaf._traversalOrderNumber;
                    draw.primitiveSet = primitiveIndex;
                    draw.first = primitiveFirst(*primitives);
                    draw.count = primitives->getNumIndices();
                    draw.activeTextureUnitMask = nativeTextureUnitMask;
                    draw.shadowBindingCount = shadowBindingCount;
                    draw.shadowSamplerUniformMask = shadowSamplerUniformMask;
                    draw.shadowSamplerValueMask = shadowSamplerValueMask;
                    draw.shadowMatrixUniformMask = shadowMatrixUniformMask;
                    draw.shadowMatrixValueMask = shadowMatrixValueMask;
                    draw.shadowTextureMask = shadowTextureMask;
                    draw.binNumber = bin.getBinNum();
                    draw.indexed = primitives->getDrawElements() != nullptr;
                    draw.depthTest = modeEnabled(mState, GL_DEPTH_TEST, false);
                    draw.depthWrite = depthWrite;
                    draw.colorWriteMask = resolvedColorMask;
                    draw.cullFace = cullFace;
                    draw.depthCompare = depthCompare;
                    draw.blendMode = blendMode;
                    draw.cullMode = cullMode;
                    draw.frontWinding = frontWinding;
                    draw.depthNear = depthNear;
                    draw.depthFar = depthFar;
                    draw.lights = worldState.lights;
                    draw.lightCount = worldState.lightCount;
                    draw.emissiveMultiplier = worldState.emissiveMultiplier;
                    draw.specularStrength = worldState.specularStrength;
                    draw.alphaRef = worldState.alphaRef;
                    draw.alphaTest = false;
                    draw.wp1128TargetTree = mCurrentWp1128TargetTree;
                    draw.simpleWater = simpleWater;
                    draw.singleTraversal = mInsideSingleTraversal;
                    draw.particle = particle != nullptr;
                    draw.skyPass = skyPass;
                    draw.skyOpacity = skyOpacity;
                    if (moonSkyPass)
                    {
                        std::copy_n(moonBlend.ptr(), 4, draw.moonBlend.begin());
                        std::copy_n(atmosphereFade.ptr(), 4, draw.atmosphereFade.begin());
                    }
                    draw.tes3mpRemoteActor = tes3mpRemoteActor;
                    draw.tes3mpRemoteActorUpdated
                        = tes3mpRemoteActorUpdated;
                    draw.environmentRoute = mCurrentEnvironmentRoute;
                    draw.viewport = viewport;
                    draw.scissor = scissor;
                    draw.colorFormat = colorFormat;
                    draw.geometry = &geometry;
                    draw.primitives = primitives;
                    draw.positions = positions;
                    draw.normals = normals;
                    draw.texCoords = texCoords;
                    draw.colors = colors;
                    draw.material = material;
                    draw.baseTexture = baseTexture;
                    draw.blendTexture = blendTexture;
                    draw.program = program;
                    draw.shadowBindings = shadowBindings;
                    copyMatrix(*leaf._projection, draw.projection);
                    copyMatrix(*leaf._modelview, draw.modelView);
                    draw.textureMatrix = textureMatrix;
                    draw.blendTextureMatrix = blendTextureMatrix;
                    draw.frameState = worldState.frame;
                    timing.mark(LeafPhase::SinkEmit);
                    const bool emitted = mSink.emit(draw);
                    timing.mark(LeafPhase::DrawPrepare);
                    if (!emitted)
                    {
                        observeEnvironmentReject(
                            mCurrentEnvironmentRoute, RejectReason::SinkRejected);
                        reject(RejectReason::SinkRejected, &leaf, &bin, primitiveIndex);
                        mStats.aborted = true;
                        return false;
                    }
                    observeEnvironmentDraw(mCurrentEnvironmentRoute);
                    ++mStats.drawsEmitted;
                    if (!taggedStereoEye)
                        ++mStats.untaggedDrawsEmitted;
                    else if (stereoEye == 0)
                        ++mStats.stereoLeftDrawsEmitted;
                    else
                        ++mStats.stereoRightDrawsEmitted;
                }
                return true;
            }

            bool rejectLeaf(RejectReason reason, const osgUtil::RenderLeaf& leaf,
                const osgUtil::RenderBin& bin, std::uint32_t primitiveSet = 0)
            {
                observeEnvironmentReject(mCurrentEnvironmentRoute, reason);
                reject(reason, &leaf, &bin, primitiveSet,
                    mCurrentWp1128TargetTree);
                return true;
            }

            void observeEnvironmentLeaf(EnvironmentRouteCategory category)
            {
                switch (category)
                {
                    case EnvironmentRouteCategory::Sky:
                        ++mStats.skyLeavesVisited;
                        break;
                    case EnvironmentRouteCategory::TerrainBase:
                        ++mStats.terrainBaseLeavesVisited;
                        break;
                    case EnvironmentRouteCategory::TerrainBlend:
                        ++mStats.terrainBlendLeavesVisited;
                        break;
                    case EnvironmentRouteCategory::None:
                        break;
                }
            }

            void observeEnvironmentReject(
                EnvironmentRouteCategory category, RejectReason reason)
            {
                switch (category)
                {
                    case EnvironmentRouteCategory::Sky:
                        ++mStats.skyLeavesRejected;
                        mStats.skyLastReject = reason;
                        if (mStats.skyRejectReasonCount
                            < mStats.skyRejectReasons.size())
                        {
                            mStats.skyRejectReasons[mStats.skyRejectReasonCount]
                                = reason;
                        }
                        ++mStats.skyRejectReasonCount;
                        break;
                    case EnvironmentRouteCategory::TerrainBase:
                        ++mStats.terrainBaseLeavesRejected;
                        mStats.terrainBaseLastReject = reason;
                        break;
                    case EnvironmentRouteCategory::TerrainBlend:
                        ++mStats.terrainBlendLeavesRejected;
                        mStats.terrainBlendLastReject = reason;
                        break;
                    case EnvironmentRouteCategory::None:
                        break;
                }
            }

            void observeEnvironmentDraw(EnvironmentRouteCategory category)
            {
                switch (category)
                {
                    case EnvironmentRouteCategory::Sky:
                        ++mStats.skyDrawsEmitted;
                        break;
                    case EnvironmentRouteCategory::TerrainBase:
                        ++mStats.terrainBaseDrawsEmitted;
                        break;
                    case EnvironmentRouteCategory::TerrainBlend:
                        ++mStats.terrainBlendDrawsEmitted;
                        break;
                    case EnvironmentRouteCategory::None:
                        break;
                }
            }

            RejectReason validatePrimitive(const osg::PrimitiveSet* primitives, std::size_t vertexCount)
            {
                if (primitives == nullptr || primitives->getMode() != osg::PrimitiveSet::TRIANGLES)
                    return RejectReason::UnsupportedPrimitiveMode;
                if (primitives->getNumInstances() != 0)
                    return RejectReason::UnsupportedPrimitiveType;
                const unsigned int count = primitives->getNumIndices();
                if (count == 0 || count % 3 != 0)
                    return RejectReason::InvalidPrimitiveRange;

                if (const auto* arrays = dynamic_cast<const osg::DrawArrays*>(primitives))
                {
                    if (arrays->getFirst() < 0
                        || static_cast<std::uint64_t>(arrays->getFirst()) + arrays->getCount() > vertexCount)
                        return RejectReason::InvalidPrimitiveRange;
                    return RejectReason::None;
                }

                const auto* elements = dynamic_cast<const osg::DrawElementsUShort*>(primitives);
                if (elements == nullptr)
                    return RejectReason::UnsupportedPrimitiveType;
                if (mPrimitiveValidation != nullptr)
                    return mPrimitiveValidation->inRange(*elements, vertexCount)
                        ? RejectReason::None : RejectReason::IndexOutOfRange;
                for (const unsigned short index : *elements)
                {
                    if (index >= vertexCount)
                        return RejectReason::IndexOutOfRange;
                }
                return RejectReason::None;
            }

            static std::uint32_t primitiveFirst(const osg::PrimitiveSet& primitives)
            {
                if (const auto* arrays = dynamic_cast<const osg::DrawArrays*>(&primitives))
                    return static_cast<std::uint32_t>(arrays->getFirst());
                return 0;
            }

            osg::State& mState;
            ResolvedDrawSink& mSink;
            const osgUtil::RenderBin::DrawCallback* mRootCallback = nullptr;
            const FirstPersonExtractionContext* mFirstPerson = nullptr;
            PrimitiveValidationCache* mPrimitiveValidation = nullptr;
            LeafPhaseTotals* mLeafPhases = nullptr;
            osgUtil::RenderBin* mRootBin = nullptr;
            Renderer::FirstPersonPhase mFirstPersonPhase = Renderer::FirstPersonPhase::Idle;
            Renderer::FirstPersonView mFirstPersonView = Renderer::FirstPersonView::Mono;
            const osg::Depth* mFirstPersonInitialDepth = nullptr;
            const osg::Viewport* mRenderStageViewport = nullptr;
            ExtractionStats mStats {};
            std::uint64_t mNextSequence = 0;
            EnvironmentRouteCategory mCurrentEnvironmentRoute
                = EnvironmentRouteCategory::None;
            bool mCurrentWp1128TargetTree = false;
            bool mInsideSingleTraversal = false;
            bool mInsideTransparent = false;
        };
    }

    namespace
    {
        void appendMatrixHash(std::uint64_t& hash,
            const std::array<float, 16>& matrix) noexcept
        {
            for (const float value : matrix)
            {
                std::uint32_t bits = 0;
                static_assert(sizeof(bits) == sizeof(value));
                std::memcpy(&bits, &value, sizeof(bits));
                for (unsigned shift = 0; shift < 32; shift += 8)
                {
                    hash ^= (bits >> shift) & 0xffU;
                    hash *= 1099511628211ULL;
                }
            }
        }
    }

    std::uint64_t resolvedDrawMatrixHash(const ResolvedDraw& draw) noexcept
    {
        std::uint64_t hash = 1469598103934665603ULL;
        appendMatrixHash(hash, draw.projection);
        appendMatrixHash(hash, draw.modelView);
        return hash;
    }

    std::uint64_t resolvedDrawProjectionHash(const ResolvedDraw& draw) noexcept
    {
        std::uint64_t hash = 1469598103934665603ULL;
        appendMatrixHash(hash, draw.projection);
        return hash;
    }

    ExtractionStats extractRenderBin(osgUtil::RenderBin& root, osg::State& state,
        osgUtil::RenderLeaf*& previous, ResolvedDrawSink& sink,
        const osgUtil::RenderBin::DrawCallback* rootCallback,
        const FirstPersonExtractionContext* firstPerson)
    {
        return Extractor(state, sink, rootCallback, firstPerson).run(root, previous);
    }

    ExtractionStats extractRenderBinCached(osgUtil::RenderBin& root, osg::State& state,
        osgUtil::RenderLeaf*& previous, ResolvedDrawSink& sink,
        PrimitiveValidationCache& validation,
        const osgUtil::RenderBin::DrawCallback* rootCallback,
        const FirstPersonExtractionContext* firstPerson, LeafPhaseTotals* phases)
    {
        return Extractor(state, sink, rootCallback, firstPerson, &validation, phases).run(root, previous);
    }

    osg::ref_ptr<osgUtil::RenderBin> installWorldRenderBinPrototype(ResolvedDrawSink& sink)
    {
        osg::ref_ptr<osgUtil::RenderBin> prototype = new osgUtil::RenderBin;
        prototype->setDrawCallback(new RenderBinDrawCallback(sink));
        osgUtil::RenderBin::addRenderBinPrototype(WorldRenderBinName, prototype);
        return prototype;
    }

    void routeToWorldRenderBin(osg::StateSet& stateSet)
    {
        stateSet.setRenderBinDetails(0, WorldRenderBinName);
    }

    void RenderBinDrawCallback::drawImplementation(
        osgUtil::RenderBin* bin, osg::RenderInfo& renderInfo, osgUtil::RenderLeaf*& previous)
    {
        if (bin == nullptr || renderInfo.getState() == nullptr)
        {
            mLastStats = {};
            mLastStats.aborted = true;
            mSink.reject({ RejectReason::InvalidStateStack, nullptr, bin, 0 });
            return;
        }
        mLastStats = extractRenderBin(*bin, *renderInfo.getState(), previous, mSink, this);
    }
}
