#include "Ps3MoveHardware.hpp"
#include "MoveGyroInput.hpp"
#include "GyroTrackingPreference.hpp"

#include <sysmodule/sysmodule.h>
#include <spurs/spurs.h>
#include <sys/spu.h>
#include <sys/thread.h>
#include <sys/systime.h>

#include <algorithm>
#include <cstdlib>
#include <malloc.h>

namespace OpenMWPS3::Input
{
    namespace
    {
        // The profile setup/runtime clock grants exclusive access to GEM.
        std::array<MoveGyroState, 2> sSensors {};
        InputProfile sLookProfile = InputProfile::DualShock3;
        std::uint32_t sLookGeneration = 0;
        std::uint64_t sConsumedArrival = 0;
        int sLookWand = -1;
        bool sReadLookSensors = false;

        bool moduleLoadSucceeded(std::int32_t result)
        {
            return result == SYSMODULE_OK
                || static_cast<std::uint32_t>(result)
                    == static_cast<std::uint32_t>(SYSMODULE_ERR_DUPLICATE);
        }

        struct VectorLanes
        {
            float value[4];
        };

        VectorLanes lanes(vec_float4 value)
        {
            union
            {
                vec_float4 vector;
                VectorLanes lanes;
            } converted { value };
            return converted.lanes;
        }

        Vec3 vector3(vec_float4 value, float scale = 1.0F)
        {
            const VectorLanes source = lanes(value);
            return { source.value[0] * scale, source.value[1] * scale,
                source.value[2] * scale };
        }

        struct RatePacket
        {
            Vec3 rate;
            std::uint64_t time;
            std::int32_t counter;
            bool recenter;
        };

        RatePacket ratePacket(const gemInertialState& packet)
        {
            const auto rate = vector3(packet.gyro);
            const auto bias = vector3(packet.gyro_bias);
            return {{rate.x - bias.x, rate.y - bias.y, rate.z - bias.z},
                static_cast<std::uint64_t>(packet.time), packet.counter,
                buttonSet(packet.pad.buttons, MoveButton::Select)};
        }

        bool observeSensor(std::uint8_t wand, const gemInertialState& latest, std::uint64_t now)
        {
            auto& sensor = sSensors[wand];
            const RatePacket current = ratePacket(latest);
            // At low rendering rates GEM can hold many packets between two updates.
            // Read their real angular history, bounded in both work and elapsed time.
            if (!sensor.arrival || current.time <= sensor.packetTime
                || current.time - sensor.packetTime <= 40000)
                return sensor.observe(current.rate, current.time, current.counter, now, current.recenter);
            std::array<RatePacket, 24> history;
            std::size_t count = 0;
            std::uint64_t before = current.time;
            while (count < history.size() && before > sensor.packetTime + 1)
            {
                gemInertialState packet {};
                if (gemGetInertialState(wand, GEM_INERTIAL_PREVIOUS, before - 1, &packet) != 0)
                    break;
                const auto sample = ratePacket(packet);
                if (sample.time <= sensor.packetTime || sample.time >= before
                    || current.time - sample.time > 200000 || current.time - sample.time >= now)
                    break;
                history[count++] = sample;
                before = sample.time;
            }
            Vec3 travel {};
            float total = 0;
            auto apply = [&](const RatePacket& p) {
                const auto arrival = now - (current.time - p.time);
                if (arrival <= sensor.arrival
                    || !sensor.observe(p.rate, p.time, p.counter, arrival, p.recenter))
                    return;
                if (p.recenter)
                {
                    total = 0;
                    travel = {};
                }
                total += sensor.seconds;
                travel.x += sensor.rates.x * sensor.seconds;
                travel.y += sensor.rates.y * sensor.seconds;
                travel.z += sensor.rates.z * sensor.seconds;
            };
            while (count) apply(history[--count]);
            apply(current);
            if (total > 0)
                sensor.rates = {travel.x / total, travel.y / total, travel.z / total};
            sensor.seconds = total;
            return true;
        }

        Quaternion quaternion(vec_float4 value)
        {
            const VectorLanes source = lanes(value);
            return { source.value[0], source.value[1], source.value[2],
                source.value[3] };
        }

        float normalizedAnalog(std::uint16_t value, bool invert)
        {
            const float clamped
                = static_cast<float>(std::min<std::uint16_t>(value, 255));
            const float normalized = std::clamp((clamped - 128.0F) / 127.0F,
                -1.0F, 1.0F);
            return invert ? -normalized : normalized;
        }

        std::uint16_t navigationButtons(const gemExtPortData& source)
        {
            std::uint16_t result = 0;
            const auto set = [&result](NavigationButton button, bool pressed) {
                if (pressed)
                    result |= static_cast<std::uint16_t>(button);
            };
            set(NavigationButton::Cross, source.BTN_CROSS != 0);
            set(NavigationButton::Circle, source.BTN_CIRCLE != 0);
            set(NavigationButton::L1, source.BTN_L1 != 0);
            set(NavigationButton::L2, source.BTN_L2 != 0);
            set(NavigationButton::L3, source.BTN_L3 != 0);
            set(NavigationButton::Start, source.BTN_START != 0);
            set(NavigationButton::Select, source.BTN_SELECT != 0);
            set(NavigationButton::DpadLeft, source.BTN_LEFT != 0);
            set(NavigationButton::DpadRight, source.BTN_RIGHT != 0);
            return result;
        }

        std::uint16_t navigationButtons(const padData& source)
        {
            std::uint16_t result = 0;
            const auto set = [&result](NavigationButton button, bool pressed) {
                if (pressed)
                    result |= static_cast<std::uint16_t>(button);
            };
            set(NavigationButton::Cross, source.BTN_CROSS != 0);
            set(NavigationButton::Circle, source.BTN_CIRCLE != 0);
            set(NavigationButton::L1, source.BTN_L1 != 0);
            set(NavigationButton::L2, source.BTN_L2 != 0);
            set(NavigationButton::L3, source.BTN_L3 != 0);
            set(NavigationButton::Start, source.BTN_START != 0);
            set(NavigationButton::Select, source.BTN_SELECT != 0);
            set(NavigationButton::DpadLeft, source.BTN_LEFT != 0);
            set(NavigationButton::DpadRight, source.BTN_RIGHT != 0);
            return result;
        }

        HardwareMoveStatus moveStatus(std::int32_t result)
        {
            switch (result)
            {
                case 0:
                    return HardwareMoveStatus::Ready;
                case 1:
                    return HardwareMoveStatus::Disconnected;
                case 2:
                    return HardwareMoveStatus::CalibrationRequired;
                case 3:
                case 4:
                    return HardwareMoveStatus::Calibrating;
                case 5:
                    return HardwareMoveStatus::HueRequired;
                case 6:
                case 7:
                    return HardwareMoveStatus::NoVideo;
                default:
                    return HardwareMoveStatus::Disconnected;
            }
        }
    }

    void setMoveGyroLookProfile(InputProfile profile, std::uint32_t generation) noexcept
    {
        if (sLookProfile != profile || sLookGeneration != generation)
        {
            sLookProfile = profile;
            sLookGeneration = generation;
            sLookWand = -1;
            sConsumedArrival = 0;
            sReadLookSensors = false;
        }
    }

    void centerMoveGyroWands() noexcept
    {
        for (auto& sensor : sSensors)
        {
            sensor.orientation = {};
            sensor.seconds = 0;
        }
        sLookWand = -1;
    }

    bool readMoveGyroLook(float (&rates)[3], float& seconds, bool allow) noexcept
    {
        rates[0] = rates[1] = rates[2] = seconds = 0;
        sReadLookSensors = allow && sLookProfile != InputProfile::DualShock3;
        if (sLookProfile == InputProfile::DualShock3)
            return false;
        const auto now = static_cast<std::uint64_t>(sysGetSystemTime());
        const int wand = sLookProfile == InputProfile::DualMove && sSensors[1].fresh(now) ? 1 : 0;
        const auto& sensor = sSensors[wand];
        if (!allow || !sensor.fresh(now))
        {
            sLookWand = -1;
            return true;
        }
        if (sLookWand == wand && sensor.arrival != sConsumedArrival)
        {
            rates[0] = sensor.rates.x;
            rates[1] = sensor.rates.y;
            rates[2] = sensor.rates.z;
            seconds = sensor.seconds;
        }
        sConsumedArrival = sensor.arrival;
        sLookWand = wand;
        return true;
    }

    Ps3MoveHardware::Ps3MoveHardware(Spurs* sharedSpurs)
        : mSharedSpurs(sharedSpurs)
    {
    }

    Ps3MoveHardware::~Ps3MoveHardware()
    {
        close();
    }

    HardwareResult Ps3MoveHardware::fail(const char* stage, std::int32_t result,
        HardwareResult mapped)
    {
        mDiagnostics.lastStage = stage;
        mDiagnostics.lastNativeResult = result;
        return mapped;
    }

    HardwareResult Ps3MoveHardware::open(std::uint8_t maximumMoves)
    {
        close();
        mDiagnostics = {};
        if (maximumMoves == 0 || maximumMoves > 2)
            return fail("validate_maximum_moves", maximumMoves,
                HardwareResult::InvalidRequest);
        mMaximumMoves = maximumMoves;

        std::int32_t result = 0;
        result = ioPadInit(MAX_PORT_NUM);
        if (result == PAD_OK)
        {
            mPadUsable = true;
            mPadOwned = true;
        }
        else if (static_cast<std::uint32_t>(result)
            == static_cast<std::uint32_t>(PAD_ERROR_ALREADY_INITIALIZED))
            mPadUsable = true;

        const bool inertial = gyroOnlyTrackingEnabled();
        if (!inertial)
        {
            result = sysModuleLoad(SYSMODULE_CAMERA);
            if (!moduleLoadSucceeded(result))
                return fail("load_camera_module", result,
                    HardwareResult::ModuleLoadFailed);
            mCameraModuleOwned = result == SYSMODULE_OK;
        }

        result = sysModuleLoad(SYSMODULE_GEM);
        if (!moduleLoadSucceeded(result))
            return fail("load_gem_module", result,
                HardwareResult::ModuleLoadFailed);
        mGemModuleOwned = result == SYSMODULE_OK;

        if (!inertial)
        {
            result = sysMemContainerCreate(&mContainer, 0x200000);
            if (result != 0)
                return fail("create_camera_container", result,
                    HardwareResult::MemoryFailed);
            mContainerCreated = true;

            result = cameraInit();
            if (result != 0)
                return fail("camera_init", result, HardwareResult::CameraFailed);
            mCameraInitialized = true;

            cameraType type = CAM_TYPE_UNKNOWN;
            result = cameraGetType(0, &type);
            if (result != 0 || type != CAM_TYPE_PLAYSTATION_EYE)
                return fail("camera_get_type", result != 0 ? result : type,
                    HardwareResult::CameraUnavailable);

            mCameraInfo = {};
            mCameraInfo.format = CAM_FORM_RAW8;
            mCameraInfo.resolution = CAM_RESO_VGA;
            mCameraInfo.framerate = 60;
            mCameraInfo.info_ver = 0x0101;
            mCameraInfo.container = mContainer;
            result = cameraOpenEx(0, &mCameraInfo);
            if (result != 0)
            {
                const HardwareResult mapped
                    = static_cast<std::uint32_t>(result)
                        == static_cast<std::uint32_t>(CAMERA_ERRO_NO_DEVICE_FOUND)
                    ? HardwareResult::CameraUnavailable
                    : HardwareResult::CameraFailed;
                return fail("camera_open", result, mapped);
            }
            mCameraOpened = true;
            mCameraRead = {};
            mCameraRead.version = 0x0100;
            mCameraRead.buffer = mCameraInfo.buffer;
        }

        const std::int32_t gemBytes = gemGetMemorySize(maximumMoves);
        if (gemBytes <= 0)
            return fail("gem_memory_size", gemBytes, HardwareResult::GemFailed);
        mGemMemory = memalign(128, static_cast<std::size_t>(gemBytes));
        if (mGemMemory == nullptr)
            return fail("gem_memory_allocate", gemBytes,
                HardwareResult::MemoryFailed);

        if (mSharedSpurs != nullptr)
            mActiveSpurs = mSharedSpurs;
        else
        {
            result = sysSpuInitialize(6, 0);
            if (result != 0)
                return fail("spu_initialize", result,
                    HardwareResult::GemFailed);
            sys_ppu_thread_t thread = 0;
            std::int32_t threadPriority = 0;
            result = sysThreadGetId(&thread);
            if (result == 0)
                result = sysThreadGetPriority(thread, &threadPriority);
            if (result != 0)
                return fail("ppu_thread_priority", result,
                    HardwareResult::GemFailed);
            SpursAttribute spursAttribute {};
            result = spursAttributeInitialize(&spursAttribute, 5, 250,
                threadPriority > 0 ? threadPriority - 1 : threadPriority, true);
            if (result != 0)
                return fail("spurs_attribute", result,
                    HardwareResult::GemFailed);
            result = spursAttributeSetNamePrefix(&spursAttribute,
                "openmw-gem", 10);
            if (result != 0)
                return fail("spurs_name", result, HardwareResult::GemFailed);
            result = spursInitializeWithAttribute(&mOwnedSpurs,
                &spursAttribute);
            if (result != 0)
                return fail("spurs_initialize", result,
                    HardwareResult::GemFailed);
            mOwnedSpursInitialized = true;
            mActiveSpurs = &mOwnedSpurs;
        }

        gemAttribute attribute {};
        attribute.version = MOVE_VERSION;
        attribute.max = maximumMoves;
        attribute.memory = mGemMemory;
        attribute.spurs = mActiveSpurs;
        for (std::uint8_t& priority : attribute.spu_priorities)
            priority = 1;
        result = gemInit(&attribute);
        if (result != 0)
            return fail("gem_init", result, HardwareResult::GemFailed);
        mGemInitialized = true;

        if (inertial)
        {
            mDiagnostics.lastStage = "inertial_running";
            return HardwareResult::Ok;
        }
        result = gemPrepareCamera(128, 0.5F);
        if (result != 0)
            return fail("gem_prepare_camera", result, HardwareResult::GemFailed);
        result = cameraStart(0);
        if (result != 0)
            return fail("camera_start", result, HardwareResult::CameraFailed);
        mCameraStarted = true;
        mDiagnostics.lastStage = "running";
        mDiagnostics.lastNativeResult = 0;
        return HardwareResult::Ok;
    }

    HardwareResult Ps3MoveHardware::readFrame(HardwareTrackingFrame& frame)
    {
        frame = {};
        if (!mGemInitialized)
            return fail("read_before_open", -1, HardwareResult::InvalidRequest);
        const auto now = static_cast<std::uint64_t>(sysGetSystemTime());
        gemInfo devices {};
        const bool pollSensors = !mCameraStarted || sReadLookSensors;
        const auto infoResult = pollSensors ? gemGetInfo(&devices) : 0;
        bool sensorChange = false;
        for (std::uint8_t i = 0; pollSensors && i < mMaximumMoves; ++i)
        {
            auto& sensor = sSensors[i];
            gemInertialState packet {};
            if (infoResult || devices.status[i] != 1
                || gemGetInertialState(i, GEM_INERTIAL_LATEST, 0, &packet) != 0)
            {
                sensorChange |= sensor.arrival != 0;
                sensor = {};
                if (!mCameraStarted) mTriggerStates[i].reset();
                continue;
            }
            sensorChange |= observeSensor(i, packet, now);
            if (mCameraStarted || !sensor.fresh(now)) continue;
            auto& wand = frame.moves[i];
            wand.status = HardwareMoveStatus::Ready;
            wand.moveButtons = packet.pad.buttons;
            const auto trigger = static_cast<std::uint16_t>(MoveButton::Trigger);
            if (mTriggerStates[i].update(true, (wand.moveButtons & trigger) != 0, packet.pad.ANA_T))
                wand.moveButtons |= trigger;
            else
                wand.moveButtons &= ~trigger;
            wand.pose.orientation = sensor.orientation;
            wand.pose.angularVelocityRadiansPerSecond = sensor.rates;
            wand.pose.trackingStatus = GyroAnchored;
            wand.pose.sampleTimestampUs = sensor.arrival;
            wand.pose.confidence = 1.0F;
            wand.pose.buttons = wand.moveButtons;
            if (packet.ext.isconnected)
                wand.navigation = {true, NavTransport::GemExternalPortAccessoryFallback,
                    normalizedAnalog(packet.ext.ANA_L_H, false), normalizedAnalog(packet.ext.ANA_L_V, true),
                    navigationButtons(packet.ext)};
        }
        if (!mCameraStarted)
        {
            if (!sensorChange) return HardwareResult::NoFrame;
            frame.timestampUs = now;
        }
        else
        {
            const std::int32_t cameraResult = cameraReadEx(0, &mCameraRead);
            // A timed-out Eye read supplies no new pose. Keep the tracking session
            // open and let its normal freshness checks expire the previous pose.
            if (static_cast<std::uint32_t>(cameraResult)
                == static_cast<std::uint32_t>(CAMERA_ERRO_TIMEOUT))
                return HardwareResult::NoFrame;
            if (cameraResult != 0)
                return fail("camera_read", cameraResult, HardwareResult::CameraFailed);
            if (mCameraRead.readcount == 0)
                return HardwareResult::NoFrame;
            ++mDiagnostics.cameraFrames;
            frame.timestampUs = static_cast<std::uint64_t>(mCameraRead.timestamp);
            frame.eyeConnected = true;

            const void* cameraBuffer
                = reinterpret_cast<const void*>(static_cast<std::uintptr_t>(
                    mCameraRead.buffer));
            std::int32_t result
                = gemUpdateStart(cameraBuffer, mCameraRead.timestamp);
            if (result != 0)
                return fail("gem_update_start", result, HardwareResult::GemFailed);
            result = gemUpdateFinish();
            if (result != 0)
                return fail("gem_update_finish", result, HardwareResult::GemFailed);
            ++mDiagnostics.gemUpdates;

            for (std::uint8_t index = 0; index < mMaximumMoves; ++index)
            {
                gemState state {};
                const std::int32_t stateResult
                    = gemGetState(index, STATE_LATEST_IMAGE_TIME, 0, &state);
                HardwareMoveSample& destination = frame.moves[index];
                destination.status = moveStatus(stateResult);
                if (stateResult < 0 || stateResult > 7)
                    return fail("gem_get_state", stateResult,
                        HardwareResult::GemFailed);
                destination.moveButtons = state.paddata.buttons;
                const bool trigger = mTriggerStates[index].update(
                    destination.status != HardwareMoveStatus::Disconnected,
                    buttonSet(destination.moveButtons, MoveButton::Trigger), state.paddata.ANA_T);
                const auto triggerMask = static_cast<std::uint16_t>(MoveButton::Trigger);
                destination.moveButtons = trigger
                    ? destination.moveButtons | triggerMask
                    : destination.moveButtons & ~triggerMask;
                destination.pose.buttons = destination.moveButtons;
                destination.pose.sampleTimestampUs
                    = static_cast<std::uint64_t>(state.time);
                destination.pose.positionMetres = vector3(state.pos, 0.001F);
                destination.pose.linearVelocityMetresPerSecond
                    = vector3(state.vel, 0.001F);
                destination.pose.orientation = quaternion(state.quat);
                destination.pose.angularVelocityRadiansPerSecond
                    = vector3(state.angvel);

                if (destination.status == HardwareMoveStatus::Ready)
                {
                    ++mDiagnostics.readySamples;
                    const bool positionTracked
                        = (state.tracking & GEM_TRACKING_POSITION_TRACKED) != 0;
                    const bool visible
                        = (state.tracking & GEM_TRACKING_VISIBLE) != 0;
                    if (positionTracked && visible)
                    {
                        destination.pose.trackingStatus
                            = TrackingStatus::OpticalTracked;
                        destination.pose.confidence = 1.0F;
                        ++mDiagnostics.opticalSamples;
                    }
                    else if (positionTracked)
                    {
                        destination.pose.trackingStatus
                            = TrackingStatus::OpticalPredicted;
                        destination.pose.confidence = 0.65F;
                    }
                    else
                    {
                        destination.pose.trackingStatus
                            = TrackingStatus::InertialOnly;
                        destination.pose.confidence = 0.35F;
                    }
                }

                const gemExtPortData& external = state.extportdata;
                if (external.isconnected != 0)
                {
                    destination.navigation.connected = true;
                    destination.navigation.transport
                        = NavTransport::GemExternalPortAccessoryFallback;
                    destination.navigation.analogX
                        = normalizedAnalog(external.ANA_L_H, false);
                    destination.navigation.analogY
                        = normalizedAnalog(external.ANA_L_V, true);
                    destination.navigation.buttons = navigationButtons(external);
                    ++mDiagnostics.externalPortSamples;
                }
            }

        }
        if (mPadUsable)
        {
            bool navigationRead = false;
            padInfo info {};
            if (ioPadGetInfo(&info) == PAD_OK)
            {
                constexpr std::uint16_t SonyVendor = 0x054c;
                constexpr std::uint16_t NavigationProduct = 0x042f;
                for (std::uint32_t port = 0; port < MAX_PORT_NUM; ++port)
                {
                    if (info.status[port] == 0
                        || info.vendor_id[port] != SonyVendor
                        || info.product_id[port] != NavigationProduct)
                        continue;
                    padData data {};
                    if (ioPadGetData(port, &data) != PAD_OK)
                        continue;
                    HardwareNavigationSample navigation;
                    navigation.connected = true;
                    navigation.transport = NavTransport::PadPeripheral;
                    if (data.len != 0)
                    {
                        navigation.analogX
                            = normalizedAnalog(data.ANA_L_H, false);
                        navigation.analogY
                            = normalizedAnalog(data.ANA_L_V, true);
                        navigation.buttons = navigationButtons(data);
                    }
                    frame.moves[0].navigation = mNavigationPacket.update(
                        static_cast<int>(port), true, data.len != 0, navigation);
                    navigationRead = true;
                    ++mDiagnostics.navigationPadSamples;
                    break;
                }
            }
            if (!navigationRead)
                mNavigationPacket.reset();
        }
        mDiagnostics.lastStage = "read_frame";
        mDiagnostics.lastNativeResult = 0;
        return HardwareResult::Ok;
    }

    HardwareResult Ps3MoveHardware::requestCalibration(std::uint8_t move)
    {
        if (!mGemInitialized || move >= mMaximumMoves)
            return fail("calibrate_validate", move,
                HardwareResult::InvalidRequest);
        if (!mCameraStarted) return HardwareResult::Ok;
        const std::int32_t result = gemCalibrate(move);
        if (result != 0)
            return fail("gem_calibrate", result, HardwareResult::GemFailed);
        return HardwareResult::Ok;
    }

    HardwareResult Ps3MoveHardware::requestTrackingHues()
    {
        if (!mGemInitialized)
            return fail("track_hues_validate", -1,
                HardwareResult::InvalidRequest);
        if (!mCameraStarted) return HardwareResult::Ok;
        const std::array<std::uint32_t, 4> requested {
            4U << 24U, 4U << 24U, 4U << 24U, 4U << 24U
        };
        const std::int32_t result = gemTrackHues(requested.data(), nullptr);
        if (result != 0)
            return fail("gem_track_hues", result, HardwareResult::GemFailed);
        return HardwareResult::Ok;
    }

    void Ps3MoveHardware::close()
    {
        if (mGemInitialized)
        {
            sSensors = {};
            sLookWand = -1;
        }
        mNavigationPacket.reset();
        for (auto& trigger : mTriggerStates)
            trigger.reset();
        if (mCameraStarted)
            static_cast<void>(cameraStop(0));
        mCameraStarted = false;
        if (mGemInitialized)
            static_cast<void>(gemEnd());
        mGemInitialized = false;
        if (mOwnedSpursInitialized)
            static_cast<void>(spursFinalize(&mOwnedSpurs));
        mOwnedSpursInitialized = false;
        mActiveSpurs = nullptr;
        if (mCameraOpened)
            static_cast<void>(cameraClose(0));
        mCameraOpened = false;
        if (mCameraInitialized)
            static_cast<void>(cameraEnd());
        mCameraInitialized = false;
        std::free(mGemMemory);
        mGemMemory = nullptr;
        if (mContainerCreated)
            static_cast<void>(sysMemContainerDestroy(mContainer));
        mContainerCreated = false;
        mContainer = 0;
        if (mGemModuleOwned)
            static_cast<void>(sysModuleUnload(SYSMODULE_GEM));
        mGemModuleOwned = false;
        if (mCameraModuleOwned)
            static_cast<void>(sysModuleUnload(SYSMODULE_CAMERA));
        mCameraModuleOwned = false;
        if (mPadOwned)
            static_cast<void>(ioPadEnd());
        mPadOwned = false;
        mPadUsable = false;
        mMaximumMoves = 0;
    }
}
