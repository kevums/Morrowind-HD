#pragma once

#include <BulletCollision/CollisionDispatch/btDefaultCollisionConfiguration.h>

namespace OpenMWPS3::Physics
{
    // These are initial pool capacities, not collision limits. Keep Bullet's
    // dispatcher defaults so overflow continues through its heap fallback.
    inline constexpr int PreallocatedCollisionEntries = 512;

    inline btDefaultCollisionConstructionInfo collisionPoolConfiguration()
    {
        btDefaultCollisionConstructionInfo info;
        info.m_defaultMaxPersistentManifoldPoolSize = PreallocatedCollisionEntries;
        info.m_defaultMaxCollisionAlgorithmPoolSize = PreallocatedCollisionEntries;
        return info;
    }
}
