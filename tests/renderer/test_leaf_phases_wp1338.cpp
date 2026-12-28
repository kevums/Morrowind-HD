#include "OsgLeafPhaseTiming.hpp"
#include "OsgPrimitiveValidationCache.hpp"
#define main originalExtractionSuite
#include "test_osg_render_leaf_bridge.cpp"
#undef main
#include <numeric>

namespace
{
    namespace Bridge = OpenMWPS3::OSG;
    using Phase = Bridge::LeafPhase;
    struct Clock
    {
        inline static std::int64_t tick = 0;
        inline static unsigned reads = 0;
        static std::int64_t now() { ++reads; return tick; }
    };
    using Scope = Bridge::BasicLeafPhaseScope<Clock>;
    std::uint64_t sum(const Bridge::LeafPhaseTotals& t)
    {
        return std::accumulate(t.usecs.begin(), t.usecs.end(), std::uint64_t { 0 });
    }
    void deterministicPhases()
    {
        { Scope disabled(nullptr); disabled.mark(Phase::SinkEmit); }
        require(Clock::reads == 0, "disabled timing never reads the clock");
        Bridge::LeafPhaseTotals all;
        {
            Scope scope(&all);
            for (unsigned i = 1; i < Bridge::LeafPhaseTotals::Count; ++i)
            {
                Clock::tick += i;
                scope.mark(static_cast<Phase>(i));
            }
            Clock::tick += 12;
        }
        require(all.valid && all.active == 0 && all.leaves == 1 && all.totalUsecs == 78
            && sum(all) == 78, "phases partition the exact leaf interval");
        for (unsigned i = 0; i < all.Count; ++i)
            require(all.entries[i] == 1 && all.usecs[i] == i + 1U, "every phase receives its interval");
        Bridge::LeafPhaseTotals repeated;
        Clock::tick = 100;
        {
            Scope scope(&repeated);
            Clock::tick = 103; scope.mark(Phase::SinkEmit);
            Clock::tick = 113; scope.mark(Phase::DrawPrepare);
            Clock::tick = 115; scope.mark(Phase::SinkEmit);
            Clock::tick = 120;
        }
        require(repeated.entries[static_cast<unsigned>(Phase::SinkEmit)] == 2
            && repeated.usecs[static_cast<unsigned>(Phase::SinkEmit)] == 15
            && repeated.totalUsecs == 20 && sum(repeated) == 20, "repeated draw/sink phases accumulate");
        Bridge::LeafPhaseTotals unwound;
        try { Scope scope(&unwound); Clock::tick += 9; throw 1; } catch (int) {}
        require(unwound.valid && unwound.active == 0 && unwound.leaves == 1
            && unwound.totalUsecs == 9 && sum(unwound) == 9, "unwinding closes the active phase");
        Bridge::LeafPhaseTotals backward;
        { Scope scope(&backward); --Clock::tick; scope.mark(Phase::Route); }
        require(!backward.valid && backward.active == 0, "backward clock is rejected");
        Bridge::LeafPhaseTotals nested;
        { Scope outer(&nested); Scope inner(&nested); ++Clock::tick; }
        require(!nested.valid && nested.active == 0 && nested.leaves == 2,
            "nested leaves cannot claim a non-overlapping partition");
        std::cout << "WP1338_PHASE_CLOCK_PASS phases=12 disabled_reads=0 partition=1 repeats=1 unwind=1 invalid_clock=1 nested_rejected=1\n";
    }

    void realExtractionPhases()
    {
        Scene scene;
        osg::ref_ptr<osgUtil::RenderBin> bin = new osgUtil::RenderBin;
        auto* leaf = scene.addLeaf("timed");
        bin->getRenderLeafList().push_back(leaf);
        Bridge::PrimitiveValidationCache validation;
        auto run = [&](bool accept, bool indicesValid) {
            CollectingSink sink; sink.accept = accept;
            osg::ref_ptr<osg::State> state = new osg::State;
            osgUtil::RenderLeaf* previous = nullptr;
            Bridge::LeafPhaseTotals totals;
            auto result = Bridge::extractRenderBinCached(*bin, *state, previous, sink,
                validation, nullptr, nullptr, &totals);
            require(totals.valid && totals.active == 0 && totals.leaves == result.leavesVisited
                && totals.leaves == 1 && sum(totals) == totals.totalUsecs, "real extraction closes and partitions every leaf");
            if (indicesValid)
            {
                for (auto entries : totals.entries) require(entries > 0, "valid draw traverses all twelve phases");
                require(result.aborted == !accept, "timing preserves sink-abort behavior");
                require(sink.draws.size() == 1, "timing retains the resolved draw");
            }
            else
            {
                require(totals.entries[static_cast<unsigned>(Phase::Indices)] == 1
                    && totals.entries[static_cast<unsigned>(Phase::DrawPrepare)] == 0
                    && totals.entries[static_cast<unsigned>(Phase::SinkEmit)] == 0,
                    "index rejection does not fabricate later phase observations");
                require(sink.draws.empty() && sink.rejections.size() == 1
                    && sink.rejections[0].reason == RejectReason::IndexOutOfRange,
                    "timing preserves the exact invalid-index rejection");
            }
            clearStateStack(*state);
        };
        run(true, true);
        run(true, true);
        require(validation.stats().hits == 1, "timing retains cache reuse");
        run(false, true);
        auto* indices = dynamic_cast<osg::DrawElementsUShort*>(leaf->_drawable->asGeometry()->getPrimitiveSet(0));
        (*indices)[2] = 8; indices->dirty();
        run(true, false);
        std::cout << "WP1338_PHASE_EXTRACTION_PASS valid=2 sink_abort=1 invalid_index=1 cache_hit=1\n";
    }
}

int main()
{
    deterministicPhases();
    realExtractionPhases();
    return 0;
}
