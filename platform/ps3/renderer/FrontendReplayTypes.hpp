#pragma once

#include <cstddef>
#include <cstdint>

namespace OpenMWPS3::Renderer
{
    constexpr std::uint64_t FnvOffset = 14695981039346656037ULL;
    constexpr std::uint64_t FnvPrime = 1099511628211ULL;

    enum class CompatibilityOpcode : std::uint8_t
    {
        SetPass = 1,
        SetProgram = 2,
        BindArrayBuffer = 3,
        BindElementBuffer = 4,
        BindTexture = 5,
        SetMaterialState = 6,
        SetGeometryState = 7,
        Draw = 8,
    };

    struct CompatibilityEvent
    {
        CompatibilityOpcode opcode {};
        std::uint8_t slot = 0;
        bool indexed = false;
        std::uint32_t count = 0;
        std::uint32_t mode = 0;
        std::uint64_t key = 0;
        std::uint64_t value = 0;
    };

    struct DirectRecord
    {
        std::uint64_t passKey = 0;
        std::uint64_t programKey = 0;
        std::uint64_t materialKey = 0;
        std::uint64_t meshKey = 0;
        std::uint32_t mode = 0;
        std::uint32_t count = 0;
        bool indexed = false;
    };

    struct WorkloadFixture
    {
        const char* name = nullptr;
        const CompatibilityEvent* compatibilityEvents = nullptr;
        std::size_t compatibilityEventCount = 0;
        const DirectRecord* directRecords = nullptr;
        std::size_t directRecordCount = 0;
        std::uint64_t expectedCommandHash = 0;
        std::uint32_t targetDraws = 0;
        std::uint32_t sourceFrameIndex = 0;
        std::uint32_t mappedDraws = 0;
        std::uint32_t submittedDraws = 0;
        std::uint32_t noOpDraws = 0;
    };

    struct ReplayStats
    {
        bool passed = false;
        std::uint32_t inputItems = 0;
        std::uint32_t draws = 0;
        std::uint32_t stateAssignments = 0;
        std::uint32_t redundantAssignments = 0;
        std::uint64_t commandHash = FnvOffset;
    };

    class CommandSink
    {
    public:
        void reset();
        void submit(const DirectRecord& record);
        [[nodiscard]] std::uint32_t draws() const { return mDraws; }
        [[nodiscard]] std::uint64_t hash() const { return mHash; }

    private:
        std::uint64_t mHash = FnvOffset;
        std::uint32_t mDraws = 0;
    };

    void mixU64(std::uint64_t& hash, std::uint64_t value);
}
