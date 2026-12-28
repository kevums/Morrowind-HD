#include "objectcache.hpp"

#include <algorithm>
#include <cstdio>
#include <string>
#include <vector>

using Cache = Resource::GenericObjectCache<std::string>;
static int failures = 0;
static int checks = 0;

static void check(bool value, const char* name)
{
    ++checks;
    failures += !value;
    std::printf("WP1314_CACHE_CHECK name=%s passed=%d\n", name, value ? 1 : 0);
}

int main()
{
    {
        Cache cache;
        osg::ref_ptr<osg::Node> live = new osg::Node;
        cache.addEntryToObjectCache("live", live.get());
        cache.update(10.0, 0.0);
        check(cache.getRefFromObjectCache("live").get() == live.get(), "zero_expiry_keeps_live_identity");
        live = nullptr;
        cache.update(11.0, 0.0);
        check(cache.getStats().mSize == 0, "zero_expiry_releases_after_last_owner");
    }
    {
        Cache cache;
        std::vector<osg::ref_ptr<osg::Object>> owners;
        unsigned loads = 0;
        for (unsigned i = 0; i < 5; ++i)
        {
            auto object = cache.getRefFromObjectCache("shared_mesh");
            if (!object)
            {
                object = new osg::Node;
                ++loads;
                cache.addEntryToObjectCache("shared_mesh", object.get());
            }
            owners.push_back(object);
            object = nullptr;
            cache.update(10.0 + i, 0.0);
        }
        check(loads == 1, "successive_live_users_load_once");
        check(std::all_of(owners.begin(), owners.end(), [&](const auto& object) {
            return object == owners.front();
        }), "successive_live_users_share_identity");
        owners.clear();
        cache.update(20.0, 0.0);
        check(cache.getStats().mSize == 0, "shared_resource_expires_after_all_owners");
    }
    {
        Cache cache;
        cache.addEntryToObjectCache("unused", new osg::Node);
        cache.update(10.0, 0.0);
        check(cache.getStats().mSize == 0, "unused_zero_expiry_releases_immediately");
    }
    {
        Cache cache;
        osg::ref_ptr<osg::Node> live = new osg::Node;
        cache.addEntryToObjectCache("positive", live.get());
        cache.update(10.0, 2.0);
        cache.update(15.0, 2.0);
        check(cache.getRefFromObjectCache("positive").get() == live.get(), "positive_expiry_keeps_live_identity");
        live = nullptr;
        cache.update(16.0, 2.0);
        check(cache.getStats().mSize == 1, "unused_positive_expiry_respects_delay");
        cache.update(17.0, 2.0);
        check(cache.getStats().mSize == 0, "unused_positive_expiry_releases_at_boundary");
    }
    {
        Cache cache;
        cache.addEntryToObjectCache("new", new osg::Node);
        cache.update(10.0, 2.0);
        check(cache.getStats().mSize == 1, "new_unused_positive_expiry_initializes_time");
        cache.update(12.0, 2.0);
        check(cache.getStats().mSize == 0, "new_unused_positive_expiry_eventually_releases");
    }
    {
        Cache cache;
        osg::ref_ptr<osg::Node> live = new osg::Node;
        cache.addEntryToObjectCache("explicit", live.get());
        cache.clear();
        check(cache.getStats().mSize == 0 && live->referenceCount() == 1, "explicit_clear_preserves_external_owner");
    }
    {
        Cache cache;
        cache.addEntryToObjectCache("missing", nullptr);
        cache.update(10.0, 2.0);
        const auto missing = cache.getRefFromObjectCacheOrNone("missing");
        check(missing.has_value() && !*missing, "negative_cache_retains_null_with_delay");
        cache.update(12.0, 2.0);
        check(!cache.getRefFromObjectCacheOrNone("missing"), "negative_cache_expires_at_boundary");
        cache.addEntryToObjectCache("missing", nullptr);
        cache.update(13.0, 0.0);
        check(cache.getStats().mSize == 0, "negative_cache_zero_expiry_unchanged");
    }
    std::printf("WP1314_CACHE_RESULT checks=%d failures=%d\n", checks, failures);
    return failures ? 1 : 0;
}
