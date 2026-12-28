#include "NativeWorldCaptureFormat.hpp"
#include "NativeWorldCaptureReplay.hpp"

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <span>
#include <vector>

namespace
{
    using namespace OpenMWPS3::Renderer;

    void putU8(std::vector<std::uint8_t>& bytes, std::uint8_t value)
    {
        bytes.push_back(value);
    }

    void putU16(std::vector<std::uint8_t>& bytes, std::uint16_t value)
    {
        putU8(bytes, static_cast<std::uint8_t>(value));
        putU8(bytes, static_cast<std::uint8_t>(value >> 8U));
    }

    void putU32(std::vector<std::uint8_t>& bytes, std::uint32_t value)
    {
        for (unsigned int shift = 0; shift < 32; shift += 8)
            putU8(bytes, static_cast<std::uint8_t>(value >> shift));
    }

    void putU64(std::vector<std::uint8_t>& bytes, std::uint64_t value)
    {
        putU32(bytes, static_cast<std::uint32_t>(value));
        putU32(bytes, static_cast<std::uint32_t>(value >> 32U));
    }

    void putF32(std::vector<std::uint8_t>& bytes, float value)
    {
        std::uint32_t bits = 0;
        static_assert(sizeof(bits) == sizeof(value));
        std::memcpy(&bits, &value, sizeof(bits));
        putU32(bytes, bits);
    }

    void patchU64(std::vector<std::uint8_t>& bytes, std::size_t offset, std::uint64_t value)
    {
        for (unsigned int shift = 0; shift < 64; shift += 8)
            bytes[offset + shift / 8] = static_cast<std::uint8_t>(value >> shift);
    }

    void patchF32(std::vector<std::uint8_t>& bytes, std::size_t offset, float value)
    {
        std::uint32_t bits = 0;
        static_assert(sizeof(bits) == sizeof(value));
        std::memcpy(&bits, &value, sizeof(bits));
        for (unsigned int shift = 0; shift < 32; shift += 8)
            bytes[offset + shift / 8] = static_cast<std::uint8_t>(bits >> shift);
    }

    void putIdentity(std::vector<std::uint8_t>& bytes)
    {
        for (std::size_t index = 0; index < 16; ++index)
            putF32(bytes, index % 5 == 0 ? 1.f : 0.f);
    }

    struct Fixture
    {
        std::vector<std::uint8_t> bytes;
        std::size_t packetOffset = 0;
    };

    Fixture makeFixture(NativeFilterMode minFilter = NativeFilterMode::Linear)
    {
        Fixture fixture;
        auto& bytes = fixture.bytes;
        bytes.insert(bytes.end(), CaptureFormat::Magic.begin(), CaptureFormat::Magic.end());
        putU32(bytes, CaptureFormat::SchemaVersion);
        putU32(bytes, CaptureFormat::HeaderBytes);
        putU32(bytes, 1);
        putU32(bytes, 1);
        putU32(bytes, 1);
        putU32(bytes, 1);
        putU64(bytes, 3 * sizeof(NativeWorldVertex));
        putU64(bytes, 3 * sizeof(std::uint16_t));
        putU64(bytes, sizeof(std::uint32_t));
        putU64(bytes, 0);

        for (std::size_t index = 0; index < 8; ++index)
            putF32(bytes, index < 4 ? 0.2f : 0.f);
        putF32(bytes, 1000.f);
        putF32(bytes, 0.001f);
        putF32(bytes, 100.f);
        putF32(bytes, 80.f);
        putF32(bytes, 1.f);
        putF32(bytes, 1.f);

        putU32(bytes, 3);
        putU32(bytes, 0);
        putU32(bytes, 3);
        putU32(bytes, 3 * sizeof(NativeWorldVertex));
        putU32(bytes, 3 * sizeof(std::uint16_t));
        putU8(bytes, 1);
        putU8(bytes, 0);
        putU8(bytes, 0);
        putU8(bytes, 0);
        for (std::size_t vertex = 0; vertex < 3; ++vertex)
        {
            for (std::size_t component = 0; component < 13; ++component)
                putF32(bytes, component == 0 ? static_cast<float>(vertex) : 0.f);
        }
        putU16(bytes, 0);
        putU16(bytes, 1);
        putU16(bytes, 2);
        while (bytes.size() % 4 != 0)
            putU8(bytes, 0);

        putU16(bytes, 1);
        putU16(bytes, 1);
        putU32(bytes, 4);
        putU32(bytes, 1);
        putU8(bytes, static_cast<std::uint8_t>(SourceTextureEncoding::Rgba8));
        putU8(bytes, static_cast<std::uint8_t>(NativeWrapMode::Repeat));
        putU8(bytes, static_cast<std::uint8_t>(NativeWrapMode::Repeat));
        putU8(bytes, static_cast<std::uint8_t>(minFilter));
        putU8(bytes, static_cast<std::uint8_t>(NativeFilterMode::Linear));
        putU8(bytes, 1);
        putU8(bytes, 0);
        putU8(bytes, 0);
        putF32(bytes, 1.f);
        putF32(bytes, 0.f);
        putF32(bytes, -1.f);
        putF32(bytes, 0.f);
        putU32(bytes, 4);
        putU32(bytes, 0xff336699U);

        fixture.packetOffset = bytes.size();
        putU16(bytes, 0);
        putU16(bytes, 0);
        putU8(bytes, static_cast<std::uint8_t>(OpenMWPS3::ShaderPack::ProgramId::WorldLit));
        putU8(bytes, 3);
        putU8(bytes, 1);
        putU8(bytes, 1);
        putU8(bytes, 1);
        putU8(bytes, 1);
        putU8(bytes, static_cast<std::uint8_t>(DepthCompare::Less));
        putU8(bytes, static_cast<std::uint8_t>(CullMode::Back));
        putU8(bytes, static_cast<std::uint8_t>(FrontWinding::CounterClockwise));
        putU8(bytes, static_cast<std::uint8_t>(NativeWrapMode::Repeat));
        putU8(bytes, static_cast<std::uint8_t>(NativeWrapMode::Repeat));
        putU8(bytes, static_cast<std::uint8_t>(minFilter));
        putU8(bytes, static_cast<std::uint8_t>(NativeFilterMode::Linear));
        putU8(bytes, 0);
        putU8(bytes, ColorWriteAll);
        putU8(bytes, 0);
        putU32(bytes, 0);
        putU32(bytes, 3);
        const std::array<float, 9> drawScalars = { 0.f, 1.f, 1.f, 0.f, -1.f, 0.f, 1.f, 1.f, 0.f };
        for (float value : drawScalars)
            putF32(bytes, value);
        for (std::size_t index = 0; index < 17; ++index)
            putF32(bytes, index % 4 == 3 ? 1.f : 0.5f);
        for (std::size_t index = 0; index < 8 * 20; ++index)
            putF32(bytes, index < 20 ? 1.f : 0.f);
        for (std::size_t index = 0; index < 6; ++index)
            putIdentity(bytes);
        if (bytes.size() - fixture.packetOffset != CaptureFormat::PacketRecordBytes)
            return {};
        patchU64(bytes, 56, bytes.size());
        return fixture;
    }

    class Backend final : public NativeResourceBackend
    {
    public:
        bool uploadGeometry(const GeometryLoweringPlan& plan,
            std::span<const NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices, NativeResourceHandle& handle) override
        {
            if (rejectUploads || plan.vertexCount != 3 || vertices.size() != 3
                || indices.size() != 3 || indices[2] != 2)
                return false;
            handle = 11;
            ++geometryUploads;
            return true;
        }

        bool uploadTexture(const TextureLoweringPlan& plan,
            std::span<const std::uint32_t> pixels, NativeResourceHandle& handle) override
        {
            if (rejectUploads || plan.width != 1 || plan.height != 1
                || pixels.size() != 1 || pixels[0] != 0xff336699U)
                return false;
            uploadedMinFilter = plan.minFilter;
            handle = 22;
            ++textureUploads;
            return true;
        }

        NativeResourceHandle resolveFrameTexture(const NativeFrameTextureRequest&) override
        {
            return InvalidNativeResource;
        }

        bool submit(const NativeDrawPacket& packet) override
        {
            lastColorWriteMask = packet.colorWriteMask;
            drawnMinFilter = packet.minFilter;
            if (rejectDraw || packet.geometry != 11 || packet.texture != 22
                || packet.count != 3)
                return false;
            if (packet.program == OpenMWPS3::ShaderPack::ProgramId::WorldLit)
            {
                if (packet.shadowTextures
                        != std::array<NativeResourceHandle, 3> { 31, 32, 33 }
                    || packet.shadowTextureCount != 3 || packet.lightCount != 1)
                    return false;
            }
            else if (packet.program == OpenMWPS3::ShaderPack::ProgramId::ShadowAlpha)
            {
                if (packet.shadowTextures != std::array<NativeResourceHandle, 3> {}
                    || packet.shadowTextureCount != 0 || packet.lightCount != 0
                    || !packet.alphaTest || std::fabs(packet.alphaRef - 0.5f) > 0.0001f)
                    return false;
                if (expectShadowDelta
                    && (packet.projection[10] != 1.25f
                        || packet.modelView[11] != 30.48046875f))
                    return false;
            }
            else if (packet.program == OpenMWPS3::ShaderPack::ProgramId::TerrainBase)
            {
                if (packet.shadowTextures != std::array<NativeResourceHandle, 3> {}
                    || packet.shadowTextureCount != 0 || packet.alphaTest)
                    return false;
            }
            else
                return false;
            ++draws;
            return true;
        }

        std::uint8_t lastColorWriteMask = 255;
        NativeFilterMode uploadedMinFilter = NativeFilterMode::Nearest;
        NativeFilterMode drawnMinFilter = NativeFilterMode::Nearest;

        void releaseGeometry(NativeResourceHandle handle) override
        {
            if (handle == 11)
                ++geometryReleases;
        }

        void releaseTexture(NativeResourceHandle handle) override
        {
            if (handle == 22)
                ++textureReleases;
        }

        std::uint32_t geometryUploads = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t draws = 0;
        std::uint32_t geometryReleases = 0;
        std::uint32_t textureReleases = 0;
        bool rejectUploads = false;
        bool rejectDraw = false;
        bool expectShadowDelta = false;
    };

    class CorpusBackend final : public NativeResourceBackend
    {
    public:
        bool uploadGeometry(const GeometryLoweringPlan& plan,
            std::span<const NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices, NativeResourceHandle& handle) override
        {
            if (vertices.size() != plan.vertexCount || indices.size_bytes() != plan.indexBytes)
                return false;
            handle = mNextHandle++;
            return handle != InvalidNativeResource;
        }

        bool uploadTexture(const TextureLoweringPlan& plan,
            std::span<const std::uint32_t> pixels, NativeResourceHandle& handle) override
        {
            if (pixels.size_bytes() != plan.nativeBytes)
                return false;
            handle = mNextHandle++;
            return handle != InvalidNativeResource;
        }

        NativeResourceHandle resolveFrameTexture(const NativeFrameTextureRequest&) override
        {
            return InvalidNativeResource;
        }

        bool submit(const NativeDrawPacket& packet) override
        {
            return packet.geometry != InvalidNativeResource
                && packet.texture != InvalidNativeResource && packet.count != 0;
        }

        void releaseGeometry(NativeResourceHandle) override {}
        void releaseTexture(NativeResourceHandle) override {}

    private:
        NativeResourceHandle mNextHandle = 1;
    };

    int probeCorpus(const char* path)
    {
        std::ifstream input(path, std::ios::binary | std::ios::ate);
        if (!input || input.tellg() <= 0)
            return 20;
        const auto size = static_cast<std::size_t>(input.tellg());
        input.seekg(0, std::ios::beg);
        std::vector<std::uint8_t> bytes(size);
        if (!input.read(reinterpret_cast<char*>(bytes.data()), static_cast<std::streamsize>(size)))
            return 21;
        NativeWorldCaptureInfo info;
        NativeWorldReplayStatus status = NativeWorldReplayStatus::InputTooSmall;
        if (!readNativeWorldCaptureInfo(bytes, info, status))
            return 22;
        CorpusBackend backend;
        NativeWorldReplayStats stats;
        if (!replayNativeWorldCapture(bytes, backend, { 0x1001, 0x1002, 0x1003 }, stats))
        {
            std::cerr << "replay_status=" << nativeWorldReplayStatusName(stats.status)
                      << " bytes_consumed=" << stats.bytesConsumed << '\n';
            return 23;
        }
        if (stats.geometryUploads != info.geometryCount
            || stats.textureUploads != info.textureCount
            || stats.packetsSubmitted != info.packetCount
            || stats.trianglesSubmitted != info.triangleCount)
            return 24;
        std::cout << "OPENMW_PS3_CAPTURE_REPLAY_RESULT passed=1 geometry="
                  << stats.geometryUploads << " textures=" << stats.textureUploads
                  << " packets=" << stats.packetsSubmitted
                  << " triangles=" << stats.trianglesSubmitted
                  << " bytes=" << stats.bytesConsumed << '\n';
        return 0;
    }
}

int main(int argc, char** argv)
{
    using namespace OpenMWPS3::Renderer;
    if (argc == 2)
        return probeCorpus(argv[1]);
    if (argc != 1)
        return 25;
    Fixture fixture = makeFixture();
    if (fixture.bytes.empty())
        return 1;

    for (std::uint8_t mask = 0; mask <= ColorWriteAll; ++mask)
    {
        Fixture masked = fixture;
        masked.bytes[masked.packetOffset + 18] = mask;
        Backend maskedBackend;
        NativeWorldReplayStats maskedStats;
        if (!replayNativeWorldCapture(masked.bytes, maskedBackend, { 31, 32, 33 }, maskedStats)
            || maskedBackend.lastColorWriteMask != mask || maskedBackend.draws != 1)
            return 26;
    }
    Fixture legacy = fixture;
    legacy.bytes[8] = CaptureFormat::LegacySchemaVersion;
    legacy.bytes[legacy.packetOffset + 18] = 0;
    Backend legacyBackend;
    NativeWorldReplayStats legacyStats;
    if (!replayNativeWorldCapture(legacy.bytes, legacyBackend, { 31, 32, 33 }, legacyStats)
        || legacyBackend.lastColorWriteMask != ColorWriteAll)
        return 27;
    for (unsigned variant = 0; variant < 3; ++variant)
    {
        Fixture invalid = variant == 0 ? legacy : fixture;
        invalid.bytes[invalid.packetOffset + (variant == 2 ? 19 : 18)] = variant == 1 ? 16 : 1;
        Backend invalidMaskBackend;
        if (replayNativeWorldCapture(invalid.bytes, invalidMaskBackend, { 31, 32, 33 }, legacyStats)
            || legacyStats.status != NativeWorldReplayStatus::InvalidPacket || invalidMaskBackend.draws != 0
            || invalidMaskBackend.geometryReleases != 1 || invalidMaskBackend.textureReleases != 1)
            return 28;
    }
    std::cout << "WP1325_CAPTURE_COLOR_MASK_PASS masks=16 legacy_all_channels=1 invalid_records_rejected=3\n";

    NativeWorldCaptureInfo info;
    NativeWorldReplayStatus status = NativeWorldReplayStatus::InputTooSmall;
    if (!readNativeWorldCaptureInfo(fixture.bytes, info, status)
        || status != NativeWorldReplayStatus::Success || info.geometryCount != 1
        || info.textureCount != 1 || info.packetCount != 1 || info.triangleCount != 1
        || info.fileBytes != fixture.bytes.size())
        return 2;

    Backend backend;
    NativeWorldReplayStats stats;
    if (!replayNativeWorldCapture(fixture.bytes, backend, { 31, 32, 33 }, stats)
        || stats.status != NativeWorldReplayStatus::Success || stats.geometryUploads != 1
        || stats.textureUploads != 1 || stats.packetsSubmitted != 1
        || stats.trianglesSubmitted != 1 || stats.bytesConsumed != fixture.bytes.size()
        || backend.geometryReleases != 1 || backend.textureReleases != 1)
        return 3;

    const Fixture bilinear = makeFixture(NativeFilterMode::LinearMipmapNearest);
    Backend bilinearBackend;
    if (!replayNativeWorldCapture(bilinear.bytes, bilinearBackend, { 31, 32, 33 }, stats)
        || bilinearBackend.uploadedMinFilter != NativeFilterMode::LinearMipmapNearest
        || bilinearBackend.drawnMinFilter != NativeFilterMode::LinearMipmapNearest)
        return 29;

    Fixture shadowFixture = fixture;
    shadowFixture.bytes[shadowFixture.packetOffset + 4]
        = static_cast<std::uint8_t>(OpenMWPS3::ShaderPack::ProgramId::ShadowAlpha);
    shadowFixture.bytes[shadowFixture.packetOffset + 5] = 0;
    shadowFixture.bytes[shadowFixture.packetOffset + 6] = 0;
    shadowFixture.bytes[shadowFixture.packetOffset + 17] = 1;
    patchF32(shadowFixture.bytes, shadowFixture.packetOffset + 60, 0.5f);
    Backend shadowBackend;
    if (!replayNativeWorldCapture(shadowFixture.bytes, shadowBackend, {}, stats)
        || stats.status != NativeWorldReplayStatus::Success
        || stats.packetsSubmitted != 1 || stats.trianglesSubmitted != 1
        || shadowBackend.draws != 1 || shadowBackend.geometryReleases != 1
        || shadowBackend.textureReleases != 1)
        return 8;

    Fixture terrainFixture = fixture;
    terrainFixture.bytes[terrainFixture.packetOffset + 4]
        = static_cast<std::uint8_t>(OpenMWPS3::ShaderPack::ProgramId::TerrainBase);
    terrainFixture.bytes[terrainFixture.packetOffset + 5] = 0;
    Backend terrainBackend;
    if (!replayNativeWorldCapture(terrainFixture.bytes, terrainBackend, {}, stats)
        || stats.status != NativeWorldReplayStatus::Success
        || stats.packetsSubmitted != 1 || stats.trianglesSubmitted != 1
        || terrainBackend.draws != 1 || terrainBackend.geometryReleases != 1
        || terrainBackend.textureReleases != 1)
        return 11;

    Backend transformedShadowBackend;
    transformedShadowBackend.expectShadowDelta = true;
    const NativeShadowReplayDelta shadowDelta { true, 1.25f, 30.48046875f };
    if (!replayNativeWorldCapture(
            shadowFixture.bytes, transformedShadowBackend, {}, stats, shadowDelta)
        || stats.status != NativeWorldReplayStatus::Success
        || transformedShadowBackend.draws != 1)
        return 10;

    std::vector<std::uint8_t> invalidShadow = shadowFixture.bytes;
    invalidShadow[shadowFixture.packetOffset + 17] = 0;
    Backend invalidShadowBackend;
    if (replayNativeWorldCapture(invalidShadow, invalidShadowBackend, {}, stats)
        || stats.status != NativeWorldReplayStatus::InvalidPacket)
        return 9;

    std::vector<std::uint8_t> invalidMagic = fixture.bytes;
    invalidMagic[0] ^= 0xffU;
    if (readNativeWorldCaptureInfo(invalidMagic, info, status)
        || status != NativeWorldReplayStatus::InvalidMagic)
        return 4;

    std::vector<std::uint8_t> invalidPacket = fixture.bytes;
    invalidPacket[fixture.packetOffset] = 1;
    Backend invalidBackend;
    if (replayNativeWorldCapture(invalidPacket, invalidBackend, { 31, 32, 33 }, stats)
        || stats.status != NativeWorldReplayStatus::InvalidPacket
        || invalidBackend.geometryReleases != 1 || invalidBackend.textureReleases != 1)
        return 5;

    Backend rejectingBackend;
    rejectingBackend.rejectDraw = true;
    if (replayNativeWorldCapture(fixture.bytes, rejectingBackend, { 31, 32, 33 }, stats)
        || stats.status != NativeWorldReplayStatus::BackendRejected
        || rejectingBackend.geometryReleases != 1 || rejectingBackend.textureReleases != 1)
        return 6;

    std::vector<std::uint8_t> truncated = fixture.bytes;
    truncated.pop_back();
    if (readNativeWorldCaptureInfo(truncated, info, status)
        || status != NativeWorldReplayStatus::InvalidHeader)
        return 7;

    return 0;
}
