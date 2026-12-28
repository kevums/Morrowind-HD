#include "DirectRecordAdapter.hpp"

namespace OpenMWPS3::Renderer
{
    bool DirectRecordAdapter::replay(
        const DirectRecord* records, std::size_t count, CommandSink& sink, ReplayStats& stats) const
    {
        sink.reset();
        stats = {};
        stats.inputItems = static_cast<std::uint32_t>(count);
        for (std::size_t index = 0; index < count; ++index)
        {
            if (records[index].mode == 0)
                return false;
            if (records[index].count == 0)
                continue;
            sink.submit(records[index]);
        }
        stats.draws = sink.draws();
        stats.commandHash = sink.hash();
        stats.passed = true;
        return true;
    }
}
