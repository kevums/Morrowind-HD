#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_PS3_MOVE_HARDWARE_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_PS3_MOVE_HARDWARE_HPP

#include "MoveTracking.hpp"
#include "MovePacketState.hpp"

#include <io/camera.h>
#include <io/move.h>
#include <io/pad.h>
#include <spurs/types.h>
#include <sys/memory.h>

#include <cstdint>

namespace OpenMWPS3::Input
{
    struct Ps3MoveDiagnostics
    {
        const char* lastStage = "cold";
        std::int32_t lastNativeResult = 0;
        std::uint32_t cameraFrames = 0;
        std::uint32_t gemUpdates = 0;
        std::uint32_t readySamples = 0;
        std::uint32_t opticalSamples = 0;
        std::uint32_t navigationPadSamples = 0;
        std::uint32_t externalPortSamples = 0;
    };

    class Ps3MoveHardware final : public IMoveHardware
    {
    public:
        explicit Ps3MoveHardware(Spurs* sharedSpurs = nullptr);
        ~Ps3MoveHardware() override;

        HardwareResult open(std::uint8_t maximumMoves) override;
        HardwareResult readFrame(HardwareTrackingFrame& frame) override;
        HardwareResult requestCalibration(std::uint8_t move) override;
        HardwareResult requestTrackingHues() override;
        void close() override;

        const Ps3MoveDiagnostics& diagnostics() const noexcept
        {
            return mDiagnostics;
        }

    private:
        cameraInfoEx mCameraInfo {};
        cameraReadInfo mCameraRead {};
        alignas(SPURS_ALIGN) Spurs mOwnedSpurs {};
        Spurs* mSharedSpurs = nullptr;
        Spurs* mActiveSpurs = nullptr;
        sys_mem_container_t mContainer = 0;
        void* mGemMemory = nullptr;
        Ps3MoveDiagnostics mDiagnostics {};
        std::uint8_t mMaximumMoves = 0;
        NavigationPacketState mNavigationPacket;
        std::array<MoveTriggerState, 2> mTriggerStates;
        bool mCameraModuleOwned = false;
        bool mGemModuleOwned = false;
        bool mContainerCreated = false;
        bool mCameraInitialized = false;
        bool mCameraOpened = false;
        bool mCameraStarted = false;
        bool mGemInitialized = false;
        bool mOwnedSpursInitialized = false;
        bool mPadUsable = false;
        bool mPadOwned = false;

        HardwareResult fail(const char* stage, std::int32_t result,
            HardwareResult mapped);
    };
}

#endif
