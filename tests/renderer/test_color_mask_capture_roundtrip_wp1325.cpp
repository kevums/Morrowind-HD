// Exercise the actual private fixture writer and its recorder in this TU.
#include "platform/ps3/osg/OsgLiveCullCapture.cpp"
#include "platform/ps3/renderer/NativeWorldCaptureReplay.hpp"
#include <iostream>

int main(int argc, char** argv)
{
    using namespace OpenMWPS3;
    if (argc != 2 || std::filesystem::exists(argv[1])) return 1;
    OSG::CaptureBackend source(true);
    Renderer::GeometryLoweringPlan geometry;
    geometry.vertexCount = 3; geometry.indexCount = 3;
    geometry.vertexBytes = 3 * sizeof(Renderer::NativeWorldVertex);
    const std::array<Renderer::NativeWorldVertex, 3> vertices {};
    Renderer::NativeResourceHandle geometryHandle = 0, textureHandle = 0;
    if (!source.uploadGeometry(geometry, vertices, {}, geometryHandle)) return 2;
    Renderer::TextureLoweringPlan texture;
    texture.width = texture.height = 1; texture.pitch = 4;
    texture.nativeBytes = 4; texture.nativeMipLevels = 1;
    const std::array<std::uint32_t, 1> pixels { 0xffffffffU };
    if (!source.uploadTexture(texture, pixels, textureHandle)) return 3;
    Renderer::NativeDrawPacket packet;
    packet.program = ShaderPack::ProgramId::WorldLit;
    packet.geometry = geometryHandle; packet.texture = textureHandle; packet.count = 3;
    packet.shadowTextureCount = 3;
    packet.depthTest = true;
    for (unsigned i = 0; i < 16; ++i)
        packet.projection[i] = packet.modelView[i] = packet.textureMatrix[i] = i % 5 == 0 ? 1.f : 0.f;
    for (unsigned mask = 0; mask <= Renderer::ColorWriteAll; ++mask)
    {
        packet.colorWriteMask = mask;
        if (!source.submit(packet)) return 4;
    }
    if (!OSG::writeFixtureSnapshot(argv[1], source, {}, 16, false)) return 5;
    std::ifstream input(argv[1], std::ios::binary);
    const std::vector<std::uint8_t> bytes { std::istreambuf_iterator<char>(input), std::istreambuf_iterator<char>() };
    Renderer::NativeWorldCaptureInfo info;
    Renderer::NativeWorldReplayStatus status;
    if (!Renderer::readNativeWorldCaptureInfo(bytes, info, status) || info.schemaVersion != 2) return 6;
    OSG::CaptureBackend destination(true);
    Renderer::NativeWorldReplayStats stats;
    if (!Renderer::replayNativeWorldCapture(bytes, destination, { 101, 102, 103 }, stats)
        || destination.packets().size() != 16) return 7;
    for (unsigned mask = 0; mask <= Renderer::ColorWriteAll; ++mask)
    {
        const auto& replayed = destination.packets()[mask];
        if (replayed.colorWriteMask != mask || !replayed.depthTest || !replayed.depthWrite
            || replayed.projection != packet.projection || replayed.modelView != packet.modelView) return 8;
    }
    std::cout << "WP1325_ACTUAL_CAPTURE_ROUNDTRIP_PASS schema=2 masks=16 depth_matrices_preserved=1\n";
}
