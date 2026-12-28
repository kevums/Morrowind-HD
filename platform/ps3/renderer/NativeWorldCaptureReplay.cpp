#include "NativeWorldCaptureReplay.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>
#include <new>
#include <vector>

#include "NativeWorldCaptureFormat.hpp"

namespace OpenMWPS3::Renderer
{
    namespace
    {
        class LittleEndianReader
        {
        public:
            explicit LittleEndianReader(std::span<const std::uint8_t> bytes)
                : mBytes(bytes)
            {
            }

            bool bytes(void* destination, std::size_t size)
            {
                if (size > mBytes.size() - std::min(mOffset, mBytes.size()))
                    return false;
                std::memcpy(destination, mBytes.data() + mOffset, size);
                mOffset += size;
                return true;
            }

            bool skip(std::size_t size)
            {
                if (size > mBytes.size() - std::min(mOffset, mBytes.size()))
                    return false;
                mOffset += size;
                return true;
            }

            bool align(std::size_t alignment)
            {
                if (alignment == 0)
                    return false;
                const std::size_t remainder = mOffset % alignment;
                return remainder == 0 || skip(alignment - remainder);
            }

            bool u8(std::uint8_t& value)
            {
                return bytes(&value, sizeof(value));
            }

            bool u16(std::uint16_t& value)
            {
                std::array<std::uint8_t, 2> encoded {};
                if (!bytes(encoded.data(), encoded.size()))
                    return false;
                value = static_cast<std::uint16_t>(encoded[0])
                    | static_cast<std::uint16_t>(encoded[1] << 8U);
                return true;
            }

            bool u32(std::uint32_t& value)
            {
                std::array<std::uint8_t, 4> encoded {};
                if (!bytes(encoded.data(), encoded.size()))
                    return false;
                value = static_cast<std::uint32_t>(encoded[0])
                    | (static_cast<std::uint32_t>(encoded[1]) << 8U)
                    | (static_cast<std::uint32_t>(encoded[2]) << 16U)
                    | (static_cast<std::uint32_t>(encoded[3]) << 24U);
                return true;
            }

            bool u64(std::uint64_t& value)
            {
                std::uint32_t low = 0;
                std::uint32_t high = 0;
                if (!u32(low) || !u32(high))
                    return false;
                value = static_cast<std::uint64_t>(low)
                    | (static_cast<std::uint64_t>(high) << 32U);
                return true;
            }

            bool f32(float& value)
            {
                std::uint32_t bits = 0;
                if (!u32(bits))
                    return false;
                static_assert(sizeof(bits) == sizeof(value));
                std::memcpy(&value, &bits, sizeof(value));
                return std::isfinite(value);
            }

            [[nodiscard]] std::size_t offset() const { return mOffset; }
            [[nodiscard]] std::size_t size() const { return mBytes.size(); }

        private:
            std::span<const std::uint8_t> mBytes;
            std::size_t mOffset = 0;
        };

        template <std::size_t Size>
        bool readFloats(LittleEndianReader& reader, std::array<float, Size>& values)
        {
            for (float& value : values)
            {
                if (!reader.f32(value))
                    return false;
            }
            return true;
        }

        template <std::size_t Size>
        bool readFloats(LittleEndianReader& reader, float (&values)[Size])
        {
            for (float& value : values)
            {
                if (!reader.f32(value))
                    return false;
            }
            return true;
        }

        bool readLight(LittleEndianReader& reader, NativeWorldLight& light)
        {
            return readFloats(reader, light.position)
                && readFloats(reader, light.ambient)
                && readFloats(reader, light.diffuse)
                && readFloats(reader, light.specular)
                && readFloats(reader, light.attenuation);
        }

        bool textureLayoutBytes(const TextureLoweringPlan& plan, std::size_t& bytes)
        {
            bytes = 0;
            if (plan.width == 0 || plan.height == 0
                || plan.nativeMipLevels == 0 || plan.nativeMipLevels > 15)
                return false;
            if (plan.nativeEncoding == NativeTextureEncoding::Argb8)
            {
                if (plan.nativeMipLevels != 1
                    || plan.pitch < static_cast<std::uint32_t>(plan.width) * 4U)
                    return false;
                bytes = static_cast<std::size_t>(plan.pitch) * plan.height;
                return true;
            }
            const std::size_t blockBytes
                = plan.nativeEncoding == NativeTextureEncoding::Dxt1 ? 8U : 16U;
            if (plan.pitch < static_cast<std::size_t>((plan.width + 3U) / 4U) * blockBytes)
                return false;
            std::uint16_t mipHeight = plan.height;
            for (std::uint8_t level = 0; level < plan.nativeMipLevels; ++level)
            {
                const std::size_t rows = (mipHeight + 3U) / 4U;
                if (rows > (std::numeric_limits<std::size_t>::max() - bytes) / plan.pitch)
                    return false;
                bytes += rows * plan.pitch;
                mipHeight = std::max<std::uint16_t>(1, mipHeight / 2U);
            }
            return true;
        }

        bool readHeaderAndFrame(LittleEndianReader& reader,
            NativeWorldCaptureInfo& info, NativeWorldReplayStatus& status)
        {
            if (reader.size() < CaptureFormat::HeaderBytes + CaptureFormat::FrameStateBytes)
            {
                status = NativeWorldReplayStatus::InputTooSmall;
                return false;
            }
            std::array<std::uint8_t, CaptureFormat::Magic.size()> magic {};
            if (!reader.bytes(magic.data(), magic.size()))
            {
                status = NativeWorldReplayStatus::InputTooSmall;
                return false;
            }
            if (magic != CaptureFormat::Magic)
            {
                status = NativeWorldReplayStatus::InvalidMagic;
                return false;
            }
            std::uint32_t schema = 0;
            std::uint32_t headerBytes = 0;
            if (!reader.u32(schema) || !reader.u32(headerBytes))
            {
                status = NativeWorldReplayStatus::InvalidHeader;
                return false;
            }
            if (schema != CaptureFormat::SchemaVersion && schema != CaptureFormat::LegacySchemaVersion)
            {
                status = NativeWorldReplayStatus::UnsupportedSchema;
                return false;
            }
            info.schemaVersion = schema;
            if (headerBytes != CaptureFormat::HeaderBytes
                || !reader.u32(info.geometryCount)
                || !reader.u32(info.textureCount)
                || !reader.u32(info.packetCount)
                || !reader.u32(info.triangleCount)
                || !reader.u64(info.vertexBytes)
                || !reader.u64(info.indexBytes)
                || !reader.u64(info.textureBytes)
                || !reader.u64(info.fileBytes)
                || reader.offset() != CaptureFormat::HeaderBytes
                || info.fileBytes != reader.size())
            {
                status = NativeWorldReplayStatus::InvalidHeader;
                return false;
            }
            if (info.geometryCount == 0 || info.textureCount == 0 || info.packetCount == 0
                || info.geometryCount > CaptureFormat::MaxGeometryRecords
                || info.textureCount > CaptureFormat::MaxTextureRecords
                || info.packetCount > CaptureFormat::MaxPacketRecords)
            {
                status = NativeWorldReplayStatus::LimitExceeded;
                return false;
            }
            const std::size_t frameStart = reader.offset();
            NativeWorldFrameState& frame = info.frameState;
            if (!readFloats(reader, frame.globalAmbient)
                || !readFloats(reader, frame.fogColor)
                || !reader.f32(frame.fogStart)
                || !reader.f32(frame.fogScale)
                || !reader.f32(frame.maximumShadowDistance)
                || !reader.f32(frame.shadowFadeStart)
                || !reader.f32(frame.shadowDepthBias)
                || !reader.f32(frame.shadowCompareSign)
                || reader.offset() - frameStart != CaptureFormat::FrameStateBytes
                || frame.maximumShadowDistance < 0.f || frame.shadowFadeStart < 0.f)
            {
                status = NativeWorldReplayStatus::InvalidFrameState;
                return false;
            }
            status = NativeWorldReplayStatus::Success;
            return true;
        }

        bool addWithoutOverflow(std::uint64_t& destination, std::uint64_t value)
        {
            if (value > std::numeric_limits<std::uint64_t>::max() - destination)
                return false;
            destination += value;
            return true;
        }

        template <class Enum>
        bool enumInRange(std::uint8_t value, Enum maximum)
        {
            return value <= static_cast<std::uint8_t>(maximum);
        }

        void releaseResources(NativeResourceBackend& backend,
            const std::array<NativeResourceHandle, CaptureFormat::MaxGeometryRecords>& geometry,
            const std::array<NativeResourceHandle, CaptureFormat::MaxTextureRecords>& textures)
        {
            for (NativeResourceHandle handle : geometry)
            {
                if (handle != InvalidNativeResource)
                    backend.releaseGeometry(handle);
            }
            for (NativeResourceHandle handle : textures)
            {
                if (handle != InvalidNativeResource)
                    backend.releaseTexture(handle);
            }
        }
    }

    std::string_view nativeWorldReplayStatusName(NativeWorldReplayStatus status)
    {
        switch (status)
        {
            case NativeWorldReplayStatus::Success: return "success";
            case NativeWorldReplayStatus::InputTooSmall: return "input_too_small";
            case NativeWorldReplayStatus::InvalidMagic: return "invalid_magic";
            case NativeWorldReplayStatus::UnsupportedSchema: return "unsupported_schema";
            case NativeWorldReplayStatus::InvalidHeader: return "invalid_header";
            case NativeWorldReplayStatus::LimitExceeded: return "limit_exceeded";
            case NativeWorldReplayStatus::InvalidFrameState: return "invalid_frame_state";
            case NativeWorldReplayStatus::InvalidGeometry: return "invalid_geometry";
            case NativeWorldReplayStatus::InvalidTexture: return "invalid_texture";
            case NativeWorldReplayStatus::InvalidPacket: return "invalid_packet";
            case NativeWorldReplayStatus::AllocationFailed: return "allocation_failed";
            case NativeWorldReplayStatus::BackendRejected: return "backend_rejected";
            case NativeWorldReplayStatus::TrailingData: return "trailing_data";
        }
        return "unknown";
    }

    bool readNativeWorldCaptureInfo(std::span<const std::uint8_t> bytes,
        NativeWorldCaptureInfo& info, NativeWorldReplayStatus& status)
    {
        info = {};
        LittleEndianReader reader(bytes);
        return readHeaderAndFrame(reader, info, status);
    }

    bool replayNativeWorldCapture(std::span<const std::uint8_t> bytes,
        NativeResourceBackend& backend,
        const std::array<NativeResourceHandle, 3>& shadowTextures,
        NativeWorldReplayStats& stats,
        const NativeShadowReplayDelta& shadowDelta)
    {
        stats = {};
        LittleEndianReader reader(bytes);
        NativeWorldCaptureInfo info;
        if (!readHeaderAndFrame(reader, info, stats.status))
            return false;

        std::array<NativeResourceHandle, CaptureFormat::MaxGeometryRecords> geometryHandles {};
        std::array<NativeResourceHandle, CaptureFormat::MaxTextureRecords> textureHandles {};
        const auto fail = [&](NativeWorldReplayStatus status)
        {
            stats.status = status;
            stats.bytesConsumed = reader.offset();
            releaseResources(backend, geometryHandles, textureHandles);
            return false;
        };

        std::uint64_t vertexBytes = 0;
        std::uint64_t indexBytes = 0;
        std::uint64_t textureBytes = 0;
        try
        {
            for (std::uint32_t recordIndex = 0; recordIndex < info.geometryCount; ++recordIndex)
            {
                const std::size_t start = reader.offset();
                GeometryLoweringPlan plan;
                std::uint32_t vertexBytes32 = 0;
                std::uint32_t indexBytes32 = 0;
                std::uint8_t indexed = 0;
                std::array<std::uint8_t, 3> reserved {};
                if (!reader.u32(plan.vertexCount) || !reader.u32(plan.first)
                    || !reader.u32(plan.indexCount) || !reader.u32(vertexBytes32)
                    || !reader.u32(indexBytes32) || !reader.u8(indexed)
                    || !reader.bytes(reserved.data(), reserved.size())
                    || reader.offset() - start != CaptureFormat::GeometryRecordBytes
                    || indexed > 1 || reserved != std::array<std::uint8_t, 3> {}
                    || plan.vertexCount == 0 || plan.indexCount == 0
                    || plan.indexCount % 3U != 0
                    || vertexBytes32 != static_cast<std::uint64_t>(plan.vertexCount)
                        * sizeof(NativeWorldVertex)
                    || indexBytes32 != (indexed != 0
                        ? static_cast<std::uint64_t>(plan.indexCount) * sizeof(std::uint16_t) : 0))
                    return fail(NativeWorldReplayStatus::InvalidGeometry);
                plan.identity = static_cast<std::uint64_t>(recordIndex) + 1;
                plan.primitiveIdentity = plan.identity;
                plan.vertexBytes = vertexBytes32;
                plan.indexBytes = indexBytes32;
                plan.indexed = indexed != 0;
                if ((!plan.indexed && (plan.first > plan.vertexCount
                        || plan.indexCount > plan.vertexCount - plan.first))
                    || !addWithoutOverflow(vertexBytes, plan.vertexBytes)
                    || !addWithoutOverflow(indexBytes, plan.indexBytes))
                    return fail(NativeWorldReplayStatus::InvalidGeometry);

                std::vector<NativeWorldVertex> vertices(plan.vertexCount);
                for (NativeWorldVertex& vertex : vertices)
                {
                    if (!readFloats(reader, vertex.position)
                        || !readFloats(reader, vertex.normal)
                        || !readFloats(reader, vertex.texCoord)
                        || !readFloats(reader, vertex.color))
                        return fail(NativeWorldReplayStatus::InvalidGeometry);
                }
                std::vector<std::uint16_t> indices(plan.indexed ? plan.indexCount : 0);
                for (std::uint16_t& index : indices)
                {
                    if (!reader.u16(index) || index >= plan.vertexCount)
                        return fail(NativeWorldReplayStatus::InvalidGeometry);
                }
                if (!reader.align(4))
                    return fail(NativeWorldReplayStatus::InvalidGeometry);
                plan.indices = indices.empty() ? nullptr : indices.data();
                if (!backend.uploadGeometry(plan, vertices, indices, geometryHandles[recordIndex])
                    || geometryHandles[recordIndex] == InvalidNativeResource)
                    return fail(NativeWorldReplayStatus::BackendRejected);
                ++stats.geometryUploads;
            }

            for (std::uint32_t recordIndex = 0; recordIndex < info.textureCount; ++recordIndex)
            {
                const std::size_t start = reader.offset();
                TextureLoweringPlan plan;
                std::uint32_t pitch = 0;
                std::uint32_t pixelCount = 0;
                std::uint32_t nativeBytes = 0;
                std::uint8_t sourceEncoding = 0;
                std::uint8_t wrapS = 0;
                std::uint8_t wrapT = 0;
                std::uint8_t minFilter = 0;
                std::uint8_t magFilter = 0;
                std::uint8_t nativeEncoding = 0;
                std::uint8_t reserved = 0;
                if (!reader.u16(plan.width) || !reader.u16(plan.height)
                    || !reader.u32(pitch) || !reader.u32(pixelCount)
                    || !reader.u8(sourceEncoding) || !reader.u8(wrapS)
                    || !reader.u8(wrapT) || !reader.u8(minFilter)
                    || !reader.u8(magFilter) || !reader.u8(plan.nativeMipLevels)
                    || !reader.u8(nativeEncoding) || !reader.u8(reserved)
                    || !reader.f32(plan.maxAnisotropy) || !reader.f32(plan.minLod)
                    || !reader.f32(plan.maxLod) || !reader.f32(plan.lodBias)
                    || !reader.u32(nativeBytes)
                    || reader.offset() - start != CaptureFormat::TextureRecordBytes
                    || reserved != 0
                    || plan.width == 0 || plan.height == 0
                    || plan.nativeMipLevels == 0 || plan.nativeMipLevels > 15
                    || pitch > std::numeric_limits<std::uint16_t>::max()
                    || static_cast<std::uint64_t>(pixelCount) * sizeof(std::uint32_t) != nativeBytes
                    || !enumInRange(sourceEncoding, SourceTextureEncoding::Bc3)
                    || !enumInRange(nativeEncoding, NativeTextureEncoding::Dxt45)
                    || !enumInRange(wrapS, NativeWrapMode::ClampToEdge)
                    || !enumInRange(wrapT, NativeWrapMode::ClampToEdge)
                    || !enumInRange(minFilter, NativeFilterMode::LinearMipmapNearest)
                    || !enumInRange(magFilter, NativeFilterMode::Linear)
                    || plan.maxAnisotropy < 1.f
                    || !addWithoutOverflow(textureBytes, nativeBytes))
                    return fail(NativeWorldReplayStatus::InvalidTexture);
                plan.imageIdentity = static_cast<std::uint64_t>(recordIndex) + 1;
                plan.textureIdentity = plan.imageIdentity;
                plan.sourceEncoding = static_cast<SourceTextureEncoding>(sourceEncoding);
                plan.nativeEncoding = static_cast<NativeTextureEncoding>(nativeEncoding);
                plan.wrapS = static_cast<NativeWrapMode>(wrapS);
                plan.wrapT = static_cast<NativeWrapMode>(wrapT);
                plan.minFilter = static_cast<NativeFilterMode>(minFilter);
                plan.magFilter = static_cast<NativeFilterMode>(magFilter);
                plan.pitch = static_cast<std::uint16_t>(pitch);
                plan.nativeBytes = nativeBytes;
                std::size_t layoutBytes = 0;
                if (!textureLayoutBytes(plan, layoutBytes) || layoutBytes != nativeBytes)
                    return fail(NativeWorldReplayStatus::InvalidTexture);
                std::vector<std::uint32_t> pixels(pixelCount);
                for (std::uint32_t& pixel : pixels)
                {
                    if (!reader.u32(pixel))
                        return fail(NativeWorldReplayStatus::InvalidTexture);
                }
                if (!backend.uploadTexture(plan, pixels, textureHandles[recordIndex])
                    || textureHandles[recordIndex] == InvalidNativeResource)
                    return fail(NativeWorldReplayStatus::BackendRejected);
                ++stats.textureUploads;
            }

            if (vertexBytes != info.vertexBytes || indexBytes != info.indexBytes
                || textureBytes != info.textureBytes)
                return fail(NativeWorldReplayStatus::InvalidHeader);

            for (std::uint32_t packetIndex = 0; packetIndex < info.packetCount; ++packetIndex)
            {
                const std::size_t start = reader.offset();
                NativeDrawPacket packet;
                std::uint16_t geometryIndex = 0;
                std::uint16_t textureIndex = 0;
                std::uint8_t program = 0;
                std::uint8_t indexed = 0;
                std::uint8_t depthTest = 0;
                std::uint8_t depthWrite = 0;
                std::uint8_t depthCompare = 0;
                std::uint8_t cullMode = 0;
                std::uint8_t frontWinding = 0;
                std::uint8_t wrapS = 0;
                std::uint8_t wrapT = 0;
                std::uint8_t minFilter = 0;
                std::uint8_t magFilter = 0;
                std::uint8_t alphaTest = 0;
                std::array<std::uint8_t, 2> reserved {};
                if (!reader.u16(geometryIndex) || !reader.u16(textureIndex)
                    || !reader.u8(program) || !reader.u8(packet.shadowTextureCount)
                    || !reader.u8(packet.lightCount) || !reader.u8(indexed)
                    || !reader.u8(depthTest) || !reader.u8(depthWrite)
                    || !reader.u8(depthCompare) || !reader.u8(cullMode)
                    || !reader.u8(frontWinding) || !reader.u8(wrapS) || !reader.u8(wrapT)
                    || !reader.u8(minFilter) || !reader.u8(magFilter)
                    || !reader.u8(alphaTest) || !reader.bytes(reserved.data(), reserved.size())
                    || !reader.u32(packet.first) || !reader.u32(packet.count)
                    || !reader.f32(packet.depthNear) || !reader.f32(packet.depthFar)
                    || !reader.f32(packet.maxAnisotropy) || !reader.f32(packet.minLod)
                    || !reader.f32(packet.maxLod) || !reader.f32(packet.lodBias)
                    || !reader.f32(packet.emissiveMultiplier)
                    || !reader.f32(packet.specularStrength) || !reader.f32(packet.alphaRef)
                    || !readFloats(reader, packet.material.ambient)
                    || !readFloats(reader, packet.material.diffuse)
                    || !readFloats(reader, packet.material.emission)
                    || !readFloats(reader, packet.material.specular)
                    || !reader.f32(packet.material.shininess))
                    return fail(NativeWorldReplayStatus::InvalidPacket);
                for (NativeWorldLight& light : packet.lights)
                {
                    if (!readLight(reader, light))
                        return fail(NativeWorldReplayStatus::InvalidPacket);
                }
                if (!readFloats(reader, packet.projection)
                    || !readFloats(reader, packet.modelView)
                    || !readFloats(reader, packet.textureMatrix))
                    return fail(NativeWorldReplayStatus::InvalidPacket);
                for (auto& matrix : packet.shadowMatrices)
                {
                    if (!readFloats(reader, matrix))
                        return fail(NativeWorldReplayStatus::InvalidPacket);
                }
                const auto programId = static_cast<ShaderPack::ProgramId>(program);
                const bool worldProgram = programId == ShaderPack::ProgramId::WorldLit;
                const bool terrainProgram
                    = programId == ShaderPack::ProgramId::TerrainBase;
                const bool shadowProgram = programId == ShaderPack::ProgramId::ShadowAlpha;
                if (shadowDelta.enabled)
                {
                    if (!shadowProgram || !std::isfinite(shadowDelta.projection10)
                        || !std::isfinite(shadowDelta.modelView11Add))
                        return fail(NativeWorldReplayStatus::InvalidPacket);
                    packet.projection[10] = shadowDelta.projection10;
                    packet.modelView[11] += shadowDelta.modelView11Add;
                    if (!std::isfinite(packet.modelView[11]))
                        return fail(NativeWorldReplayStatus::InvalidPacket);
                }
                if (reader.offset() - start != CaptureFormat::PacketRecordBytes
                    || geometryIndex >= info.geometryCount || textureIndex >= info.textureCount
                    || (!worldProgram && !terrainProgram && !shadowProgram)
                    || (worldProgram && packet.shadowTextureCount != 0
                        && packet.shadowTextureCount != 3)
                    || (terrainProgram && (packet.shadowTextureCount != 0
                        || alphaTest != 0))
                    || (shadowProgram && (packet.shadowTextureCount != 0
                        || packet.lightCount != 0 || alphaTest != 1
                        || !std::isfinite(packet.alphaRef)
                        || std::fabs(packet.alphaRef - 0.5f) > 0.0001f))
                    || packet.lightCount > packet.lights.size()
                    || indexed > 1 || depthTest > 1 || depthWrite > 1 || alphaTest > 1
                    || reserved[1] != 0
                    || (info.schemaVersion == CaptureFormat::LegacySchemaVersion
                        ? reserved[0] != 0 : !validColorWriteMask(reserved[0]))
                    || !enumInRange(depthCompare, DepthCompare::Equal)
                    || !enumInRange(cullMode, CullMode::FrontAndBack)
                    || !enumInRange(frontWinding, FrontWinding::Clockwise)
                    || !enumInRange(wrapS, NativeWrapMode::ClampToEdge)
                    || !enumInRange(wrapT, NativeWrapMode::ClampToEdge)
                    || !enumInRange(minFilter, NativeFilterMode::LinearMipmapNearest)
                    || !enumInRange(magFilter, NativeFilterMode::Linear)
                    || packet.count == 0 || packet.count % 3U != 0
                    || packet.depthNear < 0.f || packet.depthFar > 1.f
                    || packet.depthNear > packet.depthFar || packet.maxAnisotropy < 1.f)
                    return fail(NativeWorldReplayStatus::InvalidPacket);
                packet.program = programId;
                packet.geometry = geometryHandles[geometryIndex];
                packet.texture = textureHandles[textureIndex];
                packet.indexed = indexed != 0;
                packet.depthTest = depthTest != 0;
                packet.depthWrite = depthWrite != 0;
                packet.colorWriteMask = info.schemaVersion == CaptureFormat::LegacySchemaVersion
                    ? ColorWriteAll : reserved[0];
                packet.depthCompare = static_cast<DepthCompare>(depthCompare);
                packet.cullMode = static_cast<CullMode>(cullMode);
                packet.frontWinding = static_cast<FrontWinding>(frontWinding);
                packet.wrapS = static_cast<NativeWrapMode>(wrapS);
                packet.wrapT = static_cast<NativeWrapMode>(wrapT);
                packet.minFilter = static_cast<NativeFilterMode>(minFilter);
                packet.magFilter = static_cast<NativeFilterMode>(magFilter);
                packet.alphaTest = alphaTest != 0;
                if (packet.shadowTextureCount == 3)
                {
                    if (std::any_of(shadowTextures.begin(), shadowTextures.end(),
                            [](NativeResourceHandle handle)
                            { return handle == InvalidNativeResource; }))
                        return fail(NativeWorldReplayStatus::InvalidPacket);
                    packet.shadowTextures = shadowTextures;
                }
                if (!backend.submit(packet))
                    return fail(NativeWorldReplayStatus::BackendRejected);
                ++stats.packetsSubmitted;
                const std::uint32_t triangles = packet.count / 3U;
                if (triangles > std::numeric_limits<std::uint32_t>::max()
                        - stats.trianglesSubmitted)
                    return fail(NativeWorldReplayStatus::InvalidPacket);
                stats.trianglesSubmitted += triangles;
            }
        }
        catch (const std::bad_alloc&)
        {
            return fail(NativeWorldReplayStatus::AllocationFailed);
        }

        if (reader.offset() != reader.size())
            return fail(NativeWorldReplayStatus::TrailingData);
        if (stats.trianglesSubmitted != info.triangleCount)
            return fail(NativeWorldReplayStatus::InvalidHeader);
        stats.status = NativeWorldReplayStatus::Success;
        stats.bytesConsumed = reader.offset();
        releaseResources(backend, geometryHandles, textureHandles);
        return true;
    }
}
