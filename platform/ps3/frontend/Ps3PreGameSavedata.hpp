#ifndef OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_PRE_GAME_SAVEDATA_HPP
#define OPENMW_PS3_PLATFORM_PS3_FRONTEND_PS3_PRE_GAME_SAVEDATA_HPP

#include "../input/PreGameInput.hpp"

#include <cstdint>

namespace OpenMWPS3::Frontend
{
    enum class Ps3SavedataStatus : std::uint8_t
    {
        Ready = 0,
        NotFound,
        Corrupt,
        Busy,
        MemoryFailure,
        NativeFailure,
    };

    struct Ps3SavedataResult
    {
        Ps3SavedataStatus status = Ps3SavedataStatus::NativeFailure;
        Input::PreGameSelectionRecord record {};
        std::int32_t nativeResult = 0;
        std::uint32_t transferredBytes = 0;
    };

    class Ps3PreGameSavedata
    {
    public:
        Ps3SavedataResult load();
        Ps3SavedataResult save(
            const Input::PreGameSelectionRecord& record);
    };
}

#endif
