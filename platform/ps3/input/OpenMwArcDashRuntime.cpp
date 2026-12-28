#if !defined(__PSL1GHT__)
#error "The OpenMW ArcDash runtime is only for PSL1GHT Cell builds"
#endif

#include "OpenMwArcDashRuntime.hpp"

#include "ArcDash.hpp"
#include "ArcDashGroundPath.hpp"
#include "ArcDashScenePreview.hpp"
#include "GameplayConfigurationBinding.hpp"
#include "GameplaySidebandBinding.hpp"
#include "OpenMwArcDashMovement.hpp"
#include "OpenMwArcDashWorldRay.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <memory>
#include <optional>

#include <osg/Vec3f>

#include <components/sceneutil/lightmanager.hpp>
#include <components/resource/resourcesystem.hpp>
#include <components/resource/scenemanager.hpp>
#include <apps/openmw/mwrender/vismask.hpp>
#include <components/detournavigator/areatype.hpp>
#include <components/detournavigator/navigatorutils.hpp>
#include <components/detournavigator/status.hpp>
#include <components/esm/refid.hpp>
#include <components/misc/constants.hpp>
#include <components/settings/values.hpp>

#include <apps/openmw/mwbase/environment.hpp>
#include <apps/openmw/mwbase/inputmanager.hpp>
#include <apps/openmw/mwbase/windowmanager.hpp>
#include <apps/openmw/mwbase/world.hpp>
#include <apps/openmw/mwmechanics/creaturestats.hpp>
#include <apps/openmw/mwphysics/collisiontype.hpp>
#include <apps/openmw/mwphysics/physicssystem.hpp>
#include <apps/openmw/mwrender/camera.hpp>
#include <apps/openmw/mwrender/renderingmanager.hpp>
#include <apps/openmw/mwworld/cell.hpp>
#include <apps/openmw/mwworld/cellstore.hpp>
#include <apps/openmw/mwworld/class.hpp>
#include <apps/openmw/mwworld/refdata.hpp>

namespace OpenMWPS3::Input
{
    namespace
    {
        constexpr float ShapeToleranceMetres = 0.01F;
        constexpr float NavigationSurfaceLiftMetres = 0.03F;
        constexpr float MaximumStaleSidebandSeconds = 0.10F;
        constexpr int ArcDashCollisionMask
            = MWPhysics::CollisionType_World
            | MWPhysics::CollisionType_HeightMap
            | MWPhysics::CollisionType_Door
            | MWPhysics::CollisionType_Actor
            | MWPhysics::CollisionType_Water;

        Vec3 toPortable(const osg::Vec3f& value, float scale)
        {
            return { value.x() * scale, value.y() * scale,
                value.z() * scale };
        }

        osg::Vec3f toOsg(const Vec3& value, float scale)
        {
            return { value.x * scale, value.y * scale, value.z * scale };
        }

        float portableDistance(const Vec3& left, const Vec3& right)
        {
            const float x = left.x - right.x;
            const float y = left.y - right.y;
            const float z = left.z - right.z;
            return std::sqrt(x * x + y * y + z * z);
        }

        ArcDashSurface classifySurface(int collisionGroup)
        {
            if ((collisionGroup & MWPhysics::CollisionType_Water) != 0)
                return ArcDashSurface::Water;
            if ((collisionGroup & MWPhysics::CollisionType_Door) != 0)
                return ArcDashSurface::Door;
            if ((collisionGroup & MWPhysics::CollisionType_Actor) != 0)
                return ArcDashSurface::Actor;
            if ((collisionGroup & (MWPhysics::CollisionType_World
                    | MWPhysics::CollisionType_HeightMap))
                != 0)
                return ArcDashSurface::WalkableWorld;
            return ArcDashSurface::Unsupported;
        }

        class OpenMwArcDashWorld final : public IArcDashWorld
        {
        public:
            OpenMwArcDashWorld(MWBase::World& world,
                const MWPhysics::PhysicsSystem& physics,
                const MWWorld::Ptr& player, float radiusMetres,
                float halfHeightMetres)
                : mWorld(world)
                , mPhysics(physics)
                , mPlayer(player)
                , mRadiusMetres(radiusMetres)
                , mHalfHeightMetres(halfHeightMetres)
            {
            }

            ArcDashHit castAimSegment(
                const Vec3& fromMetres, const Vec3& toMetres) override
            {
                const osg::Vec3f from
                    = toOsg(fromMetres, Constants::UnitsPerMeter);
                const osg::Vec3f to
                    = toOsg(toMetres, Constants::UnitsPerMeter);
                const MWPhysics::RayCastingResult hit = mPhysics.castRay(
                    from, to, { MWWorld::ConstPtr(mPlayer) }, {},
                    ArcDashCollisionMask);

                ArcDashHit result;
                result.hit = hit.mHit;
                result.surface = classifySurface(hit.mCollisionGroup);
                if (hit.mHit)
                {
                    result.positionMetres = toPortable(
                        hit.mHitPos, 1.0F / Constants::UnitsPerMeter);
                    result.normal = toPortable(hit.mHitNormal, 1.0F);
                    const float fullDistance = (to - from).length();
                    result.fraction = fullDistance > 0.0F
                        ? std::clamp((hit.mHitPos - from).length()
                                / fullDistance,
                            0.0F, 1.0F)
                        : 1.0F;
                }
                mLastCollisionHit = result.hit;
                return result;
            }

            bool capsuleClear(const Vec3& centreMetres,
                float radiusMetres, float halfHeightMetres) override
            {
                if (!shapeMatches(radiusMetres, halfHeightMetres))
                    return false;
                const Vec3 actualCentre = toPortable(
                    mPhysics.getCollisionObjectPosition(mPlayer),
                    1.0F / Constants::UnitsPerMeter);
                if (portableDistance(actualCentre, centreMetres)
                    <= ShapeToleranceMetres)
                    return true;
                return mPhysics.isActorShapeClear(MWWorld::ConstPtr(mPlayer),
                    toOsg(centreMetres, Constants::UnitsPerMeter),
                    ArcDashCollisionMask);
            }

            ArcDashNavigationStatus findNavigationPath(
                const Vec3& startCentreMetres,
                const Vec3& destinationCentreMetres, float radiusMetres,
                float halfHeightMetres, ArcDashPath& output) override
            {
                output = {};
                mLastNavigationStatus = -1;
                mLastNavigationPointCount = 0;
                if (!shapeMatches(radiusMetres, halfHeightMetres))
                    return ArcDashNavigationStatus::InvalidPath;
                if (!Settings::navigator().mEnable)
                {
                    const auto status = findArcDashGroundPath(*this, startCentreMetres, destinationCentreMetres,
                        radiusMetres, halfHeightMetres, output);
                    mLastNavigationPointCount = output.pointCount;
                    return status;
                }
                if (mWorld.getNavigator() == nullptr)
                {
                    return ArcDashNavigationStatus::Unavailable;
                }

                osg::Vec3f start
                    = toOsg(startCentreMetres, Constants::UnitsPerMeter);
                osg::Vec3f destination = toOsg(
                    destinationCentreMetres, Constants::UnitsPerMeter);
                start.z() -= halfHeightMetres * Constants::UnitsPerMeter;
                destination.z()
                    -= halfHeightMetres * Constants::UnitsPerMeter;

                const DetourNavigator::AgentBounds agentBounds
                    = mWorld.getPathfindingAgentBounds(mPlayer);
                const auto navigator = mWorld.getNavigator();
                const auto navMesh = navigator->getNavMesh(agentBounds);
                if (navMesh == nullptr)
                    return ArcDashNavigationStatus::Unavailable;

                const DetourNavigator::Flags flags
                    = DetourNavigator::Flag_walk
                    | DetourNavigator::Flag_swim;
                dtQueryFilter filter;
                filter.setIncludeFlags(flags);

                const DetourNavigator::Settings& settings
                    = navigator->getSettings();
                const osg::Vec3f startNav
                    = DetourNavigator::toNavMeshCoordinates(
                        settings.mRecast, start);
                const osg::Vec3f destinationNav
                    = DetourNavigator::toNavMeshCoordinates(
                        settings.mRecast, destination);
                const osg::Vec3f polyHalfExtents
                    = DetourNavigator::toNavMeshCoordinates(
                          settings.mRecast, agentBounds.mHalfExtents)
                    * 4.0F;
                const osg::Vec3f destinationHalfExtents = polyHalfExtents
                    + osg::Vec3f(0.05F * Constants::UnitsPerMeter,
                        0.05F * Constants::UnitsPerMeter,
                        0.05F * Constants::UnitsPerMeter);

                const auto locked = navMesh->lock();
                const dtNavMeshQuery& query = locked->getQuery();
                dtPolyRef startRef = 0;
                dtPolyRef destinationRef = 0;
                osg::Vec3f nearestStart;
                osg::Vec3f nearestDestination;
                if (dtStatusFailed(query.findNearestPoly(startNav.ptr(),
                        polyHalfExtents.ptr(), &filter, &startRef,
                        nearestStart.ptr()))
                    || startRef == 0
                    || dtStatusFailed(query.findNearestPoly(
                        destinationNav.ptr(), destinationHalfExtents.ptr(),
                        &filter, &destinationRef,
                        nearestDestination.ptr()))
                    || destinationRef == 0)
                {
                    return ArcDashNavigationStatus::NoPath;
                }

                std::array<dtPolyRef, MaximumArcDashPathPoints> polygons {};
                int polygonCount = 0;
                if (dtStatusFailed(query.findPath(startRef, destinationRef,
                        nearestStart.ptr(), nearestDestination.ptr(),
                        &filter, polygons.data(), &polygonCount,
                        static_cast<int>(polygons.size())))
                    || polygonCount <= 0)
                {
                    return ArcDashNavigationStatus::NoPath;
                }
                if (polygons[static_cast<std::size_t>(polygonCount - 1)]
                    != destinationRef)
                {
                    return ArcDashNavigationStatus::PartialPath;
                }

                std::array<float, MaximumArcDashPathPoints * 3> corners {};
                std::array<unsigned char, MaximumArcDashPathPoints>
                    cornerFlags {};
                int cornerCount = 0;
                constexpr int straightPathOptions
                    = DT_STRAIGHTPATH_AREA_CROSSINGS
                    | DT_STRAIGHTPATH_ALL_CROSSINGS;
                if (dtStatusFailed(query.findStraightPath(nearestStart.ptr(),
                        nearestDestination.ptr(), polygons.data(),
                        polygonCount, corners.data(), cornerFlags.data(),
                        nullptr, &cornerCount,
                        static_cast<int>(MaximumArcDashPathPoints),
                        straightPathOptions)))
                {
                    return ArcDashNavigationStatus::NoPath;
                }
                mLastNavigationPointCount
                    = static_cast<std::size_t>(cornerCount);
                if (cornerCount < 2
                    || (cornerFlags[static_cast<std::size_t>(cornerCount - 1)]
                            & DT_STRAIGHTPATH_END)
                        == 0)
                {
                    return ArcDashNavigationStatus::InvalidPath;
                }

                mLastNavigationStatus
                    = static_cast<int>(DetourNavigator::Status::Success);
                output.pointCount = static_cast<std::size_t>(cornerCount);
                const float centreLift = halfHeightMetres
                    + NavigationSurfaceLiftMetres;
                for (std::size_t index = 0; index < output.pointCount;
                     ++index)
                {
                    const osg::Vec3f navPoint(corners[index * 3],
                        corners[index * 3 + 1], corners[index * 3 + 2]);
                    output.points[index] = toPortable(
                        DetourNavigator::fromNavMeshCoordinates(
                            settings.mRecast, navPoint),
                        1.0F / Constants::UnitsPerMeter);
                    output.points[index].z += centreLift;
                }
                output.points[0] = startCentreMetres;
                output.points[output.pointCount - 1]
                    = destinationCentreMetres;
                return ArcDashNavigationStatus::Success;
            }

            ArcDashHit sweepCapsule(const Vec3& fromCentreMetres,
                const Vec3& toCentreMetres, float radiusMetres,
                float halfHeightMetres) override
            {
                ArcDashHit result;
                mLastCollisionHit = false;
                if (!shapeMatches(radiusMetres, halfHeightMetres))
                {
                    result.fraction = -1.0F;
                    return result;
                }
                const MWPhysics::ActorShapeCastResult hit
                    = mPhysics.castActorShape(MWWorld::ConstPtr(mPlayer),
                        toOsg(fromCentreMetres, Constants::UnitsPerMeter),
                        toOsg(toCentreMetres, Constants::UnitsPerMeter),
                        ArcDashCollisionMask);
                result.hit = hit.mHit;
                result.fraction = hit.mFraction;
                result.surface = classifySurface(hit.mCollisionGroup);
                if (hit.mHit)
                {
                    result.positionMetres = toPortable(
                        hit.mHitPos, 1.0F / Constants::UnitsPerMeter);
                    result.normal = toPortable(hit.mHitNormal, 1.0F);
                }
                mLastCollisionHit = result.hit;
                return result;
            }

            int lastNavigationStatus() const
            {
                return mLastNavigationStatus;
            }

            std::size_t lastNavigationPointCount() const
            {
                return mLastNavigationPointCount;
            }

            bool lastCollisionHit() const
            {
                return mLastCollisionHit;
            }

        private:
            bool shapeMatches(float radiusMetres,
                float halfHeightMetres) const
            {
                return std::fabs(radiusMetres - mRadiusMetres)
                        <= ShapeToleranceMetres
                    && std::fabs(halfHeightMetres - mHalfHeightMetres)
                        <= ShapeToleranceMetres;
            }

            MWBase::World& mWorld;
            const MWPhysics::PhysicsSystem& mPhysics;
            MWWorld::Ptr mPlayer;
            float mRadiusMetres;
            float mHalfHeightMetres;
            bool mLastCollisionHit = false;
            int mLastNavigationStatus = -1;
            std::size_t mLastNavigationPointCount = 0;
        };

        class OpenMwArcDashRuntime
        {
        public:
            void update(float deltaSeconds, bool paused)
            {
                const GameplayConfigurationBinding configuration
                    = gameplayConfigurationBinding();
                if (!configuration.ready || configuration.generation == 0
                    || configuration.configuration.profile
                        != InputProfile::DualMove
                    || !isValid(configuration.configuration))
                {
                    stop();
                    return;
                }

                const MWBase::Environment& environment
                    = MWBase::Environment::get();
                MWBase::World& world = *environment.getWorld();
                MWWorld::Ptr player = world.getPlayerPtr();
                if (player.isEmpty() || !player.isInCell())
                {
                    stop();
                    return;
                }
                const MWPhysics::RayCastingInterface* rayCasting
                    = world.getRayCasting();
                if (rayCasting == nullptr)
                {
                    stop();
                    return;
                }
                const auto* physics
                    = static_cast<const MWPhysics::PhysicsSystem*>(rayCasting);
                if (physics->getActor(player) == nullptr)
                {
                    stop();
                    return;
                }

                const osg::Vec3f halfExtents = physics->getHalfExtents(player);
                const float radiusMetres
                    = std::max(halfExtents.x(), halfExtents.y())
                    / Constants::UnitsPerMeter;
                const float halfHeightMetres
                    = halfExtents.z() / Constants::UnitsPerMeter;
                if (!std::isfinite(radiusMetres)
                    || !std::isfinite(halfHeightMetres)
                    || radiusMetres <= 0.0F
                    || halfHeightMetres < radiusMetres)
                {
                    stop();
                    return;
                }

                if (!mController.started()
                    || mConfigurationGeneration
                        != configuration.generation
                    || std::fabs(radiusMetres - mRadiusMetres)
                        > ShapeToleranceMetres
                    || std::fabs(halfHeightMetres - mHalfHeightMetres)
                        > ShapeToleranceMetres)
                {
                    start(configuration, player, radiusMetres,
                        halfHeightMetres);
                    if (!mController.started())
                        return;
                }

                const GameplaySidebandBinding sideband
                    = gameplaySidebandBinding();
                if (sideband.published
                    && sideband.sequence != mLastSidebandSequence)
                    mStaleSidebandSeconds = 0.0F;
                else if (std::isfinite(deltaSeconds) && deltaSeconds > 0.0F)
                    mStaleSidebandSeconds += std::min(deltaSeconds, 1.0F);
                mLastSidebandSequence = sideband.sequence;
                const bool sidebandReady = sideband.published
                    && mStaleSidebandSeconds
                        <= MaximumStaleSidebandSeconds
                    && sideband.configurationGeneration
                        == configuration.generation
                    && sideband.actions.nativeChannelsEnabled
                    && sideband.actions.profile == InputProfile::DualMove
                    && sideband.actions.status == RouteStatus::Ready
                    && sideband.actions.handPresentation.status
                        == HandPresentationStatus::Ready;

                const ESM::RefId worldspace
                    = player.getCell()->getCell()->getWorldSpace();
                const bool cellChanged
                    = mWorldspace.has_value() && *mWorldspace != worldspace;

                const bool guiMode
                    = environment.getWindowManager()->isGuiMode();
                const MWMechanics::CreatureStats& stats
                    = player.getClass().getCreatureStats(player);
                const bool movementAllowed = !paused && !guiMode
                    && environment.getInputManager()->getControlSwitch(
                        "playercontrols")
                    && !stats.isDead() && !stats.isParalyzed()
                    && !stats.getKnockedDown();

                ArcDashFrameInput input;
                input.intent.arcDashAim
                    = sidebandReady && sideband.actions.arcDashAim;
                input.intent.arcDashCommit
                    = sidebandReady && sideband.actions.arcDashCommit;
                if (input.intent.arcDashAim)
                {
                    input.aimRay = selectArcDashAimRay(configuration.configuration, sideband.actions.handPresentation);
                    const MWRender::Camera* camera = world.getCamera();
                    if (input.aimRay.available && camera && camera->getTrackingPtr() == player)
                    {
                        // The tracked position is the player's camera/head node in first person,
                        // and the player's tracking point in third person, independent of camera distance.
                        const osg::Vec3d eye = camera->getTrackedPosition() / Constants::UnitsPerMeter;
                        const Vec3 eyeMetres { float(eye.x()), float(eye.y()), float(eye.z()) };
                        input.aimRay = openMwArcDashWorldRay(input.aimRay, eyeMetres,
                            player.getRefData().getPosition().rot[2]);
                    }
                    else
                        input.aimRay.available = false;
                }
                input.playerCapsuleCentreMetres = toPortable(
                    physics->getCollisionObjectPosition(player),
                    1.0F / Constants::UnitsPerMeter);
                input.deltaSeconds = deltaSeconds;
                input.devicesReady = sidebandReady;
                input.movementAllowed = movementAllowed;
                input.menuOpen = paused || guiMode;
                input.cellChanged = cellChanged;

                OpenMwArcDashWorld adapter(world, *physics, player,
                    radiusMetres, halfHeightMetres);
                const ArcDashOutput output
                    = mController.update(input, adapter);
                if (output.renderPreview && output.preview.aimPointCount >= 2)
                {
                    auto* rendering = world.getRenderingManager();
                    auto* root = rendering ? rendering->getLightRoot() : nullptr;
                    if (root)
                        mPreview.update(*root, output.preview, Constants::UnitsPerMeter, MWRender::Mask_Effect,
                            [](osg::Geode& marker) {
                                MWBase::Environment::get().getResourceSystem()->getSceneManager()->recreateShaders(&marker);
                            });
                    else
                        mPreview.hide();
                }
                else
                    mPreview.hide();

                const bool observed = mHavePreviousCentre
                    && (input.playerCapsuleCentreMetres.x
                            != mPreviousCentre.x
                        || input.playerCapsuleCentreMetres.y
                            != mPreviousCentre.y
                        || input.playerCapsuleCentreMetres.z
                            != mPreviousCentre.z);

                bool queued = false;
                if (output.queueOrdinaryMovement)
                {
                    Vec3 localVelocity;
                    Vec3 worldVelocity
                        = output.requestedWorldVelocityMetresPerSecond;
                    if (!world.isSwimming(player) && !world.isFlying(player))
                        worldVelocity.z = 0.0F;
                    const float yaw
                        = player.getRefData().getPosition().rot[2];
                    if (openMwArcDashLocalVelocity(
                            worldVelocity, yaw, Constants::UnitsPerMeter,
                            localVelocity))
                    {
                        world.queueMovement(player, toOsg(localVelocity, 1.0F));
                        queued = true;
                    }
                }

                if (output.event != ArcDashEvent::None
                    || output.phase != ArcDashPhase::Idle || queued)
                {
                    std::printf(
                        "OPENMW_PS3_ARCDASH_FRAME s=1 g=%u q=%llu p=%u s=%u e=%u c=%u t=%u a=%u d=%d n=%u r=%u qd=%u o=%u h=%u v=%u b=%u i=%u x=0 f=0\n",
                        configuration.generation,
                        static_cast<unsigned long long>(sideband.sequence),
                        static_cast<unsigned>(output.phase),
                        static_cast<unsigned>(output.status),
                        static_cast<unsigned>(output.event),
                        static_cast<unsigned>(output.cancelReason),
                        static_cast<unsigned>(output.preview.status),
                        static_cast<unsigned>(
                            output.preview.aimPointCount),
                        adapter.lastNavigationStatus(),
                        static_cast<unsigned>(
                            adapter.lastNavigationPointCount()),
                        output.queueOrdinaryMovement ? 1U : 0U,
                        queued ? 1U : 0U,
                        observed ? 1U : 0U,
                        adapter.lastCollisionHit() ? 1U : 0U,
                        output.playerVisible ? 1U : 0U,
                        output.screenBlackout ? 1U : 0U,
                        output.instantRelocation ? 1U : 0U);
                }

                mPreviousCentre = input.playerCapsuleCentreMetres;
                mHavePreviousCentre = true;
                mWorldspace = worldspace;
            }

            void stop()
            {
                mPreview.hide();
                if (mController.started())
                    mController.stop();
            }

        private:
            void start(const GameplayConfigurationBinding& configuration,
                const MWWorld::Ptr& player, float radiusMetres,
                float halfHeightMetres)
            {
                mController.stop();
                ArcDashSettings settings;
                settings.capsuleRadiusMetres = radiusMetres;
                settings.capsuleHalfHeightMetres = halfHeightMetres;
                if (mController.start(configuration.configuration, settings)
                    != ArcDashStatus::Ready)
                    return;
                mConfigurationGeneration = configuration.generation;
                mRadiusMetres = radiusMetres;
                mHalfHeightMetres = halfHeightMetres;
                mWorldspace
                    = player.getCell()->getCell()->getWorldSpace();
                mHavePreviousCentre = false;
                mLastSidebandSequence = 0;
                mStaleSidebandSeconds = 0.0F;
                std::printf(
                    "OPENMW_PS3_ARCDASH_START s=1 g=%u\n",
                    configuration.generation);
            }

            ArcDashController mController;
            ArcDashScenePreview mPreview;
            std::optional<ESM::RefId> mWorldspace;
            Vec3 mPreviousCentre {};
            std::uint32_t mConfigurationGeneration = 0;
            float mRadiusMetres = 0.0F;
            float mHalfHeightMetres = 0.0F;
            float mStaleSidebandSeconds = 0.0F;
            std::uint64_t mLastSidebandSequence = 0;
            bool mHavePreviousCentre = false;
        };

        std::unique_ptr<OpenMwArcDashRuntime>& runtimeStorage()
        {
            static std::unique_ptr<OpenMwArcDashRuntime> runtime;
            return runtime;
        }
    }

    void updateOpenMwArcDash(float deltaSeconds, bool paused)
    {
        std::unique_ptr<OpenMwArcDashRuntime>& runtime = runtimeStorage();
        if (!runtime)
            runtime = std::make_unique<OpenMwArcDashRuntime>();
        runtime->update(deltaSeconds, paused);
    }

    void clearOpenMwArcDash()
    {
        runtimeStorage().reset();
    }
}
