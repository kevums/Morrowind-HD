    void Scene::updatePs3ExteriorReferenceResidency(float duration)
    {
        using Policy = OpenMWPS3::World::ExteriorTraversal;
        if (!mCurrentCell || !mCurrentCell->isExterior() || mPs3ChargenWorldSuspended)
            return;
        const float elapsed = std::isfinite(duration) ? std::clamp(duration, 0.f, .5f) : 0.f;
        for (auto& reference : mPs3ExteriorReferences)
            reference.mRetry.update(elapsed);
        const osg::Vec3f position = mWorld.getPlayerPtr().getRefData().getPosition().asVec3();
        const float requested = Policy::distance(Settings::camera().mViewingDistance);
        const float loadRadius = Policy::loadRadius(requested);
        const float retireRadius = Policy::retireRadius(requested);
        mPs3ExteriorResidencyElapsed += elapsed;
        const osg::Vec3f movement = position - mPs3ExteriorResidencyLastPosition;
        if (mPs3ExteriorResidencyElapsed < 0.f && movement.length2() < 64.f * 64.f)
            return;
        std::array<osg::Vec3f, 128> actorPositions;
        std::size_t actorCount = 0;
        bool actorOverflow = false;
        for (const auto& actor : mPs3ExteriorReferences)
        {
            if (!actor.mResident || !actor.mPtr.getClass().isActor()) continue;
            if (actorCount == actorPositions.size()) { actorOverflow = true; break; }
            actorPositions[actorCount++] = actor.mPtr.getRefData().getPosition().asVec3();
        }
        const auto distance = [&](const Ptr& ptr) {
            const osg::Vec3f delta = ptr.getRefData().getPosition().asVec3() - position;
            return std::sqrt(delta.x() * delta.x() + delta.y() * delta.y());
        };
        const auto edgeDistance = [&](const Ps3ExteriorReferenceResidency& reference) {
            return std::max(0.f, distance(reference.mPtr) - reference.mBoundsRadius);
        };
        const auto collisionNeeded = [&](const Ps3ExteriorReferenceResidency& reference) {
            if (edgeDistance(reference) <= Policy::PhysicsRadius)
                return true;
            // Nearby actors also need solid ground/buildings, even beyond the player.
            if (actorOverflow) return true;
            for (std::size_t i = 0; i < actorCount; ++i)
            {
                const auto offset = actorPositions[i] - reference.mPtr.getRefData().getPosition().asVec3();
                const float range = reference.mBoundsRadius + 512.f;
                if (offset.x() * offset.x() + offset.y() * offset.y() <= range * range)
                    return true;
            }
            return false;
        };
        unsigned retired = 0, demoted = 0, activated = 0, promoted = 0, pending = 0;
        bool blocked = false;
        for (auto& reference : mPs3ExteriorReferences)
        {
            if (!reference.mResident) continue;
            if (!mActiveCells.contains(reference.mCell) || reference.mPtr.mRef->isDeleted()
                || !reference.mPtr.getRefData().isEnabled() || edgeDistance(reference) > retireRadius)
            {
                removeObjectFromScene(reference.mPtr);
                ++retired;
            }
            else if (!reference.mVisualOnly && reference.mPtr.getType() == ESM::REC_STAT
                && !ps3ExteriorCollisionSkeleton(reference.mPtr)
                && edgeDistance(reference) > Policy::PhysicsRetirement && !collisionNeeded(reference))
            {
                if (const auto object = mPhysics->getObject(reference.mPtr))
                {
                    if (object->getShapeInstance()->mVisualCollisionType == Resource::VisualCollisionType::None)
                        mNavigator.removeObject(DetourNavigator::ObjectId(object), nullptr);
                    mPhysics->remove(reference.mPtr);
                }
                reference.mVisualOnly = true;
                ++demoted;
            }
        }
        const auto reclaim = [&]() {
            mRendering.flushUnrefQueueAndWait();
            // Native identities must not keep CPU geometry alive during cache expiry.
            OpenMWPS3::OSG::pruneNativeWorldResourceCache();
            mRendering.getResourceSystem()->updateCache(mRendering.getReferenceTime());
            OpenMWPS3::OSG::pruneNativeWorldResourceCache();
            malloc_trim(0);
            mPs3ExteriorResidencyElapsed = 0.f;
        };
        if (retired || demoted || mPs3ExteriorResidencyElapsed >= Policy::SweepSeconds)
            reclaim();

        struct Candidate { std::size_t index; float distance; bool promotion; };
        const auto less = [](const Candidate& a, const Candidate& b) {
            if (a.promotion != b.promotion) return a.promotion;
            return a.distance < b.distance;
        };
        OpenMWPS3::World::ExteriorCandidateQueue<Candidate, 32, decltype(less)> candidates(less);
        for (std::size_t i = 0; i < mPs3ExteriorReferences.size(); ++i)
        {
            const auto& reference = mPs3ExteriorReferences[i];
            if (!mActiveCells.contains(reference.mCell) || reference.mPtr.mRef->isDeleted()
                || !reference.mPtr.getRefData().isEnabled() || !reference.mRetry.ready()) continue;
            const float d = edgeDistance(reference);
            const bool promotion = reference.mResident && reference.mVisualOnly && collisionNeeded(reference);
            if (promotion || (!reference.mResident && d <= loadRadius))
                candidates.push({i, d, promotion});
        }
        pending = static_cast<unsigned>(candidates.eligible());
        Ps3ExteriorHeapBackend heapBackend;
        const auto started = std::chrono::steady_clock::now();
        unsigned attempted = 0;
        for (const auto& candidate : candidates)
        {
            auto& reference = mPs3ExteriorReferences[candidate.index];
            const bool visualOnly = reference.mPtr.getType() == ESM::REC_STAT
                && !ps3ExteriorCollisionSkeleton(reference.mPtr) && !collisionNeeded(reference);
            // The normal insertion reserve covers every visible reference.
            // Spend the extra preparation budget only outside the fog endpoint;
            // an arbitrary 2,048-unit cutoff must not starve visible scenery.
            const bool preparingOnly = candidate.distance > requested && !candidate.promotion;
            auto heap = heapBackend.sample();
            if (!Policy::admit(heap, preparingOnly))
            {
                // Prefer the nearest missing object. Scenery retired here stays
                // registered and can return; actors and nearby collision stay intact.
                for (unsigned n = 0; n < 8; ++n)
                {
                    Ps3ExteriorReferenceResidency* farthest = nullptr;
                    float farthestDistance = std::max(Policy::PhysicsRetirement, candidate.distance + 768.f);
                    for (auto& resident : mPs3ExteriorReferences)
                    {
                        if (!resident.mResident || resident.mPtr.getClass().isActor()
                            || ps3ExteriorCollisionSkeleton(resident.mPtr)) continue;
                        const float d = edgeDistance(resident);
                        if (d > farthestDistance && !collisionNeeded(resident))
                        { farthest = &resident; farthestDistance = d; }
                    }
                    if (!farthest) break;
                    removeObjectFromScene(farthest->mPtr);
                    ++retired;
                }
                reclaim();
                heap = heapBackend.sample();
                if (!Policy::admit(heap, preparingOnly)) { blocked = true; break; }
            }
            ++attempted;
            try
            {
                // Pure statics can be drawn far away without constructing every
                // distant Bullet shape. Promote them before player/actor contact.
                if (candidate.promotion)
                {
                    const auto model = getModel(reference.mPtr);
                    if (!model.empty())
                        reference.mPtr.getClass().insertObject(reference.mPtr, model,
                            makeDirectNodeRotation(reference.mPtr), *mPhysics);
                    addObject(reference.mPtr, mWorld, *mPhysics, mLowestPoint, false, mNavigator);
                    updateObjectScale(reference.mPtr);
                    reference.mVisualOnly = false;
                    ++promoted;
                }
                else if (visualOnly)
                {
                    addObject(reference.mPtr, mWorld, mPagedRefs, *mPhysics, mRendering, true);
                    updateObjectScale(reference.mPtr);
                    reference.mResident = true;
                    reference.mVisualOnly = true;
                    ++activated;
                }
                else
                {
                    addObjectToScene(reference.mPtr);
                    if (reference.mResident) ++activated;
                }
                if (reference.mResident)
                {
                    reference.mRetry.reset();
                    if (auto* node = reference.mPtr.getRefData().getBaseNode())
                        reference.mBoundsRadius = std::clamp(node->getBound().radius(), 0.f, 4096.f);
                }
                else reference.mRetry.failed();
            }
            catch (const std::exception& e)
            {
                Log(Debug::Error) << "PS3 exterior insertion failed for " << reference.mPtr.getCellRef().getRefId()
                    << ": " << e.what();
                removeObjectFromScene(reference.mPtr);
                reference.mRetry.failed();
            }
            const auto microseconds = std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now() - started).count();
            if (attempted >= Policy::MaximumBatch || microseconds >= Policy::WorkMicroseconds) break;
        }
        if (activated || retired || promoted || demoted || blocked)
        {
            unsigned residents = 0, visual = 0, visiblePending = 0;
            float nearestPending = loadRadius + 1.f;
            for (const auto& ref : mPs3ExteriorReferences)
            {
                residents += ref.mResident; visual += ref.mResident && ref.mVisualOnly;
                if (!ref.mResident && mActiveCells.contains(ref.mCell)
                    && !ref.mPtr.mRef->isDeleted() && ref.mPtr.getRefData().isEnabled())
                {
                    const float d = edgeDistance(ref);
                    visiblePending += d <= requested;
                    nearestPending = std::min(nearestPending, d);
                }
            }
            const auto heap = heapBackend.sample();
            std::printf("OPENMW_PS3_WP1444_TRAVERSAL schema=1 requested=%.0f load=%.0f retire=%.0f "
                "residents=%u visual=%u registered=%llu activated=%u promoted=%u demoted=%u retired=%u "
                "pending=%u blocked=%u visible_pending=%u nearest_pending=%.0f kernel=%u "
                "heap_free=%llu heap_credit=%llu x=%.3f y=%.3f\n",
                double(requested), double(loadRadius), double(retireRadius), residents, visual,
                static_cast<unsigned long long>(mPs3ExteriorReferences.size()), activated, promoted, demoted, retired,
                pending, unsigned(blocked), visiblePending, double(nearestPending), heap.kernelFree,
                static_cast<unsigned long long>(heap.free),
                static_cast<unsigned long long>(Policy::reusable(heap)), double(position.x()), double(position.y()));
        }
        mPs3ExteriorResidencyLastPosition = position;
        mPs3ExteriorResidencyPositionInitialized = true;
        if (blocked && activated == 0 && promoted == 0)
            mPs3ExteriorResidencyElapsed = -.1f;
    }
