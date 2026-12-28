#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <span>

#include "../shader_pack/ShaderPermutationCatalog.hpp"
#include "NativeColorWriteMask.hpp"

namespace OpenMWPS3::Renderer
{
    enum class NativeResourceClass : std::uint8_t
    {
        World,
        FixedUi,
    };

    enum class NativeBackendRejectReason : std::uint8_t
    {
        None,
        Unknown,
        InvalidRequest,
        RetirementBudget,
        ResidentSlots,
        AllocationFailed,
        AddressTranslationFailed,
        FrameInactive,
        ResourceMissing,
        InvalidPacket,
        CommandBuffer,
        TextureBinding,
    };

    enum class DepthCompare : std::uint8_t
    {
        Less,
        LessOrEqual,
        Greater,
        GreaterOrEqual,
        Equal,
    };

    enum class CullMode : std::uint8_t
    {
        None,
        Front,
        Back,
        FrontAndBack,
    };

    enum class FrontWinding : std::uint8_t
    {
        CounterClockwise,
        Clockwise,
    };

    enum class SourceTextureEncoding : std::uint8_t
    {
        Rgba8,
        Bgra8,
        Rgb8,
        Bgr8,
        Luminance8,
        LuminanceAlpha8,
        Alpha8,
        Bc1Rgb,
        Bc1Rgba,
        Bc2,
        Bc3,
    };

    enum class NativeTextureEncoding : std::uint8_t
    {
        Argb8,
        Dxt1,
        Dxt23,
        Dxt45,
    };

    enum class NativeWrapMode : std::uint8_t
    {
        Repeat,
        MirroredRepeat,
        ClampToEdge,
    };

    enum class NativeFilterMode : std::uint8_t
    {
        Nearest,
        Linear,
        LinearMipmapNearest,
    };

    enum class NativeBlendMode : std::uint8_t
    {
        Disabled,
        Alpha,
        PremultipliedAlpha,
        Additive,
        // Terrain's first weighted layer replaces the destination: SRC_ALPHA, ZERO.
        WeightedReplace,
    };

    struct NativeScissor
    {
        std::uint16_t x = 0;
        std::uint16_t y = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        bool enabled = false;

        bool operator==(const NativeScissor&) const = default;
    };

    struct NativeViewport
    {
        std::uint16_t x = 0;
        std::uint16_t y = 0;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        bool enabled = false;

        bool operator==(const NativeViewport&) const = default;
    };

    struct NativeWorldVertex
    {
        float position[4];
        float normal[3];
        float texCoord[2];
        float color[4];
    };

    static_assert(sizeof(NativeWorldVertex) == 52);

    struct GeometryLoweringPlan
    {
        std::uint64_t identity = 0;
        std::uint64_t primitiveIdentity = 0;
        std::uint32_t vertexCount = 0;
        std::uint32_t first = 0;
        std::uint32_t indexCount = 0;
        std::size_t vertexBytes = 0;
        std::size_t indexBytes = 0;
        const std::uint16_t* indices = nullptr;
        std::uint32_t positionsModifiedCount = 0;
        std::uint32_t normalsModifiedCount = 0;
        std::uint32_t texCoordsModifiedCount = 0;
        std::uint32_t colorsModifiedCount = 0;
        std::uint32_t primitivesModifiedCount = 0;
        NativeResourceClass resourceClass = NativeResourceClass::World;
        bool indexed = false;
    };

    struct TextureLoweringPlan
    {
        std::uint64_t imageIdentity = 0;
        std::uint64_t textureIdentity = 0;
        SourceTextureEncoding sourceEncoding = SourceTextureEncoding::Rgba8;
        NativeTextureEncoding nativeEncoding = NativeTextureEncoding::Argb8;
        NativeWrapMode wrapS = NativeWrapMode::Repeat;
        NativeWrapMode wrapT = NativeWrapMode::Repeat;
        NativeFilterMode minFilter = NativeFilterMode::Linear;
        NativeFilterMode magFilter = NativeFilterMode::Linear;
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        std::uint16_t pitch = 0;
        std::uint8_t sourceMipLevels = 0;
        std::uint8_t nativeMipLevels = 1;
        std::size_t sourceBaseBytes = 0;
        std::size_t nativeBytes = 0;
        std::uint32_t imageModifiedCount = 0;
        float maxAnisotropy = 1.f;
        float minLod = 0.f;
        float maxLod = -1.f;
        float lodBias = 0.f;
        NativeResourceClass resourceClass = NativeResourceClass::World;
        bool sourceTopLeft = false;
        bool discardedSourceMipChain = false;
    };

    using NativeResourceHandle = std::uint32_t;
    inline constexpr NativeResourceHandle InvalidNativeResource = 0;

    struct NativeResourceBudget
    {
        std::size_t geometryBytes = 0;
        std::size_t textureBytes = 0;
    };

    struct NativeMaterial
    {
        std::array<float, 4> ambient { 0.2f, 0.2f, 0.2f, 1.f };
        std::array<float, 4> diffuse { 0.8f, 0.8f, 0.8f, 1.f };
        std::array<float, 4> emission { 0.f, 0.f, 0.f, 1.f };
        std::array<float, 4> specular { 0.f, 0.f, 0.f, 1.f };
        float shininess = 0.f;
    };

    struct NativeWorldLight
    {
        std::array<float, 4> position {};
        std::array<float, 4> ambient {};
        std::array<float, 4> diffuse {};
        std::array<float, 4> specular {};
        std::array<float, 4> attenuation { 1.f, 0.f, 0.f, 1.f };
    };

    struct NativeWorldFrameState
    {
        std::array<float, 4> globalAmbient { 0.2f, 0.2f, 0.2f, 1.f };
        std::array<float, 4> fogColor {};
        float fogStart = 10000.f;
        float fogScale = 0.f;
        float maximumShadowDistance = 1.f;
        float shadowFadeStart = 0.f;
        float shadowDepthBias = 1.f;
        float shadowCompareSign = 1.f;

        bool operator==(const NativeWorldFrameState&) const = default;
    };

    enum class NativeFrameTextureRole : std::uint8_t
    {
        ShadowCascade,
    };

    struct NativeFrameTextureRequest
    {
        NativeFrameTextureRole role = NativeFrameTextureRole::ShadowCascade;
        std::uint64_t textureIdentity = 0;
        std::uint32_t sourceTextureUnit = 0;
        std::uint8_t roleIndex = 0;

        bool operator==(const NativeFrameTextureRequest&) const = default;
    };

    struct NativeShadowCascadeRequest
    {
        NativeFrameTextureRequest texture {};
        std::uint16_t sourceWidth = 0;
        std::uint16_t sourceHeight = 0;
    };

    // Owns the frame-local producer/consumer ordering around NativeResourceBackend.
    // The OSG bridge never receives RSX addresses; it identifies a cascade by
    // the exact OpenMW texture object that the perspective traversal samples.
    class NativeWorldFrameGraph
    {
    public:
        virtual ~NativeWorldFrameGraph() = default;

        virtual bool shouldRenderShadowCascade(
            const NativeShadowCascadeRequest& request) = 0;
        virtual bool beginShadowCascade(const NativeShadowCascadeRequest& request) = 0;
        virtual bool endShadowCascade(bool publish) = 0;
        virtual bool ensureShadowCascade(const NativeFrameTextureRequest& request) = 0;
    };

    struct NativeDrawPacket
    {
        ShaderPack::ProgramId program = ShaderPack::ProgramId::Unknown;
        NativeResourceHandle geometry = InvalidNativeResource;
        NativeResourceHandle texture = InvalidNativeResource;
        NativeResourceHandle blendTexture = InvalidNativeResource;
        std::array<NativeResourceHandle, 3> shadowTextures {};
        std::array<std::array<float, 16>, 3> shadowMatrices {};
        std::uint8_t shadowTextureCount = 0;
        std::uint32_t first = 0;
        std::uint32_t count = 0;
        bool indexed = false;
        bool depthTest = false;
        bool depthWrite = true;
        std::uint8_t colorWriteMask = ColorWriteAll;
        DepthCompare depthCompare = DepthCompare::Less;
        CullMode cullMode = CullMode::None;
        FrontWinding frontWinding = FrontWinding::CounterClockwise;
        float depthNear = 0.f;
        float depthFar = 1.f;
        NativeWrapMode wrapS = NativeWrapMode::Repeat;
        NativeWrapMode wrapT = NativeWrapMode::Repeat;
        NativeFilterMode minFilter = NativeFilterMode::Linear;
        NativeFilterMode magFilter = NativeFilterMode::Linear;
        float maxAnisotropy = 1.f;
        float minLod = 0.f;
        float maxLod = -1.f;
        float lodBias = 0.f;
        NativeWrapMode blendWrapS = NativeWrapMode::Repeat;
        NativeWrapMode blendWrapT = NativeWrapMode::Repeat;
        NativeFilterMode blendMinFilter = NativeFilterMode::Linear;
        NativeFilterMode blendMagFilter = NativeFilterMode::Linear;
        float blendMaxAnisotropy = 1.f;
        float blendMinLod = 0.f;
        float blendMaxLod = -1.f;
        float blendLodBias = 0.f;
        NativeBlendMode blendMode = NativeBlendMode::Disabled;
        NativeViewport viewport {};
        NativeScissor scissor {};
        std::array<NativeWorldLight, 8> lights {};
        std::uint8_t lightCount = 0;
        float emissiveMultiplier = 1.f;
        float specularStrength = 1.f;
        float alphaRef = 0.f;
        bool alphaTest = false;
        std::uint8_t skyPass = 0xffU;
        float skyOpacity = 1.f;
        bool diagnosticUnlitColor = false;
        bool diagnosticWorldVertexConstantFragment = false;
        bool diagnosticWorldVertexLightingFragment = false;
        bool diagnosticWorldPositionConstantColor = false;
        bool diagnosticWorldPositionVertexColor = false;
        bool diagnosticWorldSignatureVertexColor = false;
        bool diagnosticWorldInputVertexColor = false;
        bool diagnosticWorldViewPositionVertexColor = false;
        bool diagnosticWorldShadow0VertexColor = false;
        bool diagnosticWorldShadow1VertexColor = false;
        bool diagnosticWorldShadow2VertexColor = false;
        bool diagnosticWorldSecondaryVertexColor = false;
        bool diagnosticWorldViewShadowsVertexColor = false;
        bool diagnosticWorldGlobalAmbientVertexColor = false;
        bool diagnosticWorldMaterialAmbientVertexColor = false;
        bool diagnosticWorldAmbientEmissionVertexColor = false;
        bool diagnosticWorldDirectionalDiffuseVertexColor = false;
        bool diagnosticWorldPointLightPrimaryVertexColor = false;
        bool diagnosticWp984MatrixConventionAnchor = false;
        bool diagnosticWp985ContributionAtlas = false;
        std::uint8_t diagnosticWp985ContributionAtlasOrdinal = 0;
        std::uint16_t diagnosticWp985ContributionAtlasEpoch = 0;
        bool diagnosticWp986IdentityOverlay = false;
        bool softwareCursor = false;
        std::uint8_t diagnosticWp986IdentityPaletteIndex = 0;
        std::uint16_t diagnosticWp986IdentityOverlayEpoch = 0;
        NativeMaterial material {};
        std::array<float, 16> projection {};
        std::array<float, 16> modelView {};
        std::array<float, 16> textureMatrix {};
        std::array<float, 16> blendTextureMatrix {};
    };

    class NativeResourceBackend
    {
    public:
        virtual ~NativeResourceBackend() = default;
        virtual bool updateWorldFrameState(const NativeWorldFrameState&) { return true; }
        virtual bool uploadGeometry(const GeometryLoweringPlan& plan,
            std::span<const NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices, NativeResourceHandle& handle) = 0;
        virtual bool uploadTexture(const TextureLoweringPlan& plan,
            std::span<const std::uint32_t> argbPixels, NativeResourceHandle& handle) = 0;
        virtual NativeResourceHandle resolveFrameTexture(
            const NativeFrameTextureRequest& request) = 0;
        virtual bool submit(const NativeDrawPacket& packet) = 0;
        virtual NativeBackendRejectReason lastRejectReason() const
        {
            return NativeBackendRejectReason::Unknown;
        }
        virtual void releaseGeometry(NativeResourceHandle handle) = 0;
        virtual void releaseTexture(NativeResourceHandle handle) = 0;
    };
}
