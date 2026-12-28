#include "FrontendReplayTypes.hpp"

namespace OpenMWPS3::Renderer
{
    void mixU64(std::uint64_t& hash, std::uint64_t value)
    {
        for (std::uint32_t byte = 0; byte < 8; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= FnvPrime;
        }
    }

    void CommandSink::reset()
    {
        mHash = FnvOffset;
        mDraws = 0;
    }

    void CommandSink::submit(const DirectRecord& record)
    {
        mixU64(mHash, record.passKey);
        mixU64(mHash, record.programKey);
        mixU64(mHash, record.materialKey);
        mixU64(mHash, record.meshKey);
        mixU64(mHash, record.mode);
        mixU64(mHash, record.count);
        mixU64(mHash, record.indexed ? 1U : 0U);
        ++mDraws;
    }
}
