#pragma once

#include <MyGUI_VertexData.h>
#include <algorithm>
#include <cmath>
#include <span>

namespace OpenMWPS3::OSG
{
    // ui_textured.vcg passes position.xyz directly to clip space with w=1.
    // Reject only batches wholly outside one x/y clip plane. A crossing
    // triangle, a boundary contact or nonfinite data still reaches the GPU.
    inline bool uiBatchOutsideClip(std::span<const MyGUI::Vertex> vertices) noexcept
    {
        if (vertices.empty())
            return false;
        float left = vertices.front().x, right = left;
        float bottom = vertices.front().y, top = bottom;
        for (const auto& vertex : vertices)
        {
            if (!std::isfinite(vertex.x) || !std::isfinite(vertex.y))
                return false;
            left = std::min(left, vertex.x);
            right = std::max(right, vertex.x);
            bottom = std::min(bottom, vertex.y);
            top = std::max(top, vertex.y);
        }
        return right < -1.f || left > 1.f || top < -1.f || bottom > 1.f;
    }
}
