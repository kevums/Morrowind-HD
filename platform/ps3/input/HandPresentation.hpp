#ifndef OPENMW_PS3_PLATFORM_PS3_INPUT_HAND_PRESENTATION_HPP
#define OPENMW_PS3_PLATFORM_PS3_INPUT_HAND_PRESENTATION_HPP

#include "InputContracts.hpp"

#include <array>
#include <cstdint>

namespace OpenMWPS3::Input
{
    enum class HandPoseSource : std::uint8_t
    {
        FixedViewmodel = 0,
        TrackedPlayerSpace,
    };

    enum class HandPresentationStatus : std::uint8_t
    {
        Ready = 0,
        RouteNotReady,
        InvalidConfiguration,
        ContractMismatch,
        InvalidPose,
    };

    struct HandPresentationSettings
    {
        Vec3 controllerLocalRayDirection { 0.0F, 0.0F, -1.0F };
        float minimumRayConfidence = 0.70F;
    };

    bool isValid(const HandPresentationSettings& settings);

    struct DisplayedHand
    {
        HandPoseSource source = HandPoseSource::FixedViewmodel;
        HandPose pose {};
        bool visible = true;
        bool authoritativeCollider = false;
    };

    struct TrackedInteractionRay
    {
        Hand hand = Hand::Left;
        Vec3 originMetres {};
        Vec3 direction {};
        float confidence = 0.0F;
        bool available = false;
        bool routesToWorldActivate = false;
        bool routesToSpellAim = false;
        bool routesToFixedUi = false;
        bool authoritativePhysics = false;
    };

    struct HandPresentation
    {
        HandPresentationStatus status = HandPresentationStatus::RouteNotReady;
        std::array<DisplayedHand, 2> hands {};
        std::array<TrackedInteractionRay, 2> interactionRays {};
        bool fixedUiPanes = true;
        bool headTracking = false;
    };

    HandPresentation composeHandPresentation(
        const InputConfiguration& configuration, const RoutedInput& routed,
        const std::array<HandPose, 2>& fixedViewmodelPoses,
        const HandPresentationSettings& settings = {});
}

#endif
