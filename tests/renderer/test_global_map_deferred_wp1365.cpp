#include "platform/ps3/osg/OsgGlobalMapDeferred.hpp"
#include "platform/ps3/osg/OsgLocalMapCapture.hpp"
#include "platform/ps3/osg/OsgGlobalMapImageRevision.hpp"
#include <osg/RenderInfo>
#include <cassert>
#include <cstring>
#include <iostream>

namespace O = OpenMWPS3::OSG;
namespace R = OpenMWPS3::Renderer;

struct Targets final : R::NativeWorldFrameGraph, R::NativeLocalMapTargets
{
    bool active = false, admit = true;
    R::NativeLocalMapRequest current;
    bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { return false; }
    bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { assert(false); return false; }
    bool endShadowCascade(bool) override { assert(false); return false; }
    bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { assert(false); return false; }
    bool beginLocalMap(const R::NativeLocalMapRequest& r) override
    { assert(!active); current=r; active=admit; return active; }
    bool localMapActive(const R::NativeLocalMapRequest& r) const override { return active && r==current; }
    bool endLocalMap(const R::NativeLocalMapRequest& r, std::span<std::uint8_t> bytes, bool publish) override
    {
        assert(active && r==current); active=false;
        if (!publish) return false;
        for (std::size_t i=0;i<bytes.size();i+=4)
        { bytes[i]=10+i; bytes[i+1]=20+i; bytes[i+2]=30+i; bytes[i+3]=255; }
        return true;
    }
};

osg::ref_ptr<osg::Image> image(int width, int height, GLenum format=GL_RGBA)
{
    osg::ref_ptr<osg::Image> result=new osg::Image;
    result->allocateImage(width,height,1,format,GL_UNSIGNED_BYTE,1);
    std::memset(result->data(),0,result->getTotalSizeInBytes());
    return result;
}

struct Cell
{
    osg::ref_ptr<osg::Texture2D> texture=new osg::Texture2D;
    osg::ref_ptr<osg::Camera> camera=new osg::Camera;
    osg::ref_ptr<O::LocalMapCapture> capture;
    Cell()
    { texture->setTextureSize(2,2); capture=O::installLocalMapCapture(*camera,*texture); assert(capture); }
    void render()
    { osg::RenderInfo info; camera->getPreDrawCallback()->run(info); camera->getPostDrawCallback()->run(info); }
};

int main()
{
    using Result=O::GlobalMapDeferred::Result;
    using Status=O::LocalMapPublicationState::Status;
    Targets targets;
    R::installNativeWorldBackend(nullptr,&targets);
    auto destination=image(4,4), mask=image(4,4,GL_ALPHA);
    std::memset(mask->data(),255,mask->getTotalSizeInBytes());
    mask->data(0,2)[0]=127;
    osg::ref_ptr<osg::Texture2D> overlay=new osg::Texture2D(destination);
    O::GlobalMapDeferred queue(*overlay,*destination,mask,2);
    Cell a;
    const auto initial=destination->getModifiedCount();
    O::GlobalMapImageRevision snapshot(destination);
    assert(snapshot.matches(destination));
    osg::ref_ptr<osg::Image> encodedSnapshot=new osg::Image(*destination,osg::CopyOp::DEEP_COPY_ALL);
    assert(!snapshot.matches(encodedSnapshot));
    assert(queue.request(0,0,2,2,a.texture,false)==Result::Queued && queue.pending()==1);
    for (unsigned i=0;i<40;++i) assert(!queue.process().changed());
    assert(destination->getModifiedCount()==initial); // Idle retries do not upload again.
    assert(queue.request(0,0,2,2,a.texture,false)==Result::Queued && queue.pending()==1);
    assert(queue.request(0,0,3,2,a.texture,false)==Result::Invalid && queue.pending()==1);
    a.render();
    assert(O::localMapPublicationState(*a.texture)->status()==Status::Published);
    assert(queue.process().published==1 && queue.pending()==0);
    assert(destination->getModifiedCount()==initial+1);
    assert(!snapshot.matches(destination)); // Pending exploration made the async PNG snapshot stale.
    snapshot=O::GlobalMapImageRevision(destination);
    assert(snapshot.matches(destination));
    assert(destination->data(0,2)[0]==10 && destination->data(0,2)[3]==127);
    assert(destination->data(1,3)[0]==22 && destination->data(1,3)[3]==255);
    for(unsigned i=0;i<40;++i) assert(!queue.process().changed());
    assert(destination->getModifiedCount()==initial+1);

    // Clear/load cancellation prevents an older, later-finishing generation
    // from writing over the new overlay. Ready saved-image copies stay immediate.
    Cell b;
    assert(queue.request(2,0,2,2,b.texture,false)==Result::Queued);
    assert(queue.request(0,0,4,4,nullptr,true)==Result::Updated && queue.pending()==0);
    assert(!snapshot.matches(destination)); // Clearing/loading also invalidates a prepared PNG.
    b.render(); assert(!queue.process().changed() && destination->data(2,2)[0]==0);
    Cell c;
    assert(queue.request(0,0,2,2,c.texture,false)==Result::Queued);
    queue.cancel(); c.render(); assert(!queue.process().changed());
    assert(queue.request(2,2,2,2,a.texture,false)==Result::Updated);
    assert(destination->data(2,0)[0]==10);

    // A newer source for the same cell replaces the older pending request.
    Cell d,e;
    assert(queue.request(0,0,2,2,d.texture,false)==Result::Queued);
    assert(queue.request(0,0,2,2,e.texture,false)==Result::Queued && queue.pending()==1);
    d.render(); assert(!queue.process().changed());
    e.render(); assert(queue.process().published==1);

    // Same texture, different capture generation: the older capture must not
    // publish its pixels, and its queued request must not sample the new source.
    Cell f;
    assert(queue.request(0,0,2,2,f.texture,false)==Result::Queued);
    osg::ref_ptr<osg::Camera> newerCamera=new osg::Camera;
    auto newer=O::installLocalMapCapture(*newerCamera,*f.texture);
    f.render(); assert(f.capture->finished() && !f.capture->published() && !f.texture->getImage());
    assert(queue.process().stale==1);
    assert(queue.request(0,0,2,2,f.texture,false)==Result::Queued);
    osg::RenderInfo info;
    newerCamera->getPreDrawCallback()->run(info); newerCamera->getPostDrawCallback()->run(info);
    assert(queue.process().published==1);

    // Failed, abandoned and unloaded producers all retire without leaking the texture.
    Cell g;
    targets.admit=false;
    assert(queue.request(0,0,2,2,g.texture,false)==Result::Queued);
    g.render(); g.render(); g.render();
    assert(queue.process().failed==1 && queue.pending()==0);
    assert(queue.request(0,0,2,2,g.texture,false)==Result::FailedSource);
    targets.admit=true;
    Cell h;
    assert(queue.request(0,0,2,2,h.texture,false)==Result::Queued);
    h.camera=nullptr; h.capture=nullptr;
    assert(O::localMapPublicationState(*h.texture)->status()==Status::Failed);
    assert(queue.process().failed==1);
    {
        Cell temporary;
        assert(queue.request(0,0,2,2,temporary.texture,false)==Result::Queued);
    }
    assert(queue.process().expired==1 && queue.pending()==0);

    // The finite destination grid bounds the number of requests, with no
    // arbitrary cell cap that would discard valid distant expansion cells.
    Cell pending;
    for(int top=0;top<4;top+=2) for(int x=0;x<4;x+=2)
        assert(queue.request(x,top,2,2,pending.texture,false)==Result::Queued);
    assert(queue.pending()==4);
    assert(queue.request(4,0,2,2,pending.texture,false)==Result::Invalid);
    assert(queue.request(-2,0,2,2,pending.texture,false)==Result::Invalid);
    assert(queue.request(1,0,2,2,pending.texture,false)==Result::Invalid);
    assert(queue.request(0,0,2,2,pending.texture,false,.5f)==Result::Invalid && queue.pending()==4);
    queue.cancel();

    // Changing or destroying a destination retires pending work without writing stale storage.
    assert(queue.request(0,0,2,2,pending.texture,false)==Result::Queued);
    overlay->setImage(image(4,4));
    assert(queue.process().expired==1);
    overlay->setImage(destination);
    assert(queue.request(0,0,2,2,pending.texture,false)==Result::Queued);
    mask=nullptr;
    assert(queue.process().expired==1);
    {
        auto temporary=image(2,2);
        snapshot=O::GlobalMapImageRevision(temporary);
        assert(snapshot.matches(temporary));
    }
    assert(!snapshot.matches(destination) && !snapshot.matches(nullptr));
    R::installNativeWorldBackend(nullptr);
    std::cout << "WP1365_GLOBAL_MAP_DEFERRED_PASS actual_capture=1 lifecycle=1 cancellation=1 generations=1 bounded_grid=1 idle_no_dirty=1 save_revision=1 gpu_tested=0\n";
}
