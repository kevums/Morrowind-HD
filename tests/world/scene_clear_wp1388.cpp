// Exercise the actual engine clear body with modeled cache/deferred ownership.
#include <cassert>
#include <cstdio>
#include <limits>
#include <memory>
#include <set>
#include <string>
#include <vector>

static std::vector<std::string> events;
static int live = 0, pending = 0, cached = 0;
static void event(const char* name) { events.emplace_back(name); }
static void reportPs3SceneClearMemory(const char* name) { event(name); }
static int malloc_trim(int) { assert(live == 0 && pending == 0 && cached == 0); event("trim"); return 0; }
namespace OpenMWPS3::OSG {
struct Resources { bool sinkPresent = true; unsigned geometryResidents=1, textureResidents=2;
    std::size_t geometryNativeBytes=100, textureNativeBytes=200, transientReadbackBytes=0;
    bool transientReadbackReleased=false; };
static Resources clearNativeWorldResourceCache() { assert(live==0); event("native"); return {}; }
}
struct ResourceSystem {
    void clearCache() { assert(live==0 && pending==0); cached=0; event("resources"); }
};
struct Rendering {
    ResourceSystem resources;
    std::size_t clearTerrainViewCache() { assert(live==0); event("views"); return 2; }
    std::size_t flushUnrefQueueAndWait() { assert(live==0); int n=pending; pending=0; event("unrefs"); return n; }
    ResourceSystem* getResourceSystem() { return &resources; }
};
struct Guard { ~Guard() { event("guard_release"); } };
struct Navigator { std::unique_ptr<Guard> makeUpdateGuard() { event("guard"); return std::make_unique<Guard>(); } };
struct Preloader { void clear() { assert(live==0); event("preloader"); } };
struct Scene {
    Navigator mNavigator;
    Rendering mRendering;
    std::set<int*> mActiveCells;
    int* mCurrentCell = nullptr;
    float mLowestPoint = -1;
    std::unique_ptr<Preloader> mPreloader = std::make_unique<Preloader>();
    bool mPs3ChargenWorldSuspended = true, mPs3StationaryLocalSettlingArmed = true;
    void unloadCell(int* cell, Guard* guard) {
        assert(guard); assert(mActiveCells.erase(cell)==1); --live; ++pending; event("unload");
    }
    void clear();
};
#include WP1388_BODY

int main() {
    Scene scene;
    int cells[3] {};
    for (int count : {3, 0, 2}) {
        for (int i=0; i<count; ++i) scene.mActiveCells.insert(cells+i);
        scene.mCurrentCell = count ? cells : nullptr;
        scene.mLowestPoint=-5;
        scene.mPs3ChargenWorldSuspended=scene.mPs3StationaryLocalSettlingArmed=true;
        live=count; pending=2; cached=4; events.clear();
        scene.clear();
        assert(scene.mActiveCells.empty() && !scene.mCurrentCell);
        assert(scene.mLowestPoint==std::numeric_limits<float>::max());
        std::vector<std::string> expected;
#if defined(__PSL1GHT__)
        expected.push_back("begin");
#endif
        expected.push_back("guard");
        for(int i=0;i<count;++i) expected.push_back("unload");
        expected.insert(expected.end(), {"guard_release","preloader"});
#if defined(__PSL1GHT__)
        expected.insert(expected.end(), {"cells_unloaded","native","native_cache_cleared",
            "views","terrain_views_cleared","unrefs","unrefs_drained","resources",
            "resource_caches_cleared","trim","allocator_trimmed"});
        assert(!scene.mPs3ChargenWorldSuspended && !scene.mPs3StationaryLocalSettlingArmed);
#endif
        const bool passed=events==expected;
        std::printf("WP1388_CASE cells=%d passed=%d pending=%d cached=%d\n",count,passed,pending,cached);
        if (!passed) return 1;
#if defined(__PSL1GHT__)
        assert(pending==0 && cached==0);
#else
        assert(pending==count+2 && cached==4);
#endif
    }
    return 0;
}
