#include "OsgPrimitiveValidationCache.hpp"

// Reuse the established scene constructors and assertion helpers; its ordinary
// extraction suite also runs against these same production objects below.
#define main originalExtractionSuite
#include "test_osg_render_leaf_bridge.cpp"
#undef main

#include <new>

namespace
{
    using Cache = OpenMWPS3::OSG::PrimitiveValidationCache;
    using Elements = osg::DrawElementsUShort;
    struct PlacementElements final : Elements
    {
        using Elements::Elements;
        ~PlacementElements() override = default;
    };

    void testVersionsAndLifetime()
    {
        Cache cache;
        const unsigned short good[] { 0, 1, 2 };
        osg::ref_ptr<Elements> indices = new Elements(GL_TRIANGLES, 3, good);
        require(cache.inRange(*indices, 3), "cold indices pass");
        require(cache.inRange(*indices, 3) && cache.stats().hits == 1, "unchanged version reuses validation");
        (*indices)[2] = 3;
        indices->dirty();
        require(!cache.inRange(*indices, 3), "same-size dirty index rejects");
        (*indices)[2] = 2;
        indices->dirty();
        require(cache.inRange(*indices, 3), "corrected dirty indices recover");
        require(!cache.inRange(*indices, 2), "shrinking vertex array revalidates");
        require(cache.inRange(*indices, 4), "growing vertex array revalidates");
        auto scans = cache.stats().scans;
        indices->reserve(indices->capacity() + 64);
        require(cache.inRange(*indices, 4) && cache.stats().scans == scans + 1,
            "storage relocation revalidates even without dirty");
        indices->push_back(9);
        require(!cache.inRange(*indices, 4), "size change revalidates even without dirty");
        indices->pop_back();
        require(cache.inRange(*indices, 4), "size restored after rejection is validated again");

        // Reuse precisely the same address and dirty count. The old observer
        // must expire; comparing raw addresses alone would accept bad indices.
        alignas(PlacementElements) unsigned char storage[sizeof(PlacementElements)];
        auto* first = new (storage) PlacementElements(GL_TRIANGLES, 3, good);
        require(cache.inRange(*first, 3), "first placement lifetime is valid");
        first->~PlacementElements();
        const unsigned short bad[] { 0, 1, 8 };
        auto* second = new (storage) PlacementElements(GL_TRIANGLES, 3, bad);
        require(!cache.inRange(*second, 3), "reused object address cannot reuse expired lifetime");
        second->~PlacementElements();

        std::vector<osg::ref_ptr<Elements>> many;
        for (unsigned i = 0; i < Cache::Capacity * 4; ++i)
        {
            many.push_back(new Elements(GL_TRIANGLES, 3, good));
            require(cache.inRange(*many.back(), 3), "capacity collisions preserve valid draws");
        }
        require(cache.stats().replacements > 0, "bounded capacity eviction exercised");
        for (auto& item : many)
        {
            (*item)[2] = 8;
            item->dirty();
            require(!cache.inRange(*item, 3), "capacity churn cannot hide changed invalid indices");
        }
        require(cache.stats().requests == cache.stats().hits + cache.stats().scans,
            "each request either scans or hits");
        std::cout << "WP1337_CACHE_VERSION_LIFETIME_PASS capacity=" << Cache::Capacity
                  << " bytes=" << sizeof(Cache) << '\n';
    }

    void testCachedExtractionMatchesOriginal()
    {
        namespace Bridge = OpenMWPS3::OSG;
        Scene scene;
        osg::ref_ptr<osgUtil::RenderBin> bin = new osgUtil::RenderBin;
        auto* leaf = scene.addLeaf("mutation");
        bin->getRenderLeafList().push_back(leaf);
        auto* geometry = leaf->_drawable->asGeometry();
        auto* indices = dynamic_cast<Elements*>(geometry->getPrimitiveSet(0));
        auto* positions = dynamic_cast<osg::Vec3Array*>(geometry->getVertexArray());
        Cache cache;
        unsigned comparisons = 0;
        auto compare = [&](RejectReason expected) {
            CollectingSink before, after;
            osg::ref_ptr<osg::State> a = new osg::State, b = new osg::State;
            osgUtil::RenderLeaf* previousA = nullptr;
            osgUtil::RenderLeaf* previousB = nullptr;
            auto control = Bridge::extractRenderBin(*bin, *a, previousA, before);
            auto candidate = Bridge::extractRenderBinCached(*bin, *b, previousB, after, cache);
            require(control.passed == candidate.passed && control.aborted == candidate.aborted
                && control.leavesRejected == candidate.leavesRejected && control.drawsEmitted == candidate.drawsEmitted,
                "cached extraction retains control outcomes");
            require(before.names == after.names && before.rejections.size() == after.rejections.size()
                && previousA == previousB && a->getStateSetStackSize() == b->getStateSetStackSize(),
                "cached extraction retains ordering and state continuation");
            if (expected == RejectReason::None)
            {
                require(after.draws.size() == 1 && after.rejections.empty(), "valid mutation still draws");
                require(Bridge::resolvedDrawMatrixHash(before.draws[0]) == Bridge::resolvedDrawMatrixHash(after.draws[0])
                    && before.draws[0].primitives == after.draws[0].primitives
                    && before.draws[0].count == after.draws[0].count,
                    "cached validation retains resolved draw inputs");
            }
            else require(after.draws.empty() && after.rejections.size() == 1
                && before.rejections[0].reason == expected && after.rejections[0].reason == expected,
                "cached validation retains exact rejection");
            clearStateStack(*a); clearStateStack(*b);
            ++comparisons;
        };
        compare(RejectReason::None);
        compare(RejectReason::None);
        require(cache.stats().hits == 1, "native extraction actually reaches the cache");
        (*indices)[2] = 3; indices->dirty(); compare(RejectReason::IndexOutOfRange);
        (*indices)[2] = 2; indices->dirty(); compare(RejectReason::None);
        positions->resize(2); positions->dirty(); compare(RejectReason::IndexOutOfRange);
        positions->resize(3); positions->dirty(); compare(RejectReason::None);
        indices->setMode(GL_LINES); compare(RejectReason::UnsupportedPrimitiveMode);
        indices->setMode(GL_TRIANGLES); compare(RejectReason::None);
        indices->setNumInstances(1); compare(RejectReason::UnsupportedPrimitiveType);
        indices->setNumInstances(0); compare(RejectReason::None);
        indices->pop_back(); compare(RejectReason::InvalidPrimitiveRange);
        indices->push_back(2); compare(RejectReason::None);
        geometry->setPrimitiveSet(0, new osg::DrawArrays(GL_TRIANGLES, 0, 3)); compare(RejectReason::None);
        geometry->setPrimitiveSet(0, new osg::DrawArrays(GL_TRIANGLES, 1, 3)); compare(RejectReason::InvalidPrimitiveRange);
        const unsigned int uintIndices[] { 0, 1, 2 };
        geometry->setPrimitiveSet(0, new osg::DrawElementsUInt(GL_TRIANGLES, 3, uintIndices));
        compare(RejectReason::UnsupportedPrimitiveType);
        const unsigned short bad[] { 0, 1, 8 };
        geometry->setPrimitiveSet(0, new Elements(GL_TRIANGLES, 3, bad)); compare(RejectReason::IndexOutOfRange);
        geometry->setPrimitiveSet(0, new Elements(GL_TRIANGLES)); compare(RejectReason::InvalidPrimitiveRange);
        std::cout << "WP1337_CACHED_EXTRACTION_PARITY_PASS comparisons=" << comparisons << '\n';
    }
}

int main()
{
    require(originalExtractionSuite() == 0, "original extraction suite passes");
    testVersionsAndLifetime();
    testCachedExtractionMatchesOriginal();
    return 0;
}
