#pragma once

#include "FrontendReplayTypes.hpp"

#include <cstddef>

namespace OpenMWPS3::Renderer
{
    class DirectRecordAdapter
    {
    public:
        [[nodiscard]] bool replay(
            const DirectRecord* records, std::size_t count, CommandSink& sink, ReplayStats& stats) const;
    };
}
