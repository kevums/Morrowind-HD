#include "platform/ps3/osg/OsgPreviewCapture.hpp"
#include "platform/ps3/renderer/NativePreviewPool.hpp"
#include "platform/ps3/renderer/NativePreviewRaster.hpp"
#include <osg/RenderInfo>
#include <cassert>
#include <iostream>
#include <set>

namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;
namespace
{
    class Targets final : public R::NativeWorldFrameGraph, public R::NativePreviewTargets
    {
    public:
        R::NativePreviewLease active;
        unsigned begins = 0, ends = 0, published = 0;
        bool fail = false;
        std::uint32_t clear = 0;
        bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { std::abort(); }
        bool endShadowCascade(bool) override { std::abort(); }
        bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { std::abort(); }
        bool beginPreview(const R::NativePreviewLease& owner, std::uint32_t depth) override
        { ++begins; clear = depth; if (fail || active) return false; active = owner; return true; }
        bool previewActive(const R::NativePreviewLease& owner) const override { return active && owner == active; }
        bool endPreview(const R::NativePreviewLease& owner, bool publish) override
        { assert(previewActive(owner)); ++ends; if (publish) ++published; active.reset(); return publish; }
        R::NativeResourceHandle resolvePreviewTexture(const R::NativePreviewLease&) override { std::abort(); }
    };
    struct Surface { unsigned allocation = 0; };
}

int main()
{
    Targets targets, replacement;
    R::installNativeWorldBackend(nullptr, &targets);
    osg::ref_ptr<osg::Camera> camera = new osg::Camera;
    osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D;
    texture->setTextureSize(512, 1024);
    camera->attach(osg::Camera::COLOR_BUFFER, texture);
    camera->setClearDepth(0.0);
    auto capture = O::installPreviewCapture(*camera, *texture);
    assert(capture && O::previewCapture(camera) == capture && capture->needsRedraw());
    assert(camera->getBufferAttachmentMap().empty() && camera->getClearMask() == 0);
    assert(camera->getRenderTargetImplementation() == osg::Camera::FRAME_BUFFER);
    assert(!O::installPreviewCapture(*camera, *texture));
    osg::RenderInfo info;
    auto begin = [&] { (*camera->getPreDrawCallback())(info); };
    auto end = [&] { (*camera->getPostDrawCallback())(info); };
    begin(); begin(); assert(targets.begins == 1 && targets.clear == 0 && capture->drawing());
    end(); end(); assert(targets.ends == 1 && targets.published == 1 && !capture->needsRedraw());
    assert(!capture->drawing() && !texture->getImage());
    capture->requestRedraw(); assert(capture->needsRedraw());
    begin(); capture->record(false); capture->record(true); end();
    assert(targets.ends == 2 && targets.published == 1 && capture->needsRedraw());
    targets.fail = true;
    begin(); end(); assert(capture->needsRedraw());
    begin(); end(); assert(!capture->needsRedraw() && !capture->drawing());
    // A replacement renderer gets its own attempts. Never end a stale device.
    targets.fail = false; capture->requestRedraw(); begin();
    const auto endsBefore = targets.ends;
    R::installNativeWorldBackend(nullptr, &replacement);
    assert(!capture->drawing() && capture->needsRedraw()); end();
    assert(targets.ends == endsBefore && replacement.ends == 0);
    targets.active.reset(); // The retired device cancels its own outstanding camera.
    begin(); end(); assert(replacement.published == 1 && !capture->needsRedraw());
    texture->setTextureSize(256, 256); capture->requestRedraw(); begin(); end();
    assert(replacement.begins == 1); // Resized/foreign texture cannot borrow the old allocation.

    R::NativePreviewOwner layout(1, 512, 1024);
    R::NativeViewport viewport {0, 0, 256, 768, true};
    R::NativeScissor scissor {8, 16, 32, 64, true};
    assert(R::validPreviewRaster(layout, viewport, scissor) && viewport.y == 0 && scissor.y == 16);
    viewport = {0, 900, 256, 768, true}; const auto unchanged = viewport;
    assert(!R::validPreviewRaster(layout, viewport, scissor) && viewport == unchanged);

    R::NativePreviewPool<Surface> pool;
    unsigned sequence = 0, allocations = 0, frees = 0, fences = 0;
    bool failAllocation = false, expectFence = false;
    std::set<unsigned> live;
    auto allocate = [&](Surface& surface, unsigned, unsigned) {
        surface.allocation = ++sequence; live.insert(surface.allocation); ++allocations;
        return !failAllocation;
    };
    auto release = [&](Surface& surface) {
        if (expectFence) assert(fences != 0);
        assert(live.erase(surface.allocation) == 1); ++frees; surface = {};
    };
    auto fence = [&] { ++fences; };
    auto acquire = [&](const R::NativePreviewLease& owner) { return pool.acquire(owner, allocate, release, fence); };
    auto owner = std::make_shared<R::NativePreviewOwner>(2, 512, 1024);
    auto* entry = acquire(owner); assert(entry && entry->bytes == 4 * 1024 * 1024 && allocations == 1);
    assert(!pool.published(owner)); entry->ready = true; assert(pool.published(owner) == entry);
    pool.endFrame(); assert(pool.published(owner) == entry && allocations == 1);
    assert(acquire(owner) == entry && !entry->ready && allocations == 1);
    entry->ready = true;
    auto owner2 = std::make_shared<R::NativePreviewOwner>(3, 512, 1024);
    assert(acquire(owner2));
    auto owner3 = std::make_shared<R::NativePreviewOwner>(4, 256, 256);
    assert(!acquire(owner3)); // Never evict either live preview to admit a third.
    std::weak_ptr<const R::NativePreviewOwner> weak = owner;
    owner.reset(); assert(!weak.expired() && !acquire(owner3)); // Frame still borrows it.
    pool.endFrame(); assert(weak.expired());
    expectFence = true;
    assert(acquire(owner3) && fences == 1 && frees == 1 && allocations == 3);
    assert(pool.find(owner2));
    auto owner4 = std::make_shared<R::NativePreviewOwner>(5, 256, 256);
    failAllocation = true; assert(!acquire(owner4) && !pool.find(owner4) && frees == 2);
    failAllocation = false; assert(acquire(owner4));
    auto owner5 = std::make_shared<R::NativePreviewOwner>(6, 256, 256);
    assert(acquire(owner5));
    auto owner6 = std::make_shared<R::NativePreviewOwner>(7, 256, 256);
    assert(!acquire(owner6)); // Four resident entries, despite remaining byte budget.
    assert(!acquire(std::make_shared<R::NativePreviewOwner>(8, 1025, 1)));
    pool.shutdown(release, fence); assert(live.empty() && allocations == frees && fences == 2);
    assert(!pool.find(owner2));
    R::installNativeWorldBackend(nullptr);
    std::cout << "WP1367_PREVIEW_LIFECYCLE_PASS camera_callbacks=1 retry=1 generation=1 "
        "raster=1 budget=1 deferred_lifetime=1 fenced_reclaim=1 gpu_rendered=0\n";
}
