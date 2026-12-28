#include <cassert>
#include <chrono>
#include <thread>

#include "platform/ps3/renderer/RenderWorkTiming.hpp"

using namespace OpenMWPS3::Renderer;

static const auto& counter(RenderWorkKind kind)
{
    return RenderWorkTiming::counters[static_cast<unsigned>(kind)];
}

int main()
{
    {
        RenderWorkScope ignored(RenderWorkKind::WorldCallback);
    }
    assert(counter(RenderWorkKind::WorldCallback).calls == 0);
    RenderWorkTiming::begin();
    {
        RenderWorkScope world(RenderWorkKind::WorldCallback);
        RenderWorkScope shader(RenderWorkKind::ShaderDispatch);
        RenderWorkScope resource(RenderWorkKind::ResourceEmit);
        {
            RenderWorkScope geometry(RenderWorkKind::GeometryEnsure);
            std::this_thread::sleep_for(std::chrono::milliseconds(2));
        }
        {
            RenderWorkScope texture(RenderWorkKind::TextureEnsure);
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
    }
    RenderWorkTiming::end();
    assert(!RenderWorkTiming::invalid && RenderWorkTiming::activeScopes == 0);
    assert(counter(RenderWorkKind::WorldCallback).calls == 1);
    assert(counter(RenderWorkKind::WorldCallback).usecs >= counter(RenderWorkKind::ShaderDispatch).usecs);
    assert(counter(RenderWorkKind::ShaderDispatch).usecs >= counter(RenderWorkKind::ResourceEmit).usecs);
    assert(counter(RenderWorkKind::ResourceEmit).usecs >= counter(RenderWorkKind::GeometryEnsure).usecs
        + counter(RenderWorkKind::TextureEnsure).usecs);
    assert(counter(RenderWorkKind::GeometryEnsure).usecs >= 1000);
    RenderWorkTiming::report(1, 1);

    // A draw worker crossing the end boundary must invalidate the frame.
    RenderWorkTiming::begin();
    std::atomic<bool> ready { false }, release { false };
    std::thread worker([&] {
        RenderWorkScope scope(RenderWorkKind::UiSubmit);
        ready = true;
        while (!release.load()) std::this_thread::yield();
    });
    while (!ready.load()) std::this_thread::yield();
    RenderWorkTiming::end();
    assert(RenderWorkTiming::invalid && RenderWorkTiming::activeScopes == 1);
    RenderWorkTiming::report(2, 2);
    // Old-epoch work must not be credited to a later render window.
    RenderWorkTiming::begin();
    release = true;
    worker.join();
    RenderWorkTiming::end();
    assert(RenderWorkTiming::invalid && RenderWorkTiming::activeScopes == 0);
    assert(counter(RenderWorkKind::UiSubmit).calls == 0);
    RenderWorkTiming::report(3, 3);
    RenderWorkTiming::begin();
    RenderWorkTiming::end();
    assert(!RenderWorkTiming::invalid && RenderWorkTiming::activeScopes == 0);
    RenderWorkTiming::report(4, 4);
}
