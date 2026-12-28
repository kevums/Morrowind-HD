#pragma once

#include <array>
#include <cstdint>

#include "NativeWorldBackend.hpp"

namespace OpenMWPS3::Renderer
{
    enum class StereoDrawKind : std::uint8_t
    {
        Perspective,
        FixedUi,
        SharedSky,
    };

    enum class NativeDrawTarget : std::uint8_t
    {
        Current,
        LeftEye,
        RightEye,
        StereoEyes,
    };

    struct NativeDrawRoute
    {
        NativeDrawTarget target = NativeDrawTarget::Current;
        NativeViewport viewport {};
        NativeScissor scissor {};

        bool operator==(const NativeDrawRoute&) const = default;
    };

    struct NativeDrawRoutingPlan
    {
        std::array<NativeDrawRoute, 2> routes {};
        std::uint8_t routeCount = 0;
        bool valid = false;
    };

    // OSG applies the active RenderStage viewport directly, outside the
    // StateSet stack inspected by the native extraction bridge. During the
    // second brute-force stereo traversal that stack can therefore still
    // expose the left-eye viewport. Prefer the stage viewport only when it
    // has the same dimensions and a different origin. A deliberately
    // full-surface fixed-UI viewport remains untouched.
    constexpr NativeViewport repairStaleStereoViewport(
        const NativeViewport& captured, const NativeViewport& stage)
    {
        if (captured.enabled && stage.enabled
            && captured.width == stage.width
            && captured.height == stage.height
            && (captured.x != stage.x || captured.y != stage.y))
            return stage;
        return captured;
    }

    // OpenMW's per-eye world cameras render each eye at an internal origin of
    // zero. The cull callback supplies the missing eye identity. Translate
    // only eye-sized viewports; full-surface fixed UI is intentionally kept
    // at the origin so routeStereoDraw duplicates it to both targets.
    constexpr NativeViewport routeTaggedStereoViewport(
        const NativeViewport& captured, const NativeViewport& stage,
        std::uint8_t eye)
    {
        NativeViewport routed = repairStaleStereoViewport(captured, stage);
        if (eye == 1U && captured.enabled && stage.enabled
            && captured.width == stage.width
            && captured.height == stage.height
            && routed.x == 0 && stage.x == 0
            && routed.width <= 32767U)
        {
            routed.x = routed.width;
        }
        return routed;
    }

    namespace StereoDrawRoutingDetail
    {
        constexpr bool isExactViewport(const NativeViewport& viewport,
            std::uint16_t x, std::uint16_t y,
            std::uint16_t width, std::uint16_t height)
        {
            return viewport.enabled && viewport.x == x && viewport.y == y
                && viewport.width == width && viewport.height == height;
        }

        constexpr bool isInBounds(const NativeScissor& scissor,
            std::uint16_t width, std::uint16_t height)
        {
            return !scissor.enabled
                || (scissor.width != 0 && scissor.height != 0
                    && scissor.x <= width && scissor.y <= height
                    && scissor.width <= width - scissor.x
                    && scissor.height <= height - scissor.y);
        }

        constexpr std::uint16_t scaleFloor(std::uint32_t value,
            std::uint16_t sourceExtent, std::uint16_t targetExtent)
        {
            return static_cast<std::uint16_t>(
                static_cast<std::uint64_t>(value) * targetExtent
                / sourceExtent);
        }

        constexpr std::uint16_t scaleCeil(std::uint32_t value,
            std::uint16_t sourceExtent, std::uint16_t targetExtent)
        {
            return static_cast<std::uint16_t>((
                static_cast<std::uint64_t>(value) * targetExtent
                + sourceExtent - 1U) / sourceExtent);
        }

        constexpr NativeScissor mapEyeScissor(const NativeScissor& source,
            std::uint16_t eyeX, std::uint16_t eyeWidth,
            std::uint16_t sourceHeight, std::uint16_t targetWidth,
            std::uint16_t targetHeight, bool& visible)
        {
            visible = true;
            if (!source.enabled)
                return {};

            const std::uint32_t sourceRight
                = static_cast<std::uint32_t>(source.x) + source.width;
            const std::uint32_t eyeRight
                = static_cast<std::uint32_t>(eyeX) + eyeWidth;
            const std::uint32_t clippedLeft
                = source.x > eyeX ? source.x : eyeX;
            const std::uint32_t clippedRight
                = sourceRight < eyeRight ? sourceRight : eyeRight;
            if (clippedLeft >= clippedRight)
            {
                visible = false;
                return {};
            }

            const std::uint16_t mappedLeft = scaleFloor(
                clippedLeft - eyeX, eyeWidth, targetWidth);
            const std::uint16_t mappedRight = scaleCeil(
                clippedRight - eyeX, eyeWidth, targetWidth);
            const std::uint16_t mappedTop = scaleFloor(
                source.y, sourceHeight, targetHeight);
            const std::uint16_t mappedBottom = scaleCeil(
                static_cast<std::uint32_t>(source.y) + source.height,
                sourceHeight, targetHeight);
            if (mappedLeft >= mappedRight || mappedTop >= mappedBottom)
            {
                visible = false;
                return {};
            }
            return {
                mappedLeft,
                mappedTop,
                static_cast<std::uint16_t>(mappedRight - mappedLeft),
                static_cast<std::uint16_t>(mappedBottom - mappedTop),
                true,
            };
        }
    }

    // OpenMW's brute-force stereo path submits a left-half and a right-half
    // viewport. The PS3 renderer maps either half onto the profile's eye
    // target: full 1280x720 for frame-packed/sequential, or native 960x1080
    // packed-eye resolution for 1080p side-by-side. If a producer retains
    // fixed UI in both eye traversals, its orthographic geometry remains
    // authored in the left eye's coordinate space. Treat that left traversal
    // as authoritative, duplicate it to both targets, and suppress the
    // redundant right traversal. The live MyGUI producer is instead a single
    // full-surface traversal, which also targets both eyes. Shared sky uses
    // the same duplication to keep its projected positions equal in both eyes.
    constexpr NativeDrawRoutingPlan routeStereoDraw(
        StereoDrawKind kind, const NativeViewport& viewport,
        const NativeScissor& scissor, std::uint16_t surfaceWidth,
        std::uint16_t surfaceHeight, std::uint16_t targetWidth,
        std::uint16_t targetHeight)
    {
        NativeDrawRoutingPlan plan;
        if (surfaceWidth == 0 || surfaceHeight == 0
            || targetWidth == 0 || targetHeight == 0
            || (surfaceWidth & 1U) != 0
            || !StereoDrawRoutingDetail::isInBounds(
                scissor, surfaceWidth, surfaceHeight))
            return plan;

        const NativeViewport targetViewport { 0, 0, targetWidth,
            targetHeight, true };
        if (kind != StereoDrawKind::Perspective
            && StereoDrawRoutingDetail::isExactViewport(
                viewport, 0, 0, surfaceWidth, surfaceHeight))
        {
            bool visible = true;
            const NativeScissor mappedScissor
                = StereoDrawRoutingDetail::mapEyeScissor(scissor,
                    0, surfaceWidth, surfaceHeight,
                    targetWidth, targetHeight, visible);
            if (!visible)
            {
                plan.valid = true;
                return plan;
            }
            plan.routes[0] = {
                NativeDrawTarget::LeftEye, targetViewport, mappedScissor
            };
            plan.routes[1] = {
                NativeDrawTarget::RightEye, targetViewport, mappedScissor
            };
            plan.routeCount = 2;
            plan.valid = true;
            return plan;
        }

        const std::uint16_t eyeWidth
            = static_cast<std::uint16_t>(surfaceWidth / 2U);
        if (kind != StereoDrawKind::Perspective
            && StereoDrawRoutingDetail::isExactViewport(
                viewport, 0, 0, eyeWidth, surfaceHeight))
        {
            bool visible = true;
            const NativeScissor mappedScissor
                = StereoDrawRoutingDetail::mapEyeScissor(
                    scissor, 0, eyeWidth, surfaceHeight,
                    targetWidth, targetHeight, visible);
            if (visible)
            {
                plan.routes[0] = {
                    NativeDrawTarget::LeftEye, targetViewport, mappedScissor
                };
                plan.routes[1] = {
                    NativeDrawTarget::RightEye, targetViewport, mappedScissor
                };
                plan.routeCount = 2;
            }
            plan.valid = true;
            return plan;
        }
        if (kind != StereoDrawKind::Perspective
            && StereoDrawRoutingDetail::isExactViewport(
                viewport, eyeWidth, 0, eyeWidth, surfaceHeight))
        {
            plan.valid = true;
            return plan;
        }

        NativeDrawTarget target = NativeDrawTarget::Current;
        std::uint16_t eyeX = 0;
        if (StereoDrawRoutingDetail::isExactViewport(
                viewport, 0, 0, eyeWidth, surfaceHeight))
            target = NativeDrawTarget::LeftEye;
        else if (StereoDrawRoutingDetail::isExactViewport(
                     viewport, eyeWidth, 0, eyeWidth, surfaceHeight))
        {
            target = NativeDrawTarget::RightEye;
            eyeX = eyeWidth;
        }
        else
            return plan;

        bool visible = true;
        const NativeScissor mappedScissor
            = StereoDrawRoutingDetail::mapEyeScissor(
                scissor, eyeX, eyeWidth, surfaceHeight,
                targetWidth, targetHeight, visible);
        if (visible)
        {
            plan.routes[0] = { target, targetViewport, mappedScissor };
            plan.routeCount = 1;
        }
        plan.valid = true;
        return plan;
    }

    // Retain the original frame-packed call shape for diagnostic probes and
    // source compatibility. Frame-packed and sequential targets match the
    // logical source dimensions, so this remains an exact specialization.
    constexpr NativeDrawRoutingPlan routeFramePackedDraw(
        StereoDrawKind kind, const NativeViewport& viewport,
        const NativeScissor& scissor, std::uint16_t surfaceWidth,
        std::uint16_t surfaceHeight)
    {
        return routeStereoDraw(kind, viewport, scissor,
            surfaceWidth, surfaceHeight, surfaceWidth, surfaceHeight);
    }
}
