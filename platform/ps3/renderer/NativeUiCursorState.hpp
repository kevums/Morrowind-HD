#pragma once

#include <cstdint>

namespace OpenMWPS3::Renderer
{
    struct NativeUiCursorState
    {
        bool visible = true;
        bool active = true;
        std::uint32_t generation = 1;
    };

    inline NativeUiCursorState& nativeUiCursorStorage()
    {
        static NativeUiCursorState state;
        return state;
    }

    inline void publishNativeUiCursorState(bool visible, bool active)
    {
        NativeUiCursorState& state = nativeUiCursorStorage();
        if (state.visible == visible && state.active == active)
            return;
        state.visible = visible;
        state.active = active;
        if (++state.generation == 0)
            ++state.generation;
    }

    inline NativeUiCursorState nativeUiCursorState()
    {
        return nativeUiCursorStorage();
    }
}
