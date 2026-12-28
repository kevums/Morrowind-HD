#include <cassert>
#include <chrono>
#include <thread>

#include "platform/ps3/renderer/EngineFrameTiming.hpp"

using namespace OpenMWPS3::Renderer;

int main()
{
    nearbyRenderDiagnostic.reset(false);
    {
        EngineLoopTiming loop;
        EngineFrameTiming frame;
        assert(!loop.enabled && !frame.enabled);
        frame.mark(EngineFrameTiming::Physics);
        frame.finish(1, 1, 0.2f);
        loop.finish(1, 1);
        assert(EngineFrameTiming::samples == 0);
    }
    nearbyRenderDiagnostic.reset(true);
    {
        EngineFrameTiming frame;
        frame.finish(2, 2, 0.2f);
        assert(EngineFrameTiming::samples == 0);
        assert(!EngineFrameTiming::lastFrameReported);
    }
    nearbyRenderDiagnostic.mainTerrainFrames = 1;
    for (unsigned i = 1; i <= EngineFrameTiming::SampleLimit; ++i)
    {
        EngineLoopTiming loop;
        loop.mark(1);
        EngineFrameTiming frame;
        frame.mark(EngineFrameTiming::Physics);
        if (i == 1)
            std::this_thread::sleep_for(std::chrono::milliseconds(2));
        frame.mark(EngineFrameTiming::Rendering);
        frame.mark(EngineFrameTiming::LuaFinish);
        frame.finish(100 + i, 100 + i, 0.2f);
        if (i == 1)
            assert(frame.elapsed[EngineFrameTiming::Physics] >= 1000);
        loop.mark(2);
        loop.mark(3);
        loop.finish(100 + i, 100 + i);
    }
    {
        EngineLoopTiming loop;
        EngineFrameTiming frame;
        assert(!loop.enabled && !frame.enabled);
        frame.finish(999, 999, 0.2f);
        loop.finish(999, 999);
        assert(EngineFrameTiming::samples == EngineFrameTiming::SampleLimit);
    }
}
