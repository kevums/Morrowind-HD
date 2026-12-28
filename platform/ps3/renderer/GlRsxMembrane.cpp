#include "GlRsxMembrane.hpp"

namespace OpenMWPS3::Renderer
{
    template <std::size_t Capacity>
    bool GlRsxMembrane::StateTable<Capacity>::assign(
        std::uint64_t key, std::uint64_t value, bool& redundant)
    {
        std::size_t position = 0;
        while (position < size && entries[position].key < key)
            ++position;
        if (position < size && entries[position].key == key)
        {
            redundant = entries[position].value == value;
            entries[position].value = value;
            return true;
        }
        if (size == Capacity)
            return false;
        for (std::size_t index = size; index > position; --index)
            entries[index] = entries[index - 1];
        entries[position] = { key, value };
        ++size;
        redundant = false;
        return true;
    }

    void GlRsxMembrane::reset()
    {
        mPassKey = 0;
        mProgramKey = 0;
        mArrayBuffer = 0;
        mElementBuffer = 0;
        mTextures.fill(0);
        mTextureMask = 0;
        mMaterialStates.clear();
        mGeometryStates.clear();
    }

    std::uint64_t GlRsxMembrane::materialKey() const
    {
        std::uint64_t hash = FnvOffset;
        mixU64(hash, mProgramKey);
        for (std::uint32_t slot = 0; slot < TextureSlots; ++slot)
        {
            if ((mTextureMask & (1U << slot)) == 0)
                continue;
            mixU64(hash, slot);
            mixU64(hash, mTextures[slot]);
        }
        for (std::size_t index = 0; index < mMaterialStates.size; ++index)
        {
            mixU64(hash, mMaterialStates.entries[index].key);
            mixU64(hash, mMaterialStates.entries[index].value);
        }
        return hash;
    }

    std::uint64_t GlRsxMembrane::meshKey() const
    {
        std::uint64_t hash = FnvOffset;
        mixU64(hash, mArrayBuffer);
        mixU64(hash, mElementBuffer);
        for (std::size_t index = 0; index < mGeometryStates.size; ++index)
        {
            mixU64(hash, mGeometryStates.entries[index].key);
            mixU64(hash, mGeometryStates.entries[index].value);
        }
        return hash;
    }

    bool GlRsxMembrane::replay(
        const CompatibilityEvent* events, std::size_t count, CommandSink& sink, ReplayStats& stats)
    {
        reset();
        sink.reset();
        stats = {};
        stats.inputItems = static_cast<std::uint32_t>(count);
        for (std::size_t index = 0; index < count; ++index)
        {
            const CompatibilityEvent& event = events[index];
            bool redundant = false;
            switch (event.opcode)
            {
                case CompatibilityOpcode::SetPass:
                    redundant = mPassKey == event.key;
                    mPassKey = event.key;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::SetProgram:
                    redundant = mProgramKey == event.key;
                    mProgramKey = event.key;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::BindArrayBuffer:
                    redundant = mArrayBuffer == event.key;
                    mArrayBuffer = event.key;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::BindElementBuffer:
                    redundant = mElementBuffer == event.key;
                    mElementBuffer = event.key;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::BindTexture:
                    if (event.slot >= TextureSlots)
                        return false;
                    redundant = (mTextureMask & (1U << event.slot)) != 0
                        && mTextures[event.slot] == event.key;
                    mTextures[event.slot] = event.key;
                    mTextureMask |= 1U << event.slot;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::SetMaterialState:
                    if (!mMaterialStates.assign(event.key, event.value, redundant))
                        return false;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::SetGeometryState:
                    if (!mGeometryStates.assign(event.key, event.value, redundant))
                        return false;
                    ++stats.stateAssignments;
                    break;
                case CompatibilityOpcode::Draw:
                {
                    if (event.mode == 0)
                        return false;
                    if (event.count == 0)
                        break;
                    const DirectRecord record {
                        mPassKey,
                        mProgramKey,
                        materialKey(),
                        meshKey(),
                        event.mode,
                        event.count,
                        event.indexed,
                    };
                    sink.submit(record);
                    break;
                }
                default:
                    return false;
            }
            if (redundant)
                ++stats.redundantAssignments;
        }
        stats.draws = sink.draws();
        stats.commandHash = sink.hash();
        stats.passed = true;
        return true;
    }
}
