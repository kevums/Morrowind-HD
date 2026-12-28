#include "OsgResourceLowering.hpp"
#include "OsgNativeResourceSink.hpp"
#include "OsgNativeShadowHandoff.hpp"
#include "OsgNativeWorldBridge.hpp"
#include "NativeWorldBackendBinding.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <limits>
#include <vector>

#include <osg/Geometry>
#include <osg/Group>
#include <osg/Image>
#include <osg/Material>
#include <osg/PrimitiveSet>
#include <osg/Texture2D>
#include <osg/Uniform>

namespace
{
    using OpenMWPS3::OSG::ResourceLowerStatus;

    void require(bool condition, const char* message)
    {
        if (!condition)
        {
            std::cerr << "requirement failed: " << message << '\n';
            std::exit(1);
        }
    }

    bool near(float actual, float expected)
    {
        return std::abs(actual - expected) < 0.00001f;
    }

    class RecordingBackend final : public OpenMWPS3::OSG::NativeResourceBackend
    {
    public:
        bool updateWorldFrameState(
            const OpenMWPS3::Renderer::NativeWorldFrameState& state) override
        {
            ++frameStateUpdates;
            lastFrameState = state;
            return acceptFrameState;
        }

        bool uploadGeometry(const OpenMWPS3::OSG::GeometryLoweringPlan& plan,
            std::span<const OpenMWPS3::OSG::NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices,
            OpenMWPS3::OSG::NativeResourceHandle& handle) override
        {
            if (!acceptUploads)
            {
                lastBackendRejectReason
                    = OpenMWPS3::Renderer::NativeBackendRejectReason::Unknown;
                return false;
            }
            if (activeGeometryResources >= maximumGeometryResources)
            {
                lastBackendRejectReason
                    = OpenMWPS3::Renderer::NativeBackendRejectReason::ResidentSlots;
                return false;
            }
            ++geometryUploads;
            ++activeGeometryResources;
            lastGeometry = plan;
            geometryVertices.assign(vertices.begin(), vertices.end());
            geometryIndices.assign(indices.begin(), indices.end());
            handle = nextHandle++;
            lastBackendRejectReason
                = OpenMWPS3::Renderer::NativeBackendRejectReason::None;
            return true;
        }

        bool uploadTexture(const OpenMWPS3::OSG::TextureLoweringPlan& plan,
            std::span<const std::uint32_t> pixels,
            OpenMWPS3::OSG::NativeResourceHandle& handle) override
        {
            if (!acceptUploads)
            {
                lastBackendRejectReason
                    = OpenMWPS3::Renderer::NativeBackendRejectReason::Unknown;
                return false;
            }
            if (rejectCompressedTextures
                && plan.nativeEncoding
                    != OpenMWPS3::Renderer::NativeTextureEncoding::Argb8)
            {
                ++compressedTextureRejections;
                lastBackendRejectReason
                    = OpenMWPS3::Renderer::NativeBackendRejectReason::InvalidRequest;
                return false;
            }
            if (activeTextureResources >= maximumTextureResources)
            {
                lastBackendRejectReason
                    = OpenMWPS3::Renderer::NativeBackendRejectReason::ResidentSlots;
                return false;
            }
            ++textureUploads;
            ++activeTextureResources;
            lastTexture = plan;
            texturePixels.assign(pixels.begin(), pixels.end());
            handle = nextHandle++;
            lastBackendRejectReason
                = OpenMWPS3::Renderer::NativeBackendRejectReason::None;
            return true;
        }

        OpenMWPS3::OSG::NativeResourceHandle resolveFrameTexture(
            const OpenMWPS3::OSG::NativeFrameTextureRequest& request) override
        {
            ++frameTextureLookups;
            lastFrameTexture = request;
            return acceptFrameTextures ? nextHandle++ : OpenMWPS3::OSG::InvalidNativeResource;
        }

        bool submit(const OpenMWPS3::OSG::NativeDrawPacket& packet) override
        {
            if (!acceptSubmit)
                return false;
            packets.push_back(packet);
            return true;
        }

        OpenMWPS3::Renderer::NativeBackendRejectReason
        lastRejectReason() const override
        {
            return lastBackendRejectReason;
        }

        void releaseGeometry(OpenMWPS3::OSG::NativeResourceHandle) override
        {
            ++geometryReleases;
            if (activeGeometryResources != 0)
                --activeGeometryResources;
        }
        void releaseTexture(OpenMWPS3::OSG::NativeResourceHandle) override
        {
            ++textureReleases;
            if (activeTextureResources != 0)
                --activeTextureResources;
        }

        bool acceptUploads = true;
        bool rejectCompressedTextures = false;
        bool acceptSubmit = true;
        bool acceptFrameTextures = true;
        bool acceptFrameState = true;
        std::uint32_t frameStateUpdates = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t compressedTextureRejections = 0;
        std::uint32_t geometryReleases = 0;
        std::uint32_t textureReleases = 0;
        std::uint32_t frameTextureLookups = 0;
        std::size_t activeGeometryResources = 0;
        std::size_t activeTextureResources = 0;
        std::size_t maximumGeometryResources
            = std::numeric_limits<std::size_t>::max();
        std::size_t maximumTextureResources
            = std::numeric_limits<std::size_t>::max();
        OpenMWPS3::Renderer::NativeBackendRejectReason lastBackendRejectReason
            = OpenMWPS3::Renderer::NativeBackendRejectReason::None;
        OpenMWPS3::OSG::NativeResourceHandle nextHandle = 1;
        OpenMWPS3::OSG::GeometryLoweringPlan lastGeometry;
        OpenMWPS3::OSG::TextureLoweringPlan lastTexture;
        OpenMWPS3::OSG::NativeFrameTextureRequest lastFrameTexture;
        OpenMWPS3::Renderer::NativeWorldFrameState lastFrameState;
        std::vector<OpenMWPS3::OSG::NativeWorldVertex> geometryVertices;
        std::vector<std::uint16_t> geometryIndices;
        std::vector<std::uint32_t> texturePixels;
        std::vector<OpenMWPS3::OSG::NativeDrawPacket> packets;
    };

    class RecordingFrameGraph final : public OpenMWPS3::Renderer::NativeWorldFrameGraph
    {
    public:
        bool shouldRenderShadowCascade(
            const OpenMWPS3::Renderer::NativeShadowCascadeRequest& request) override
        {
            ++admissions;
            if (request.texture.roleIndex >= maximumCascades)
            {
                ++suppressed;
                return false;
            }
            return true;
        }

        bool beginShadowCascade(
            const OpenMWPS3::Renderer::NativeShadowCascadeRequest& request) override
        {
            ++begins;
            active = request;
            return accept;
        }

        bool endShadowCascade(bool publish) override
        {
            ++ends;
            published = publish;
            return accept;
        }

        bool ensureShadowCascade(
            const OpenMWPS3::Renderer::NativeFrameTextureRequest& request) override
        {
            if (ensures < ensured.size())
                ensured[ensures] = request;
            ++ensures;
            return accept;
        }

        bool accept = true;
        bool published = false;
        std::uint8_t maximumCascades = 3;
        std::uint32_t begins = 0;
        std::uint32_t ends = 0;
        std::uint32_t ensures = 0;
        std::uint32_t admissions = 0;
        std::uint32_t suppressed = 0;
        OpenMWPS3::Renderer::NativeShadowCascadeRequest active {};
        std::array<OpenMWPS3::Renderer::NativeFrameTextureRequest, 3> ensured {};
    };

    struct GeometryFixture
    {
        GeometryFixture()
        {
            positions->push_back({ 1.f, 2.f, 3.f });
            positions->push_back({ 4.f, 5.f, 6.f });
            positions->push_back({ 7.f, 8.f, 9.f });
            normals->assign(3, osg::Vec3(0.f, 0.f, 1.f));
            texCoords->push_back({ 0.f, 0.f });
            texCoords->push_back({ 1.f, 0.f });
            texCoords->push_back({ 0.f, 1.f });
            colors->push_back({ 255U, 128U, 0U, 64U });
            colors->push_back({ 0U, 255U, 0U, 255U });
            colors->push_back({ 0U, 0U, 255U, 255U });
            const unsigned short sourceIndices[] = { 2, 1, 0 };
            indices = new osg::DrawElementsUShort(
                osg::PrimitiveSet::TRIANGLES, 3, sourceIndices);
            geometry->setVertexArray(positions);
            geometry->setNormalArray(normals, osg::Array::BIND_PER_VERTEX);
            geometry->setTexCoordArray(0, texCoords, osg::Array::BIND_PER_VERTEX);
            geometry->setColorArray(colors, osg::Array::BIND_PER_VERTEX);
            geometry->addPrimitiveSet(indices);

            draw.meshIdentity = 0x1234U;
            draw.geometry = geometry;
            draw.positions = positions;
            draw.normals = normals;
            draw.texCoords = texCoords;
            draw.colors = colors;
            draw.primitives = indices;
            draw.first = 0;
            draw.count = 3;
            draw.indexed = true;
        }

        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        osg::ref_ptr<osg::Vec3Array> positions = new osg::Vec3Array;
        osg::ref_ptr<osg::Vec3Array> normals = new osg::Vec3Array;
        osg::ref_ptr<osg::Vec2Array> texCoords = new osg::Vec2Array;
        osg::ref_ptr<osg::Vec4ubArray> colors = new osg::Vec4ubArray;
        osg::ref_ptr<osg::DrawElementsUShort> indices;
        OpenMWPS3::OSG::ResolvedDraw draw;
    };

    OpenMWPS3::OSG::ResolvedDraw makeTextureDraw(osg::Image* image)
    {
        OpenMWPS3::OSG::ResolvedDraw draw;
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(image);
        texture->setWrap(osg::Texture::WRAP_S, osg::Texture::REPEAT);
        texture->setWrap(osg::Texture::WRAP_T, osg::Texture::CLAMP_TO_EDGE);
        texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR_MIPMAP_LINEAR);
        texture->setFilter(osg::Texture::MAG_FILTER, osg::Texture::NEAREST);
        texture->setMaxAnisotropy(4.f);
        texture->setMinLOD(-2.f);
        texture->setMaxLOD(3.f);
        texture->setLODBias(0.5f);
        draw.baseTexture = texture.get();
        draw.baseTexture->ref();
        draw.textureIdentity = reinterpret_cast<std::uintptr_t>(draw.baseTexture);
        return draw;
    }

    void releaseTextureDraw(OpenMWPS3::OSG::ResolvedDraw& draw)
    {
        const_cast<osg::Texture2D*>(draw.baseTexture)->unref();
        draw.baseTexture = nullptr;
    }

    osg::ref_ptr<osg::Image> makeCompressedImage(GLenum format,
        const std::uint8_t* bytes, std::size_t count, GLenum dataType = GL_UNSIGNED_BYTE)
    {
        auto* owned = new unsigned char[count];
        std::copy(bytes, bytes + count, owned);
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->setImage(4, 4, 1, static_cast<GLint>(format), format,
            dataType, owned, osg::Image::USE_NEW_DELETE, 1);
        return image;
    }

    std::vector<std::uint32_t> lowerTexture(
        OpenMWPS3::OSG::ResolvedDraw& draw, OpenMWPS3::OSG::TextureLoweringPlan& plan)
    {
        require(OpenMWPS3::OSG::describeTexture(draw, plan) == ResourceLowerStatus::Ready,
            "texture description");
        std::vector<std::uint32_t> pixels(
            static_cast<std::size_t>(plan.width) * plan.height);
        require(OpenMWPS3::OSG::writeTextureArgb8(draw, plan, pixels) == ResourceLowerStatus::Ready,
            "texture lowering");
        return pixels;
    }

    void testGeometryLowering()
    {
        using namespace OpenMWPS3::OSG;
        GeometryFixture fixture;
        GeometryLoweringPlan plan;
        require(describeGeometry(fixture.draw, plan) == ResourceLowerStatus::Ready,
            "indexed geometry description");
        require(plan.identity == 0x1234U && plan.vertexCount == 3 && plan.indexCount == 3,
            "geometry counts and identity");
        require(plan.vertexBytes == 3 * sizeof(NativeWorldVertex)
                && plan.indexBytes == 3 * sizeof(std::uint16_t) && plan.indices[0] == 2,
            "geometry upload sizes and index view");

        std::array<NativeWorldVertex, 3> vertices {};
        require(writeGeometryVertices(fixture.draw, vertices) == ResourceLowerStatus::Ready,
            "geometry vertex lowering");
        require(near(vertices[0].position[0], 1.f) && near(vertices[0].position[3], 1.f)
                && near(vertices[0].normal[2], 1.f) && near(vertices[1].texCoord[0], 1.f),
            "position, normal, and UV lowering");
        require(near(vertices[0].color[0], 1.f) && near(vertices[0].color[1], 128.f / 255.f)
                && near(vertices[0].color[3], 64.f / 255.f),
            "unsigned-byte color normalization");

        fixture.draw.colors = nullptr;
        require(writeGeometryVertices(fixture.draw, vertices) == ResourceLowerStatus::Ready,
            "missing color array uses white");
        require(near(vertices[2].color[0], 1.f) && near(vertices[2].color[3], 1.f),
            "default vertex color is opaque white");

        fixture.normals->pop_back();
        fixture.normals->dirty();
        require(describeGeometry(fixture.draw, plan) == ResourceLowerStatus::InvalidGeometryData,
            "short normal array rejected");
        fixture.normals->push_back(osg::Vec3(0.f, 0.f, 1.f));
        fixture.normals->dirty();

        (*fixture.indices)[0] = 3;
        fixture.indices->dirty();
        require(describeGeometry(fixture.draw, plan) == ResourceLowerStatus::InvalidGeometryData,
            "out-of-range index rejected");
        (*fixture.indices)[0] = 2;
        fixture.indices->dirty();

        osg::ref_ptr<osg::DrawArrays> invalidRange
            = new osg::DrawArrays(osg::PrimitiveSet::TRIANGLES, 2, 2);
        fixture.draw.primitives = invalidRange;
        fixture.draw.first = 2;
        fixture.draw.count = 2;
        fixture.draw.indexed = false;
        require(describeGeometry(fixture.draw, plan) == ResourceLowerStatus::InvalidGeometryData,
            "out-of-range non-indexed draw rejected");

        fixture.draw.primitives = fixture.indices;
        fixture.draw.first = 0;
        fixture.draw.count = 3;
        fixture.draw.indexed = true;
        osg::ref_ptr<osg::Vec3Array> unsupportedColors = new osg::Vec3Array(3);
        unsupportedColors->setBinding(osg::Array::BIND_PER_VERTEX);
        fixture.draw.colors = unsupportedColors;
        require(writeGeometryVertices(fixture.draw, vertices)
                == ResourceLowerStatus::UnsupportedColorArray,
            "unsupported color storage rejected");

        fixture.draw.colors = nullptr;
        fixture.draw.primitives = fixture.indices;
        fixture.draw.indexed = false;
        require(describeGeometry(fixture.draw, plan)
                == ResourceLowerStatus::UnsupportedPrimitiveType,
            "draw-kind and primitive storage mismatch rejected");

        fixture.draw.indexed = true;
        fixture.draw.texCoords = nullptr;
        require(describeGeometry(fixture.draw, plan)
                == ResourceLowerStatus::NullResource,
            "missing UVs remain rejected outside the captured sky atmosphere path");
        osg::ref_ptr<osg::Image> atmosphereImage = new osg::Image;
        atmosphereImage->allocateImage(
            1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto atmosphereTexture = makeTextureDraw(atmosphereImage);
        fixture.draw.baseTexture = atmosphereTexture.baseTexture;
        fixture.draw.textureIdentity = atmosphereTexture.textureIdentity;
        fixture.draw.environmentRoute = EnvironmentRouteCategory::Sky;
        fixture.draw.skyPass = 0;
        require(describeGeometry(fixture.draw, plan)
                == ResourceLowerStatus::Ready
                && writeGeometryVertices(fixture.draw, vertices)
                    == ResourceLowerStatus::Ready
                && near(vertices[0].texCoord[0], 0.f)
                && near(vertices[0].texCoord[1], 0.f)
                && near(vertices[2].texCoord[0], 0.f)
                && near(vertices[2].texCoord[1], 0.f),
            "captured pass-0 atmosphere lowers absent UVs to a constant zero coordinate only with its 1x1 texture");
        releaseTextureDraw(atmosphereTexture);
    }

    void testUncompressedAndRowLength()
    {
        auto* bytes = new unsigned char[24] {
            1, 2, 3, 4, 5, 6, 7, 8, 0, 0, 0, 0,
            9, 10, 11, 12, 13, 14, 15, 16, 0, 0, 0, 0,
        };
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->setImage(2, 2, 1, GL_RGBA, GL_RGBA, GL_UNSIGNED_BYTE,
            bytes, osg::Image::USE_NEW_DELETE, 1, 3);
        image->setOrigin(osg::Image::TOP_LEFT);
        auto draw = makeTextureDraw(image);
        OpenMWPS3::OSG::TextureLoweringPlan plan;
        const auto pixels = lowerTexture(draw, plan);
        require(plan.width == 2 && plan.height == 2 && plan.pitch == 8
                && plan.nativeBytes == 16 && plan.sourceTopLeft,
            "uncompressed texture plan");
        require(plan.wrapS == OpenMWPS3::OSG::NativeWrapMode::Repeat
                && plan.wrapT == OpenMWPS3::OSG::NativeWrapMode::ClampToEdge
                && plan.minFilter == OpenMWPS3::OSG::NativeFilterMode::Linear
                && plan.magFilter == OpenMWPS3::OSG::NativeFilterMode::Nearest
                && plan.maxAnisotropy == 4.f && plan.minLod == -2.f
                && plan.maxLod == 3.f && plan.lodBias == 0.5f,
            "sampler state translation with single-level minification fallback");
        require(pixels == std::vector<std::uint32_t>({
                    0x04010203U, 0x08050607U, 0x0c090a0bU, 0x100d0e0fU }),
            "row-length aware RGBA to numeric ARGB conversion");
        auto* texture = const_cast<osg::Texture2D*>(draw.baseTexture);
        texture->setFilter(osg::Texture::MIN_FILTER, osg::Texture::LINEAR_MIPMAP_NEAREST);
        require(OpenMWPS3::OSG::describeTexture(draw, plan) == ResourceLowerStatus::Ready
                && plan.minFilter == OpenMWPS3::OSG::NativeFilterMode::LinearMipmapNearest
                && plan.magFilter == OpenMWPS3::OSG::NativeFilterMode::Nearest,
            "bilinear mip selection survives world texture lowering");
        releaseTextureDraw(draw);
    }

    void testBc1Bc2Bc3()
    {
        const std::array<std::uint8_t, 8> bc1Red = { 0x00, 0xf8, 0xe0, 0x07, 0, 0, 0, 0 };
        auto bc1Draw = makeTextureDraw(makeCompressedImage(GL_COMPRESSED_RGB_S3TC_DXT1_EXT,
            bc1Red.data(), bc1Red.size()));
        OpenMWPS3::OSG::TextureLoweringPlan plan;
        auto pixels = lowerTexture(bc1Draw, plan);
        require(plan.sourceEncoding == OpenMWPS3::OSG::SourceTextureEncoding::Bc1Rgb
                && std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0xffff0000U;
                }),
            "BC1 opaque red block decoding");
        releaseTextureDraw(bc1Draw);

        const std::array<std::uint8_t, 8> bc1QuantizedRed
            = { 0x00, 0x18, 0x00, 0x00, 0xaa, 0xaa, 0xaa, 0xaa };
        auto quantizedDraw = makeTextureDraw(makeCompressedImage(
            GL_COMPRESSED_RGB_S3TC_DXT1_EXT,
            bc1QuantizedRed.data(), bc1QuantizedRed.size()));
        pixels = lowerTexture(quantizedDraw, plan);
        require(std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0xff100000U;
                }),
            "BC1 expands RGB565 endpoints by bit replication before interpolation");
        releaseTextureDraw(quantizedDraw);

        const std::array<std::uint8_t, 8> bc1Transparent
            = { 0x00, 0x00, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff };
        auto bc1aDraw = makeTextureDraw(makeCompressedImage(GL_COMPRESSED_RGBA_S3TC_DXT1_EXT,
            bc1Transparent.data(), bc1Transparent.size()));
        pixels = lowerTexture(bc1aDraw, plan);
        require(std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0x00000000U;
                }),
            "BC1 one-bit alpha decoding");
        releaseTextureDraw(bc1aDraw);

        auto bc1OpaqueBlackDraw = makeTextureDraw(makeCompressedImage(
            GL_COMPRESSED_RGB_S3TC_DXT1_EXT,
            bc1Transparent.data(), bc1Transparent.size()));
        pixels = lowerTexture(bc1OpaqueBlackDraw, plan);
        require(std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0xff000000U;
                }),
            "BC1 RGB three-color mode keeps the black code opaque");
        releaseTextureDraw(bc1OpaqueBlackDraw);

        std::array<std::uint8_t, 16> bc2 {};
        std::fill_n(bc2.begin(), 8, 0x88U);
        bc2[8] = 0x00; bc2[9] = 0xf8; bc2[10] = 0xe0; bc2[11] = 0x07;
        auto bc2Draw = makeTextureDraw(makeCompressedImage(GL_COMPRESSED_RGBA_S3TC_DXT3_EXT,
            bc2.data(), bc2.size()));
        pixels = lowerTexture(bc2Draw, plan);
        require(std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0x88ff0000U;
                }),
            "BC2 explicit alpha decoding");
        releaseTextureDraw(bc2Draw);

        std::array<std::uint8_t, 16> bc3 {};
        bc3[0] = 255; bc3[1] = 0;
        bc3[8] = 0xe0; bc3[9] = 0x07; bc3[10] = 0x00; bc3[11] = 0xf8;
        auto bc3Draw = makeTextureDraw(makeCompressedImage(GL_COMPRESSED_RGBA_S3TC_DXT5_EXT,
            bc3.data(), bc3.size()));
        pixels = lowerTexture(bc3Draw, plan);
        require(std::all_of(pixels.begin(), pixels.end(), [](std::uint32_t value) {
                    return value == 0xff00ff00U;
                }),
            "BC3 interpolated alpha table and color decoding");
        releaseTextureDraw(bc3Draw);
    }

    void testCompressedNativeMipChain()
    {
        constexpr std::size_t BaseBytes = 256;
        constexpr std::size_t Mip1Offset = BaseBytes;
        constexpr std::size_t Mip2Offset = 320;
        constexpr std::size_t Mip3Offset = 336;
        constexpr std::size_t SourceBytes = 352;
        auto* owned = new unsigned char[SourceBytes];
        std::fill(owned, owned + BaseBytes, 0x11U);
        std::fill(owned + Mip1Offset, owned + Mip2Offset, 0x22U);
        std::fill(owned + Mip2Offset, owned + Mip3Offset, 0x33U);
        std::fill(owned + Mip3Offset, owned + SourceBytes, 0x44U);
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->setImage(16, 16, 1, GL_COMPRESSED_RGBA_S3TC_DXT3_EXT,
            GL_COMPRESSED_RGBA_S3TC_DXT3_EXT, GL_UNSIGNED_BYTE, owned,
            osg::Image::USE_NEW_DELETE, 1);
        image->setMipmapLevels(osg::Image::MipmapDataType {
            Mip1Offset, Mip2Offset, Mip3Offset });
        auto draw = makeTextureDraw(image);

        OpenMWPS3::OSG::TextureLoweringPlan plan;
        require(OpenMWPS3::OSG::describeTexture(draw, plan)
                == ResourceLowerStatus::Ready,
            "compressed native mip description");
        require(plan.nativeEncoding
                    == OpenMWPS3::Renderer::NativeTextureEncoding::Dxt23
                && plan.sourceMipLevels == 4 && plan.nativeMipLevels == 3
                && plan.pitch == 64 && plan.sourceBaseBytes == 256
                && plan.nativeBytes == 448 && plan.discardedSourceMipChain,
            "compressed native mip plan keeps complete BC blocks with constant base pitch");

        OpenMWPS3::OSG::TextureLoweringPlan uiPlan = plan;
        require(OpenMWPS3::OSG::forceTexturePlanArgb8(uiPlan)
                    == ResourceLowerStatus::Ready
                && uiPlan.nativeEncoding
                    == OpenMWPS3::Renderer::NativeTextureEncoding::Argb8
                && uiPlan.sourceMipLevels == 4 && uiPlan.nativeMipLevels == 1
                && uiPlan.pitch == 64 && uiPlan.nativeBytes == 1024
                && uiPlan.discardedSourceMipChain,
            "compressed MyGUI source receives an explicit full-size ARGB staging plan");
        std::vector<std::uint32_t> uiPixels(uiPlan.nativeBytes / sizeof(std::uint32_t));
        require(OpenMWPS3::OSG::writeTextureArgb8(draw, uiPlan, uiPixels)
                    == ResourceLowerStatus::Ready
                && uiPixels.size() == 256,
            "compressed MyGUI source decodes safely into the forced ARGB plan");

        std::vector<std::uint32_t> words(plan.nativeBytes / sizeof(std::uint32_t));
        require(OpenMWPS3::OSG::writeTextureNative(draw, plan, words)
                == ResourceLowerStatus::Ready,
            "compressed native mip write");
        const auto* bytes = reinterpret_cast<const std::uint8_t*>(words.data());
        const auto allBytes = [bytes](std::size_t begin, std::size_t end, std::uint8_t value)
        {
            return std::all_of(bytes + begin, bytes + end,
                [value](std::uint8_t byte) { return byte == value; });
        };
        require(allBytes(0, 256, 0x11U)
                && allBytes(256, 288, 0x22U) && allBytes(288, 320, 0)
                && allBytes(320, 352, 0x22U) && allBytes(352, 384, 0)
                && allBytes(384, 400, 0x33U) && allBytes(400, 448, 0),
            "compressed native mip rows are copied and padded at the certified RSX pitch");
        releaseTextureDraw(draw);
    }

    void testFailClosedCases()
    {
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(2, 2, 1, GL_RGBA, GL_FLOAT);
        auto draw = makeTextureDraw(image);
        OpenMWPS3::OSG::TextureLoweringPlan plan;
        require(OpenMWPS3::OSG::describeTexture(draw, plan)
                == ResourceLowerStatus::UnsupportedDataType,
            "floating-point source texture rejected");
        releaseTextureDraw(draw);

        const std::array<std::uint8_t, 8> compressedBytes {};
        auto compressedDraw = makeTextureDraw(makeCompressedImage(
            GL_COMPRESSED_RGB_S3TC_DXT1_EXT,
            compressedBytes.data(), compressedBytes.size(), GL_FLOAT));
        require(OpenMWPS3::OSG::describeTexture(compressedDraw, plan)
                == ResourceLowerStatus::UnsupportedDataType,
            "compressed texture with inconsistent data type rejected");
        releaseTextureDraw(compressedDraw);

        osg::ref_ptr<osg::Image> swizzleImage = new osg::Image;
        swizzleImage->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto swizzleDraw = makeTextureDraw(swizzleImage);
        const_cast<osg::Texture2D*>(swizzleDraw.baseTexture)->setSwizzle(
            osg::Vec4i(GL_BLUE, GL_GREEN, GL_RED, GL_ALPHA));
        require(OpenMWPS3::OSG::describeTexture(swizzleDraw, plan)
                == ResourceLowerStatus::UnsupportedTextureParameters,
            "non-default texture swizzle rejected instead of silently ignored");
        releaseTextureDraw(swizzleDraw);
    }

    void testBoundedNativeResourceSink()
    {
        using namespace OpenMWPS3;
        GeometryFixture fixture;
        osg::ref_ptr<osg::Image> image = new osg::Image;
        image->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE, 1);
        const std::array<unsigned char, 16> sourcePixels = {
            255, 0, 0, 255, 0, 255, 0, 255,
            0, 0, 255, 255, 255, 255, 255, 255,
        };
        std::copy(sourcePixels.begin(), sourcePixels.end(), image->data());
        auto textureDraw = makeTextureDraw(image);
        fixture.draw.baseTexture = textureDraw.baseTexture;
        fixture.draw.textureIdentity = textureDraw.textureIdentity;
        fixture.draw.depthTest = true;
        fixture.draw.depthWrite = true;
        fixture.draw.depthCompare = OSG::DepthCompare::LessOrEqual;
        fixture.draw.cullMode = OSG::CullMode::Back;
        fixture.draw.frontWinding = OSG::FrontWinding::Clockwise;
        fixture.draw.depthNear = 0.25f;
        fixture.draw.depthFar = 0.75f;
        fixture.draw.viewport = { 640, 0, 640, 720, true };
        fixture.draw.scissor = { 700, 20, 500, 600, true };
        fixture.draw.projection[0] = 2.f;
        fixture.draw.modelView[5] = 3.f;
        fixture.draw.textureMatrix[10] = 4.f;
        osg::ref_ptr<osg::Material> material = new osg::Material;
        material->setDiffuse(osg::Material::FRONT, osg::Vec4(0.5f, 0.6f, 0.7f, 0.8f));
        material->setShininess(osg::Material::FRONT, 12.f);
        fixture.draw.material = material;
        fixture.draw.tes3mpRemoteActor = true;
        fixture.draw.tes3mpRemoteActorUpdated = true;

        RecordingBackend backend;
        auto sinkOwner = std::make_unique<OSG::OsgNativeResourceSink>(
            backend, OSG::NativeResourceBudget {
                1024U * 1024U, 1024U * 1024U });
        OSG::OsgNativeResourceSink& sink = *sinkOwner;
        const ShaderPack::Permutation* world = ShaderPack::findPermutation(ShaderPack::ProgramId::WorldLit);
        require(world != nullptr, "world finite permutation exists");
        require(sink.emit(fixture.draw, *world), "first native resource draw submitted");
        require(sink.emit(fixture.draw, *world), "second native resource draw submitted from residency cache");
        require(backend.geometryUploads == 1 && backend.textureUploads == 1
                && backend.packets.size() == 2,
            "resources upload once and two draws submit");

        const std::array<std::uint8_t, 8> compressedRed
            = { 0x00, 0xf8, 0xe0, 0x07, 0, 0, 0, 0 };
        auto compressedDraw = makeTextureDraw(makeCompressedImage(
            GL_COMPRESSED_RGB_S3TC_DXT1_EXT,
            compressedRed.data(), compressedRed.size()));
        const osg::Texture2D* const originalBaseTexture
            = fixture.draw.baseTexture;
        const std::uint64_t originalTextureIdentity
            = fixture.draw.textureIdentity;
        fixture.draw.baseTexture = compressedDraw.baseTexture;
        fixture.draw.textureIdentity = compressedDraw.textureIdentity;
        RecordingBackend fallbackBackend;
        fallbackBackend.rejectCompressedTextures = true;
        OSG::OsgNativeResourceSink fallbackSink(fallbackBackend,
            { 1024U * 1024U, 1024U * 1024U });
        require(fallbackSink.emit(fixture.draw, *world)
                && fallbackBackend.compressedTextureRejections == 1
                && fallbackBackend.textureUploads == 1
                && fallbackBackend.lastTexture.nativeEncoding
                    == Renderer::NativeTextureEncoding::Argb8
                && fallbackBackend.texturePixels.size() == 16
                && fallbackSink.stats().compressedTextureFallbackAttempts == 1
                && fallbackSink.stats().compressedTextureFallbacks == 1
                && fallbackSink.stats().drawsSubmitted == 1,
            "a rejected compressed upload retries as ARGB without aborting the world bin");
        fallbackSink.clear();
        fixture.draw.baseTexture = originalBaseTexture;
        fixture.draw.textureIdentity = originalTextureIdentity;
        releaseTextureDraw(compressedDraw);

        require(sink.stats().geometryLookupSlots == 1
                && sink.stats().textureLookupSlots == 1
                && sink.stats().geometryLookupMaximumSpan == 1
                && sink.stats().textureLookupMaximumSpan == 1,
            "resource lookup scans only the populated cache prefix");
        require(sink.stats().geometryFrontLookups == 2
                && sink.stats().geometryFrontHits == 1
                && sink.stats().geometryDescriptionBypasses == 1
                && sink.stats().textureFrontLookups == 2
                && sink.stats().textureFrontHits == 1,
            "second identical draw bypasses repeated geometry description and takes validated front-cache hits");
        require(sink.stats().tes3mpRemoteActorDrawsVisited == 2
                && sink.stats().tes3mpRemoteActorDrawsSubmitted == 2,
            "TES3MP actor provenance survives through native submission");
        require(sink.stats().tes3mpRemoteActorUpdatedDrawsVisited == 2
                && sink.stats().tes3mpRemoteActorUpdatedDrawsSubmitted == 2
                && sink.stats().tes3mpRemoteActorUpdatedWorldDrawsVisited == 2
                && sink.stats().tes3mpRemoteActorUpdatedWorldDrawsSubmitted == 2,
            "updated TES3MP actor provenance survives native submission");
        require(sink.stats().tes3mpRemoteActorUpdatedFirstSequence
                    == fixture.draw.sequence
                && sink.stats().tes3mpRemoteActorUpdatedFirstProjectionHash
                    == OSG::resolvedDrawProjectionHash(fixture.draw)
                && sink.stats().tes3mpRemoteActorUpdatedFirstMatrixHash
                    == OSG::resolvedDrawMatrixHash(fixture.draw),
            "updated actor first-draw projection and full matrix identities remain observable");
        OSG::ProgramMapping terrainProgramRejection;
        terrainProgramRejection.status = OSG::ProgramMapStatus::UnknownPermutation;
        constexpr std::string_view TerrainProgramSha
            = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
        std::copy(TerrainProgramSha.begin(), TerrainProgramSha.end(),
            terrainProgramRejection.openmwPermutationSha256.begin());
        fixture.draw.environmentRoute
            = OSG::EnvironmentRouteCategory::TerrainBase;
        sink.rejectProgram(fixture.draw, terrainProgramRejection);
        require(sink.stats().terrainBaseProgramRejections == 1
                && sink.stats().terrainBaseLastProgramStatus
                    == OSG::ProgramMapStatus::UnknownPermutation
                && std::string_view(
                    sink.stats().terrainBaseLastProgramSha256.data(), 64)
                    == TerrainProgramSha,
            "terrain-base shader rejection retains exact status and hash");
        OSG::ProgramMapping terrainBlendProgramRejection;
        terrainBlendProgramRejection.status
            = OSG::ProgramMapStatus::UnknownPermutation;
        constexpr std::string_view TerrainBlendProgramSha
            = "fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210";
        std::copy(TerrainBlendProgramSha.begin(), TerrainBlendProgramSha.end(),
            terrainBlendProgramRejection.openmwPermutationSha256.begin());
        fixture.draw.environmentRoute
            = OSG::EnvironmentRouteCategory::TerrainBlend;
        fixture.draw.activeTextureUnitMask = 0x3;
        fixture.draw.blendMode
            = OpenMWPS3::Renderer::NativeBlendMode::Additive;
        fixture.draw.depthCompare
            = OpenMWPS3::Renderer::DepthCompare::Equal;
        sink.rejectProgram(fixture.draw, terrainBlendProgramRejection);
        require(sink.stats().terrainBlendProgramRejections == 1
                && sink.stats().terrainBlendLastProgramStatus
                    == OSG::ProgramMapStatus::UnknownPermutation
                && std::string_view(
                    sink.stats().terrainBlendLastProgramSha256.data(), 64)
                    == TerrainBlendProgramSha
                && sink.stats().terrainBlendLastActiveTextureUnitMask == 0x3
                && sink.stats().terrainBlendLastBlendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::Additive
                && sink.stats().terrainBlendLastDepthCompare
                    == OpenMWPS3::Renderer::DepthCompare::Equal,
            "terrain-blend shader rejection retains exact status, hash, and texture units");
        const std::uint32_t submittedBeforeTerrainBlend
            = sink.stats().drawsSubmitted;
        require(sink.emit(fixture.draw, *world)
                && sink.stats().terrainBlendDrawsVisited == 1
                && sink.stats().terrainBlendDrawsSubmitted == 0
                && sink.stats().drawsSubmitted
                    == submittedBeforeTerrainBlend,
            "terrain-blend route rejects a mismatched mapped world program");
        osg::ref_ptr<osg::Image> blendImage = new osg::Image;
        blendImage->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        const std::array<std::uint8_t, 16> blendPixels = {
            255, 255, 255, 0, 255, 255, 255, 64,
            255, 255, 255, 128, 255, 255, 255, 255,
        };
        std::copy(blendPixels.begin(), blendPixels.end(), blendImage->data());
        auto blendTextureDraw = makeTextureDraw(blendImage);
        fixture.draw.blendTexture = blendTextureDraw.baseTexture;
        fixture.draw.blendTextureIdentity = blendTextureDraw.textureIdentity;
        fixture.draw.blendTextureMatrix[5] = 7.f;
        const ShaderPack::Permutation* terrainBlend
            = ShaderPack::findPermutation(ShaderPack::ProgramId::TerrainBlend);
        require(terrainBlend != nullptr,
            "terrain-blend finite permutation exists");
        RecordingBackend terrainBlendBackend;
        auto terrainBlendSink = std::make_unique<OSG::OsgNativeResourceSink>(
            terrainBlendBackend, OSG::NativeResourceBudget {
                1024U * 1024U, 1024U * 1024U });
        require(terrainBlendSink->emit(fixture.draw, *terrainBlend),
            "exact terrain-blend resources lower through the dedicated program");
        require(terrainBlendBackend.geometryUploads == 1
                && terrainBlendBackend.textureUploads == 2
                && terrainBlendBackend.packets.size() == 1
                && terrainBlendBackend.packets.back().program
                    == ShaderPack::ProgramId::TerrainBlend
                && terrainBlendBackend.packets.back().texture
                    != OSG::InvalidNativeResource
                && terrainBlendBackend.packets.back().blendTexture
                    != OSG::InvalidNativeResource
                && terrainBlendBackend.packets.back().texture
                    != terrainBlendBackend.packets.back().blendTexture
                && terrainBlendBackend.packets.back().blendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::Additive
                && terrainBlendBackend.packets.back().depthCompare
                    == OpenMWPS3::Renderer::DepthCompare::Equal
                && terrainBlendBackend.packets.back().blendTextureMatrix[5]
                    == 7.f
                && terrainBlendSink->stats().terrainBlendDrawsVisited == 1
                && terrainBlendSink->stats().terrainBlendDrawsSubmitted == 1,
            "terrain-blend packet retains two distinct resources, exact raster state, and unit-1 matrix");
        fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::TerrainBase;
        fixture.draw.blendMode = OpenMWPS3::Renderer::NativeBlendMode::WeightedReplace;
        fixture.draw.depthCompare = OpenMWPS3::Renderer::DepthCompare::LessOrEqual;
        require(terrainBlendSink->emit(fixture.draw, *terrainBlend)
                && terrainBlendBackend.packets.size() == 2
                && terrainBlendBackend.textureUploads == 2
                && terrainBlendBackend.packets.back().blendMode
                    == OpenMWPS3::Renderer::NativeBlendMode::WeightedReplace
                && terrainBlendBackend.packets.back().depthCompare
                    == OpenMWPS3::Renderer::DepthCompare::LessOrEqual
                && terrainBlendBackend.packets.back().blendTextureMatrix[5] == 7.f
                && terrainBlendSink->stats().terrainBaseDrawsSubmitted == 1
                && terrainBlendSink->stats().terrainBlendDrawsSubmitted == 1,
            "weighted first layer uses both cached textures and replaces with LEQUAL while retaining base accounting");
        const auto rejectWeighted = [&] {
            require(terrainBlendSink->emit(fixture.draw, *terrainBlend)
                    && terrainBlendBackend.packets.size() == 2,
                "malformed weighted terrain state cannot submit");
        };
        fixture.draw.depthCompare = OpenMWPS3::Renderer::DepthCompare::Equal;
        rejectWeighted();
        fixture.draw.depthCompare = OpenMWPS3::Renderer::DepthCompare::LessOrEqual;
        fixture.draw.blendMode = OpenMWPS3::Renderer::NativeBlendMode::Additive;
        rejectWeighted();
        fixture.draw.blendMode = OpenMWPS3::Renderer::NativeBlendMode::WeightedReplace;
        fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::TerrainBlend;
        rejectWeighted();
        fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::TerrainBase;
        fixture.draw.blendTexture = nullptr;
        rejectWeighted();
        fixture.draw.blendTexture = blendTextureDraw.baseTexture;
        const auto* unweightedProgram = ShaderPack::findPermutation(ShaderPack::ProgramId::TerrainBase);
        require(unweightedProgram != nullptr && terrainBlendSink->emit(fixture.draw, *unweightedProgram)
                && terrainBlendBackend.packets.size() == 2,
            "weighted base rejects the single-sampler unweighted shader");
        terrainBlendSink->clear();
        releaseTextureDraw(blendTextureDraw);
        fixture.draw.blendTexture = nullptr;
        fixture.draw.blendTextureIdentity = 0;
        fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::None;
        fixture.draw.activeTextureUnitMask = 1;
        fixture.draw.blendMode
            = OpenMWPS3::Renderer::NativeBlendMode::Disabled;
        fixture.draw.depthCompare
            = OpenMWPS3::Renderer::DepthCompare::LessOrEqual;
        const ShaderPack::Permutation* terrain
            = ShaderPack::findPermutation(ShaderPack::ProgramId::TerrainBase);
        require(terrain != nullptr, "terrain-base finite permutation exists");
        RecordingBackend terrainBackend;
        auto terrainSink = std::make_unique<OSG::OsgNativeResourceSink>(
            terrainBackend, OSG::NativeResourceBudget {
                1024U * 1024U, 1024U * 1024U });
        fixture.draw.environmentRoute
            = OSG::EnvironmentRouteCategory::TerrainBase;
        require(terrainSink->emit(fixture.draw, *terrain),
            "terrain-base resources lower through the dedicated program");
        require(terrainBackend.packets.size() == 1
                && terrainBackend.packets.back().program
                    == ShaderPack::ProgramId::TerrainBase
                && terrainSink->stats().terrainBaseDrawsVisited == 1
                && terrainSink->stats().terrainBaseDrawsSubmitted == 1,
            "terrain-base provenance reaches a native packet and submission census");
        fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::None;

        require(backend.geometryIndices == std::vector<std::uint16_t>({ 2, 1, 0 }),
            "native geometry upload receives an explicit bounded index view");
        require(sink.stats().geometryHits == 1 && sink.stats().textureHits == 1
                && sink.stats().geometryResidents == 1 && sink.stats().textureResidents == 1,
            "bounded residency hit accounting");
        require(sink.stats().residentGeometryBytes
                    == 3 * sizeof(OSG::NativeWorldVertex) + 3 * sizeof(std::uint16_t)
                && sink.stats().residentTextureBytes == 16,
            "resident byte budgets include vertices, indices, and pixels");
        const OSG::NativeDrawPacket& packet = backend.packets.front();
        require(packet.program == ShaderPack::ProgramId::WorldLit
                && packet.geometry != OSG::InvalidNativeResource
                && packet.texture != OSG::InvalidNativeResource,
            "native packet contains finite program and resource handles");
        require(packet.depthCompare == OSG::DepthCompare::LessOrEqual
                && packet.cullMode == OSG::CullMode::Back
                && packet.frontWinding == OSG::FrontWinding::Clockwise
                && packet.depthNear == 0.25f && packet.depthFar == 0.75f
                && packet.indexed && packet.count == 3,
            "native packet retains draw state");
        require(packet.viewport == fixture.draw.viewport
                && packet.scissor == fixture.draw.scissor,
            "native packet retains OSG stereo viewport and scissor state");
        require(packet.maxAnisotropy == 4.f && packet.minLod == -2.f
                && packet.maxLod == 3.f && packet.lodBias == 0.5f,
            "native packet retains sampler quality and LOD parameters");
        require(near(packet.material.diffuse[0], 0.5f)
                && near(packet.material.diffuse[3], 0.8f)
                && near(packet.material.shininess, 12.f),
            "native packet resolves material constants");
        require(packet.projection[0] == 2.f && packet.modelView[5] == 3.f
                && packet.textureMatrix[10] == 4.f,
            "native packet retains all three matrices");
        require(backend.texturePixels == std::vector<std::uint32_t>({
                    0xffff0000U, 0xff00ff00U, 0xff0000ffU, 0xffffffffU }),
            "native texture upload uses numeric ARGB words");

        fixture.draw.activeTextureUnitMask = (std::uint64_t { 1 } << 31) | 1;
        require(sink.emit(fixture.draw, *world),
            "passive globally bound texture units do not invalidate a mapped permutation");
        require(sink.lastResourceStatus() == OSG::ResourceLowerStatus::Ready
                && backend.packets.size() == 3
                && sink.stats().geometryHits == 2 && sink.stats().textureHits == 2,
            "exact program identity defines the consumed finite texture inputs");

        std::array<osg::ref_ptr<osg::Texture2D>, 3> shadowTextures;
        fixture.draw.activeTextureUnitMask = (std::uint64_t { 1 } << 28) | 1;
        fixture.draw.shadowBindingCount = 3;
        fixture.draw.shadowMatrixValueMask = 0x7U;
        for (std::size_t cascade = 0; cascade < shadowTextures.size(); ++cascade)
        {
            shadowTextures[cascade] = new osg::Texture2D;
            OSG::ResolvedShadowBinding& binding = fixture.draw.shadowBindings[cascade];
            binding.texture = shadowTextures[cascade];
            binding.textureIdentity = reinterpret_cast<std::uintptr_t>(binding.texture);
            binding.sourceTextureUnit = static_cast<std::uint32_t>(29 + cascade);
            binding.matrix[0] = static_cast<float>(2 + cascade);
            fixture.draw.activeTextureUnitMask |= std::uint64_t { 1 } << binding.sourceTextureUnit;
        }
        backend.acceptFrameTextures = false;
        require(sink.emit(fixture.draw, *world),
            "unregistered frame texture skips without aborting siblings");
        require(sink.lastResourceStatus() == OSG::ResourceLowerStatus::UnresolvedFrameTexture
                && backend.packets.size() == 3 && sink.stats().frameTextureMisses == 1,
            "missing producer registration is an explicit nonfatal gate");

        backend.acceptFrameTextures = true;
        require(sink.emit(fixture.draw, *world),
            "registered three-cascade draw reaches native submission");
        require(backend.packets.size() == 4 && backend.packets.back().shadowTextureCount == 3
                && backend.packets.back().shadowTextures[0] != OSG::InvalidNativeResource
                && backend.packets.back().shadowTextures[1] != OSG::InvalidNativeResource
                && backend.packets.back().shadowTextures[2] != OSG::InvalidNativeResource
                && backend.packets.back().shadowMatrices[2][0] == 4.f
                && backend.lastFrameTexture.roleIndex == 2,
            "native packet retains canonical shadow handles, matrices, and cascade order");

        RecordingBackend unshadowedBackend;
        unshadowedBackend.acceptFrameTextures = false;
        auto unshadowedSinkOwner
            = std::make_unique<OSG::OsgNativeResourceSink>(unshadowedBackend,
                OSG::NativeResourceBudget {
                    1024U * 1024U, 1024U * 1024U }, false);
        OSG::OsgNativeResourceSink& unshadowedSink
            = *unshadowedSinkOwner;
        require(unshadowedSink.emit(fixture.draw, *world),
            "bounded production bridge can lower a world draw before cascade handoff");
        require(unshadowedBackend.frameStateUpdates == 1
                && unshadowedBackend.frameTextureLookups == 0
                && unshadowedBackend.packets.size() == 1
                && unshadowedBackend.packets.back().shadowTextureCount == 0
                && unshadowedSink.stats().frameTextureBypasses == 3,
            "pre-cascade mode updates frame state and explicitly suppresses shadow sampling");
        unshadowedSink.clear();

        fixture.draw.activeTextureUnitMask = 0;
        fixture.draw.shadowBindingCount = 0;
        fixture.draw.shadowMatrixValueMask = 0;

        image->data()[0] = 0;
        image->dirty();
        require(sink.emit(fixture.draw, *world),
            "dirty image invalidates and replaces native texture residency");
        require(backend.textureUploads == 2 && backend.textureReleases == 1
                && sink.stats().textureInvalidations == 1
                && backend.texturePixels.front() == 0xff000000U,
            "image modified count controls texture re-upload");

        (*fixture.positions)[0].x() = 10.f;
        fixture.positions->dirty();
        require(sink.emit(fixture.draw, *world),
            "dirty geometry invalidates and replaces native geometry residency");
        require(backend.geometryUploads == 2 && backend.geometryReleases == 1
                && sink.stats().geometryInvalidations == 1
                && near(backend.geometryVertices.front().position[0], 10.f),
            "array modified count controls geometry re-upload");

        const ShaderPack::Permutation* ui = ShaderPack::findPermutation(ShaderPack::ProgramId::UiTextured);
        require(ui != nullptr && sink.emit(fixture.draw, *ui),
            "non-world finite program is skipped without aborting siblings");
        require(sink.lastResourceStatus() == OSG::ResourceLowerStatus::UnsupportedProgram
                && sink.stats().drawsSkipped == 3,
            "unsupported finite resource route fails closed");

        RecordingBackend diagnosticBackend;
        auto diagnosticSinkOwner
            = std::make_unique<OSG::OsgNativeResourceSink>(diagnosticBackend,
                OSG::NativeResourceBudget {
                    1024U * 1024U, 1024U * 1024U });
        OSG::OsgNativeResourceSink& diagnosticSink
            = *diagnosticSinkOwner;
        fixture.draw.tes3mpRemoteActorDiagnosticHighlight = true;
        fixture.draw.alphaTest = true;
        fixture.draw.alphaRef = 0.5f;
        require(diagnosticSink.emit(fixture.draw, *world)
                && diagnosticSink.emit(fixture.draw, *world),
            "opt-in remote actor diagnostic highlight submits twice");
        require(diagnosticBackend.textureUploads == 2
                && diagnosticSink.stats().tes3mpRemoteActorDiagnosticTextureUploads == 1
                && diagnosticSink.stats().tes3mpRemoteActorDiagnosticDrawsSubmitted == 2
                && diagnosticBackend.texturePixels
                    == std::vector<std::uint32_t>({ 0xffffffffU }),
            "diagnostic white texture is uploaded once and reused");
        const OSG::NativeDrawPacket& highlighted
            = diagnosticBackend.packets.back();
        require(!highlighted.depthTest && !highlighted.depthWrite
                && highlighted.cullMode == OSG::CullMode::None
                && !highlighted.alphaTest
                && highlighted.material.ambient
                    == std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f })
                && highlighted.material.diffuse
                    == std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f })
                && highlighted.material.emission
                    == std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f }),
            "diagnostic draw bypasses occluding depth, culling, and source alpha while forcing emissive magenta");
        diagnosticSink.clear();

        RecordingBackend preservedRasterBackend;
        auto preservedRasterSinkOwner
            = std::make_unique<OSG::OsgNativeResourceSink>(
                preservedRasterBackend, OSG::NativeResourceBudget {
                    1024U * 1024U, 1024U * 1024U });
        OSG::OsgNativeResourceSink& preservedRasterSink
            = *preservedRasterSinkOwner;
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveRasterState = true;
        fixture.draw.depthTest = true;
        fixture.draw.depthWrite = true;
        fixture.draw.cullMode = OSG::CullMode::Back;
        fixture.draw.alphaTest = true;
        fixture.draw.alphaRef = 0.5f;
        require(preservedRasterSink.emit(fixture.draw, *world),
            "diagnostic material can retain the actor's resolved raster state");
        const OSG::NativeDrawPacket& rasterPreserved
            = preservedRasterBackend.packets.back();
        require(rasterPreserved.depthTest && rasterPreserved.depthWrite
                && rasterPreserved.cullMode == OSG::CullMode::Back
                && rasterPreserved.alphaTest
                && near(rasterPreserved.alphaRef, 0.5f)
                && preservedRasterSink.stats()
                    .tes3mpRemoteActorDiagnosticRasterPreservedDrawsSubmitted == 1,
            "preserve-raster diagnostic changes only texture and material state");
        preservedRasterSink.clear();

        RecordingBackend sourceTextureBackend;
        auto sourceTextureSinkOwner
            = std::make_unique<OSG::OsgNativeResourceSink>(sourceTextureBackend,
                OSG::NativeResourceBudget {
                    1024U * 1024U, 1024U * 1024U });
        OSG::OsgNativeResourceSink& sourceTextureSink
            = *sourceTextureSinkOwner;
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveSourceTexture = true;
        require(sourceTextureSink.emit(fixture.draw, *world),
            "diagnostic material can retain the actor's real source texture");
        const OSG::NativeDrawPacket& sourceTexturePreserved
            = sourceTextureBackend.packets.back();
        require(sourceTextureBackend.textureUploads == 1
                && sourceTextureBackend.texturePixels.size() == 4
                && sourceTextureBackend.texturePixels.front() == 0xff000000U
                && sourceTextureSink.stats()
                    .tes3mpRemoteActorDiagnosticTextureUploads == 0
                && sourceTextureSink.stats()
                    .tes3mpRemoteActorDiagnosticSourceTextureDrawsSubmitted == 1
                && sourceTexturePreserved.depthTest
                && sourceTexturePreserved.material.emission
                    == std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f }),
            "preserve-source-texture diagnostic changes only material state");
        sourceTextureSink.clear();

        RecordingBackend materialBackend;
        OSG::OsgNativeResourceSink materialSink(materialBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveMaterial = true;
        require(materialSink.emit(fixture.draw, *world),
            "diagnostic ambient mode can retain the actor's real material");
        const OSG::NativeDrawPacket& materialPreserved
            = materialBackend.packets.back();
        require(near(materialPreserved.material.diffuse[0], 0.5f)
                && materialPreserved.material.emission
                    != std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f })
                && materialSink.stats()
                    .tes3mpRemoteActorDiagnosticMaterialPreservedDrawsSubmitted == 1,
            "preserve-material diagnostic does not replace source constants");
        materialSink.clear();

        fixture.draw.singlePlayerWorldDiagnosticBoundsTransform = true;
        RecordingBackend boundsBackend;
        OSG::OsgNativeResourceSink boundsSink(boundsBackend,
            { 1024U * 1024U, 1024U * 1024U });
        require(boundsSink.emit(fixture.draw, *world)
                && boundsBackend.geometryVertices.size() == fixture.positions->size()
                && boundsBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 2, 1, 0 })
                && near(boundsBackend.geometryVertices.front().position[0], 10.f)
                && near(boundsBackend.geometryVertices.front().color[0], 1.f)
                && near(boundsBackend.geometryVertices.front().color[1], 128.f / 255.f)
                && boundsSink.stats()
                    .singlePlayerWorldDiagnosticBoundsDrawsSubmitted == 1
                && boundsSink.stats()
                    .singlePlayerWorldDiagnosticBoundsIndexedDrawsSubmitted == 1
                && boundsSink.stats()
                    .singlePlayerWorldDiagnosticBoundsVerticesSubmitted == 3
                && boundsSink.stats()
                    .singlePlayerWorldDiagnosticBoundsElementsSubmitted == 3,
            "bounds diagnostic preserves real vertices and indices through native submission");
        boundsSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticBoundsTransform = false;

        RecordingBackend triangleBackend;
        OSG::OsgNativeResourceSink triangleSink(triangleBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticTriangle = true;
        require(triangleSink.emit(fixture.draw, *world)
                && triangleSink.emit(fixture.draw, *world)
                && triangleBackend.geometryUploads == 1
                && triangleBackend.geometryVertices.size() == 3
                && triangleBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(triangleBackend.geometryVertices[0].position[0], -0.25f)
                && near(triangleBackend.geometryVertices[1].position[0], 0.25f)
                && near(triangleBackend.geometryVertices[2].position[1], 0.28f)
                && triangleBackend.packets.back().first == 0
                && triangleBackend.packets.back().count == 3
                && triangleBackend.packets.back().indexed
                && triangleSink.stats()
                    .singlePlayerWorldDiagnosticTriangleDrawsSubmitted == 2
                && triangleSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "diagnostic triangle uploads once and replaces source geometry for each submission");
        triangleSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticTriangle = false;

        RecordingBackend unlitBackend;
        OSG::OsgNativeResourceSink unlitSink(unlitBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticUnlitColor = true;
        require(unlitSink.emit(fixture.draw, *world)
                && unlitSink.emit(fixture.draw, *world)
                && unlitBackend.geometryUploads == 1
                && unlitBackend.geometryVertices.size() == 3
                && unlitBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(unlitBackend.geometryVertices[0].color[0], 1.f)
                && near(unlitBackend.geometryVertices[0].color[1], 0.f)
                && near(unlitBackend.geometryVertices[0].color[2], 1.f)
                && unlitBackend.packets.back().diagnosticUnlitColor
                && unlitSink.stats().singlePlayerWorldDiagnosticUnlitDrawsSubmitted == 2
                && unlitSink.stats().singlePlayerWorldDiagnosticUnlitUploads == 1,
            "unlit diagnostic triangle carries direct magenta color and packet routing proof");
        unlitSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticUnlitColor = false;

        RecordingBackend worldVertexBackend;
        OSG::OsgNativeResourceSink worldVertexSink(worldVertexBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment = true;
        require(worldVertexSink.emit(fixture.draw, *world)
                && worldVertexSink.emit(fixture.draw, *world)
                && worldVertexBackend.geometryUploads == 1
                && worldVertexBackend.geometryVertices.size() == 3
                && worldVertexBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(worldVertexBackend.geometryVertices[0].color[0], 1.f)
                && near(worldVertexBackend.geometryVertices[0].color[1], 1.f)
                && near(worldVertexBackend.geometryVertices[0].color[2], 1.f)
                && worldVertexBackend.packets.back()
                    .diagnosticWorldVertexConstantFragment
                && worldVertexSink.stats()
                    .singlePlayerWorldDiagnosticWorldVertexConstantFragmentDrawsSubmitted
                    == 2
                && worldVertexSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "world-vertex diagnostic reuses the known white triangle and routes the constant fragment");
        worldVertexSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldVertexConstantFragment = false;

        RecordingBackend lightingBackend;
        OSG::OsgNativeResourceSink lightingSink(lightingBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldVertexLightingFragment = true;
        require(lightingSink.emit(fixture.draw, *world)
                && lightingSink.emit(fixture.draw, *world)
                && lightingBackend.geometryUploads == 1
                && lightingBackend.geometryVertices.size() == 3
                && lightingBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(lightingBackend.geometryVertices[0].color[0], 1.f)
                && near(lightingBackend.geometryVertices[0].color[1], 1.f)
                && near(lightingBackend.geometryVertices[0].color[2], 1.f)
                && lightingBackend.packets.back()
                    .diagnosticWorldVertexLightingFragment
                && lightingSink.stats()
                    .singlePlayerWorldDiagnosticWorldVertexLightingFragmentDrawsSubmitted
                    == 2
                && lightingSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "lighting diagnostic reuses the known triangle and routes the WorldLit COLOR0 fragment");
        lightingSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldVertexLightingFragment = false;

        RecordingBackend color0Backend;
        OSG::OsgNativeResourceSink color0Sink(color0Backend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldPositionConstantColor = true;
        require(color0Sink.emit(fixture.draw, *world)
                && color0Sink.emit(fixture.draw, *world)
                && color0Backend.geometryUploads == 1
                && color0Backend.geometryVertices.size() == 3
                && color0Backend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && color0Backend.packets.back()
                    .diagnosticWorldPositionConstantColor
                && color0Sink.stats()
                    .singlePlayerWorldDiagnosticWorldPositionConstantColorDrawsSubmitted
                    == 2
                && color0Sink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "COLOR0 diagnostic reuses the known triangle and routes the diagnostic world-position vertex");
        color0Sink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldPositionConstantColor = false;

        RecordingBackend vertexColorBackend;
        OSG::OsgNativeResourceSink vertexColorSink(vertexColorBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldPositionVertexColor = true;
        require(vertexColorSink.emit(fixture.draw, *world)
                && vertexColorSink.emit(fixture.draw, *world)
                && vertexColorBackend.geometryUploads == 1
                && vertexColorBackend.geometryVertices.size() == 3
                && vertexColorBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(vertexColorBackend.geometryVertices[0].color[0], 1.f)
                && near(vertexColorBackend.geometryVertices[0].color[1], 1.f)
                && near(vertexColorBackend.geometryVertices[0].color[2], 1.f)
                && vertexColorBackend.packets.back()
                    .diagnosticWorldPositionVertexColor
                && vertexColorSink.stats()
                    .singlePlayerWorldDiagnosticWorldPositionVertexColorDrawsSubmitted
                    == 2
                && vertexColorSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "vertex-color diagnostic reuses the known white triangle and routes its COLOR0 input");
        vertexColorSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldPositionVertexColor = false;

        RecordingBackend signatureColorBackend;
        OSG::OsgNativeResourceSink signatureColorSink(signatureColorBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldSignatureVertexColor = true;
        require(signatureColorSink.emit(fixture.draw, *world)
                && signatureColorSink.emit(fixture.draw, *world)
                && signatureColorBackend.geometryUploads == 1
                && signatureColorBackend.geometryVertices.size() == 3
                && signatureColorBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(signatureColorBackend.geometryVertices[0].normal[2], 1.f)
                && near(signatureColorBackend.geometryVertices[0].color[0], 1.f)
                && near(signatureColorBackend.geometryVertices[0].color[1], 1.f)
                && near(signatureColorBackend.geometryVertices[0].color[2], 1.f)
                && signatureColorBackend.packets.back()
                    .diagnosticWorldSignatureVertexColor
                && signatureColorSink.stats()
                    .singlePlayerWorldDiagnosticWorldSignatureVertexColorDrawsSubmitted
                    == 2
                && signatureColorSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "signature-color diagnostic reuses the known white triangle and routes the complete WorldLit input layout");
        signatureColorSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldSignatureVertexColor = false;

        RecordingBackend inputColorBackend;
        OSG::OsgNativeResourceSink inputColorSink(inputColorBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldInputVertexColor = true;
        require(inputColorSink.emit(fixture.draw, *world)
                && inputColorSink.emit(fixture.draw, *world)
                && inputColorBackend.geometryUploads == 1
                && inputColorBackend.geometryVertices.size() == 3
                && inputColorBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(inputColorBackend.geometryVertices[0].normal[2], 1.f)
                && near(inputColorBackend.geometryVertices[0].color[0], 1.f)
                && near(inputColorBackend.geometryVertices[0].color[1], 1.f)
                && near(inputColorBackend.geometryVertices[0].color[2], 1.f)
                && inputColorBackend.packets.back()
                    .diagnosticWorldInputVertexColor
                && inputColorSink.stats()
                    .singlePlayerWorldDiagnosticWorldInputVertexColorDrawsSubmitted
                    == 2
                && inputColorSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "input-color diagnostic reuses the known white triangle and routes the exact WorldLit inputs to minimal outputs");
        inputColorSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldInputVertexColor = false;

        RecordingBackend viewPositionColorBackend;
        OSG::OsgNativeResourceSink viewPositionColorSink(viewPositionColorBackend,
            { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldViewPositionVertexColor = true;
        require(viewPositionColorSink.emit(fixture.draw, *world)
                && viewPositionColorSink.emit(fixture.draw, *world)
                && viewPositionColorBackend.geometryUploads == 1
                && viewPositionColorBackend.geometryVertices.size() == 3
                && viewPositionColorBackend.geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(viewPositionColorBackend.geometryVertices[0].normal[2], 1.f)
                && near(viewPositionColorBackend.geometryVertices[0].color[0], 1.f)
                && viewPositionColorBackend.packets.back()
                    .diagnosticWorldViewPositionVertexColor
                && viewPositionColorSink.stats()
                    .singlePlayerWorldDiagnosticWorldViewPositionVertexColorDrawsSubmitted
                    == 2
                && viewPositionColorSink.stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "view-position diagnostic reuses exact WorldLit inputs and adds only TEXCOORD1");
        viewPositionColorSink.clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldViewPositionVertexColor = false;

        auto shadow0ColorBackend = std::make_unique<RecordingBackend>();
        auto shadow0ColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *shadow0ColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow0VertexColor = true;
        require(shadow0ColorSink->emit(fixture.draw, *world)
                && shadow0ColorSink->emit(fixture.draw, *world)
                && shadow0ColorBackend->geometryUploads == 1
                && shadow0ColorBackend->geometryVertices.size() == 3
                && shadow0ColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(shadow0ColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(shadow0ColorBackend->geometryVertices[0].color[0], 1.f)
                && shadow0ColorBackend->packets.back()
                    .diagnosticWorldShadow0VertexColor
                && shadow0ColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldShadow0VertexColorDrawsSubmitted
                    == 2
                && shadow0ColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "shadow0 diagnostic reuses exact WorldLit inputs and adds only TEXCOORD2");
        shadow0ColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow0VertexColor = false;

        auto shadow1ColorBackend = std::make_unique<RecordingBackend>();
        auto shadow1ColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *shadow1ColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow1VertexColor = true;
        require(shadow1ColorSink->emit(fixture.draw, *world)
                && shadow1ColorSink->emit(fixture.draw, *world)
                && shadow1ColorBackend->geometryUploads == 1
                && shadow1ColorBackend->geometryVertices.size() == 3
                && shadow1ColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(shadow1ColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(shadow1ColorBackend->geometryVertices[0].color[0], 1.f)
                && shadow1ColorBackend->packets.back()
                    .diagnosticWorldShadow1VertexColor
                && shadow1ColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldShadow1VertexColorDrawsSubmitted
                    == 2
                && shadow1ColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "shadow1 diagnostic reuses exact WorldLit inputs and adds only TEXCOORD3");
        shadow1ColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow1VertexColor = false;

        auto shadow2ColorBackend = std::make_unique<RecordingBackend>();
        auto shadow2ColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *shadow2ColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow2VertexColor = true;
        require(shadow2ColorSink->emit(fixture.draw, *world)
                && shadow2ColorSink->emit(fixture.draw, *world)
                && shadow2ColorBackend->geometryUploads == 1
                && shadow2ColorBackend->geometryVertices.size() == 3
                && shadow2ColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(shadow2ColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(shadow2ColorBackend->geometryVertices[0].color[0], 1.f)
                && shadow2ColorBackend->packets.back()
                    .diagnosticWorldShadow2VertexColor
                && shadow2ColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldShadow2VertexColorDrawsSubmitted
                    == 2
                && shadow2ColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "shadow2 diagnostic reuses exact WorldLit inputs and adds only TEXCOORD4");
        shadow2ColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldShadow2VertexColor = false;

        auto secondaryColorBackend = std::make_unique<RecordingBackend>();
        auto secondaryColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *secondaryColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldSecondaryVertexColor = true;
        require(secondaryColorSink->emit(fixture.draw, *world)
                && secondaryColorSink->emit(fixture.draw, *world)
                && secondaryColorBackend->geometryUploads == 1
                && secondaryColorBackend->geometryVertices.size() == 3
                && secondaryColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(secondaryColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(secondaryColorBackend->geometryVertices[0].color[0], 1.f)
                && secondaryColorBackend->packets.back()
                    .diagnosticWorldSecondaryVertexColor
                && secondaryColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldSecondaryVertexColorDrawsSubmitted
                    == 2
                && secondaryColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "secondary diagnostic reuses WP918 and adds only COLOR1");
        secondaryColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldSecondaryVertexColor = false;

        auto viewShadowsColorBackend = std::make_unique<RecordingBackend>();
        auto viewShadowsColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *viewShadowsColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldViewShadowsVertexColor = true;
        require(viewShadowsColorSink->emit(fixture.draw, *world)
                && viewShadowsColorSink->emit(fixture.draw, *world)
                && viewShadowsColorBackend->geometryUploads == 1
                && viewShadowsColorBackend->geometryVertices.size() == 3
                && viewShadowsColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(viewShadowsColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(viewShadowsColorBackend->geometryVertices[0].color[0], 1.f)
                && viewShadowsColorBackend->packets.back()
                    .diagnosticWorldViewShadowsVertexColor
                && viewShadowsColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldViewShadowsVertexColorDrawsSubmitted
                    == 2
                && viewShadowsColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "view-shadows diagnostic reuses WP919 with production shadow expressions");
        viewShadowsColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldViewShadowsVertexColor = false;

        auto globalAmbientColorBackend = std::make_unique<RecordingBackend>();
        auto globalAmbientColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *globalAmbientColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor = true;
        require(globalAmbientColorSink->emit(fixture.draw, *world)
                && globalAmbientColorSink->emit(fixture.draw, *world)
                && globalAmbientColorBackend->geometryUploads == 1
                && globalAmbientColorBackend->geometryVertices.size() == 3
                && globalAmbientColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(globalAmbientColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(globalAmbientColorBackend->geometryVertices[0].color[0], 1.f)
                && globalAmbientColorBackend->packets.back()
                    .diagnosticWorldGlobalAmbientVertexColor
                && globalAmbientColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColorDrawsSubmitted
                    == 2
                && globalAmbientColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "global-ambient diagnostic reuses the complete WorldLit interface");
        globalAmbientColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldGlobalAmbientVertexColor = false;

        auto materialAmbientColorBackend = std::make_unique<RecordingBackend>();
        auto materialAmbientColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *materialAmbientColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor = true;
        require(materialAmbientColorSink->emit(fixture.draw, *world)
                && materialAmbientColorSink->emit(fixture.draw, *world)
                && materialAmbientColorBackend->geometryUploads == 1
                && materialAmbientColorBackend->geometryVertices.size() == 3
                && materialAmbientColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(materialAmbientColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(materialAmbientColorBackend->geometryVertices[0].color[0], 1.f)
                && materialAmbientColorBackend->packets.back()
                    .diagnosticWorldMaterialAmbientVertexColor
                && materialAmbientColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColorDrawsSubmitted
                    == 2
                && materialAmbientColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "material-ambient diagnostic reuses the complete WorldLit interface");
        materialAmbientColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldMaterialAmbientVertexColor = false;

        auto ambientEmissionColorBackend = std::make_unique<RecordingBackend>();
        auto ambientEmissionColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *ambientEmissionColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor = true;
        require(ambientEmissionColorSink->emit(fixture.draw, *world)
                && ambientEmissionColorSink->emit(fixture.draw, *world)
                && ambientEmissionColorBackend->geometryUploads == 1
                && ambientEmissionColorBackend->geometryVertices.size() == 3
                && ambientEmissionColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(ambientEmissionColorBackend->geometryVertices[0].normal[2], 1.f)
                && near(ambientEmissionColorBackend->geometryVertices[0].color[0], 1.f)
                && ambientEmissionColorBackend->packets.back()
                    .diagnosticWorldAmbientEmissionVertexColor
                && ambientEmissionColorBackend->packets.back().material.ambient
                    == std::array<float, 4>({ 1.f, 1.f, 1.f, 1.f })
                && ambientEmissionColorBackend->packets.back().material.emission
                    == std::array<float, 4>({ 1.f, 0.f, 0.f, 1.f })
                && near(ambientEmissionColorBackend->packets.back().emissiveMultiplier,
                    1.f)
                && ambientEmissionColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColorDrawsSubmitted
                    == 2
                && ambientEmissionColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "ambient-emission diagnostic reuses the complete WorldLit interface");
        ambientEmissionColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldAmbientEmissionVertexColor = false;

        auto directionalDiffuseColorBackend = std::make_unique<RecordingBackend>();
        auto directionalDiffuseColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *directionalDiffuseColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor = true;
        require(directionalDiffuseColorSink->emit(fixture.draw, *world)
                && directionalDiffuseColorSink->emit(fixture.draw, *world)
                && directionalDiffuseColorBackend->geometryUploads == 1
                && directionalDiffuseColorBackend->geometryVertices.size() == 3
                && directionalDiffuseColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(directionalDiffuseColorBackend->geometryVertices[0].normal[2],
                    1.f)
                && near(directionalDiffuseColorBackend->geometryVertices[0].color[0],
                    1.f)
                && directionalDiffuseColorBackend->packets.back()
                    .diagnosticWorldDirectionalDiffuseVertexColor
                && directionalDiffuseColorBackend->packets.back().lightCount == 1
                && directionalDiffuseColorBackend->packets.back().lights[0].position
                    == std::array<float, 4>({ 0.f, 0.f, 1.f, 0.f })
                && directionalDiffuseColorBackend->packets.back().lights[0].diffuse
                    == std::array<float, 4>({ 1.f, 0.f, 0.f, 1.f })
                && directionalDiffuseColorBackend->packets.back().material.ambient
                    == std::array<float, 4>({ 1.f, 1.f, 1.f, 1.f })
                && directionalDiffuseColorBackend->packets.back().material.diffuse
                    == std::array<float, 4>({ 1.f, 1.f, 1.f, 1.f })
                && directionalDiffuseColorBackend->packets.back().material.emission
                    == std::array<float, 4>({ 0.f, 1.f, 0.f, 1.f })
                && near(directionalDiffuseColorBackend->packets.back()
                        .emissiveMultiplier,
                    1.f)
                && directionalDiffuseColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColorDrawsSubmitted
                    == 2
                && directionalDiffuseColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "directional-diffuse diagnostic reuses the complete WorldLit interface");
        directionalDiffuseColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldDirectionalDiffuseVertexColor = false;

        auto pointLightPrimaryColorBackend = std::make_unique<RecordingBackend>();
        auto pointLightPrimaryColorSink = std::make_unique<OSG::OsgNativeResourceSink>(
            *pointLightPrimaryColorBackend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        fixture.draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor = true;
        require(pointLightPrimaryColorSink->emit(fixture.draw, *world)
                && pointLightPrimaryColorSink->emit(fixture.draw, *world)
                && pointLightPrimaryColorBackend->geometryUploads == 1
                && pointLightPrimaryColorBackend->geometryVertices.size() == 3
                && pointLightPrimaryColorBackend->geometryIndices
                    == std::vector<std::uint16_t>({ 0, 1, 2 })
                && near(pointLightPrimaryColorBackend->geometryVertices[0].normal[2],
                    1.f)
                && near(pointLightPrimaryColorBackend->geometryVertices[0].color[0],
                    1.f)
                && pointLightPrimaryColorBackend->packets.back()
                    .diagnosticWorldPointLightPrimaryVertexColor
                && pointLightPrimaryColorBackend->packets.back().lightCount == 2
                && pointLightPrimaryColorBackend->packets.back().lights[0].position
                    == std::array<float, 4>({ 0.f, 0.f, 1.f, 0.f })
                && pointLightPrimaryColorBackend->packets.back().lights[0].diffuse
                    == std::array<float, 4>({ 0.f, 0.f, 0.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().lights[1].position
                    == std::array<float, 4>({ 0.f, 0.f, 1.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().lights[1].ambient
                    == std::array<float, 4>({ 0.f, 1.f, 0.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().lights[1].diffuse
                    == std::array<float, 4>({ 1.f, 0.f, 0.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().lights[1].attenuation
                    == std::array<float, 4>({ 1.f, 0.f, 0.f, 100.f })
                && pointLightPrimaryColorBackend->packets.back().material.ambient
                    == std::array<float, 4>({ 1.f, 1.f, 1.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().material.diffuse
                    == std::array<float, 4>({ 1.f, 1.f, 1.f, 1.f })
                && pointLightPrimaryColorBackend->packets.back().material.emission
                    == std::array<float, 4>({ 0.f, 0.f, 1.f, 1.f })
                && near(pointLightPrimaryColorBackend->packets.back()
                        .emissiveMultiplier,
                    1.f)
                && pointLightPrimaryColorSink->stats()
                    .singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColorDrawsSubmitted
                    == 2
                && pointLightPrimaryColorSink->stats()
                    .singlePlayerWorldDiagnosticTriangleUploads == 1,
            "point-light primary diagnostic reuses the complete WorldLit interface");
        pointLightPrimaryColorSink->clear();
        fixture.draw.singlePlayerWorldDiagnosticWorldPointLightPrimaryVertexColor = false;
        fixture.draw.tes3mpRemoteActorDiagnosticHighlight = false;
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveRasterState = false;
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveSourceTexture = false;
        fixture.draw.tes3mpRemoteActorDiagnosticPreserveMaterial = false;
        fixture.draw.alphaTest = false;
        fixture.draw.alphaRef = 0.f;

        OSG::ResolvedDraw boundedDraw = fixture.draw;
        require(OSG::applySinglePlayerWorldDiagnosticBounds(boundedDraw)
                && boundedDraw.singlePlayerWorldDiagnosticBoundsTransform
                && boundedDraw.projection
                    == std::array<float, 16>({
                        1.f, 0.f, 0.f, 0.f,
                        0.f, 1.f, 0.f, 0.f,
                        0.f, 0.f, 1.f, 0.f,
                        0.f, 0.f, 0.f, 1.f,
                    })
                && !boundedDraw.viewport.enabled && !boundedDraw.scissor.enabled
                && boundedDraw.frameState.globalAmbient
                    == std::array<float, 4>({ 1.f, 0.f, 1.f, 1.f })
                && near(boundedDraw.frameState.fogScale, 0.f),
            "bounds diagnostic applies deterministic clip and fragment visibility controls");
        for (const osg::Vec3& position : *fixture.positions)
        {
            const float x = boundedDraw.modelView[0] * position.x()
                + boundedDraw.modelView[1] * position.y()
                + boundedDraw.modelView[2] * position.z()
                + boundedDraw.modelView[3];
            const float y = boundedDraw.modelView[4] * position.x()
                + boundedDraw.modelView[5] * position.y()
                + boundedDraw.modelView[6] * position.z()
                + boundedDraw.modelView[7];
            require(std::abs(x) <= 0.32001f && std::abs(y) <= 0.32001f,
                "bounds diagnostic contains transformed source vertices in the central viewport");
        }

        sink.clear();
        require(backend.geometryReleases == 2 && backend.textureReleases == 2
                && sink.stats().geometryResidents == 0 && sink.stats().textureResidents == 0
                && sink.stats().residentGeometryBytes == 0
                && sink.stats().residentTextureBytes == 0,
            "explicit residency clear releases backend handles");
        releaseTextureDraw(textureDraw);

        GeometryFixture rejectedFixture;
        osg::ref_ptr<osg::Image> rejectedImage = new osg::Image;
        rejectedImage->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto rejectedTextureDraw = makeTextureDraw(rejectedImage);
        rejectedFixture.draw.baseTexture = rejectedTextureDraw.baseTexture;
        rejectedFixture.draw.textureIdentity = rejectedTextureDraw.textureIdentity;
        RecordingBackend rejectedBackend;
        rejectedBackend.acceptUploads = false;
        OSG::OsgNativeResourceSink rejectedSink(
            rejectedBackend, { 1024U * 1024U, 1024U * 1024U });
        require(!rejectedSink.emit(rejectedFixture.draw, *world),
            "backend upload rejection aborts extraction");
        require(rejectedSink.lastResourceStatus() == OSG::ResourceLowerStatus::BackendRejected,
            "backend rejection status is explicit");
        releaseTextureDraw(rejectedTextureDraw);

        GeometryFixture capacityGeometryA;
        GeometryFixture capacityGeometryB;
        osg::ref_ptr<osg::Image> capacitySharedImage = new osg::Image;
        capacitySharedImage->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto capacitySharedTexture = makeTextureDraw(capacitySharedImage);
        capacityGeometryA.draw.baseTexture = capacitySharedTexture.baseTexture;
        capacityGeometryA.draw.textureIdentity = capacitySharedTexture.textureIdentity;
        capacityGeometryB.draw.baseTexture = capacitySharedTexture.baseTexture;
        capacityGeometryB.draw.textureIdentity = capacitySharedTexture.textureIdentity;
        RecordingBackend geometryCapacityBackend;
        geometryCapacityBackend.maximumGeometryResources = 1;
        auto geometryCapacitySink = std::make_unique<OSG::OsgNativeResourceSink>(
            geometryCapacityBackend, OSG::NativeResourceBudget {
                1024U * 1024U, 1024U * 1024U });
        require(geometryCapacitySink->emit(capacityGeometryA.draw, *world)
                && geometryCapacitySink->emit(capacityGeometryB.draw, *world),
            "world geometry rotates one resident when the backend preserves UI slots");
        require(geometryCapacitySink->stats().geometryCapacityEvictions == 1
                && geometryCapacitySink->stats().geometryResidents == 1
                && geometryCapacityBackend.geometryReleases == 1
                && geometryCapacityBackend.geometryUploads == 2,
            "geometry capacity retry is bounded, observable, and successful");
        geometryCapacitySink->clear();
        geometryCapacitySink.reset();
        releaseTextureDraw(capacitySharedTexture);

        GeometryFixture capacityTextureFixture;
        osg::ref_ptr<osg::Image> capacityImageA = new osg::Image;
        osg::ref_ptr<osg::Image> capacityImageB = new osg::Image;
        capacityImageA->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        capacityImageB->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto capacityTextureA = makeTextureDraw(capacityImageA);
        auto capacityTextureB = makeTextureDraw(capacityImageB);
        RecordingBackend textureCapacityBackend;
        textureCapacityBackend.maximumTextureResources = 1;
        auto textureCapacitySink = std::make_unique<OSG::OsgNativeResourceSink>(
            textureCapacityBackend, OSG::NativeResourceBudget {
                1024U * 1024U, 1024U * 1024U });
        capacityTextureFixture.draw.baseTexture = capacityTextureA.baseTexture;
        capacityTextureFixture.draw.textureIdentity = capacityTextureA.textureIdentity;
        require(textureCapacitySink->emit(capacityTextureFixture.draw, *world),
            "first texture occupies the bounded backend slot");
        capacityTextureFixture.draw.baseTexture = capacityTextureB.baseTexture;
        capacityTextureFixture.draw.textureIdentity = capacityTextureB.textureIdentity;
        require(textureCapacitySink->emit(capacityTextureFixture.draw, *world),
            "world texture rotates one resident when the backend preserves UI slots");
        require(textureCapacitySink->stats().textureCapacityEvictions == 1
                && textureCapacitySink->stats().textureResidents == 1
                && textureCapacityBackend.textureReleases == 1
                && textureCapacityBackend.textureUploads == 2,
            "texture capacity retry is bounded, observable, and successful");
        textureCapacitySink->clear();
        textureCapacitySink.reset();
        releaseTextureDraw(capacityTextureA);
        releaseTextureDraw(capacityTextureB);

        GeometryFixture budgetFixture;
        osg::ref_ptr<osg::Image> budgetImage = new osg::Image;
        budgetImage->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto budgetTextureDraw = makeTextureDraw(budgetImage);
        budgetFixture.draw.baseTexture = budgetTextureDraw.baseTexture;
        budgetFixture.draw.textureIdentity = budgetTextureDraw.textureIdentity;
        RecordingBackend budgetBackend;
        OSG::OsgNativeResourceSink budgetSink(
            budgetBackend, { 1024U * 1024U, 8U });
        require(budgetSink.emit(budgetFixture.draw, *world),
            "resource beyond the configured byte budget skips without corrupting traversal");
        require(budgetSink.lastResourceStatus() == OSG::ResourceLowerStatus::BudgetExceeded
                && budgetBackend.geometryUploads == 1 && budgetBackend.textureUploads == 0,
            "texture byte budget is enforced before upload");
        releaseTextureDraw(budgetTextureDraw);

        GeometryFixture shadowFixture;
        osg::ref_ptr<osg::Image> shadowImage = new osg::Image;
        shadowImage->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        std::fill(shadowImage->data(), shadowImage->data() + 4, 255U);
        auto shadowTextureDraw = makeTextureDraw(shadowImage);
        shadowFixture.draw.baseTexture = shadowTextureDraw.baseTexture;
        shadowFixture.draw.textureIdentity = shadowTextureDraw.textureIdentity;
        shadowFixture.draw.alphaTest = true;
        shadowFixture.draw.alphaRef = 0.5f;
        RecordingBackend shadowBackend;
        OSG::OsgNativeResourceSink shadowSink(
            shadowBackend, { 1024U * 1024U, 1024U * 1024U });
        const ShaderPack::Permutation* shadow
            = ShaderPack::findPermutation(ShaderPack::ProgramId::ShadowAlpha);
        require(shadow != nullptr && shadowSink.emit(shadowFixture.draw, *shadow),
            "shadow-alpha finite program lowers through the native resource path");
        require(shadowBackend.packets.size() == 1
                && shadowBackend.packets[0].program == ShaderPack::ProgramId::ShadowAlpha
                && shadowBackend.packets[0].shadowTextureCount == 0
                && shadowBackend.packets[0].alphaTest
                && shadowBackend.packets[0].alphaRef == 0.5f,
            "shadow-caster packet retains alpha and excludes consumer-only cascades");
        shadowFixture.draw.alphaRef = 0.25f;
        require(shadowSink.emit(shadowFixture.draw, *shadow)
                && shadowSink.lastResourceStatus() == OSG::ResourceLowerStatus::UnsupportedProgram
                && shadowBackend.packets.size() == 1,
            "unsupported shadow alpha threshold fails closed before native submission");
        shadowSink.clear();
        releaseTextureDraw(shadowTextureDraw);
    }

    void testSkyNativeResourceSink()
    {
        using namespace OpenMWPS3;
        const ShaderPack::Permutation* sky
            = ShaderPack::findPermutation(ShaderPack::ProgramId::Sky);
        require(sky != nullptr, "sky finite permutation exists");

        osg::ref_ptr<osg::Image> cloudImage = new osg::Image;
        cloudImage->allocateImage(2, 2, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto cloudTextureDraw = makeTextureDraw(cloudImage);
        GeometryFixture cloudFixture;
        cloudFixture.draw.baseTexture = cloudTextureDraw.baseTexture;
        cloudFixture.draw.textureIdentity = cloudTextureDraw.textureIdentity;
        cloudFixture.draw.environmentRoute
            = OSG::EnvironmentRouteCategory::Sky;
        cloudFixture.draw.activeTextureUnitMask = 0x8001U;
        cloudFixture.draw.skyPass = 2;
        cloudFixture.draw.skyOpacity = 0.625f;
        cloudFixture.draw.depthTest = true;
        cloudFixture.draw.depthWrite = false;
        cloudFixture.draw.depthCompare = OSG::DepthCompare::LessOrEqual;
        cloudFixture.draw.blendMode = Renderer::NativeBlendMode::Alpha;
        cloudFixture.draw.cullMode = Renderer::CullMode::Back;

        RecordingBackend backend;
        OSG::OsgNativeResourceSink sink(backend,
            OSG::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
        require(sink.emit(cloudFixture.draw, *sky)
                && backend.geometryUploads == 1
                && backend.textureUploads == 1
                && backend.packets.size() == 1
                && backend.packets.back().program
                    == ShaderPack::ProgramId::Sky
                && backend.packets.back().skyPass == 2
                && backend.packets.back().skyOpacity == 0.625f
                && !backend.packets.back().depthWrite
                && backend.packets.back().blendMode
                    == Renderer::NativeBlendMode::Alpha
                && backend.packets.back().cullMode
                    == Renderer::CullMode::Back,
            "captured cloud state lowers to one exact native sky packet");
        sink.clear();
        releaseTextureDraw(cloudTextureDraw);

        osg::ref_ptr<osg::Image> atmosphereImage = new osg::Image;
        atmosphereImage->allocateImage(
            1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        auto atmosphereTextureDraw = makeTextureDraw(atmosphereImage);
        GeometryFixture atmosphereFixture;
        atmosphereFixture.draw.baseTexture
            = atmosphereTextureDraw.baseTexture;
        atmosphereFixture.draw.textureIdentity
            = atmosphereTextureDraw.textureIdentity;
        atmosphereFixture.draw.texCoords = nullptr;
        atmosphereFixture.draw.environmentRoute
            = OSG::EnvironmentRouteCategory::Sky;
        atmosphereFixture.draw.activeTextureUnitMask = 0x8001U;
        atmosphereFixture.draw.skyPass = 0;
        atmosphereFixture.draw.skyOpacity = 1.f;
        atmosphereFixture.draw.depthTest = true;
        atmosphereFixture.draw.depthWrite = false;
        atmosphereFixture.draw.depthCompare
            = OSG::DepthCompare::LessOrEqual;
        atmosphereFixture.draw.blendMode
            = Renderer::NativeBlendMode::Alpha;
        atmosphereFixture.draw.cullMode = Renderer::CullMode::Back;
        require(sink.emit(atmosphereFixture.draw, *sky)
                && backend.geometryVertices.size() == 3
                && near(backend.geometryVertices[0].texCoord[0], 0.f)
                && near(backend.geometryVertices[2].texCoord[1], 0.f)
                && backend.packets.size() == 2
                && backend.packets.back().program
                    == ShaderPack::ProgramId::Sky
                && backend.packets.back().skyPass == 0
                && backend.packets.back().cullMode
                    == Renderer::CullMode::None
                && backend.packets.back().blendMode
                    == Renderer::NativeBlendMode::Disabled,
            "captured atmosphere state lowers constant UVs to the exact two-sided opaque packet required by the late RSX reassert");
        sink.clear();
        releaseTextureDraw(atmosphereTextureDraw);
    }

    void testNativeWorldBridgeLifecycle()
    {
        RecordingBackend backend;
        RecordingFrameGraph frameGraph;
        OpenMWPS3::Renderer::installNativeWorldBackend(&backend, &frameGraph);
        osg::ref_ptr<osg::Group> root = new osg::Group;
        require(OpenMWPS3::OSG::installNativeWorldBridge(*root),
            "native world bridge installs on a live scene root");
        require(OpenMWPS3::OSG::nativeWorldBridgeInstalled(),
            "native world bridge reports its installed lifecycle");
        const osg::StateSet* stateSet = root->getStateSet();
        require(stateSet != nullptr && stateSet->useRenderBinDetails()
                && stateSet->getBinNumber() == 0
                && stateSet->getBinName() == OpenMWPS3::OSG::WorldRenderBinName,
            "native world bridge routes the scene root without a bin override");
        OpenMWPS3::OSG::shutdownNativeWorldBridge();
        require(!OpenMWPS3::OSG::nativeWorldBridgeInstalled(),
            "native world bridge shuts down before the backend owner");
        OpenMWPS3::Renderer::installNativeWorldBackend(nullptr);
    }

    void testNativeShadowHandoffRegistry()
    {
        using namespace OpenMWPS3;
        OSG::NativeShadowHandoffRegistry registry;
        constexpr std::uint32_t Traversal = 41;
        registry.beginPublication(Traversal);

        std::array<std::array<float, 16>, 3> matrices {};
        std::array<std::array<float, 16>, 3> projections {};
        for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
        {
            matrices[cascade][0] = 1.f;
            matrices[cascade][5] = 1.f;
            matrices[cascade][10] = 1.f;
            matrices[cascade][15] = 1.f;
            matrices[cascade][12] = static_cast<float>(cascade + 1);
            projections[cascade] = matrices[cascade];
            projections[cascade][10] = 0.25f + static_cast<float>(cascade);
            require(registry.publishMatrix(Traversal, cascade, matrices[cascade]),
                "published finite per-view shadow matrix");
            require(registry.publishCascade(Traversal, {
                    {
                        Renderer::NativeFrameTextureRole::ShadowCascade,
                        0x490000U + cascade,
                        static_cast<std::uint32_t>(29U + cascade),
                        cascade,
                    },
                    1024,
                    1024,
                }, projections[cascade]), "published bounded native shadow cascade");
        }

        // Stereo cull visitors can reuse a traversal number. A newer view must
        // remain distinct rather than replacing the exact textures above.
        registry.beginPublication(Traversal);
        for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
        {
            std::array<float, 16> stereoMatrix = matrices[cascade];
            stereoMatrix[13] = 10.f + cascade;
            std::array<float, 16> stereoProjection = projections[cascade];
            stereoProjection[14] = 20.f + cascade;
            require(registry.publishMatrix(Traversal, cascade, stereoMatrix)
                    && registry.publishCascade(Traversal, {
                        {
                            Renderer::NativeFrameTextureRole::ShadowCascade,
                            0x491000U + cascade,
                            static_cast<std::uint32_t>(29U + cascade),
                            cascade,
                        },
                        1024,
                        1024,
                    }, stereoProjection),
                "same-number stereo publication remains independently addressable");
        }

        Renderer::NativeShadowCascadeRequest matched;
        require(registry.matchCascade(projections[1], matched)
                && matched.texture.roleIndex == 1
                && matched.texture.textureIdentity == 0x490001U,
            "orthographic projection selects exact published cascade identity");

        OSG::ResolvedDraw world;
        world.shadowBindingCount = 3;
        world.shadowSamplerValueMask = 0x7U;
        world.shadowTextureMask = 0x7U;
        for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
        {
            world.shadowBindings[cascade].textureIdentity = 0x490000U + cascade;
            world.shadowBindings[cascade].sourceTextureUnit = 29U + cascade;
            world.shadowBindings[cascade].texture
                = reinterpret_cast<const osg::Texture2D*>(static_cast<std::uintptr_t>(0x1000U + cascade));
        }
        RecordingFrameGraph frameGraph;
        require(registry.prepareWorldDraw(world, frameGraph),
            "perspective consumer receives published matrices and bounded targets");
        require(world.shadowMatrixValueMask == 0x7U
                && world.shadowPublishedMatrixMask == 0x7U
                && world.shadowBindings[2].matrix == matrices[2]
                && frameGraph.ensures == 3
                && frameGraph.ensured[0].textureIdentity == 0x490000U
                && frameGraph.ensured[2].roleIndex == 2,
            "producer identities, neutral finite slot, and matrix order remain canonical");

        OSG::ResolvedDraw incomplete = world;
        incomplete.shadowMatrixValueMask = 0;
        incomplete.shadowTextureMask = 0x3U;
        require(!registry.prepareWorldDraw(incomplete, frameGraph),
            "incomplete producer-to-consumer state fails closed");

        OSG::NativeShadowHandoffRegistry& productionRegistry
            = OSG::nativeShadowHandoffRegistry();
        productionRegistry.clear();
        constexpr std::uint32_t WrapperTraversal = 77;
        OSG::beginNativeShadowPublication(WrapperTraversal);
        osg::Matrixf wrapperMatrix;
        wrapperMatrix.makeIdentity();
        wrapperMatrix(3, 0) = 4.f;
        osg::ref_ptr<osg::Uniform> wrapperUniform = new osg::Uniform(
            osg::Uniform::FLOAT_MAT4, "shadowSpaceMatrix0");
        wrapperUniform->set(wrapperMatrix);
        OSG::publishNativeShadowUniform(WrapperTraversal, *wrapperUniform);
        osg::ref_ptr<osg::Texture2D> wrapperTexture = new osg::Texture2D;
        wrapperTexture->setTextureSize(512, 256);
        osg::Matrixd wrapperProjection;
        wrapperProjection.makeIdentity();
        wrapperProjection(2, 2) = 0.375;
        OSG::publishNativeShadowCascade(
            WrapperTraversal, 29, 0, *wrapperTexture, wrapperProjection);
        std::array<float, 16> copiedProjection {};
        std::transform(wrapperProjection.ptr(), wrapperProjection.ptr() + 16,
            copiedProjection.begin(), [](double value) { return static_cast<float>(value); });
        Renderer::NativeShadowCascadeRequest wrapperMatch;
        const OSG::NativeShadowHandoffStats wrapperStats = productionRegistry.stats();
        require(productionRegistry.matchCascade(copiedProjection, wrapperMatch)
                && wrapperMatch.texture.textureIdentity
                    == reinterpret_cast<std::uintptr_t>(wrapperTexture.get())
                && wrapperMatch.sourceWidth == 512 && wrapperMatch.sourceHeight == 256
                && wrapperStats.matricesPublished == 1
                && wrapperStats.cascadesPublished == 1,
            "OpenMW overlay wrappers retain exact texture identity, size, and matrix value");
        productionRegistry.clear();
    }
}

int main()
{
    testGeometryLowering();
    testUncompressedAndRowLength();
    testBc1Bc2Bc3();
    testCompressedNativeMipChain();
    testFailClosedCases();
    testBoundedNativeResourceSink();
    testSkyNativeResourceSink();
    testNativeWorldBridgeLifecycle();
    testNativeShadowHandoffRegistry();
    std::cout << "osg_resource_lowering_test passed\n";
    return 0;
}
