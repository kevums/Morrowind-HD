#if !defined(__PSL1GHT__)
#error "The OpenMW gameplay input runtime is only for PSL1GHT Cell builds"
#endif

#include "MoveGyroMenuCursor.hpp"
#include "MoveAssignableActions.hpp"
#include "../audio/ClaudeMicrophone.hpp"
#include "../real/Voice.hpp"
#include "../real/TalkButtons.hpp"
#include "../real/SpeakButtons.hpp"
#include "FactoryMoveControls.hpp"
#include "DualMoveTravel.hpp"
#include "PreferredMoveProfile.hpp"
#include "MoveGyroInput.hpp"
#include "MoveGyroCalibration.hpp"
#include "MoveGameplayHandover.hpp"
#include "MoveTitleConfirm.hpp"
#include "GyroTrackingPreference.hpp"
#include "Ps3OpenMwInputRuntime.hpp"

#include "TrackingSpace.hpp"
#include "ProfileReferenceReadiness.hpp"
#include "LiveProfileSetupBinding.hpp"
#include "MoveMenuPointer.hpp"
#include "InventoryPointer.hpp"
#include "MoveDiagnostics.hpp"
#include "MoveActionToggleGate.hpp"
#include <cstdio>
#include "../renderer/CombinedLoadPerformanceTelemetry.hpp"

#include <sys/systime.h>

namespace OpenMWPS3::Input
{
    void setFactoryMoveLookClutch(bool held) noexcept;

    namespace
    {
        FactoryMoveButtons sFactoryButtons;
        DualMoveTravel sDualTravel;
        PhysicalControl sDriftButton = PhysicalControl::Count;
        bool sDriftArmed = false;
        DualMoveMode sDualMode = DualMoveMode::Locomotion;
        MoveRuntimeFrameClock sMoveFrameClock;
        LiveProfileSetupSession sProfileSetup;
        bool sCheckedBootProfile = false;
        MoveMenuSample sMenuSample;
        MoveGyroMenuCursor sGyroMenuCursor;
        bool sMenuActive = false;
        MoveMenuGameplayGate sMenuGameplayGate;
        MoveGameplayHandover sHandover;
        MoveActionToggleGate sToggleGate;
        MoveMenuFreshness sMenuFreshness;
        const Ps3OpenMwInputRuntime* sProfileSetupOwner = nullptr;
        // Claude (v4.54): see moveOffhandTriggerHeld().
        bool sOffhandTriggerHeld = false;
        std::uint8_t trackedHandCount(
            const Ps3OpenMwInputRuntimeFrame& frame)
        {
            if (frame.actions.handPresentation.status
                != HandPresentationStatus::Ready)
                return 0;
            std::uint8_t count = 0;
            for (const DisplayedHand& hand
                : frame.actions.handPresentation.hands)
            {
                if (hand.source == HandPoseSource::TrackedPlayerSpace
                    && hand.visible
                    && hand.pose.sampleTimestampUs && hand.pose.confidence > 0.0F && hand.pose.trackingStatus != TrackingStatus::Lost)
                    ++count;
            }
            return count;
        }
    }

    std::uint32_t takeMoveGameplayEdges() noexcept { return sFactoryButtons.take(); }
    static void resetMoveGameplayEdges(bool keepTalk) noexcept
    {
        if (!keepTalk) ::OpenMWPS3::Audio::Mic::setTalkMove(false); // Claude: menus and stops release the talk button
        sFactoryButtons.reset();
        sDriftButton = PhysicalControl::Count;
        sDriftArmed = false;
        sDualTravel.reset();
        setFactoryMoveLookClutch(false);
    }

    // Claude (v4.78): suppression keeps the talk button (see claude/v478/speak/speak_v478.py). The menu branch sets or
    // releases it each frame; stop(), stale input and tracking failures release it.
    void suppressMoveGameplayEdges() noexcept { resetMoveGameplayEdges(true); }

    // Claude (v4.78): Nav Cross clicks at the wand's pointer in the inventory windows (the controller manager says which
    // window is up and keeps the Navigation's SDL copy of the press out of the menu while the pointer is ready).
    static std::atomic<bool> sNavPointerWindow{ false };
    void setNavPointerWindow(bool window) noexcept { sNavPointerWindow.store(window, std::memory_order_relaxed); }
    bool moveMenuPointerReady() noexcept
    {
        return sMenuActive && sNavPointerWindow.load(std::memory_order_relaxed) && sMenuSample.ready;
    }

    // Claude (v4.78): a frame without a usable pose (wand out of the camera's view) still has its buttons: hold talk
    // from them as the menu and gameplay branches would.
    static void holdTalkFromButtons(InputProfile profile, std::uint64_t controls) noexcept
    {
        namespace Speak = OpenMWPS3::Real::Speak;
        if (profile == InputProfile::DualShock3)
            return;
        bool assigned = false;
        PhysicalControl button = PhysicalControl::Count;
        if (sMenuActive)
        {
            button = Speak::moveButton(profile, Speak::Role::Npc, assigned);
            assigned = assigned && (OpenMWPS3::Real::Voice::state.session.load()
                || OpenMWPS3::Audio::Mic::shared.testActive.load());
        }
        else
        {
            button = moveAssignableActionButton(profile, MoveAssignableAction::Microphone);
            assigned = button != PhysicalControl::Count;
            if (!assigned)
                button = Speak::moveButton(profile, Speak::Role::Player, assigned);
        }
        bool second=false;
        const auto alternate=Speak::moveButton(profile,Speak::Role::Npc,second);
        const bool reply=!sMenuActive && OpenMWPS3::Real::Voice::state.session.load()==0xfffffff1u && second;
        ::OpenMWPS3::Audio::Mic::setTalkMove((assigned && (controls & controlBit(button)) != 0)
            || (reply && (controls & controlBit(alternate)) != 0));
    }

    void setMoveMenuActive(bool active) {
        if (active == sMenuActive) return;
        suppressMoveGameplayEdges();
        Diagnostics::hardwareLog("move_menu_mode", "active=%u", unsigned(active));
        sGyroMenuCursor.reset();
        sMenuSample = {};
        sMenuActive = active;
    }
    MoveMenuSample liveMoveMenuSample() { return sMenuActive ? sMenuSample : MoveMenuSample{}; }

    void setLiveProfileSetupAllowed(bool allowed)
    {
        sProfileSetup.setAllowed(sProfileSetupOwner != nullptr && allowed);
        if (!sCheckedBootProfile && sProfileSetup.state().allowed)
        {
            sCheckedBootProfile = true;
            const auto preferred = preferredMoveInputConfiguration();
            const auto binding = gameplayConfigurationBinding();
            if (preferred.profile != InputProfile::DualShock3 && binding.configuration.profile == InputProfile::DualShock3)
            {
                const bool queued = sProfileSetup.request(preferred, binding, true);
                Diagnostics::hardwareLog("move_profile_resume", "requested=%u queued=%u generation=%u",
                    unsigned(preferred.profile), unsigned(queued), binding.generation);
            }
        }
    }

    bool consumeMoveTitleConfirm(bool pressed) noexcept { return sProfileSetup.consumeTitleConfirm(pressed); }
    LiveProfileSetupState liveProfileSetupState() { return sProfileSetup.state(); }
    bool requestLiveProfileSetup(const InputConfiguration& configuration)
    {
        const bool accepted = sProfileSetupOwner != nullptr
            && sProfileSetup.request(configuration, gameplayConfigurationBinding());
        Diagnostics::hardwareLog("move_setup_request", "profile=%u dominant=%u tracked_hand=%u accepted=%u allowed=%u phase=%u owner=%u",
            unsigned(configuration.profile), unsigned(configuration.dominantHand), unsigned(configuration.singleTrackedHand), unsigned(accepted),
            unsigned(sProfileSetup.state().allowed), unsigned(sProfileSetup.state().phase), unsigned(sProfileSetupOwner != nullptr));
        return accepted;
    }
    bool confirmLiveProfileSetup() {
        const bool accepted = sProfileSetupOwner != nullptr && sProfileSetup.confirm();
        Diagnostics::hardwareLog("move_ui_reference_confirm", "accepted=%u phase=%u readiness=%u reference_ready=%u",
            unsigned(accepted), unsigned(sProfileSetup.state().phase), unsigned(sProfileSetup.state().readiness), unsigned(sProfileSetup.state().referenceReady));
        return accepted;
    }
    void cancelLiveProfileSetup() { Diagnostics::hardwareLog("move_setup_cancel", "phase=%u", unsigned(sProfileSetup.state().phase)); sProfileSetup.cancel(); }

    Ps3OpenMwInputRuntime::Ps3OpenMwInputRuntime()
        : mTracking(mHardware)
    {
    }

    Ps3OpenMwInputRuntime::~Ps3OpenMwInputRuntime()
    {
        stop();
    }

    Ps3OpenMwInputRuntimeStatus Ps3OpenMwInputRuntime::start(
        const GameplayConfigurationBinding& binding)
    {
        stop();
        if (sProfileSetupOwner != nullptr && sProfileSetupOwner != this)
            return Ps3OpenMwInputRuntimeStatus::InvalidBinding;
        if (!binding.ready || binding.generation == 0
            || !isValid(binding.configuration))
            return Ps3OpenMwInputRuntimeStatus::InvalidBinding;
        mMoveProfile
            = binding.configuration.profile != InputProfile::DualShock3;
        if (mMoveProfile && !isValid(binding.playerSpaceCalibration))
            return Ps3OpenMwInputRuntimeStatus::CalibrationRequired;
        if (mAdapter.start(binding.configuration) != RouteStatus::Ready
            || mRouter.start(binding.configuration) != RouteStatus::Ready)
        {
            stop();
            return Ps3OpenMwInputRuntimeStatus::InvalidBinding;
        }
        if (mMoveProfile
            && (!sMoveFrameClock.claim(this)
                || mTracking.start(binding.configuration) != TrackingPipelineStatus::Ready))
        {
            stop();
            return Ps3OpenMwInputRuntimeStatus::TrackingFailure;
        }
        mBinding = binding;
        setMoveGyroLookProfile(binding.configuration.profile, binding.generation);
        mStarted = true;
        sProfileSetupOwner = this;
        sProfileSetup.reset();
        return Ps3OpenMwInputRuntimeStatus::Ready;
    }

    Ps3OpenMwInputRuntimeFrame Ps3OpenMwInputRuntime::releaseFrame(
        Ps3OpenMwInputRuntimeStatus status,
        TrackingPipelineStatus trackingStatus,
        TrackingTransformStatus transformStatus)
    {
        suppressMoveGameplayEdges();
        sMenuSample = {};
        sToggleGate.requireRelease();
        sHandover.reset();
        // Discard held edges and gesture history after an input gap.
        static_cast<void>(mRouter.start(mBinding.configuration));
        MotionRoutedInput unavailable;
        unavailable.routed.status = RouteStatus::NotStarted;
        Ps3OpenMwInputRuntimeFrame result;
        result.status = status;
        result.actions = mAdapter.update(unavailable);
        result.trackingStatus = trackingStatus;
        result.transformStatus = transformStatus;
        result.bindingGeneration = mBinding.generation;
        result.sampleReady = true;
        return result;
    }

    // Claude (v4.54): the Two Move off-hand trigger, or the Navigation controller's L2 with Move + Nav, as held in
    // the last gameplay sample (false while a menu owns the controls). The input manager reports it to Lua as the
    // left controller trigger, for MorrowRead's trigger page turns.
    bool moveOffhandTriggerHeld() noexcept
    {
        return sOffhandTriggerHeld;
    }

    Ps3OpenMwInputRuntimeFrame Ps3OpenMwInputRuntime::update()
    {
        if (!mStarted)
            return {};
        const std::int64_t startedUsecs = sysGetSystemTime();
        // Claude v4.47 input-cost probe: runtime update and tracking pump time on the console.
        static std::uint64_t sCostUpdates = 0, sCostTotal = 0, sCostPeak = 0, sCostPumps = 0, sCostPump = 0;
        static Diagnostics::HardwareLogSampler sCostLog;
        const auto complete = [this, startedUsecs](
            Ps3OpenMwInputRuntimeFrame result)
        {
            const std::int64_t completedUsecs = sysGetSystemTime();
            if (startedUsecs >= 0 && completedUsecs >= startedUsecs)
            {
                const auto spent = static_cast<std::uint64_t>(completedUsecs - startedUsecs);
                ++sCostUpdates;
                sCostTotal += spent;
                if (spent > sCostPeak) sCostPeak = spent;
                if (sCostLog.due(static_cast<std::uint64_t>(completedUsecs)))
                {
                    Diagnostics::hardwareLog("input_runtime_cost", "updates=%llu total_us=%.1f peak_us=%llu pumps=%llu pump_us=%.1f",
                        static_cast<unsigned long long>(sCostUpdates), double(sCostTotal) / double(sCostUpdates),
                        static_cast<unsigned long long>(sCostPeak), static_cast<unsigned long long>(sCostPumps),
                        sCostPumps ? double(sCostPump) / double(sCostPumps) : 0.0);
                    sCostUpdates = sCostTotal = sCostPeak = sCostPumps = sCostPump = 0;
                }
            }
            if (startedUsecs >= 0 && completedUsecs >= startedUsecs)
            {
                const bool ready
                    = result.status == Ps3OpenMwInputRuntimeStatus::Ready
                    && (!mMoveProfile || result.sampleReady);
                static_cast<void>(
                    Renderer::recordCombinedLoadInputSample(
                        static_cast<std::uint64_t>(startedUsecs),
                        static_cast<std::uint64_t>(completedUsecs),
                        trackedHandCount(result), ready));
            }
            static Diagnostics::HardwareLogSampler sampler;
            static unsigned previous = ~0U;
            static Diagnostics::HardwareLogSampler transitions;
            const unsigned state = unsigned(result.status) | (unsigned(result.trackingStatus) << 8U) | (unsigned(result.transformStatus) << 16U);
            const bool due = sampler.due(completedUsecs >= 0 ? completedUsecs : 0);
            if ((state != previous && transitions.due(completedUsecs >= 0 ? completedUsecs : 0, 1000000ULL)) || due)
            {
                previous = state;
                if (mMoveProfile && gyroOnlyTrackingEnabled())
                {
                    const auto assist = moveGyroAssistDiagnostics();
                    Diagnostics::hardwareLog("move_gyro_assist", "wand=%d magnetic=%s calibration=%u bias_x=%.5f bias_y=%.5f windows=%u",
                        assist.wand, moveMagneticStatus(), unsigned(moveGyroCalibrationStatus()),
                        double(assist.residualBias.x), double(assist.residualBias.y), assist.acceptedWindows);
                }
                Diagnostics::hardwareLog("input_runtime", "profile=%u generation=%u status=%u tracking=%u transform=%u sample_ready=%u hands=%u hardware=%u menu=%u pointer_ready=%u pointer_xy=%.3f,%.3f arc_aim=%u arc_commit=%u",
                    unsigned(mBinding.configuration.profile), mBinding.generation, unsigned(result.status), unsigned(result.trackingStatus), unsigned(result.transformStatus),
                    unsigned(result.sampleReady), unsigned(trackedHandCount(result)), unsigned(mTracking.lastHardwareResult()), unsigned(sMenuActive),
                    unsigned(sMenuSample.ready), double(sMenuSample.x), double(sMenuSample.y), unsigned(result.actions.arcDashAim), unsigned(result.actions.arcDashCommit));
            }
            return result;
        };
        if (sProfileSetupOwner == this)
        {
            auto& published = gameplayConfigurationStorage();
            const auto phase = sProfileSetup.state().phase;
            const bool changed = sProfileSetup.service(mTracking, sMoveFrameClock, this,
                published, startedUsecs >= 0 ? static_cast<std::uint64_t>(startedUsecs) : 0);
            if (phase != sProfileSetup.state().phase || changed)
            {
                Diagnostics::hardwareLog("move_setup_phase", "phase=%u requested=%u active=%u generation=%u hardware=%u readiness=%u reference_ready=%u",
                    unsigned(sProfileSetup.state().phase), unsigned(sProfileSetup.state().requested.profile), unsigned(published.configuration.profile), published.generation,
                    unsigned(sProfileSetup.state().hardwareResult), unsigned(sProfileSetup.state().readiness), unsigned(sProfileSetup.state().referenceReady));
                std::printf("OPENMW_PS3_PROFILE_SETUP schema=1 phase=%u profile=%u generation=%u hardware=%u reference=%u\n",
                    static_cast<unsigned int>(sProfileSetup.state().phase),
                    static_cast<unsigned int>(published.configuration.profile), published.generation,
                    static_cast<unsigned int>(sProfileSetup.state().hardwareResult),
                    static_cast<unsigned int>(sProfileSetup.state().referenceReady));
                std::fflush(stdout);
            }
            if (changed)
            {
                sMenuGameplayGate.reset();
        sToggleGate.requireRelease();
                sGyroMenuCursor.reset();
                sMenuFreshness.reset();
                mBinding = published;
                setMoveGyroLookProfile(published.configuration.profile, published.generation);
                if (sProfileSetup.state().phase == LiveProfileSetupPhase::Applied)
                {
                    centerMoveGyroWands();
                    const bool saved = savePreferredMoveInputConfiguration(published.configuration);
                    Diagnostics::hardwareLog("move_preference_apply", "profile=%u dominant=%u tracked_hand=%u stored=%u",
                        unsigned(published.configuration.profile), unsigned(published.configuration.dominantHand),
                        unsigned(published.configuration.singleTrackedHand), unsigned(saved));
                }
                const auto performance = Renderer::combinedLoadPerformanceStats();
                if (performance.configured)
                {
                    auto configuration = performance.configuration;
                    switch (mBinding.configuration.profile)
                    {
                        case InputProfile::DualShock3: configuration.inputProfile = Renderer::CombinedLoadInputProfile::Gamepad; break;
                        case InputProfile::MoveNavigation: configuration.inputProfile = Renderer::CombinedLoadInputProfile::MoveNavigation; break;
                        case InputProfile::DualMove: configuration.inputProfile = Renderer::CombinedLoadInputProfile::DualMove; break;
                    }
                    configuration.expectedTrackedHands = Renderer::expectedTrackedHands(configuration.inputProfile);
                    static_cast<void>(Renderer::configureCombinedLoadPerformance(configuration));
                }
                mMoveProfile = mBinding.configuration.profile != InputProfile::DualShock3;
                static_cast<void>(mAdapter.start(mBinding.configuration));
                static_cast<void>(mRouter.start(mBinding.configuration));
                return complete(releaseFrame(Ps3OpenMwInputRuntimeStatus::Ready,
                    mMoveProfile ? TrackingPipelineStatus::Ready : TrackingPipelineStatus::NotStarted,
                    TrackingTransformStatus::Ready));
            }
            if (sProfileSetup.pending())
            {
                auto setupFrame = sProfileSetup.menuFrame(startedUsecs >= 0 ? startedUsecs : 0);
                // The centre button confirms the reference without clicking a widget.
                setupFrame.controls &= ~(controlBit(PhysicalControl::MovePrimaryMove) | controlBit(PhysicalControl::MoveSecondaryMove));
                sMenuSample = sMenuActive ? sGyroMenuCursor.sample(setupFrame, sProfileSetup.state().requested) : MoveMenuSample{};
                const auto menu = sMenuSample;
                auto neutral = releaseFrame(Ps3OpenMwInputRuntimeStatus::NoFrame,
                    TrackingPipelineStatus::NoFrame, TrackingTransformStatus::CalibrationRequired);
                sMenuSample = menu;
                return complete(neutral);
            }
        }
        if (!mMoveProfile)
        {
            sMenuSample = {};
            MotionRoutedInput routed;
            routed.routed.status = RouteStatus::Ready;
            Ps3OpenMwInputRuntimeFrame result;
            result.status = Ps3OpenMwInputRuntimeStatus::Ready;
            result.actions = mAdapter.update(routed);
            result.trackingStatus = TrackingPipelineStatus::NotStarted;
            result.transformStatus = TrackingTransformStatus::Ready;
            result.bindingGeneration = mBinding.generation;
            return complete(result);
        }

        RawInputFrame cameraFrame;
        const std::int64_t pumpStarted = sysGetSystemTime();
        TrackingPipelineStatus trackingStatus = mTracking.pump(cameraFrame);
        const std::int64_t pumpFinished = sysGetSystemTime();
        if (pumpStarted >= 0 && pumpFinished >= pumpStarted)
        {
            ++sCostPumps;
            sCostPump += static_cast<std::uint64_t>(pumpFinished - pumpStarted);
        }
        const std::uint64_t receivedUs = startedUsecs >= 0
            ? static_cast<std::uint64_t>(startedUsecs) : 0;
        if (trackingStatus == TrackingPipelineStatus::Ready
            && !sMoveFrameClock.observe(this, cameraFrame.timestampUs, receivedUs))
            trackingStatus = TrackingPipelineStatus::NoFrame;
        if (trackingStatus == TrackingPipelineStatus::NoFrame)
        {
            if (startedUsecs < 0 || !sMenuFreshness.fresh(receivedUs)) sMenuSample = {};
            if (startedUsecs < 0 || !sMoveFrameClock.fresh(this, receivedUs))
            {
                ::OpenMWPS3::Audio::Mic::setTalkMove(false); // Claude (v4.78): stale input releases talk
                return complete(releaseFrame(Ps3OpenMwInputRuntimeStatus::NoFrame,
                    trackingStatus, TrackingTransformStatus::InvalidInput));
            }
            Ps3OpenMwInputRuntimeFrame result;
            result.status = Ps3OpenMwInputRuntimeStatus::NoFrame;
            result.trackingStatus = trackingStatus;
            result.bindingGeneration = mBinding.generation;
            return complete(result);
        }
        if (trackingStatus != TrackingPipelineStatus::Ready)
        {
            ::OpenMWPS3::Audio::Mic::setTalkMove(false); // Claude (v4.78): no buttons either
            return complete(releaseFrame(
                Ps3OpenMwInputRuntimeStatus::TrackingFailure,
                trackingStatus, TrackingTransformStatus::InvalidInput));
        }

        if (!sProfileSetup.controlsReleased(cameraFrame, mBinding.configuration))
            return complete(releaseFrame(Ps3OpenMwInputRuntimeStatus::NoFrame,
                trackingStatus, TrackingTransformStatus::Ready));

        static Diagnostics::HardwareLogSampler rawSampler;
        static std::uint64_t previousControls = 0;
        if (cameraFrame.controls != previousControls || rawSampler.due(receivedUs))
            logMoveFrame("move_game_sample", cameraFrame, mBinding.configuration, receivedUs, unsigned(mTracking.lastHardwareResult()));
        previousControls = cameraFrame.controls;
        sMenuFreshness.observe(cameraFrame, receivedUs);
        RawInputFrame playerFrame;
        const TrackingTransformStatus transformStatus
            = transformFrameToPlayerSpace(cameraFrame,
                mBinding.configuration, mBinding.playerSpaceCalibration,
                playerFrame);
        if (transformStatus != TrackingTransformStatus::Ready
            || !populateMoveAimAxes(playerFrame, mBinding.configuration))
        {
            holdTalkFromButtons(mBinding.configuration.profile, cameraFrame.controls); // Claude (v4.78)
            return complete(releaseFrame(
                Ps3OpenMwInputRuntimeStatus::TransformFailure,
                trackingStatus, transformStatus));
        }

        // Setup measures the controller relative to its shoulder reference. The
        // fixed menu has its own plane at that origin. Gameplay needs an eye-
        // relative origin, shared by the visible hands and their interaction rays.
        const Hand primaryHand = mBinding.configuration.profile == InputProfile::MoveNavigation
            ? mBinding.configuration.singleTrackedHand : mBinding.configuration.dominantHand;
        const float referenceDepth = TrackingPolicy {}.shoulderAnchors[handIndex(primaryHand)].z;
        constexpr float NeutralForwardMetres = 0.50F;
        for (auto& move : playerFrame.moves)
            if (move.connected)
                move.pose.positionMetres.z -= referenceDepth + NeutralForwardMetres;

        const bool wasSelecting = sMenuSample.ready && sMenuSample.select;
        sMenuSample = sMenuActive && sMenuFreshness.matches(cameraFrame, receivedUs)
            ? sGyroMenuCursor.sample(cameraFrame, mBinding.configuration, mBinding.playerSpaceCalibration)
            : MoveMenuSample {};
        // Claude (v4.78): Nav Cross is Move Cross at the pointer in the inventory windows.
        const bool navCross = sMenuSample.ready && sNavPointerWindow.load(std::memory_order_relaxed)
            && mBinding.configuration.profile == InputProfile::MoveNavigation
            && (cameraFrame.controls & controlBit(PhysicalControl::NavCross)) != 0;
        if (navCross)
            sMenuSample.select = true;
        if (sMenuSample.ready && sMenuSample.select && !wasSelecting)
        {
            const bool secondary = mBinding.configuration.profile == InputProfile::DualMove
                && !cameraFrame.moves[0].connected && gyroWandReady(cameraFrame.moves[1]);
            const auto cross = secondary ? PhysicalControl::MoveSecondaryCross : PhysicalControl::MovePrimaryCross;
            const auto trigger = secondary ? PhysicalControl::MoveSecondaryTrigger : PhysicalControl::MovePrimaryTrigger;
            movePointerCross = navCross || ((cameraFrame.controls & controlBit(cross))
                && !(cameraFrame.controls & controlBit(trigger)));
        }
        if (sMenuGameplayGate.suppressGameplay(playerFrame, sMenuActive))
        {
            sOffhandTriggerHeld = false;
            const auto profile = mBinding.configuration.profile;
            namespace Speak = OpenMWPS3::Real::Speak;
            static std::uint64_t previous = 0, assigning = 0;
            const auto pressed = playerFrame.controls & ~previous;
            previous = playerFrame.controls;
            assigning &= previous;
            // Claude (v4.76): the Microphone page captures a press for Player speak or NPC speak.
            if (profile != InputProfile::DualShock3 && sMenuActive && OpenMWPS3::Audio::Mic::shared.testActive.load()
                && Speak::waiting.load() >= 0)
            {
                const auto candidates = Speak::list(profile, Speak::Role::Player);
                for (unsigned i = 0; i < candidates.size && candidates.move; ++i)
                    if ((pressed & controlBit(candidates.move[i])) && Speak::offerMove(profile, candidates.move[i]))
                    {
                        assigning |= controlBit(candidates.move[i]);
                        break;
                    }
            }
            bool assigned = false;
            const auto mic = Speak::moveButton(profile, Speak::Role::Npc, assigned);
            const bool talk = profile != InputProfile::DualShock3 && sMenuActive && assigned
                && (OpenMWPS3::Real::Voice::state.session.load() || OpenMWPS3::Audio::Mic::shared.testActive.load());
            resetMoveGameplayEdges(talk);
            if (talk) OpenMWPS3::Audio::Mic::setTalkMove((playerFrame.controls & ~assigning & controlBit(mic)) != 0);
            sToggleGate.requireRelease();
            sHandover.reset();
            // Preserve free hands while the UI owns the controls, then wait for
            // button release before gameplay can consume them again.
            static_cast<void>(mRouter.start(mBinding.configuration));
            MotionRoutedInput hands;
            hands.routed = moveHandsForPresentation(playerFrame, mBinding.configuration);
            Ps3OpenMwInputRuntimeFrame neutral;
            neutral.status = Ps3OpenMwInputRuntimeStatus::Ready;
            neutral.actions = mAdapter.update(hands);
            neutral.trackingStatus = trackingStatus;
            neutral.transformStatus = transformStatus;
            neutral.bindingGeneration = mBinding.generation;
            neutral.sampleReady = true;
            return complete(neutral);
        }
        const auto profile = mBinding.configuration.profile;
        const bool legacy = moveGameplayLegacyLayout(profile);
        const bool dual = profile == InputProfile::DualMove;
        const auto settings = dual ? dualMoveSettings() : DualMoveSettings{};
        const bool modeChanged = settings.mode != sDualMode;
        if (modeChanged)
        {
            suppressMoveGameplayEdges();
            sHandover.reset();
            static_cast<void>(mRouter.start(mBinding.configuration));
            sDualMode = settings.mode;
        }
        // Claude (v4.76): Player speak (Options > Audio > Microphone). A "Microphone" action from Controls > Move
        // bindings still wins and the remap keeps its button out of gameplay, as before. Otherwise the chosen button
        // (Nav L1 by default on Move + Navigation) leaves gameplay only in Push to talk / Toggle mode.
        {
            namespace Speak = OpenMWPS3::Real::Speak;
            const auto action = moveAssignableActionButton(profile, MoveAssignableAction::Microphone);
            bool assigned = action != PhysicalControl::Count;
            auto speak = action;
            if (!assigned)
                speak = Speak::moveButton(profile, Speak::Role::Player, assigned);
            std::uint64_t mask = assigned ? controlBit(speak) : 0;
            bool other=false;
            const auto alternate=Speak::moveButton(profile,Speak::Role::Npc,other);
            const auto extra=OpenMWPS3::Real::Voice::state.session.load()==0xfffffff1u && other ? controlBit(alternate) : 0;
            mask|=extra;
            ::OpenMWPS3::Audio::Mic::setTalkMove((playerFrame.controls & mask) != 0);
            if (Speak::buttonMode())playerFrame.controls &= ~extra;
            if (action == PhysicalControl::Count && Speak::buttonMode())
                playerFrame.controls &= ~mask;
        }
        // Claude (v4.54): before travel, handover and the remap consume the button.
        sOffhandTriggerHeld = (playerFrame.controls
            & controlBit(dual ? PhysicalControl::MoveSecondaryTrigger : PhysicalControl::NavL2)) != 0;
        // Consume the travel bindings here, after the UI's unfiltered pointer/trigger
        // sample and before combat, microphone, drift, and the regular gameplay map.
        const auto& sphere = cameraFrame.moves[1].pose;
        const auto acceleration = settings.mode == DualMoveMode::Perspective
            ? offhandSphereAcceleration(sphere.sampleTimestampUs) : SphereAcceleration{};
        const Vec2 movement = dual ? sDualTravel.update(playerFrame, settings,sphere,acceleration,receivedUs) : Vec2{};
        const auto driftButton = moveAssignableActionButton(profile, MoveAssignableAction::DriftCalibration);
        const auto driftMask = driftButton == PhysicalControl::Count ? 0 : controlBit(driftButton);
        const bool driftHeld = (playerFrame.controls & driftMask) != 0;
        sHandover.prepare(playerFrame, mBinding.configuration);
        if (driftButton != sDriftButton) sDriftArmed = false;
        sDriftButton = driftButton;
        if (driftMask)
        {
            const bool onNav = driftButton < PhysicalControl::MovePrimaryTrigger
                || driftButton == PhysicalControl::NavDpadUp || driftButton == PhysicalControl::NavDpadDown;
            const auto& wand = playerFrame.moves[driftButton >= PhysicalControl::MoveSecondaryTrigger];
            const bool present = onNav ? playerFrame.navigationConnected : wand.connected && wand.calibrated;
            if (present && sDriftArmed && (playerFrame.controls & driftMask))
                requestMoveGyroCalibration();
            sDriftArmed = present && !driftHeld;
        }
        playerFrame.controls = remapMoveGameplayControls(profile, playerFrame.controls);
        if (legacy) updateMoveLookClutch(mBinding.configuration, playerFrame.controls);
        else
        {
            sFactoryButtons.update(profile, playerFrame.controls, receivedUs);
            setFactoryMoveLookClutch(sFactoryButtons.clutch());
            if (sFactoryButtons.recenter())
            {
                centerMoveGyroWands();
                const auto& pose = cameraFrame.moves[0].pose;
                PlayerSpaceCalibration reference;
                if (pose.trackingStatus == TrackingStatus::OpticalTracked && calibrationFromReferencePose(pose,
                    TrackingPolicy{}.shoulderAnchors[handIndex(primaryHand)], reference))
                {
                    mBinding.playerSpaceCalibration = reference;
                    auto& published = gameplayConfigurationStorage();
                    if (published.generation == mBinding.generation) published.playerSpaceCalibration = reference;
                }
            }
        }
        MotionRoutedInput routed = mRouter.route(playerFrame);
        if (dual)
        {
            routed.routed.intent.locomotionAxes = movement;
            routed.routed.intent.arcDashAim = false;
            routed.routed.intent.arcDashCommit = false;
        }
        const auto& primary = playerFrame.moves[0].pose;
        const bool toggleFresh = sMenuFreshness.matches(cameraFrame, receivedUs)
            && (primary.trackingStatus == GyroAnchored || primary.trackingStatus == TrackingStatus::OpticalTracked)
            && primary.confidence >= HandPresentationSettings{}.minimumRayConfidence;
        if (!sToggleGate.allow(playerFrame, toggleFresh))
        {
            routed.routed.intent.toggleWeapon = false;
            routed.routed.intent.toggleSpell = false;
        }
        if (routed.routed.status != RouteStatus::Ready)
        {
            Ps3OpenMwInputRuntimeFrame result = releaseFrame(
                Ps3OpenMwInputRuntimeStatus::RouteFailure, trackingStatus,
                transformStatus);
            result.actions.status = routed.routed.status;
            return complete(result);
        }

        Ps3OpenMwInputRuntimeFrame result;
        result.status = Ps3OpenMwInputRuntimeStatus::Ready;
        result.actions = mAdapter.update(routed);
        result.trackingStatus = trackingStatus;
        result.transformStatus = transformStatus;
        result.bindingGeneration = mBinding.generation;
        result.sampleReady = true;
        return complete(result);
    }

    void Ps3OpenMwInputRuntime::stop()
    {
        resetMoveGameplayEdges(false); // Claude (v4.78): stopping releases the talk button
        sMenuSample = {}; sMenuActive = false;
        sGyroMenuCursor.reset();
        sHandover.reset();
        sMenuGameplayGate.reset();
        sToggleGate.requireRelease();
        sMenuFreshness.reset();
        mTracking.stop();
        sMoveFrameClock.release(this);
        if (sProfileSetupOwner == this)
        {
            sProfileSetup.reset();
            sProfileSetupOwner = nullptr;
            setMoveGyroLookProfile(InputProfile::DualShock3, 0);
        }
        mRouter.stop();
        mAdapter.stop();
        mBinding = {};
        mMoveProfile = false;
        mStarted = false;
    }
}
