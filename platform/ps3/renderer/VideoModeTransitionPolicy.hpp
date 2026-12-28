#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_VIDEO_MODE_TRANSITION_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_VIDEO_MODE_TRANSITION_POLICY_HPP

#include "VideoModeRestorePolicy.hpp"

#include <algorithm>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class VideoModeTransitionBufferSource : std::uint8_t
    {
        None,
        Runtime,
        Adopted,
    };

    struct VideoModeTransitionPlan
    {
        DisplayBufferCapacity runtimeBuffers {};
        VideoModeTransitionBufferSource baselineSource
            = VideoModeTransitionBufferSource::None;
        bool reuseAdoptedBuffers = false;
        bool requiresBaseline720p = false;
        bool valid = false;
    };

    enum class VideoModeHandoffStrategy : std::uint8_t
    {
        RetainAdopted,
        ConfigureThenRegisterAdopted,
        RegisterThenConfigureRuntime,
    };

    constexpr VideoModeHandoffStrategy videoModeHandoffStrategy(
        bool reusedAdoptedBuffers, bool exactConfiguration)
    {
        if (!reusedAdoptedBuffers)
        {
            return VideoModeHandoffStrategy::RegisterThenConfigureRuntime;
        }
        return exactConfiguration
            ? VideoModeHandoffStrategy::RetainAdopted
            : VideoModeHandoffStrategy::ConfigureThenRegisterAdopted;
    }

    constexpr DisplayBufferCapacity capacityFor(const VideoModeShape& mode)
    {
        if (!isValid(mode))
            return {};
        return {
            static_cast<std::uint32_t>(mode.width) * 4U,
            mode.height,
            true,
        };
    }

    constexpr DisplayBufferCapacity unionCapacity(
        const VideoModeShape& first, const VideoModeShape& second)
    {
        if (!isValid(first) || !isValid(second))
            return {};
        return {
            static_cast<std::uint32_t>(
                std::max(first.width, second.width)) * 4U,
            std::max(first.height, second.height),
            true,
        };
    }

    // A display-buffer registration may happen while the old mode is still
    // scanning out. New runtime buffers must therefore represent the incoming
    // mode as well as the target, unless the still-registered adopted pair can
    // carry the mandatory ordinary-720p bridge into frame-packed 3D.
    constexpr VideoModeTransitionPlan planVideoModeTransition(
        const VideoModeShape& original, const VideoModeShape& target,
        const DisplayBufferCapacity& adoptedBuffers)
    {
        VideoModeTransitionPlan plan;
        if (!isValid(original) || !isValid(target))
            return plan;

        const bool adoptedRepresentsOriginal
            = canRepresent(adoptedBuffers, original);
        if (adoptedRepresentsOriginal
            && canRepresent(adoptedBuffers, target))
        {
            plan.runtimeBuffers = adoptedBuffers;
            plan.reuseAdoptedBuffers = true;
        }
        else
            plan.runtimeBuffers = capacityFor(target);

        constexpr VideoModeShape Safe720p { 1280, 720, false };
        plan.requiresBaseline720p = target.framePacked
            && !original.framePacked && !(original == Safe720p);
        if (plan.requiresBaseline720p)
        {
            if (adoptedRepresentsOriginal
                && canRepresent(adoptedBuffers, Safe720p))
            {
                plan.baselineSource
                    = VideoModeTransitionBufferSource::Adopted;
            }
            else
            {
                if (!canRepresent(plan.runtimeBuffers, original))
                {
                    plan.runtimeBuffers
                        = unionCapacity(original, target);
                }
                if (!canRepresent(plan.runtimeBuffers, original)
                    || !canRepresent(plan.runtimeBuffers, Safe720p))
                    return {};
                plan.baselineSource
                    = VideoModeTransitionBufferSource::Runtime;
            }
        }
        else if (!plan.reuseAdoptedBuffers
            && !canRepresent(plan.runtimeBuffers, original))
        {
            plan.runtimeBuffers = unionCapacity(original, target);
        }

        plan.valid = canRepresent(plan.runtimeBuffers, target)
            && (plan.reuseAdoptedBuffers
                || canRepresent(plan.runtimeBuffers, original)
                || plan.baselineSource
                    == VideoModeTransitionBufferSource::Adopted);
        return plan;
    }
}

#endif
