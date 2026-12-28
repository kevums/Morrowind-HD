#include "InputTrace.hpp"

#include "../../common/endian/little_endian_io.hpp"

#include <array>
#include <limits>

namespace OpenMWPS3::Input
{
    namespace
    {
        using OpenMWPS3::Endian::LittleEndianReader;
        using OpenMWPS3::Endian::LittleEndianWriter;

        constexpr std::array<std::byte, 4> TraceMagic {
            static_cast<std::byte>('O'), static_cast<std::byte>('M'),
            static_cast<std::byte>('I'), static_cast<std::byte>('3')
        };

        void writeVec3(LittleEndianWriter& writer, const Vec3& value)
        {
            writer.writeF32(value.x);
            writer.writeF32(value.y);
            writer.writeF32(value.z);
        }

        Vec3 readVec3(LittleEndianReader& reader)
        {
            return { reader.readF32(), reader.readF32(), reader.readF32() };
        }

        void writeMove(LittleEndianWriter& writer, const MoveSample& move)
        {
            writer.writeU8(move.connected ? 1 : 0);
            writer.writeU8(move.calibrated ? 1 : 0);
            writeVec3(writer, move.pose.positionMetres);
            writer.writeF32(move.pose.orientation.x);
            writer.writeF32(move.pose.orientation.y);
            writer.writeF32(move.pose.orientation.z);
            writer.writeF32(move.pose.orientation.w);
            writeVec3(writer, move.pose.linearVelocityMetresPerSecond);
            writeVec3(writer, move.pose.angularVelocityRadiansPerSecond);
            writer.writeF32(move.pose.confidence);
            writer.writeU8(static_cast<std::uint8_t>(move.pose.trackingStatus));
            writer.writeU64(move.pose.sampleTimestampUs);
            writer.writeU16(move.pose.buttons);
            writer.writeU8(move.gestureAttack ? 1 : 0);
        }

        MoveSample readMove(LittleEndianReader& reader)
        {
            MoveSample result;
            result.connected = reader.readU8() != 0;
            result.calibrated = reader.readU8() != 0;
            result.pose.positionMetres = readVec3(reader);
            result.pose.orientation.x = reader.readF32();
            result.pose.orientation.y = reader.readF32();
            result.pose.orientation.z = reader.readF32();
            result.pose.orientation.w = reader.readF32();
            result.pose.linearVelocityMetresPerSecond = readVec3(reader);
            result.pose.angularVelocityRadiansPerSecond = readVec3(reader);
            result.pose.confidence = reader.readF32();
            result.pose.trackingStatus
                = static_cast<TrackingStatus>(reader.readU8());
            result.pose.sampleTimestampUs = reader.readU64();
            result.pose.buttons = reader.readU16();
            result.gestureAttack = reader.readU8() != 0;
            return result;
        }

        void writeFrame(LittleEndianWriter& writer, const RawInputFrame& frame)
        {
            writer.writeU64(frame.timestampUs);
            writer.writeU8(frame.dualShock3Connected ? 1 : 0);
            writer.writeU8(frame.navigationConnected ? 1 : 0);
            writer.writeU8(frame.playStationEyeConnected ? 1 : 0);
            writer.writeU8(static_cast<std::uint8_t>(frame.navigationTransport));
            writer.writeU64(frame.controls);
            for (const float axis : frame.axes)
                writer.writeF32(axis);
            for (const MoveSample& move : frame.moves)
                writeMove(writer, move);
        }

        RawInputFrame readFrame(LittleEndianReader& reader)
        {
            RawInputFrame result;
            result.timestampUs = reader.readU64();
            result.dualShock3Connected = reader.readU8() != 0;
            result.navigationConnected = reader.readU8() != 0;
            result.playStationEyeConnected = reader.readU8() != 0;
            result.navigationTransport
                = static_cast<NavTransport>(reader.readU8());
            result.controls = reader.readU64();
            for (float& axis : result.axes)
                axis = reader.readF32();
            for (MoveSample& move : result.moves)
                move = readMove(reader);
            return result;
        }
    }

    std::size_t encodedInputTraceSize(std::size_t frameCount)
    {
        if (frameCount > MaximumInputTraceFrames
            || frameCount
                > (std::numeric_limits<std::size_t>::max() - InputTraceHeaderSize)
                    / InputTraceFrameSize)
            return 0;
        return InputTraceHeaderSize + frameCount * InputTraceFrameSize;
    }

    TraceResult encodeInputTrace(std::span<const RawInputFrame> frames,
        std::span<std::byte> destination)
    {
        if (frames.size() > MaximumInputTraceFrames)
            return { TraceStatus::TooManyFrames, 0, 0 };
        const std::size_t required = encodedInputTraceSize(frames.size());
        if (required == 0 || destination.size() < required)
            return { TraceStatus::DestinationTooSmall, 0, required };

        std::uint64_t priorTimestamp = 0;
        bool haveTimestamp = false;
        for (const RawInputFrame& frame : frames)
        {
            if (!isValid(frame))
                return { TraceStatus::InvalidFrame, 0, 0 };
            if (haveTimestamp && frame.timestampUs < priorTimestamp)
                return { TraceStatus::TimestampRegressed, 0, 0 };
            priorTimestamp = frame.timestampUs;
            haveTimestamp = true;
        }

        LittleEndianWriter writer(destination.first(required));
        writer.writeBytes(TraceMagic);
        writer.writeU16(InputTraceSchemaVersion);
        writer.writeU16(static_cast<std::uint16_t>(InputTraceFrameSize));
        writer.writeU32(static_cast<std::uint32_t>(frames.size()));
        writer.writeU32(0);
        for (const RawInputFrame& frame : frames)
            writeFrame(writer, frame);
        return { TraceStatus::Ok, frames.size(), writer.offset() };
    }

    TraceResult decodeInputTrace(std::span<const std::byte> source,
        std::span<RawInputFrame> destination)
    {
        if (source.size() < InputTraceHeaderSize)
            return { TraceStatus::Truncated, 0, 0 };
        LittleEndianReader reader(source);
        if (reader.readBytes<4>() != TraceMagic)
            return { TraceStatus::BadMagic, 0, 0 };
        if (reader.readU16() != InputTraceSchemaVersion)
            return { TraceStatus::UnsupportedSchema, 0, 0 };
        if (reader.readU16() != InputTraceFrameSize)
            return { TraceStatus::WrongFrameSize, 0, 0 };
        const std::size_t count = reader.readU32();
        if (reader.readU32() != 0)
            return { TraceStatus::UnsupportedSchema, 0, 0 };
        if (count > MaximumInputTraceFrames)
            return { TraceStatus::TooManyFrames, 0, 0 };
        const std::size_t required = encodedInputTraceSize(count);
        if (source.size() < required)
            return { TraceStatus::Truncated, 0, required };
        if (source.size() != required)
            return { TraceStatus::SizeMismatch, 0, required };
        if (destination.size() < count)
            return { TraceStatus::DestinationTooSmall, 0, required };

        std::uint64_t priorTimestamp = 0;
        bool haveTimestamp = false;
        for (std::size_t index = 0; index < count; ++index)
        {
            RawInputFrame frame = readFrame(reader);
            if (!isValid(frame))
                return { TraceStatus::InvalidFrame, index, reader.offset() };
            if (haveTimestamp && frame.timestampUs < priorTimestamp)
                return { TraceStatus::TimestampRegressed, index, reader.offset() };
            destination[index] = frame;
            priorTimestamp = frame.timestampUs;
            haveTimestamp = true;
        }
        return { TraceStatus::Ok, count, reader.offset() };
    }
}
