#ifndef OPENMW_PS3_PLATFORM_PS3_RENDERER_VIDEO_MODE_RESTORE_POLICY_HPP
#define OPENMW_PS3_PLATFORM_PS3_RENDERER_VIDEO_MODE_RESTORE_POLICY_HPP

#include <cstdint>

namespace OpenMWPS3::Renderer
{
    enum class VideoModeRestoreTarget : std::uint8_t
    {
        None,
        Original,
        Safe720p,
    };

    struct VideoModeShape
    {
        std::uint16_t width = 0;
        std::uint16_t height = 0;
        bool framePacked = false;

        constexpr bool operator==(const VideoModeShape&) const = default;
    };

    struct DisplayBufferCapacity
    {
        std::uint32_t pitch = 0;
        std::uint16_t height = 0;
        bool ready = false;
    };

    struct VideoModeRestorePlan
    {
        VideoModeRestoreTarget target = VideoModeRestoreTarget::None;
        VideoModeShape shape {};
        bool requiresAction = false;
        bool valid = false;
    };

    constexpr bool isValid(const VideoModeShape& mode)
    {
        return mode.width != 0 && mode.height != 0;
    }

    constexpr bool canRepresent(const DisplayBufferCapacity& capacity,
        const VideoModeShape& mode)
    {
        return capacity.ready && isValid(mode)
            && capacity.pitch
                >= static_cast<std::uint32_t>(mode.width) * 4U
            && capacity.height >= mode.height;
    }

    // Restore the exact incoming mode whenever the currently live buffer set
    // can represent it. If it cannot and the device is still in frame-packed
    // 3D, ordinary 720p is the mandatory safe exit because the 1280x1470
    // buffers can always represent 1280x720. An already-ordinary mode may be
    // retained when a larger incoming mode cannot fit the replacement buffers.
    constexpr VideoModeRestorePlan planVideoModeRestore(bool modeChanged,
        const VideoModeShape& original, const VideoModeShape& current,
        const DisplayBufferCapacity& buffers)
    {
        VideoModeRestorePlan plan;
        if (!isValid(original) || !isValid(current))
            return plan;
        if (!modeChanged)
        {
            plan.shape = current;
            plan.valid = true;
            return plan;
        }
        if (canRepresent(buffers, original))
        {
            plan.target = VideoModeRestoreTarget::Original;
            plan.shape = original;
            plan.requiresAction = true;
            plan.valid = true;
            return plan;
        }
        if (!current.framePacked)
        {
            plan.shape = current;
            plan.valid = true;
            return plan;
        }

        constexpr VideoModeShape Safe720p { 1280, 720, false };
        if (!canRepresent(buffers, Safe720p))
            return plan;
        plan.target = VideoModeRestoreTarget::Safe720p;
        plan.shape = Safe720p;
        plan.requiresAction = true;
        plan.valid = true;
        return plan;
    }
}

#endif
