#include "InputRouter.hpp"
#include "InputTrace.hpp"

#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

#define CHECK(expression) \
    do \
    { \
        if (!(expression)) \
            return __LINE__; \
    } while (false)

namespace
{
    using namespace OpenMWPS3::Input;

    RawInputFrame frame(std::uint64_t timestamp, std::uint64_t controls,
        float locomotion)
    {
        RawInputFrame result;
        result.timestampUs = timestamp;
        result.dualShock3Connected = true;
        result.controls = controls;
        result.axes[static_cast<std::size_t>(AxisSource::PadLeftX)] = locomotion;
        result.moves[0].pose.orientation.w = 1.0F;
        result.moves[1].pose.orientation.w = 1.0F;
        return result;
    }

    bool sameIntent(const GameplayIntent& left, const GameplayIntent& right)
    {
        return left.locomotionAxes.x == right.locomotionAxes.x
            && left.locomotionAxes.y == right.locomotionAxes.y
            && left.lookDelta.x == right.lookDelta.x
            && left.lookDelta.y == right.lookDelta.y
            && left.activate == right.activate
            && left.attackStart == right.attackStart
            && left.attackRelease == right.attackRelease
            && left.block == right.block && left.jump == right.jump
            && left.crouch == right.crouch && left.menu == right.menu
            && left.arcDashAim == right.arcDashAim
            && left.arcDashCommit == right.arcDashCommit;
    }
}

int main()
{
    using namespace OpenMWPS3::Input;

    static_assert(InputTraceHeaderSize == 16);
    static_assert(InputTraceFrameSize == 200);
    const std::array<RawInputFrame, 3> source {
        frame(0x0102030405060708ULL,
            controlBit(PhysicalControl::PadR1), 0.25F),
        frame(0x0102030405060718ULL,
            controlBit(PhysicalControl::PadR1), 0.5F),
        frame(0x0102030405060728ULL, 0, 0.0F),
    };
    std::vector<std::byte> bytes(encodedInputTraceSize(source.size()));
    const TraceResult encoded = encodeInputTrace(source, bytes);
    CHECK(encoded.status == TraceStatus::Ok);
    CHECK(encoded.frameCount == source.size());
    CHECK(encoded.bytes == bytes.size());
    CHECK(bytes[0] == static_cast<std::byte>('O'));
    CHECK(bytes[3] == static_cast<std::byte>('3'));
    CHECK(bytes[4] == std::byte { 1 } && bytes[5] == std::byte { 0 });
    CHECK(bytes[16] == std::byte { 0x08 }
        && bytes[23] == std::byte { 0x01 });

    std::array<RawInputFrame, 3> decoded {};
    const TraceResult decodedResult = decodeInputTrace(bytes, decoded);
    CHECK(decodedResult.status == TraceStatus::Ok);
    CHECK(decodedResult.frameCount == source.size());
    CHECK(decoded[0].timestampUs == source[0].timestampUs);
    CHECK(decoded[1].controls == source[1].controls);
    CHECK(decoded[1].axes == source[1].axes);

    const InputConfiguration configuration
        = defaultConfiguration(InputProfile::DualShock3);
    InputRouter live;
    InputRouter replay;
    CHECK(live.start(configuration) == RouteStatus::Ready);
    CHECK(replay.start(configuration) == RouteStatus::Ready);
    for (std::size_t index = 0; index < source.size(); ++index)
    {
        const RoutedInput liveResult = live.route(source[index]);
        const RoutedInput replayResult = replay.route(decoded[index]);
        CHECK(liveResult.status == RouteStatus::Ready);
        CHECK(replayResult.status == RouteStatus::Ready);
        CHECK(sameIntent(liveResult.intent, replayResult.intent));
    }

    std::vector<std::byte> badMagic = bytes;
    badMagic[0] = std::byte { 0 };
    CHECK(decodeInputTrace(badMagic, decoded).status == TraceStatus::BadMagic);
    CHECK(decodeInputTrace(std::span<const std::byte>(bytes).first(10), decoded)
        .status == TraceStatus::Truncated);
    std::vector<std::byte> extra = bytes;
    extra.push_back(std::byte { 0 });
    CHECK(decodeInputTrace(extra, decoded).status == TraceStatus::SizeMismatch);
    std::array<RawInputFrame, 2> tooSmall {};
    CHECK(decodeInputTrace(bytes, tooSmall).status
        == TraceStatus::DestinationTooSmall);

    std::array<RawInputFrame, 2> regressed {
        frame(20, 0, 0.0F), frame(19, 0, 0.0F)
    };
    std::vector<std::byte> rejected(encodedInputTraceSize(regressed.size()));
    CHECK(encodeInputTrace(regressed, rejected).status
        == TraceStatus::TimestampRegressed);
    CHECK(encodedInputTraceSize(MaximumInputTraceFrames + 1) == 0);
    return 0;
}
