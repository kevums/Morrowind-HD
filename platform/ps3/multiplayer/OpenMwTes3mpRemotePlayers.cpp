#include "OpenMwTes3mpRemotePlayers.hpp"

#include "Tes3mpGameplayBridge.hpp"
#include "Tes3mpRemoteActorMotion.hpp"
#include "Tes3mpRemotePlayerRegistry.hpp"
#include "../osg/OsgRenderLeafBridge.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <stdexcept>

#include <osg/StateSet>
#include <osg/Vec3f>

#include <components/esm/util.hpp>
#include <components/esm/statstate.hpp>
#include <components/esm3/loadbody.hpp>
#include <components/esm3/loadcell.hpp>
#include <components/esm3/loadnpc.hpp>
#include <components/esm3/loadrace.hpp>
#include <components/sceneutil/positionattitudetransform.hpp>

#include <apps/openmw/mwbase/environment.hpp>
#include <apps/openmw/mwbase/world.hpp>
#include <apps/openmw/mwmechanics/movement.hpp>
#include <apps/openmw/mwmechanics/creaturestats.hpp>
#include <apps/openmw/mwmechanics/stat.hpp>
#include <apps/openmw/mwworld/cellstore.hpp>
#include <apps/openmw/mwworld/class.hpp>
#include <apps/openmw/mwworld/esmstore.hpp>
#include <apps/openmw/mwworld/manualref.hpp>
#include <apps/openmw/mwworld/ptr.hpp>
#include <apps/openmw/mwworld/scene.hpp>
#include <apps/openmw/mwworld/worldmodel.hpp>

namespace OpenMWPS3::Tes3mp
{
    namespace
    {
        constexpr std::size_t MaximumDisplayNameBytes = 256;
        constexpr std::size_t MaximumModelBytes = 1024;
        constexpr std::size_t MaximumRecordIdBytes = 256;
        constexpr std::size_t MaximumCellNameBytes = 1024;
        constexpr const char* RemoteActorSceneMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp896_remote_actor_scene.txt";
        constexpr const char* RemoteActorUpdateMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp897_remote_actor_update.txt";
        constexpr const char* RemoteActorDisconnectMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp897_remote_actor_disconnect.txt";
        constexpr const char* SustainedActorSentinelPath
            = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp1051-sustained-actor.enabled";
        constexpr const char* SustainedActorEndMarkerPath
            = "/dev_hdd0/tmp/openmw_ps3_wp1051_sustained_actor_end.txt";
        constexpr unsigned SustainedActorExpectedUpdates = 6;

        struct ActorEntry
        {
            ESM::RefId recordId;
            MWWorld::Ptr ptr;
            RemotePlayerSnapshot snapshot;
            std::uint64_t guid = 0;
            std::uint64_t failedRevision = 0;
            std::uint64_t deferredRevision = 0;
            PlayerTransform createdTransform;
            PlayerStatsDynamic createdStatsDynamic;
            PlayerTransform sustainedReportedTransform;
            PlayerStatsDynamic sustainedReportedStatsDynamic;
            unsigned sustainedUpdateEpoch = 0;
            bool occupied = false;
            bool hasSnapshot = false;
            bool hasActor = false;
            bool baseInfoDirty = false;
            bool createdHasStatsDynamic = false;
            bool lifecycleUpdateReported = false;
            bool sustainedReportedHasStatsDynamic = false;
        };

        std::array<ActorEntry, MaximumRemotePlayers> sEntries;
        OpenMwRemotePlayerStats sStats;
        bool sHadBoundSession = false;
        bool sSustainedActorTraceEnabled = false;

        bool fileExists(const char* const path) noexcept
        {
            std::FILE* const file = std::fopen(path, "rb");
            if (file == nullptr)
                return false;
            static_cast<void>(std::fclose(file));
            return true;
        }

        bool sameBaseInfo(
            const PlayerBaseInfo& left, const PlayerBaseInfo& right)
        {
            return left.name == right.name && left.model == right.model
                && left.race == right.race && left.hair == right.hair
                && left.head == right.head && left.flags == right.flags
                && left.birthsign == right.birthsign
                && left.resetStats == right.resetStats;
        }

        bool sameDynamicStats(const PlayerStatsDynamic& left,
            const PlayerStatsDynamic& right) noexcept
        {
            for (unsigned index = 0; index < left.stats.size(); ++index)
            {
                const PlayerDynamicStat& a = left.stats[index];
                const PlayerDynamicStat& b = right.stats[index];
                if (a.base != b.base || a.modifier != b.modifier
                    || a.current != b.current || a.damage != b.damage
                    || a.progress != b.progress)
                    return false;
            }
            return true;
        }

        bool isCompleteSnapshot(const RemotePlayerSnapshot& snapshot)
        {
            return snapshot.hasBaseInfo && snapshot.hasPosition
                && snapshot.hasCell;
        }

        bool isBoundedSnapshot(const RemotePlayerSnapshot& snapshot)
        {
            const PlayerBaseInfo& baseInfo = snapshot.baseInfo;
            return baseInfo.name.size() <= MaximumDisplayNameBytes
                && baseInfo.model.size() <= MaximumModelBytes
                && baseInfo.race.size() <= MaximumRecordIdBytes
                && baseInfo.hair.size() <= MaximumRecordIdBytes
                && baseInfo.head.size() <= MaximumRecordIdBytes
                && baseInfo.birthsign.size() <= MaximumRecordIdBytes
                && snapshot.cell.name.size() <= MaximumCellNameBytes
                && snapshot.cell.region.size() <= MaximumCellNameBytes
                && isFinitePlayerTransform(snapshot.position.transform)
                && isFinitePlayerTransform(snapshot.position.direction)
                && (!snapshot.hasStatsDynamic
                    || isFinitePlayerStatsDynamic(snapshot.statsDynamic));
        }

        ActorEntry* findEntry(const std::uint64_t guid)
        {
            for (ActorEntry& entry : sEntries)
            {
                if (entry.occupied && entry.guid == guid)
                    return &entry;
            }
            return nullptr;
        }

        ActorEntry* findOrCreateEntry(const std::uint64_t guid)
        {
            if (ActorEntry* entry = findEntry(guid))
                return entry;
            for (ActorEntry& entry : sEntries)
            {
                if (entry.occupied)
                    continue;
                const ESM::RefId recordId = entry.recordId;
                entry = {};
                entry.recordId = recordId;
                entry.occupied = true;
                entry.guid = guid;
                ++sStats.trackedPlayers;
                return &entry;
            }
            ++sStats.applyFailures;
            return nullptr;
        }

        void destroyActor(ActorEntry& entry) noexcept
        {
            if (!entry.hasActor)
                return;
            try
            {
                MWBase::Environment::get().getWorld()->deleteObject(entry.ptr);
            }
            catch (...)
            {
                ++sStats.applyFailures;
            }
            entry.ptr = {};
            entry.hasActor = false;
            if (sStats.engineReferences > 0)
                --sStats.engineReferences;
            ++sStats.actorDeletes;
        }

        void releaseEntry(ActorEntry& entry, const bool resetRecord) noexcept
        {
            destroyActor(entry);
            const ESM::RefId recordId = resetRecord ? ESM::RefId() : entry.recordId;
            entry = {};
            entry.recordId = recordId;
            if (sStats.trackedPlayers > 0)
                --sStats.trackedPlayers;
        }

        ESM::RefId packetRefId(const std::string& value)
        {
            return value.empty() ? ESM::RefId()
                                 : ESM::RefId::stringRefId(value);
        }

        void applyPacketRefIdIfPresent(const std::string& value,
            const MWWorld::Store<ESM::BodyPart>& store, ESM::RefId& destination)
        {
            const ESM::RefId candidate = packetRefId(value);
            if (!candidate.empty() && store.search(candidate) != nullptr)
                destination = candidate;
        }

        void prepareRecord(ActorEntry& entry)
        {
            MWBase::World& world
                = *MWBase::Environment::get().getWorld();
            MWWorld::ESMStore& store = world.getStore();
            const MWWorld::Ptr player = world.getPlayerPtr();
            const auto* playerNpc = player.get<ESM::NPC>();
            if (playerNpc == nullptr || playerNpc->mBase == nullptr)
                throw std::runtime_error("OpenMW player NPC base is unavailable");

            ESM::NPC npc = *playerNpc->mBase;
            const PlayerBaseInfo& baseInfo = entry.snapshot.baseInfo;
            npc.mName = baseInfo.name.empty() ? "TES3MP Player" : baseInfo.name;
            npc.mModel = baseInfo.model;
            npc.mFlags = baseInfo.flags;
            npc.mRecordFlags = 0;
            npc.mFaction = {};
            npc.mScript = {};
            npc.mInventory.mList.clear();
            npc.mSpells.mList.clear();
            npc.mTransport.mList.clear();
            npc.mAiPackage.mList.clear();
            npc.mAiData.blank();

            const ESM::RefId race = packetRefId(baseInfo.race);
            if (!race.empty() && store.get<ESM::Race>().search(race) != nullptr)
                npc.mRace = race;
            applyPacketRefIdIfPresent(
                baseInfo.hair, store.get<ESM::BodyPart>(), npc.mHair);
            applyPacketRefIdIfPresent(
                baseInfo.head, store.get<ESM::BodyPart>(), npc.mHead);

            if (entry.recordId.empty())
            {
                const ESM::NPC* record = store.insert<ESM::NPC>(npc);
                if (record == nullptr)
                    throw std::runtime_error("OpenMW rejected remote NPC record");
                entry.recordId = record->mId;
                ++sStats.recordCreates;
            }
            else
            {
                npc.mId = entry.recordId;
                if (store.overrideRecord<ESM::NPC>(npc) == nullptr)
                    throw std::runtime_error("OpenMW rejected remote NPC override");
                ++sStats.recordOverrides;
            }
        }

        MWWorld::CellStore* resolveCell(const PlayerCell& cell)
        {
            MWWorld::WorldModel& worldModel
                = *MWBase::Environment::get().getWorldModel();
            if ((cell.data.flags & ESM::Cell::Interior) != 0)
            {
                if (cell.name.empty())
                    return nullptr;
                return worldModel.findInterior(cell.name, false);
            }
            return &worldModel.getExterior(ESM::ExteriorCellLocation(
                cell.data.gridX, cell.data.gridY,
                ESM::Cell::sDefaultWorldspaceId), false);
        }

        ESM::Position targetPosition(const ActorEntry& entry)
        {
            ESM::Position position;
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                position.pos[axis]
                    = entry.snapshot.position.transform.position[axis];
                position.rot[axis]
                    = entry.snapshot.position.transform.rotation[axis];
            }
            return position;
        }

        bool exteriorPositionMatchesCell(const ActorEntry& entry)
        {
            if ((entry.snapshot.cell.data.flags & ESM::Cell::Interior) != 0)
                return true;
            const PlayerTransform& transform
                = entry.snapshot.position.transform;
            const ESM::ExteriorCellLocation location
                = ESM::positionToExteriorCellLocation(transform.position[0],
                    transform.position[1], ESM::Cell::sDefaultWorldspaceId);
            return location.mX == entry.snapshot.cell.data.gridX
                && location.mY == entry.snapshot.cell.data.gridY;
        }

        bool createActor(ActorEntry& entry, MWWorld::CellStore& cell)
        {
            if (!MWBase::Environment::get().getWorldScene()->isCellActive(cell))
            {
                if (entry.deferredRevision != entry.snapshot.revision)
                {
                    entry.deferredRevision = entry.snapshot.revision;
                    ++sStats.inactiveCellDeferrals;
                }
                return false;
            }
            if (!exteriorPositionMatchesCell(entry))
            {
                if (entry.deferredRevision != entry.snapshot.revision)
                {
                    entry.deferredRevision = entry.snapshot.revision;
                    ++sStats.invalidSnapshots;
                }
                return false;
            }

            prepareRecord(entry);
            MWBase::World& world = *MWBase::Environment::get().getWorld();
            MWWorld::ManualRef reference(world.getStore(), entry.recordId, 1);
            entry.ptr = world.placeObject(
                reference.getPtr(), &cell, targetPosition(entry));
            osg::Node* const baseNode = entry.ptr.getRefData().getBaseNode();
            if (baseNode == nullptr)
                throw std::runtime_error("OpenMW remote NPC has no scene node");
            baseNode->getOrCreateStateSet()->setName(
                OSG::Tes3mpRemoteActorStateSetName);
            entry.hasActor = true;
            entry.baseInfoDirty = false;
            entry.createdTransform = entry.snapshot.position.transform;
            entry.createdStatsDynamic = entry.snapshot.statsDynamic;
            entry.createdHasStatsDynamic = entry.snapshot.hasStatsDynamic;
            entry.lifecycleUpdateReported = false;
            entry.sustainedReportedTransform
                = entry.snapshot.position.transform;
            entry.sustainedReportedStatsDynamic
                = entry.snapshot.statsDynamic;
            entry.sustainedReportedHasStatsDynamic
                = entry.snapshot.hasStatsDynamic;
            entry.sustainedUpdateEpoch = 0;
            ++sStats.actorCreates;
            ++sStats.engineReferences;
            const auto writeMarker = [&entry](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SCENE schema=1 "
                    "guid=%llu actor_creates=%llu references=%u node=1\n",
                    static_cast<unsigned long long>(entry.guid),
                    static_cast<unsigned long long>(sStats.actorCreates),
                    sStats.engineReferences) > 0;
            };
            if (std::FILE* const marker
                = std::fopen(RemoteActorSceneMarkerPath, "wb"))
            {
                static_cast<void>(writeMarker(marker));
                static_cast<void>(std::fclose(marker));
            }
            static_cast<void>(writeMarker(stdout));
            std::fflush(stdout);
            return true;
        }

        void reloadBaseInfo(ActorEntry& entry)
        {
            MWBase::World& world = *MWBase::Environment::get().getWorld();
            world.disable(entry.ptr);
            prepareRecord(entry);
            world.enable(entry.ptr);
            ++sStats.baseInfoReloads;
        }

        PlayerTransform currentTransform(const ActorEntry& entry)
        {
            PlayerTransform transform;
            const ESM::Position& position
                = entry.ptr.getRefData().getPosition();
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                transform.position[axis] = position.pos[axis];
                transform.rotation[axis] = position.rot[axis];
            }
            return transform;
        }

        void applyDirection(ActorEntry& entry)
        {
            MWMechanics::Movement& movement
                = entry.ptr.getClass().getMovementSettings(entry.ptr);
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                movement.mPosition[axis]
                    = entry.snapshot.position.direction.position[axis];
                movement.mRotation[axis]
                    = entry.snapshot.position.direction.rotation[axis];
            }
            ++sStats.directionUpdates;
        }

        void applyStatsDynamic(ActorEntry& entry)
        {
            if (!entry.snapshot.hasStatsDynamic)
                return;
            MWMechanics::CreatureStats& creatureStats
                = entry.ptr.getClass().getCreatureStats(entry.ptr);
            for (unsigned index = 0;
                 index < entry.snapshot.statsDynamic.stats.size(); ++index)
            {
                const PlayerDynamicStat& source
                    = entry.snapshot.statsDynamic.stats[index];
                ESM::StatState<float> state;
                state.mBase = source.base;
                // TES3MP 0.8.1 writes the old OpenMW current-modified
                // absolute value. OpenMW 0.51 stores mMod as a delta.
                state.mMod = source.modifier - source.base;
                state.mCurrent = source.current;
                state.mDamage = source.damage;
                state.mProgress = source.progress;
                MWMechanics::DynamicStat<float> value;
                value.readState(state);
                creatureStats.setDynamic(index, value);
            }
            ++sStats.statsDynamicUpdates;
        }

        void reportLifecycleUpdateIfReady(ActorEntry& entry)
        {
            if (entry.lifecycleUpdateReported
                || !entry.snapshot.hasStatsDynamic)
                return;

            bool targetMoved = false;
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                if (std::fabs(entry.snapshot.position.transform.position[axis]
                        - entry.createdTransform.position[axis]) > 0.25F)
                {
                    targetMoved = true;
                    break;
                }
            }
            const bool statsChanged = !entry.createdHasStatsDynamic
                || !sameDynamicStats(entry.snapshot.statsDynamic,
                    entry.createdStatsDynamic);
            if (!targetMoved || !statsChanged)
                return;

            const PlayerTransform applied = currentTransform(entry);
            bool positionApplied = false;
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                if (std::fabs(applied.position[axis]
                        - entry.createdTransform.position[axis]) > 0.25F)
                {
                    positionApplied = true;
                    break;
                }
            }
            const float expectedHealth
                = entry.snapshot.statsDynamic.stats[0].current;
            const float appliedHealth = entry.ptr.getClass()
                .getCreatureStats(entry.ptr).getDynamic(0).getCurrent();
            const bool statsApplied
                = std::fabs(appliedHealth - expectedHealth) <= 0.01F;
            if (!positionApplied || !statsApplied)
                return;

            osg::Node* const baseNode = entry.ptr.getRefData().getBaseNode();
            if (baseNode == nullptr)
                throw std::runtime_error(
                    "updated OpenMW remote NPC has no scene node");
            baseNode->getOrCreateStateSet()->setName(
                OSG::Tes3mpRemoteActorUpdatedStateSetName);
            entry.lifecycleUpdateReported = true;
            ++sStats.lifecycleUpdates;
            const auto writeMarker = [&entry, &applied, expectedHealth,
                                         appliedHealth](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_TES3MP_REMOTE_ACTOR_UPDATE schema=1 "
                    "guid=%llu target_y=%.3f applied_y=%.3f "
                    "health_expected=%.3f health_applied=%.3f "
                    "interpolated_frames=%llu stats_updates=%llu passed=1\n",
                    static_cast<unsigned long long>(entry.guid),
                    entry.snapshot.position.transform.position[1],
                    applied.position[1], expectedHealth, appliedHealth,
                    static_cast<unsigned long long>(sStats.interpolatedFrames),
                    static_cast<unsigned long long>(sStats.statsDynamicUpdates))
                    > 0;
            };
            if (std::FILE* const marker
                = std::fopen(RemoteActorUpdateMarkerPath, "wb"))
            {
                static_cast<void>(writeMarker(marker));
                static_cast<void>(std::fclose(marker));
            }
            static_cast<void>(writeMarker(stdout));
            std::fflush(stdout);
        }

        void reportSustainedUpdateIfReady(ActorEntry& entry)
        {
            if (!sSustainedActorTraceEnabled
                || !entry.snapshot.hasStatsDynamic
                || entry.sustainedUpdateEpoch
                    >= SustainedActorExpectedUpdates)
                return;

            bool targetChanged = false;
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                if (std::fabs(entry.snapshot.position.transform.position[axis]
                        - entry.sustainedReportedTransform.position[axis])
                    > 0.25F)
                {
                    targetChanged = true;
                    break;
                }
            }
            const bool statsChanged
                = !entry.sustainedReportedHasStatsDynamic
                || !sameDynamicStats(entry.snapshot.statsDynamic,
                    entry.sustainedReportedStatsDynamic);
            if (!targetChanged || !statsChanged)
                return;

            const PlayerTransform applied = currentTransform(entry);
            bool positionApplied = true;
            for (unsigned axis = 0; axis < 3; ++axis)
            {
                if (std::fabs(applied.position[axis]
                        - entry.snapshot.position.transform.position[axis])
                    > 0.25F)
                {
                    positionApplied = false;
                    break;
                }
            }
            const float expectedHealth
                = entry.snapshot.statsDynamic.stats[0].current;
            const float appliedHealth = entry.ptr.getClass()
                .getCreatureStats(entry.ptr).getDynamic(0).getCurrent();
            const bool statsApplied
                = std::fabs(appliedHealth - expectedHealth) <= 0.01F;
            if (!positionApplied || !statsApplied)
                return;

            entry.sustainedReportedTransform
                = entry.snapshot.position.transform;
            entry.sustainedReportedStatsDynamic
                = entry.snapshot.statsDynamic;
            entry.sustainedReportedHasStatsDynamic = true;
            ++entry.sustainedUpdateEpoch;
            ++sStats.sustainedUpdates;

            char readyMarkerPath[160] {};
            const int readyMarkerLength = std::snprintf(readyMarkerPath,
                sizeof(readyMarkerPath),
                "/dev_hdd0/tmp/"
                "openmw_ps3_wp1051_sustained_actor_epoch_%u_ready.txt",
                entry.sustainedUpdateEpoch);
            const auto writeMarker = [&entry, &applied, expectedHealth,
                                         appliedHealth](std::FILE* output)
            {
                return std::fprintf(output,
                    "OPENMW_PS3_TES3MP_REMOTE_ACTOR_SUSTAINED_UPDATE "
                    "schema=1 guid=%llu epoch=%u target_y=%.3f "
                    "applied_y=%.3f health_expected=%.3f "
                    "health_applied=%.3f interpolated_frames=%llu "
                    "stats_updates=%llu passed=1\n",
                    static_cast<unsigned long long>(entry.guid),
                    entry.sustainedUpdateEpoch,
                    entry.snapshot.position.transform.position[1],
                    applied.position[1], expectedHealth, appliedHealth,
                    static_cast<unsigned long long>(
                        sStats.interpolatedFrames),
                    static_cast<unsigned long long>(
                        sStats.statsDynamicUpdates)) > 0;
            };
            if (readyMarkerLength > 0
                && static_cast<std::size_t>(readyMarkerLength)
                    < sizeof(readyMarkerPath))
            {
                if (std::FILE* const marker
                    = std::fopen(readyMarkerPath, "wb"))
                {
                    static_cast<void>(writeMarker(marker));
                    static_cast<void>(std::fclose(marker));
                }
            }
            static_cast<void>(writeMarker(stdout));
            std::fflush(stdout);
        }

        void updateActor(ActorEntry& entry, const float frameSeconds)
        {
            if (!entry.hasSnapshot || !isCompleteSnapshot(entry.snapshot)
                || entry.failedRevision == entry.snapshot.revision)
                return;

            MWWorld::CellStore* cell = resolveCell(entry.snapshot.cell);
            if (cell == nullptr)
            {
                if (entry.deferredRevision != entry.snapshot.revision)
                {
                    entry.deferredRevision = entry.snapshot.revision;
                    ++sStats.missingCellDeferrals;
                }
                destroyActor(entry);
                return;
            }
            if (!entry.hasActor && !createActor(entry, *cell))
                return;

            if (entry.baseInfoDirty)
            {
                reloadBaseInfo(entry);
                entry.baseInfoDirty = false;
            }

            MWBase::World& world = *MWBase::Environment::get().getWorld();
            const osg::Vec3f target(
                entry.snapshot.position.transform.position[0],
                entry.snapshot.position.transform.position[1],
                entry.snapshot.position.transform.position[2]);
            if (entry.ptr.getCell() != cell)
            {
                entry.ptr = world.moveObject(entry.ptr, cell, target);
                ++sStats.cellMoves;
            }

            const RemoteActorMotionStep step = stepRemoteActorMotion(
                currentTransform(entry), entry.snapshot.position.transform,
                frameSeconds);
            if (!step.valid)
            {
                ++sStats.invalidSnapshots;
                entry.failedRevision = entry.snapshot.revision;
                return;
            }
            entry.ptr = world.moveObject(entry.ptr, cell,
                osg::Vec3f(step.transform.position[0],
                    step.transform.position[1], step.transform.position[2]));
            world.rotateObject(entry.ptr,
                osg::Vec3f(step.transform.rotation[0], 0.0F,
                    step.transform.rotation[2]));
            if (step.snapped)
                ++sStats.teleports;
            else
                ++sStats.interpolatedFrames;
            applyDirection(entry);
            applyStatsDynamic(entry);
            reportLifecycleUpdateIfReady(entry);
            reportSustainedUpdateIfReady(entry);
        }

        void consumeSnapshots()
        {
            RemotePlayerSnapshot snapshot;
            while (consumeRemotePlayerSnapshotUpdate(snapshot))
            {
                ++sStats.snapshots;
                if (!isCompleteSnapshot(snapshot))
                {
                    ++sStats.incompleteSnapshots;
                    continue;
                }
                if (!isBoundedSnapshot(snapshot))
                {
                    ++sStats.invalidSnapshots;
                    continue;
                }
                ActorEntry* entry = findOrCreateEntry(snapshot.guid);
                if (entry == nullptr)
                    continue;
                const bool baseInfoChanged = entry->hasSnapshot
                    && !sameBaseInfo(
                        entry->snapshot.baseInfo, snapshot.baseInfo);
                entry->snapshot = snapshot;
                entry->hasSnapshot = true;
                entry->failedRevision = 0;
                if (baseInfoChanged && entry->hasActor)
                    entry->baseInfoDirty = true;
            }
        }

        void consumeDisconnects() noexcept
        {
            std::uint64_t guid = 0;
            while (consumeRemotePlayerDisconnect(guid))
            {
                ++sStats.disconnects;
                if (ActorEntry* entry = findEntry(guid))
                {
                    const bool hadActor = entry->hasActor;
                    const unsigned sustainedUpdates
                        = entry->sustainedUpdateEpoch;
                    releaseEntry(*entry, false);
                    const bool passed = hadActor && !entry->occupied
                        && !entry->hasActor;
                    if (passed)
                        ++sStats.lifecycleDisconnectRemovals;
                    const auto writeMarker
                        = [guid, passed](std::FILE* output)
                    {
                        return std::fprintf(output,
                            "OPENMW_PS3_TES3MP_REMOTE_ACTOR_DISCONNECT schema=1 "
                            "guid=%llu disconnects=%llu actor_deletes=%llu "
                            "references=%u tracked=%u passed=%d\n",
                            static_cast<unsigned long long>(guid),
                            static_cast<unsigned long long>(sStats.disconnects),
                            static_cast<unsigned long long>(sStats.actorDeletes),
                            sStats.engineReferences, sStats.trackedPlayers,
                            passed ? 1 : 0) > 0;
                    };
                    if (std::FILE* const marker = std::fopen(
                            RemoteActorDisconnectMarkerPath, "wb"))
                    {
                        static_cast<void>(writeMarker(marker));
                        static_cast<void>(std::fclose(marker));
                    }
                    static_cast<void>(writeMarker(stdout));
                    std::fflush(stdout);
                    if (sSustainedActorTraceEnabled)
                    {
                        const bool sustainedPassed = hadActor
                            && sustainedUpdates
                                == SustainedActorExpectedUpdates;
                        const auto writeSustainedEnd
                            = [guid, sustainedUpdates,
                                  sustainedPassed](std::FILE* output)
                        {
                            return std::fprintf(output,
                                "OPENMW_PS3_TES3MP_REMOTE_ACTOR_"
                                "SUSTAINED_END schema=1 guid=%llu "
                                "epochs=%u expected=%u passed=%d\n",
                                static_cast<unsigned long long>(guid),
                                sustainedUpdates,
                                SustainedActorExpectedUpdates,
                                sustainedPassed ? 1 : 0) > 0;
                        };
                        if (std::FILE* const marker = std::fopen(
                                SustainedActorEndMarkerPath, "wb"))
                        {
                            static_cast<void>(writeSustainedEnd(marker));
                            static_cast<void>(std::fclose(marker));
                        }
                        static_cast<void>(writeSustainedEnd(stdout));
                        std::fflush(stdout);
                    }
                }
            }
        }

        void clearEntries(const bool resetRecords) noexcept
        {
            for (ActorEntry& entry : sEntries)
            {
                if (entry.occupied)
                    releaseEntry(entry, resetRecords);
                else if (resetRecords)
                    entry.recordId = {};
            }
        }
    }

    void updateOpenMwRemotePlayers(const float frameSeconds) noexcept
    {
        const bool bound = gameplayBridgeStats().bound;
        if (!bound)
        {
            if (sHadBoundSession)
            {
                clearEntries(false);
                ++sStats.sessionClears;
            }
            sHadBoundSession = false;
            sSustainedActorTraceEnabled = false;
            return;
        }
        if (!sHadBoundSession)
        {
            sSustainedActorTraceEnabled
                = fileExists(SustainedActorSentinelPath);
            std::printf(
                "OPENMW_PS3_TES3MP_SUSTAINED_ACTOR_CONFIG schema=1 "
                "enabled=%u expected_updates=%u\n",
                sSustainedActorTraceEnabled ? 1U : 0U,
                SustainedActorExpectedUpdates);
            std::fflush(stdout);
        }
        sHadBoundSession = true;

        try
        {
            consumeDisconnects();
            consumeSnapshots();
            for (ActorEntry& entry : sEntries)
            {
                if (!entry.occupied)
                    continue;
                try
                {
                    updateActor(entry, frameSeconds);
                }
                catch (...)
                {
                    ++sStats.applyFailures;
                    entry.failedRevision = entry.snapshot.revision;
                    destroyActor(entry);
                }
            }
        }
        catch (...)
        {
            ++sStats.applyFailures;
        }
    }

    void resetOpenMwRemotePlayers() noexcept
    {
        clearEntries(true);
        sHadBoundSession = false;
        sSustainedActorTraceEnabled = false;
        ++sStats.worldResets;
    }

    OpenMwRemotePlayerStats openMwRemotePlayerStats() noexcept
    {
        return sStats;
    }
}
