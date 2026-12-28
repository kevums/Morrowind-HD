#include "OsgLiveCullCapture.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <limits>
#include <mutex>
#include <new>
#include <span>
#include <string_view>
#include <system_error>
#include <utility>
#include <vector>

#include <osg/Node>
#include <osg/RenderInfo>
#include <osg/State>
#include <osg/StateSet>
#include <osg/Uniform>
#include <osgUtil/RenderLeaf>

#include "OsgFiniteShaderSink.hpp"
#include "OsgNativeResourceSink.hpp"
#include "../renderer/NativeWorldCaptureFormat.hpp"

namespace OpenMWPS3::OSG
{
    namespace
    {
        using Renderer::NativeWorldFrameState;
        using Renderer::NativeWorldLight;

        constexpr std::size_t RejectReasonSlots = 37;
        constexpr std::size_t ProgramStatusSlots = 16;
        constexpr std::size_t ResourceStatusSlots = 32;
        constexpr std::size_t ProgramSlots = 9;
        constexpr std::size_t UnknownProgramSlots = 32;
        constexpr std::size_t ProjectionSlots = 8;

        struct ProjectionObservation
        {
            std::array<float, 16> matrix {};
            std::uint32_t draws = 0;
        };

        struct PublishedShadowState
        {
            std::mutex mutex;
            std::array<std::array<float, 16>, 3> matrices {};
            std::uint8_t matrixMask = 0;
        };

        PublishedShadowState sPublishedShadowState;

        int shadowMatrixIndex(std::string_view name)
        {
            constexpr std::array<std::string_view, 3> Names = {
                "shadowSpaceMatrix0", "shadowSpaceMatrix1", "shadowSpaceMatrix2"
            };
            for (std::size_t index = 0; index < Names.size(); ++index)
            {
                if (name == Names[index])
                    return static_cast<int>(index);
            }
            return -1;
        }

        void applyPublishedShadowMatrices(ResolvedDraw& draw)
        {
            std::lock_guard lock(sPublishedShadowState.mutex);
            for (std::size_t cascade = 0; cascade < draw.shadowBindings.size(); ++cascade)
            {
                const std::uint8_t bit = static_cast<std::uint8_t>(1U << cascade);
                if ((draw.shadowMatrixValueMask & bit) != 0
                    || (sPublishedShadowState.matrixMask & bit) == 0
                    || draw.shadowBindings[cascade].texture == nullptr)
                    continue;
                draw.shadowBindings[cascade].matrix = sPublishedShadowState.matrices[cascade];
                draw.shadowMatrixValueMask |= bit;
                draw.shadowPublishedMatrixMask |= bit;
            }
        }

        std::string_view rejectReasonName(RejectReason value)
        {
            switch (value)
            {
                case RejectReason::None: return "none";
                case RejectReason::InvalidStateStack: return "invalid_state_stack";
                case RejectReason::UnsupportedBinCallback: return "unsupported_bin_callback";
                case RejectReason::NullLeaf: return "null_leaf";
                case RejectReason::MissingStateGraph: return "missing_state_graph";
                case RejectReason::DynamicDrawable: return "dynamic_drawable";
                case RejectReason::UnsupportedDrawable: return "unsupported_drawable";
                case RejectReason::DrawableCallback: return "drawable_callback";
                case RejectReason::MissingMatrices: return "missing_matrices";
                case RejectReason::MissingPositions: return "missing_positions";
                case RejectReason::UnsupportedPositionArray: return "unsupported_position_array";
                case RejectReason::MissingNormals: return "missing_normals";
                case RejectReason::UnsupportedNormalArray: return "unsupported_normal_array";
                case RejectReason::MissingTexCoords: return "missing_texcoords";
                case RejectReason::UnsupportedTexCoordArray: return "unsupported_texcoord_array";
                case RejectReason::UnsupportedColorArray: return "unsupported_color_array";
                case RejectReason::MissingBaseTexture: return "missing_base_texture";
                case RejectReason::UnsupportedBaseTexture: return "unsupported_base_texture";
                case RejectReason::ExtraTextureUnit: return "extra_texture_unit";
                case RejectReason::MissingProgram: return "missing_program";
                case RejectReason::BlendingEnabled: return "blending_enabled";
                case RejectReason::AlphaTestEnabled: return "alpha_test_enabled";
                case RejectReason::DepthWriteDisabled: return "depth_write_disabled";
                case RejectReason::UnsupportedDepthFunction: return "unsupported_depth_function";
                case RejectReason::InvalidViewport: return "invalid_viewport";
                case RejectReason::InvalidScissor: return "invalid_scissor";
                case RejectReason::MissingPrimitives: return "missing_primitives";
                case RejectReason::UnsupportedPrimitiveMode: return "unsupported_primitive_mode";
                case RejectReason::UnsupportedPrimitiveType: return "unsupported_primitive_type";
                case RejectReason::InvalidPrimitiveRange: return "invalid_primitive_range";
                case RejectReason::IndexOutOfRange: return "index_out_of_range";
                case RejectReason::SinkRejected: return "sink_rejected";
                case RejectReason::DiagnosticRouteSuppressed:
                    return "diagnostic_route_suppressed";
                case RejectReason::UnsupportedBlendFunction:
                    return "unsupported_blend_function";
                case RejectReason::MissingBlendTexture:
                    return "missing_blend_texture";
                case RejectReason::UnsupportedBlendTexture:
                    return "unsupported_blend_texture";
                case RejectReason::UnsupportedSkyPass:
                    return "unsupported_sky_pass";
                case RejectReason::MissingSkyOpacity:
                    return "missing_sky_opacity";
                case RejectReason::UnsupportedParticleSystem:
                    return "unsupported_particle_system";
                case RejectReason::FirstPersonTargetUnavailable:
                    return "first_person_target_unavailable";
                case RejectReason::FirstPersonViewMismatch:
                    return "first_person_view_mismatch";
                case RejectReason::FirstPersonTraversalFailed:
                    return "first_person_traversal_failed";
            }
            return "unknown";
        }

        std::string_view programStatusName(ProgramMapStatus value)
        {
            switch (value)
            {
                case ProgramMapStatus::Mapped: return "mapped";
                case ProgramMapStatus::NullProgram: return "null_program";
                case ProgramMapStatus::NoShaders: return "no_shaders";
                case ProgramMapStatus::TooManyShaders: return "too_many_shaders";
                case ProgramMapStatus::NullShader: return "null_shader";
                case ProgramMapStatus::EmptySource: return "empty_source";
                case ProgramMapStatus::DynamicDisplayVariable: return "dynamic_display_variable";
                case ProgramMapStatus::UnsupportedStage: return "unsupported_stage";
                case ProgramMapStatus::UnknownPermutation: return "unknown_permutation";
                case ProgramMapStatus::CacheFull: return "cache_full";
                case ProgramMapStatus::IncompatibleDraw: return "incompatible_draw";
            }
            return "unknown";
        }

        std::string_view resourceStatusName(ResourceLowerStatus value)
        {
            switch (value)
            {
                case ResourceLowerStatus::Ready: return "ready";
                case ResourceLowerStatus::NullResource: return "null_resource";
                case ResourceLowerStatus::InvalidDimensions: return "invalid_dimensions";
                case ResourceLowerStatus::ResourceTooLarge: return "resource_too_large";
                case ResourceLowerStatus::UnsupportedImageDepth: return "unsupported_image_depth";
                case ResourceLowerStatus::UnsupportedPixelFormat: return "unsupported_pixel_format";
                case ResourceLowerStatus::UnsupportedDataType: return "unsupported_data_type";
                case ResourceLowerStatus::InvalidImageData: return "invalid_image_data";
                case ResourceLowerStatus::InvalidCompressedPayload: return "invalid_compressed_payload";
                case ResourceLowerStatus::UnsupportedWrapMode: return "unsupported_wrap_mode";
                case ResourceLowerStatus::UnsupportedFilterMode: return "unsupported_filter_mode";
                case ResourceLowerStatus::UnsupportedTextureParameters: return "unsupported_texture_parameters";
                case ResourceLowerStatus::DestinationTooSmall: return "destination_too_small";
                case ResourceLowerStatus::InvalidGeometryData: return "invalid_geometry_data";
                case ResourceLowerStatus::UnsupportedColorArray: return "unsupported_color_array";
                case ResourceLowerStatus::UnsupportedPrimitiveType: return "unsupported_primitive_type";
                case ResourceLowerStatus::UnsupportedProgram: return "unsupported_program";
                case ResourceLowerStatus::UnsupportedAuxiliaryTextures: return "unsupported_auxiliary_textures";
                case ResourceLowerStatus::UnresolvedFrameTexture: return "unresolved_frame_texture";
                case ResourceLowerStatus::CacheFull: return "cache_full";
                case ResourceLowerStatus::BudgetExceeded: return "budget_exceeded";
                case ResourceLowerStatus::StagingAllocationFailed: return "staging_allocation_failed";
                case ResourceLowerStatus::BackendRejected: return "backend_rejected";
            }
            return "unknown";
        }

        std::size_t programIndex(ShaderPack::ProgramId value)
        {
            switch (value)
            {
                case ShaderPack::ProgramId::UiTextured: return 0;
                case ShaderPack::ProgramId::FullscreenCopy: return 1;
                case ShaderPack::ProgramId::ShadowAlpha: return 2;
                case ShaderPack::ProgramId::WorldLit: return 3;
                case ShaderPack::ProgramId::TerrainBase: return 4;
                case ShaderPack::ProgramId::RippleBlobber: return 5;
                case ShaderPack::ProgramId::RippleSimulate: return 6;
                case ShaderPack::ProgramId::TerrainBlend: return 7;
                case ShaderPack::ProgramId::Sky: return 8;
                case ShaderPack::ProgramId::Unknown: break;
            }
            return ProgramSlots;
        }

        class CaptureBackend final : public NativeResourceBackend
        {
        public:
            struct GeometryRecord
            {
                NativeResourceHandle handle = InvalidNativeResource;
                GeometryLoweringPlan plan {};
                std::vector<NativeWorldVertex> vertices;
                std::vector<std::uint16_t> indices;
                bool valid = false;
            };

            struct TextureRecord
            {
                NativeResourceHandle handle = InvalidNativeResource;
                TextureLoweringPlan plan {};
                std::vector<std::uint32_t> pixels;
                bool valid = false;
            };

            struct FrameTextureEntry
            {
                std::uint64_t identity = 0;
                NativeResourceHandle handle = InvalidNativeResource;
            };

            explicit CaptureBackend(bool retainFixture)
                : mRetainFixture(retainFixture)
            {
            }

            bool uploadGeometry(const GeometryLoweringPlan& plan,
                std::span<const NativeWorldVertex> vertices,
                std::span<const std::uint16_t> indices, NativeResourceHandle& handle) override
            {
                if (vertices.empty())
                    return false;
                handle = mNextHandle++;
                if (handle == InvalidNativeResource)
                    return false;
                if (mRetainFixture)
                {
                    try
                    {
                        GeometryRecord record;
                        record.handle = handle;
                        record.plan = plan;
                        record.plan.indices = nullptr;
                        record.vertices.assign(vertices.begin(), vertices.end());
                        record.indices.assign(indices.begin(), indices.end());
                        record.valid = true;
                        mGeometry.push_back(std::move(record));
                    }
                    catch (const std::bad_alloc&)
                    {
                        handle = InvalidNativeResource;
                        return false;
                    }
                }
                mUploadedVertexBytes += vertices.size_bytes();
                mUploadedIndexBytes += indices.size_bytes();
                return true;
            }

            NativeResourceHandle resolveFrameTexture(
                const NativeFrameTextureRequest& request) override
            {
                if (request.textureIdentity == 0 || request.roleIndex >= 3)
                    return InvalidNativeResource;
                FrameTextureEntry* destination = nullptr;
                for (FrameTextureEntry& entry : mFrameTextures)
                {
                    if (entry.identity == request.textureIdentity)
                        return entry.handle;
                    if (entry.identity == 0 && destination == nullptr)
                        destination = &entry;
                }
                if (destination == nullptr)
                    return InvalidNativeResource;
                destination->identity = request.textureIdentity;
                destination->handle = mNextHandle++;
                ++mAdoptedFrameTextures;
                return destination->handle;
            }

            bool uploadTexture(const TextureLoweringPlan& plan,
                std::span<const std::uint32_t> pixels,
                NativeResourceHandle& handle) override
            {
                if (pixels.empty())
                    return false;
                handle = mNextHandle++;
                if (handle == InvalidNativeResource)
                    return false;
                if (mRetainFixture)
                {
                    try
                    {
                        TextureRecord record;
                        record.handle = handle;
                        record.plan = plan;
                        record.pixels.assign(pixels.begin(), pixels.end());
                        record.valid = true;
                        mTextures.push_back(std::move(record));
                    }
                    catch (const std::bad_alloc&)
                    {
                        handle = InvalidNativeResource;
                        return false;
                    }
                }
                mUploadedTextureBytes += pixels.size_bytes();
                return true;
            }

            bool submit(const NativeDrawPacket& packet) override
            {
                if (mRetainFixture)
                {
                    try
                    {
                        mPackets.push_back(packet);
                    }
                    catch (const std::bad_alloc&)
                    {
                        return false;
                    }
                }
                ++mFramePackets;
                mFrameTriangles += packet.count / 3U;
                return true;
            }

            void releaseGeometry(NativeResourceHandle handle) override
            {
                for (GeometryRecord& record : mGeometry)
                {
                    if (record.handle == handle)
                        record.valid = false;
                }
            }

            void releaseTexture(NativeResourceHandle handle) override
            {
                for (TextureRecord& record : mTextures)
                {
                    if (record.handle == handle)
                        record.valid = false;
                }
            }

            void beginFrame()
            {
                mFramePackets = 0;
                mFrameTriangles = 0;
                mPackets.clear();
            }

            [[nodiscard]] std::uint64_t framePackets() const { return mFramePackets; }
            [[nodiscard]] std::uint64_t frameTriangles() const { return mFrameTriangles; }
            [[nodiscard]] std::size_t uploadedVertexBytes() const { return mUploadedVertexBytes; }
            [[nodiscard]] std::size_t uploadedIndexBytes() const { return mUploadedIndexBytes; }
            [[nodiscard]] std::size_t uploadedTextureBytes() const { return mUploadedTextureBytes; }
            [[nodiscard]] std::uint32_t adoptedFrameTextures() const { return mAdoptedFrameTextures; }
            [[nodiscard]] const auto& geometry() const { return mGeometry; }
            [[nodiscard]] const auto& textures() const { return mTextures; }
            [[nodiscard]] const auto& packets() const { return mPackets; }
            [[nodiscard]] bool retainsFixture() const { return mRetainFixture; }

        private:
            NativeResourceHandle mNextHandle = 1;
            std::uint64_t mFramePackets = 0;
            std::uint64_t mFrameTriangles = 0;
            std::size_t mUploadedVertexBytes = 0;
            std::size_t mUploadedIndexBytes = 0;
            std::size_t mUploadedTextureBytes = 0;
            std::array<FrameTextureEntry, 16> mFrameTextures {};
            std::vector<GeometryRecord> mGeometry;
            std::vector<TextureRecord> mTextures;
            std::vector<NativeDrawPacket> mPackets;
            std::uint32_t mAdoptedFrameTextures = 0;
            bool mRetainFixture = false;
        };

        class LittleEndianWriter
        {
        public:
            explicit LittleEndianWriter(std::ostream& output)
                : mOutput(output)
            {
            }

            void bytes(const void* data, std::size_t size)
            {
                mOutput.write(static_cast<const char*>(data), static_cast<std::streamsize>(size));
            }

            void u8(std::uint8_t value) { bytes(&value, sizeof(value)); }

            void u16(std::uint16_t value)
            {
                const std::uint8_t encoded[2] = {
                    static_cast<std::uint8_t>(value),
                    static_cast<std::uint8_t>(value >> 8U),
                };
                bytes(encoded, sizeof(encoded));
            }

            void u32(std::uint32_t value)
            {
                const std::uint8_t encoded[4] = {
                    static_cast<std::uint8_t>(value),
                    static_cast<std::uint8_t>(value >> 8U),
                    static_cast<std::uint8_t>(value >> 16U),
                    static_cast<std::uint8_t>(value >> 24U),
                };
                bytes(encoded, sizeof(encoded));
            }

            void u64(std::uint64_t value)
            {
                u32(static_cast<std::uint32_t>(value));
                u32(static_cast<std::uint32_t>(value >> 32U));
            }

            void f32(float value)
            {
                std::uint32_t bits = 0;
                static_assert(sizeof(bits) == sizeof(value));
                std::memcpy(&bits, &value, sizeof(bits));
                u32(bits);
            }

            [[nodiscard]] std::uint64_t offset()
            {
                const std::streampos position = mOutput.tellp();
                return position < 0 ? std::numeric_limits<std::uint64_t>::max()
                                    : static_cast<std::uint64_t>(position);
            }

            void pad(std::size_t alignment)
            {
                while (mOutput && offset() % alignment != 0)
                    u8(0);
            }

        private:
            std::ostream& mOutput;
        };

        void writeFloatArray(LittleEndianWriter& writer, std::span<const float> values)
        {
            for (float value : values)
                writer.f32(value);
        }

        void writeLight(LittleEndianWriter& writer, const NativeWorldLight& light)
        {
            writeFloatArray(writer, light.position);
            writeFloatArray(writer, light.ambient);
            writeFloatArray(writer, light.diffuse);
            writeFloatArray(writer, light.specular);
            writeFloatArray(writer, light.attenuation);
        }

        bool replaceFile(const std::filesystem::path& temporary,
            const std::filesystem::path& destination)
        {
            std::error_code error;
            std::filesystem::rename(temporary, destination, error);
            if (!error)
                return true;
            std::filesystem::remove(destination, error);
            error.clear();
            std::filesystem::rename(temporary, destination, error);
            return !error;
        }

        bool writeFixtureSnapshot(const std::filesystem::path& destination,
            const CaptureBackend& backend, const NativeWorldFrameState& frame,
            std::uint64_t triangleCount, bool shadowCaster)
        {
            namespace Format = Renderer::CaptureFormat;
            if (destination.empty() || !backend.retainsFixture() || backend.packets().empty())
                return false;

            std::vector<const CaptureBackend::GeometryRecord*> geometry;
            std::vector<const CaptureBackend::TextureRecord*> textures;
            const auto findGeometry = [&backend](NativeResourceHandle handle)
                -> const CaptureBackend::GeometryRecord*
            {
                for (const auto& record : backend.geometry())
                {
                    if (record.valid && record.handle == handle)
                        return &record;
                }
                return nullptr;
            };
            const auto findTexture = [&backend](NativeResourceHandle handle)
                -> const CaptureBackend::TextureRecord*
            {
                for (const auto& record : backend.textures())
                {
                    if (record.valid && record.handle == handle)
                        return &record;
                }
                return nullptr;
            };
            for (const NativeDrawPacket& packet : backend.packets())
            {
                const auto* geometryRecord = findGeometry(packet.geometry);
                const auto* textureRecord = findTexture(packet.texture);
                if (geometryRecord == nullptr || textureRecord == nullptr
                    || packet.program != ShaderPack::ProgramId::WorldLit
                    || (!shadowCaster && packet.shadowTextureCount != 3))
                    return false;
                if (std::find(geometry.begin(), geometry.end(), geometryRecord) == geometry.end())
                    geometry.push_back(geometryRecord);
                if (std::find(textures.begin(), textures.end(), textureRecord) == textures.end())
                    textures.push_back(textureRecord);
            }
            if (geometry.empty() || textures.empty()
                || geometry.size() > Format::MaxGeometryRecords
                || textures.size() > Format::MaxTextureRecords
                || backend.packets().size() > Format::MaxPacketRecords
                || triangleCount > std::numeric_limits<std::uint32_t>::max())
                return false;

            std::uint64_t vertexBytes = 0;
            std::uint64_t indexBytes = 0;
            std::uint64_t textureBytes = 0;
            for (const auto* record : geometry)
            {
                vertexBytes += record->vertices.size() * sizeof(NativeWorldVertex);
                indexBytes += record->indices.size() * sizeof(std::uint16_t);
            }
            for (const auto* record : textures)
                textureBytes += record->pixels.size() * sizeof(std::uint32_t);

            const std::filesystem::path temporary = destination.string() + ".tmp";
            std::fstream output(temporary,
                std::ios::binary | std::ios::in | std::ios::out | std::ios::trunc);
            if (!output)
                return false;
            LittleEndianWriter writer(output);
            writer.bytes(Format::Magic.data(), Format::Magic.size());
            writer.u32(Format::SchemaVersion);
            writer.u32(Format::HeaderBytes);
            writer.u32(static_cast<std::uint32_t>(geometry.size()));
            writer.u32(static_cast<std::uint32_t>(textures.size()));
            writer.u32(static_cast<std::uint32_t>(backend.packets().size()));
            writer.u32(static_cast<std::uint32_t>(triangleCount));
            writer.u64(vertexBytes);
            writer.u64(indexBytes);
            writer.u64(textureBytes);
            writer.u64(0);
            if (writer.offset() != Format::HeaderBytes)
                return false;

            const std::uint64_t frameStart = writer.offset();
            writeFloatArray(writer, frame.globalAmbient);
            writeFloatArray(writer, frame.fogColor);
            writer.f32(frame.fogStart);
            writer.f32(frame.fogScale);
            writer.f32(frame.maximumShadowDistance);
            writer.f32(frame.shadowFadeStart);
            writer.f32(frame.shadowDepthBias);
            writer.f32(frame.shadowCompareSign);
            if (writer.offset() - frameStart != Format::FrameStateBytes)
                return false;

            for (const auto* record : geometry)
            {
                const std::uint64_t start = writer.offset();
                const GeometryLoweringPlan& plan = record->plan;
                if (plan.vertexCount != record->vertices.size()
                    || plan.vertexBytes != record->vertices.size() * sizeof(NativeWorldVertex)
                    || plan.vertexBytes > std::numeric_limits<std::uint32_t>::max()
                    || plan.indexBytes > std::numeric_limits<std::uint32_t>::max())
                    return false;
                writer.u32(plan.vertexCount);
                writer.u32(plan.first);
                writer.u32(plan.indexCount);
                writer.u32(static_cast<std::uint32_t>(plan.vertexBytes));
                writer.u32(static_cast<std::uint32_t>(plan.indexBytes));
                writer.u8(plan.indexed ? 1 : 0);
                writer.u8(0);
                writer.u8(0);
                writer.u8(0);
                if (writer.offset() - start != Format::GeometryRecordBytes)
                    return false;
                for (const NativeWorldVertex& vertex : record->vertices)
                {
                    writeFloatArray(writer, vertex.position);
                    writeFloatArray(writer, vertex.normal);
                    writeFloatArray(writer, vertex.texCoord);
                    writeFloatArray(writer, vertex.color);
                }
                for (std::uint16_t index : record->indices)
                    writer.u16(index);
                writer.pad(4);
            }

            for (const auto* record : textures)
            {
                const std::uint64_t start = writer.offset();
                const TextureLoweringPlan& plan = record->plan;
                if (plan.nativeBytes != record->pixels.size() * sizeof(std::uint32_t)
                    || plan.nativeBytes > std::numeric_limits<std::uint32_t>::max()
                    || record->pixels.size() > std::numeric_limits<std::uint32_t>::max())
                    return false;
                writer.u16(plan.width);
                writer.u16(plan.height);
                writer.u32(plan.pitch);
                writer.u32(static_cast<std::uint32_t>(record->pixels.size()));
                writer.u8(static_cast<std::uint8_t>(plan.sourceEncoding));
                writer.u8(static_cast<std::uint8_t>(plan.wrapS));
                writer.u8(static_cast<std::uint8_t>(plan.wrapT));
                writer.u8(static_cast<std::uint8_t>(plan.minFilter));
                writer.u8(static_cast<std::uint8_t>(plan.magFilter));
                writer.u8(plan.nativeMipLevels);
                writer.u8(static_cast<std::uint8_t>(plan.nativeEncoding));
                writer.u8(0);
                writer.f32(plan.maxAnisotropy);
                writer.f32(plan.minLod);
                writer.f32(plan.maxLod);
                writer.f32(plan.lodBias);
                writer.u32(static_cast<std::uint32_t>(plan.nativeBytes));
                if (writer.offset() - start != Format::TextureRecordBytes)
                    return false;
                for (std::uint32_t pixel : record->pixels)
                    writer.u32(pixel);
            }

            for (const NativeDrawPacket& packet : backend.packets())
            {
                const auto* geometryRecord = findGeometry(packet.geometry);
                const auto* textureRecord = findTexture(packet.texture);
                const auto geometryIt = std::find(geometry.begin(), geometry.end(), geometryRecord);
                const auto textureIt = std::find(textures.begin(), textures.end(), textureRecord);
                if (geometryIt == geometry.end() || textureIt == textures.end())
                    return false;
                const std::uint64_t start = writer.offset();
                writer.u16(static_cast<std::uint16_t>(geometryIt - geometry.begin()));
                writer.u16(static_cast<std::uint16_t>(textureIt - textures.begin()));
                writer.u8(static_cast<std::uint8_t>(shadowCaster
                        ? ShaderPack::ProgramId::ShadowAlpha : packet.program));
                writer.u8(shadowCaster ? 0 : packet.shadowTextureCount);
                writer.u8(shadowCaster ? 0 : packet.lightCount);
                writer.u8(packet.indexed ? 1 : 0);
                writer.u8(packet.depthTest ? 1 : 0);
                writer.u8(packet.depthWrite ? 1 : 0);
                writer.u8(static_cast<std::uint8_t>(packet.depthCompare));
                writer.u8(static_cast<std::uint8_t>(packet.cullMode));
                writer.u8(static_cast<std::uint8_t>(packet.frontWinding));
                writer.u8(static_cast<std::uint8_t>(packet.wrapS));
                writer.u8(static_cast<std::uint8_t>(packet.wrapT));
                writer.u8(static_cast<std::uint8_t>(packet.minFilter));
                writer.u8(static_cast<std::uint8_t>(packet.magFilter));
                writer.u8(shadowCaster || packet.alphaTest ? 1 : 0);
                if (!Renderer::validColorWriteMask(packet.colorWriteMask))
                    return false;
                writer.u8(packet.colorWriteMask);
                writer.u8(0);
                writer.u32(packet.first);
                writer.u32(packet.count);
                writer.f32(packet.depthNear);
                writer.f32(packet.depthFar);
                writer.f32(packet.maxAnisotropy);
                writer.f32(packet.minLod);
                writer.f32(packet.maxLod);
                writer.f32(packet.lodBias);
                writer.f32(packet.emissiveMultiplier);
                writer.f32(packet.specularStrength);
                writer.f32(shadowCaster ? 0.5f : packet.alphaRef);
                writeFloatArray(writer, packet.material.ambient);
                writeFloatArray(writer, packet.material.diffuse);
                writeFloatArray(writer, packet.material.emission);
                writeFloatArray(writer, packet.material.specular);
                writer.f32(packet.material.shininess);
                for (const NativeWorldLight& light : packet.lights)
                    writeLight(writer, light);
                writeFloatArray(writer, packet.projection);
                writeFloatArray(writer, packet.modelView);
                writeFloatArray(writer, packet.textureMatrix);
                for (const auto& matrix : packet.shadowMatrices)
                    writeFloatArray(writer, matrix);
                if (writer.offset() - start != Format::PacketRecordBytes)
                    return false;
            }

            const std::uint64_t fileBytes = writer.offset();
            output.seekp(56, std::ios::beg);
            writer.u64(fileBytes);
            output.flush();
            output.close();
            return output && replaceFile(temporary, destination);
        }

        struct UnknownProgram
        {
            Hash::Sha256Hex sha256 {};
            std::uint32_t draws = 0;
        };

        class CaptureDownstream final : public FiniteShaderDownstream
        {
        public:
            CaptureDownstream(NativeResourceBudget budget, bool retainFixture)
                : mBackend(retainFixture)
                , mNative(mBackend, budget)
            {
            }

            void beginFrame()
            {
                mBackend.beginFrame();
                mBridgeRejections.fill(0);
                mProgramRejections.fill(0);
                mResourceRejections.fill(0);
                mPrograms.fill(0);
                mUnknownPrograms = {};
                mTextureUnitMaskOr = 0;
                mTextureUnitMaskAnd = ~std::uint64_t { 0 };
                mTextureDraws = 0;
                mAuxiliaryTextureDraws = 0;
                mShadowBindingCounts.fill(0);
                mShadowSamplerUniformMask = 0;
                mShadowSamplerValueMask = 0;
                mShadowMatrixUniformMask = 0;
                mShadowMatrixValueMask = 0;
                mShadowPublishedMatrixMask = 0;
                mShadowTextureMask = 0;
                mFrameState = {};
                mHaveFrameState = false;
                mPerspectiveDraws = 0;
                mOrthographicDraws = 0;
                mFirstProjection = {};
                mHaveFirstProjection = false;
                mProjections = {};
                mProjectionCount = 0;
                mProjectionOverflowDraws = 0;
            }

            bool emit(const ResolvedDraw& draw, const ShaderPack::Permutation& permutation) override
            {
                ResolvedDraw augmented = draw;
                applyPublishedShadowMatrices(augmented);
                // The named world bin is traversed for both the player camera
                // and OpenMW's orthographic shadow cameras. Preserve that
                // distinction so fixture selection cannot promote a larger
                // shadow traversal over the gameplay view.
                if (std::abs(augmented.projection[15]) < 1e-5f)
                    ++mPerspectiveDraws;
                else
                    ++mOrthographicDraws;
                if (!mHaveFirstProjection)
                {
                    mFirstProjection = augmented.projection;
                    mHaveFirstProjection = true;
                }
                observeProjection(augmented.projection);
                if (!mHaveFrameState)
                {
                    mFrameState = augmented.frameState;
                    mHaveFrameState = true;
                }
                observeTextureUnits(augmented);
                const std::size_t index = programIndex(permutation.id);
                if (index < mPrograms.size())
                    ++mPrograms[index];
                mNative.emit(augmented, permutation);
                const ResourceLowerStatus resourceStatus = mNative.lastResourceStatus();
                const std::size_t status = static_cast<std::size_t>(resourceStatus);
                if (resourceStatus != ResourceLowerStatus::Ready && status < mResourceRejections.size())
                    ++mResourceRejections[status];
                // This sink is an observer. A packet outside the current native
                // lowering contract must be counted without aborting capture of
                // the remaining leaves in the live render bin.
                return true;
            }

            void reject(const Rejection& rejection) override
            {
                const std::size_t reason = static_cast<std::size_t>(rejection.reason);
                if (reason < mBridgeRejections.size())
                    ++mBridgeRejections[reason];
                mNative.reject(rejection);
            }

            void rejectProgram(const ResolvedDraw& draw, const ProgramMapping& mapping) override
            {
                observeTextureUnits(draw);
                const std::size_t status = static_cast<std::size_t>(mapping.status);
                if (status < mProgramRejections.size())
                    ++mProgramRejections[status];
                if (mapping.openmwPermutationSha256[0] != '\0')
                    rememberUnknown(mapping.openmwPermutationSha256);
                mNative.rejectProgram(draw, mapping);
            }

            [[nodiscard]] const CaptureBackend& backend() const { return mBackend; }
            [[nodiscard]] const OsgNativeResourceSink& native() const { return mNative; }
            [[nodiscard]] const auto& bridgeRejections() const { return mBridgeRejections; }
            [[nodiscard]] const auto& programRejections() const { return mProgramRejections; }
            [[nodiscard]] const auto& resourceRejections() const { return mResourceRejections; }
            [[nodiscard]] const auto& programs() const { return mPrograms; }
            [[nodiscard]] const auto& unknownPrograms() const { return mUnknownPrograms; }
            [[nodiscard]] std::uint64_t textureUnitMaskOr() const { return mTextureUnitMaskOr; }
            [[nodiscard]] std::uint64_t textureUnitMaskAnd() const
            {
                return mTextureDraws == 0 ? 0 : mTextureUnitMaskAnd;
            }
            [[nodiscard]] std::uint32_t textureDraws() const { return mTextureDraws; }
            [[nodiscard]] std::uint32_t auxiliaryTextureDraws() const { return mAuxiliaryTextureDraws; }
            [[nodiscard]] const auto& shadowBindingCounts() const { return mShadowBindingCounts; }
            [[nodiscard]] std::uint8_t shadowSamplerUniformMask() const { return mShadowSamplerUniformMask; }
            [[nodiscard]] std::uint8_t shadowSamplerValueMask() const { return mShadowSamplerValueMask; }
            [[nodiscard]] std::uint8_t shadowMatrixUniformMask() const { return mShadowMatrixUniformMask; }
            [[nodiscard]] std::uint8_t shadowMatrixValueMask() const { return mShadowMatrixValueMask; }
            [[nodiscard]] std::uint8_t shadowPublishedMatrixMask() const
            {
                return mShadowPublishedMatrixMask;
            }
            [[nodiscard]] std::uint8_t shadowTextureMask() const { return mShadowTextureMask; }
            [[nodiscard]] const NativeWorldFrameState& frameState() const { return mFrameState; }
            [[nodiscard]] bool hasFrameState() const { return mHaveFrameState; }
            [[nodiscard]] std::uint32_t perspectiveDraws() const { return mPerspectiveDraws; }
            [[nodiscard]] std::uint32_t orthographicDraws() const { return mOrthographicDraws; }
            [[nodiscard]] const auto& firstProjection() const { return mFirstProjection; }
            [[nodiscard]] bool hasFirstProjection() const { return mHaveFirstProjection; }
            [[nodiscard]] const auto& projections() const { return mProjections; }
            [[nodiscard]] std::size_t projectionCount() const { return mProjectionCount; }
            [[nodiscard]] std::uint32_t projectionOverflowDraws() const
            {
                return mProjectionOverflowDraws;
            }

        private:
            void observeProjection(const std::array<float, 16>& projection)
            {
                for (std::size_t index = 0; index < mProjectionCount; ++index)
                {
                    if (mProjections[index].matrix == projection)
                    {
                        ++mProjections[index].draws;
                        return;
                    }
                }
                if (mProjectionCount == mProjections.size())
                {
                    ++mProjectionOverflowDraws;
                    return;
                }
                mProjections[mProjectionCount].matrix = projection;
                mProjections[mProjectionCount].draws = 1;
                ++mProjectionCount;
            }

            void observeTextureUnits(const ResolvedDraw& draw)
            {
                mTextureUnitMaskOr |= draw.activeTextureUnitMask;
                mTextureUnitMaskAnd &= draw.activeTextureUnitMask;
                ++mTextureDraws;
                if ((draw.activeTextureUnitMask & ~std::uint64_t { 1 }) != 0)
                    ++mAuxiliaryTextureDraws;
                if (draw.shadowBindingCount < mShadowBindingCounts.size())
                    ++mShadowBindingCounts[draw.shadowBindingCount];
                mShadowSamplerUniformMask |= draw.shadowSamplerUniformMask;
                mShadowSamplerValueMask |= draw.shadowSamplerValueMask;
                mShadowMatrixUniformMask |= draw.shadowMatrixUniformMask;
                mShadowMatrixValueMask |= draw.shadowMatrixValueMask;
                mShadowPublishedMatrixMask |= draw.shadowPublishedMatrixMask;
                mShadowTextureMask |= draw.shadowTextureMask;
            }

            void rememberUnknown(const Hash::Sha256Hex& sha256)
            {
                UnknownProgram* destination = nullptr;
                for (UnknownProgram& entry : mUnknownPrograms)
                {
                    if (entry.draws != 0 && entry.sha256 == sha256)
                    {
                        ++entry.draws;
                        return;
                    }
                    if (entry.draws == 0 && destination == nullptr)
                        destination = &entry;
                }
                if (destination != nullptr)
                {
                    destination->sha256 = sha256;
                    destination->draws = 1;
                }
            }

            CaptureBackend mBackend;
            OsgNativeResourceSink mNative;
            std::array<std::uint32_t, RejectReasonSlots> mBridgeRejections {};
            std::array<std::uint32_t, ProgramStatusSlots> mProgramRejections {};
            std::array<std::uint32_t, ResourceStatusSlots> mResourceRejections {};
            std::array<std::uint32_t, ProgramSlots> mPrograms {};
            std::array<UnknownProgram, UnknownProgramSlots> mUnknownPrograms {};
            std::uint64_t mTextureUnitMaskOr = 0;
            std::uint64_t mTextureUnitMaskAnd = ~std::uint64_t { 0 };
            std::uint32_t mTextureDraws = 0;
            std::uint32_t mAuxiliaryTextureDraws = 0;
            std::array<std::uint32_t, 4> mShadowBindingCounts {};
            std::uint8_t mShadowSamplerUniformMask = 0;
            std::uint8_t mShadowSamplerValueMask = 0;
            std::uint8_t mShadowMatrixUniformMask = 0;
            std::uint8_t mShadowMatrixValueMask = 0;
            std::uint8_t mShadowPublishedMatrixMask = 0;
            std::uint8_t mShadowTextureMask = 0;
            NativeWorldFrameState mFrameState {};
            bool mHaveFrameState = false;
            std::uint32_t mPerspectiveDraws = 0;
            std::uint32_t mOrthographicDraws = 0;
            std::array<float, 16> mFirstProjection {};
            bool mHaveFirstProjection = false;
            std::array<ProjectionObservation, ProjectionSlots> mProjections {};
            std::size_t mProjectionCount = 0;
            std::uint32_t mProjectionOverflowDraws = 0;
        };

        template <class Array, class NameFunction>
        void writeHistogram(std::ostream& output, const Array& values, NameFunction name)
        {
            output << '{';
            bool first = true;
            for (std::size_t index = 0; index < values.size(); ++index)
            {
                if (values[index] == 0)
                    continue;
                if (!first)
                    output << ',';
                first = false;
                output << '\"' << name(index) << "\":" << values[index];
            }
            output << '}';
        }

        struct InvocationObservation
        {
            std::uint64_t invocation = 0;
            ExtractionStats extraction {};
            FiniteShaderSinkStats finite {};
            std::uint64_t packets = 0;
            std::uint64_t triangles = 0;
            std::uint32_t perspectiveDraws = 0;
            std::uint32_t orthographicDraws = 0;
            std::array<std::uint32_t, ProgramSlots> programs {};
            std::array<std::uint32_t, RejectReasonSlots> bridgeRejections {};
            std::array<std::uint32_t, ProgramStatusSlots> programRejections {};
            std::array<std::uint32_t, ResourceStatusSlots> resourceRejections {};
            std::array<float, 16> firstProjection {};
            bool hasFirstProjection = false;
            std::array<ProjectionObservation, ProjectionSlots> projections {};
            std::size_t projectionCount = 0;
            std::uint32_t projectionOverflowDraws = 0;
        };

        void writeJsonFloatArray(std::ostream& output, const std::array<float, 16>& values)
        {
            output << '[' << std::setprecision(std::numeric_limits<float>::max_digits10);
            for (std::size_t index = 0; index < values.size(); ++index)
            {
                if (index != 0)
                    output << ',';
                output << values[index];
            }
            output << ']';
        }

        class LiveCullDrawCallback final : public osgUtil::RenderBin::DrawCallback
        {
        public:
            explicit LiveCullDrawCallback(const LiveCullCaptureConfig& config)
                : mOutput(config.outputPath)
                , mFixtureOutput(config.fixtureOutputPath)
                , mInvocationOutput(config.invocationOutputPath)
                , mShadowFixturePrefix(config.shadowFixturePrefix)
                , mDownstream({ config.geometryBudgetBytes, config.textureBudgetBytes },
                    !config.fixtureOutputPath.empty())
            {
                std::error_code error;
                if (mOutput.has_parent_path())
                    std::filesystem::create_directories(mOutput.parent_path(), error);
                if (mFixtureOutput.has_parent_path())
                    std::filesystem::create_directories(mFixtureOutput.parent_path(), error);
                if (mInvocationOutput.has_parent_path())
                    std::filesystem::create_directories(mInvocationOutput.parent_path(), error);
                if (mShadowFixturePrefix.has_parent_path())
                    std::filesystem::create_directories(mShadowFixturePrefix.parent_path(), error);
            }

            void drawImplementation(osgUtil::RenderBin* bin, osg::RenderInfo& renderInfo,
                osgUtil::RenderLeaf*& previous) override
            {
                std::lock_guard lock(mMutex);
                ++mInvocation;
                if (bin == nullptr || renderInfo.getState() == nullptr)
                    return;

                mDownstream.beginFrame();
                FiniteShaderDrawSink shaderSink(*renderInfo.getState(), mProgramCache, mDownstream);
                const ExtractionStats stats
                    = extractRenderBin(*bin, *renderInfo.getState(), previous, shaderSink, this);
                recordInvocation(stats, shaderSink.stats());
                captureShadowSnapshot();
                if (isBetter(stats))
                {
                    mBestPerspective = mDownstream.perspectiveDraws() != 0;
                    mBestLeaves = stats.leavesVisited;
                    mBestEmitted = stats.drawsEmitted;
                    mBestPackets = mDownstream.backend().framePackets();
                    writeSnapshot(stats, shaderSink.stats());
                }
            }

        protected:
            ~LiveCullDrawCallback() override = default;

        private:
            static constexpr std::size_t MaxInvocationObservations = 64;
            static constexpr std::uint64_t InvocationWriteStride = 16;

            void captureShadowSnapshot()
            {
                const bool perspective = mDownstream.perspectiveDraws() != 0;
                const bool orthographic = mDownstream.orthographicDraws() != 0;
                if (perspective && mShadowFixtureCount != 0)
                {
                    mShadowCaptureClosed = true;
                    return;
                }
                if (mShadowFixturePrefix.empty() || mShadowCaptureClosed || perspective
                    || !orthographic || mShadowFixtureCount >= MaxShadowFixtureCount
                    || !mDownstream.hasFrameState())
                    return;

                const std::filesystem::path destination = mShadowFixturePrefix.string()
                    + "-" + std::to_string(mShadowFixtureCount) + ".bin";
                if (writeFixtureSnapshot(destination, mDownstream.backend(),
                        mDownstream.frameState(), mDownstream.backend().frameTriangles(), true))
                    ++mShadowFixtureCount;
            }

            void recordInvocation(
                const ExtractionStats& extraction, const FiniteShaderSinkStats& finite)
            {
                if (mInvocationOutput.empty())
                    return;

                InvocationObservation observation;
                observation.invocation = mInvocation;
                observation.extraction = extraction;
                observation.finite = finite;
                observation.packets = mDownstream.backend().framePackets();
                observation.triangles = mDownstream.backend().frameTriangles();
                observation.perspectiveDraws = mDownstream.perspectiveDraws();
                observation.orthographicDraws = mDownstream.orthographicDraws();
                observation.programs = mDownstream.programs();
                observation.bridgeRejections = mDownstream.bridgeRejections();
                observation.programRejections = mDownstream.programRejections();
                observation.resourceRejections = mDownstream.resourceRejections();
                observation.firstProjection = mDownstream.firstProjection();
                observation.hasFirstProjection = mDownstream.hasFirstProjection();
                observation.projections = mDownstream.projections();
                observation.projectionCount = mDownstream.projectionCount();
                observation.projectionOverflowDraws = mDownstream.projectionOverflowDraws();

                if (mObservationCount < mObservations.size())
                {
                    mObservations[mObservationCount] = observation;
                    ++mObservationCount;
                }
                else
                {
                    mObservations[mObservationStart] = observation;
                    mObservationStart = (mObservationStart + 1) % mObservations.size();
                }

                if (mInvocation <= MaxInvocationObservations
                    || mInvocation % InvocationWriteStride == 0)
                    writeInvocationCensus();
            }

            void writeInvocationCensus()
            {
                const std::filesystem::path temporary = mInvocationOutput.string() + ".tmp";
                std::ofstream output(temporary, std::ios::binary | std::ios::trunc);
                if (!output)
                    return;

                output << "{\n"
                       << "  \"schema_version\": 1,\n"
                       << "  \"work_package\": \"WP-130M\",\n"
                       << "  \"capture_kind\": \"bounded_live_cull_invocation_census\",\n"
                       << "  \"capacity\": " << MaxInvocationObservations << ",\n"
                       << "  \"write_stride_after_capacity\": " << InvocationWriteStride << ",\n"
                       << "  \"total_invocations\": " << mInvocation << ",\n"
                       << "  \"retained_invocations\": " << mObservationCount << ",\n"
                       << "  \"observations\": [\n";
                for (std::size_t retained = 0; retained < mObservationCount; ++retained)
                {
                    const std::size_t index
                        = (mObservationStart + retained) % mObservations.size();
                    const InvocationObservation& observation = mObservations[index];
                    output << "    {\"invocation\":" << observation.invocation
                           << ",\"projection\":{\"perspective_draws\":"
                           << observation.perspectiveDraws << ",\"orthographic_draws\":"
                           << observation.orthographicDraws << ",\"first_matrix\":";
                    if (observation.hasFirstProjection)
                        writeJsonFloatArray(output, observation.firstProjection);
                    else
                        output << "null";
                    output << ",\"matrix_count\":" << observation.projectionCount
                           << ",\"overflow_draws\":" << observation.projectionOverflowDraws
                           << ",\"matrices\":[";
                    for (std::size_t projection = 0;
                         projection < observation.projectionCount; ++projection)
                    {
                        if (projection != 0)
                            output << ',';
                        output << "{\"draws\":" << observation.projections[projection].draws
                               << ",\"value\":";
                        writeJsonFloatArray(output, observation.projections[projection].matrix);
                        output << '}';
                    }
                    output << "]},\"extraction\":{\"passed\":"
                           << (observation.extraction.passed ? "true" : "false")
                           << ",\"aborted\":"
                           << (observation.extraction.aborted ? "true" : "false")
                           << ",\"bins_visited\":" << observation.extraction.binsVisited
                           << ",\"unsupported_bins\":" << observation.extraction.unsupportedBins
                           << ",\"leaves_visited\":" << observation.extraction.leavesVisited
                           << ",\"leaves_rejected\":" << observation.extraction.leavesRejected
                           << ",\"draws_emitted\":" << observation.extraction.drawsEmitted
                           << "},\"finite_shader\":{\"draws_visited\":"
                           << observation.finite.drawsVisited << ",\"draws_mapped\":"
                           << observation.finite.drawsMapped << ",\"draws_skipped\":"
                           << observation.finite.drawsSkipped << ",\"downstream_rejected\":"
                           << observation.finite.downstreamRejected
                           << "},\"native_frame\":{\"packets\":" << observation.packets
                           << ",\"triangles\":" << observation.triangles << "},\"programs\":";
                    writeHistogram(output, observation.programs, [](std::size_t program) {
                        constexpr std::array names { "ui_textured", "fullscreen_copy",
                            "shadow_alpha", "world_lit", "terrain_base",
                            "ripple_blobber", "ripple_simulate", "terrain_blend",
                            "sky" };
                        return names[program];
                    });
                    output << ",\"bridge_rejections\":";
                    writeHistogram(output, observation.bridgeRejections, [](std::size_t reason) {
                        return rejectReasonName(static_cast<RejectReason>(reason));
                    });
                    output << ",\"program_rejections\":";
                    writeHistogram(output, observation.programRejections, [](std::size_t status) {
                        return programStatusName(static_cast<ProgramMapStatus>(status));
                    });
                    output << ",\"resource_rejections\":";
                    writeHistogram(output, observation.resourceRejections, [](std::size_t status) {
                        return resourceStatusName(static_cast<ResourceLowerStatus>(status));
                    });
                    output << '}' << (retained + 1 == mObservationCount ? "\n" : ",\n");
                }
                output << "  ]\n}\n";
                output.close();
                if (output)
                    replaceFile(temporary, mInvocationOutput);
            }

            bool isBetter(const ExtractionStats& stats) const
            {
                const std::uint64_t packets = mDownstream.backend().framePackets();
                const bool perspective = mDownstream.perspectiveDraws() != 0;
                return perspective != mBestPerspective ? perspective
                    : stats.leavesVisited > mBestLeaves
                    || (stats.leavesVisited == mBestLeaves && stats.drawsEmitted > mBestEmitted)
                    || (stats.leavesVisited == mBestLeaves && stats.drawsEmitted == mBestEmitted
                        && packets > mBestPackets);
            }

            void writeSnapshot(const ExtractionStats& extraction, const FiniteShaderSinkStats& finite)
            {
                if (!mFixtureOutput.empty()
                    && (!mDownstream.hasFrameState()
                        || !writeFixtureSnapshot(mFixtureOutput, mDownstream.backend(),
                            mDownstream.frameState(), mDownstream.backend().frameTriangles(), false)))
                    return;
                const std::filesystem::path temporary = mOutput.string() + ".tmp";
                std::ofstream output(temporary, std::ios::binary | std::ios::trunc);
                if (!output)
                    return;

                const NativeResourceSinkStats& native = mDownstream.native().stats();
                const ProgramCacheStats& cache = mProgramCache.stats();
                output << "{\n"
                       << "  \"schema_version\": 1,\n"
                       << "  \"work_package\": \"WP-130G\",\n"
                       << "  \"capture_kind\": \"live_openmw_named_world_bin\",\n"
                       << "  \"snapshot_complete\": true,\n"
                       << "  \"callback_invocation\": " << mInvocation << ",\n"
                       << "  \"projection\": {\"perspective_draws\":"
                       << mDownstream.perspectiveDraws()
                       << ",\"orthographic_draws\":" << mDownstream.orthographicDraws()
                       << "},\n"
                       << "  \"extraction\": {\"passed\":" << (extraction.passed ? "true" : "false")
                       << ",\"aborted\":" << (extraction.aborted ? "true" : "false")
                       << ",\"bins_visited\":" << extraction.binsVisited
                       << ",\"unsupported_bins\":" << extraction.unsupportedBins
                       << ",\"leaves_visited\":" << extraction.leavesVisited
                       << ",\"leaves_rejected\":" << extraction.leavesRejected
                       << ",\"draws_emitted\":" << extraction.drawsEmitted << "},\n"
                       << "  \"finite_shader\": {\"draws_visited\":" << finite.drawsVisited
                       << ",\"draws_mapped\":" << finite.drawsMapped
                       << ",\"draws_skipped\":" << finite.drawsSkipped
                       << ",\"downstream_rejected\":" << finite.downstreamRejected << "},\n"
                       << "  \"native_frame\": {\"packets\":" << mDownstream.backend().framePackets()
                       << ",\"triangles\":" << mDownstream.backend().frameTriangles() << "},\n"
                       << "  \"residency\": {\"geometry_count\":" << native.geometryResidents
                       << ",\"texture_count\":" << native.textureResidents
                       << ",\"geometry_bytes\":" << native.residentGeometryBytes
                       << ",\"texture_bytes\":" << native.residentTextureBytes
                       << ",\"uploaded_vertex_bytes\":" << mDownstream.backend().uploadedVertexBytes()
                       << ",\"uploaded_index_bytes\":" << mDownstream.backend().uploadedIndexBytes()
                       << ",\"uploaded_texture_bytes\":" << mDownstream.backend().uploadedTextureBytes()
                       << "},\n"
                       << "  \"frame_textures\": {\"adopted\":"
                       << mDownstream.backend().adoptedFrameTextures()
                       << ",\"lookups\":" << native.frameTextureLookups
                       << ",\"hits\":" << native.frameTextureHits
                       << ",\"misses\":" << native.frameTextureMisses << "},\n"
                       << "  \"program_cache\": {\"entries\":" << cache.entries
                       << ",\"lookups\":" << cache.lookups << ",\"hits\":" << cache.hits
                       << ",\"misses\":" << cache.misses << ",\"rejected\":" << cache.rejected << "},\n";

                output << "  \"texture_units\": {\"draws\":" << mDownstream.textureDraws()
                       << ",\"draws_with_auxiliary\":" << mDownstream.auxiliaryTextureDraws()
                       << ",\"mask_or\":\"0x" << std::hex << mDownstream.textureUnitMaskOr()
                       << "\",\"mask_and\":\"0x" << mDownstream.textureUnitMaskAnd()
                       << "\"},\n" << std::dec;
                output << "  \"shadow_resolution\": {\"binding_count_0\":"
                       << mDownstream.shadowBindingCounts()[0]
                       << ",\"binding_count_1\":" << mDownstream.shadowBindingCounts()[1]
                       << ",\"binding_count_2\":" << mDownstream.shadowBindingCounts()[2]
                       << ",\"binding_count_3\":" << mDownstream.shadowBindingCounts()[3]
                       << ",\"sampler_uniform_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowSamplerUniformMask())
                       << ",\"sampler_value_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowSamplerValueMask())
                       << ",\"matrix_uniform_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowMatrixUniformMask())
                       << ",\"matrix_value_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowMatrixValueMask())
                       << ",\"published_matrix_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowPublishedMatrixMask())
                       << ",\"texture_mask\":"
                       << static_cast<unsigned int>(mDownstream.shadowTextureMask()) << "},\n";

                output << "  \"programs\":";
                writeHistogram(output, mDownstream.programs(), [](std::size_t index) {
                    constexpr std::array names { "ui_textured", "fullscreen_copy", "shadow_alpha",
                        "world_lit", "terrain_base", "ripple_blobber", "ripple_simulate",
                        "terrain_blend" };
                    return names[index];
                });
                output << ",\n  \"bridge_rejections\":";
                writeHistogram(output, mDownstream.bridgeRejections(), [](std::size_t index) {
                    return rejectReasonName(static_cast<RejectReason>(index));
                });
                output << ",\n  \"program_rejections\":";
                writeHistogram(output, mDownstream.programRejections(), [](std::size_t index) {
                    return programStatusName(static_cast<ProgramMapStatus>(index));
                });
                output << ",\n  \"resource_rejections\":";
                writeHistogram(output, mDownstream.resourceRejections(), [](std::size_t index) {
                    return resourceStatusName(static_cast<ResourceLowerStatus>(index));
                });
                output << ",\n  \"unknown_programs\": [";
                bool first = true;
                for (const UnknownProgram& program : mDownstream.unknownPrograms())
                {
                    if (program.draws == 0)
                        continue;
                    if (!first)
                        output << ',';
                    first = false;
                    output << "{\"sha256\":\"" << program.sha256.data()
                           << "\",\"draws\":" << program.draws << '}';
                }
                output << "]\n}\n";
                output.close();
                if (!output)
                    return;

                std::error_code error;
                std::filesystem::rename(temporary, mOutput, error);
                if (error)
                {
                    std::filesystem::remove(mOutput, error);
                    error.clear();
                    std::filesystem::rename(temporary, mOutput, error);
                }
            }

            std::filesystem::path mOutput;
            std::filesystem::path mFixtureOutput;
            std::filesystem::path mInvocationOutput;
            std::filesystem::path mShadowFixturePrefix;
            CaptureDownstream mDownstream;
            ProgramPermutationCache mProgramCache;
            std::mutex mMutex;
            std::uint64_t mInvocation = 0;
            bool mBestPerspective = false;
            std::uint32_t mBestLeaves = 0;
            std::uint32_t mBestEmitted = 0;
            std::uint64_t mBestPackets = 0;
            std::array<InvocationObservation, MaxInvocationObservations> mObservations {};
            std::size_t mObservationStart = 0;
            std::size_t mObservationCount = 0;
            static constexpr std::size_t MaxShadowFixtureCount = 3;
            std::size_t mShadowFixtureCount = 0;
            bool mShadowCaptureClosed = false;
        };
    }

    osg::ref_ptr<osgUtil::RenderBin> installLiveCullCapture(
        osg::Node& sceneRoot, const LiveCullCaptureConfig& config)
    {
        if (config.outputPath.empty())
            return {};
        osg::ref_ptr<osgUtil::RenderBin> prototype = new osgUtil::RenderBin;
        prototype->setDrawCallback(new LiveCullDrawCallback(config));
        osgUtil::RenderBin::addRenderBinPrototype(WorldRenderBinName, prototype);
        routeToWorldRenderBin(*sceneRoot.getOrCreateStateSet());
        return prototype;
    }

    void publishLiveCullShadowUniform(const osg::Uniform& uniform)
    {
        const int index = shadowMatrixIndex(uniform.getName());
        if (index < 0)
            return;
        osg::Matrixf matrix;
        if (!uniform.get(matrix))
            return;
        std::lock_guard lock(sPublishedShadowState.mutex);
        std::copy(matrix.ptr(), matrix.ptr() + 16, sPublishedShadowState.matrices[index].begin());
        sPublishedShadowState.matrixMask |= static_cast<std::uint8_t>(1U << index);
    }
}
