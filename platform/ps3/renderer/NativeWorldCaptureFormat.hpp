#pragma once

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer::CaptureFormat
{
    inline constexpr std::array<std::uint8_t, 8> Magic = {
        'O', 'M', 'W', 'P', 'S', '3', 'L', 'W'
    };
    inline constexpr std::uint32_t LegacySchemaVersion = 1;
    inline constexpr std::uint32_t SchemaVersion = 2;
    inline constexpr std::uint32_t HeaderBytes = 64;
    inline constexpr std::uint32_t FrameStateBytes = 56;
    inline constexpr std::uint32_t GeometryRecordBytes = 24;
    inline constexpr std::uint32_t TextureRecordBytes = 40;
    inline constexpr std::uint32_t PacketRecordBytes = 1156;
    inline constexpr std::size_t MaxGeometryRecords = 512;
    inline constexpr std::size_t MaxTextureRecords = 256;
    inline constexpr std::size_t MaxPacketRecords = 4096;
}
