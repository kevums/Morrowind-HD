#pragma once

#include "FrontendReplayTypes.hpp"

#include <array>
#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    class GlRsxMembrane
    {
    public:
        static constexpr std::size_t TextureSlots = 32;
        static constexpr std::size_t MaterialStateCapacity = 192;
        static constexpr std::size_t GeometryStateCapacity = 16;

        void reset();
        [[nodiscard]] bool replay(
            const CompatibilityEvent* events, std::size_t count, CommandSink& sink, ReplayStats& stats);

    private:
        struct StateEntry
        {
            std::uint64_t key = 0;
            std::uint64_t value = 0;
        };

        template <std::size_t Capacity>
        struct StateTable
        {
            std::array<StateEntry, Capacity> entries {};
            std::size_t size = 0;

            void clear() { size = 0; }
            bool assign(std::uint64_t key, std::uint64_t value, bool& redundant);
        };

        std::uint64_t materialKey() const;
        std::uint64_t meshKey() const;

        std::uint64_t mPassKey = 0;
        std::uint64_t mProgramKey = 0;
        std::uint64_t mArrayBuffer = 0;
        std::uint64_t mElementBuffer = 0;
        std::array<std::uint64_t, TextureSlots> mTextures {};
        std::uint32_t mTextureMask = 0;
        StateTable<MaterialStateCapacity> mMaterialStates;
        StateTable<GeometryStateCapacity> mGeometryStates;
    };
}
