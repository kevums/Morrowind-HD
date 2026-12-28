#include "platform/ps3/osg/OsgLocalMapCapture.hpp"
#include "platform/ps3/osg/OsgLocalMapFog.hpp"
#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/RenderInfo>
#include <osg/Viewport>
#include <algorithm>
#include <cassert>
#include <cstring>
#include <iostream>
#include <map>
#include <vector>

namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;

struct Targets final : R::NativeWorldFrameGraph, R::NativeLocalMapTargets
{
    bool admit = true, active = false, empty = false;
    unsigned begins = 0, ends = 0, cancellations = 0;
    R::NativeLocalMapRequest current;
    bool shouldRenderShadowCascade(const R::NativeShadowCascadeRequest&) override { return false; }
    bool beginShadowCascade(const R::NativeShadowCascadeRequest&) override { assert(false); return false; }
    bool endShadowCascade(bool) override { assert(false); return false; }
    bool ensureShadowCascade(const R::NativeFrameTextureRequest&) override { assert(false); return false; }
    bool beginLocalMap(const R::NativeLocalMapRequest& r) override
    {
        ++begins; assert(!active);
        if (!admit) return false;
        current = r; active = true; return true;
    }
    bool localMapActive(const R::NativeLocalMapRequest& r) const override { return active && r==current; }
    bool endLocalMap(const R::NativeLocalMapRequest& r, std::span<std::uint8_t> pixels, bool publish) override
    {
        ++ends; assert(active && r == current); active = false;
        if (!publish) { ++cancellations; return false; }
        for (std::size_t i = 0; i < pixels.size(); i += 4)
        {
            pixels[i] = empty ? 0 : 10 + i / 4;
            pixels[i+1] = empty ? 0 : 70 + i / 4;
            pixels[i+2] = empty ? 0 : 120 + i / 4;
            pixels[i+3] = 255;
        }
        return true;
    }
};

struct UiBackend final : R::NativeResourceBackend
{
    unsigned uploads = 0;
    R::NativeResourceHandle next = 1;
    std::map<R::NativeResourceHandle, std::vector<std::uint32_t>> textures;
    R::NativeDrawPacket last;
    bool uploadGeometry(const R::GeometryLoweringPlan&, std::span<const R::NativeWorldVertex>,
        std::span<const std::uint16_t>, R::NativeResourceHandle& handle) override { handle=next++; return true; }
    bool uploadTexture(const R::TextureLoweringPlan&, std::span<const std::uint32_t> pixels,
        R::NativeResourceHandle& handle) override
    { handle=next++; ++uploads; textures[handle]={pixels.begin(),pixels.end()}; return true; }
    R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override { return 0; }
    bool submit(const R::NativeDrawPacket& packet) override { last=packet; return true; }
    void releaseGeometry(R::NativeResourceHandle) override {}
    void releaseTexture(R::NativeResourceHandle handle) override { textures.erase(handle); }
};

int main()
{
    assert(!R::localMapLayout(0,128).valid && !R::localMapLayout(128,0).valid);
    assert(!R::localMapLayout(1025,1).valid && !R::localMapLayout(1,1025).valid);
    assert(!R::localMapLayout(0xffffffffU,0xffffffffU).valid);
    assert(R::localMapLayout(128,128).surfaceBytes == 65536);
    assert(R::localMapLayout(1024,1024).surfaceBytes * 2 == 8U*1024U*1024U);
    // Two partial, padded transfer bands form a vertically flipped RGBA image.
    const std::uint32_t band1[] = {0xff102030,0x80405060,0xbad0bad0,0xbad0bad0,
                                  0x40708090,0x20a0b0c0};
    const std::uint32_t band2[] = {0x10d0e0f0,0x08112233};
    std::vector<std::uint8_t> pixels(24,0xcc);
    assert(R::copyLocalMapBand(band1,4,0,2,2,3,pixels));
    assert(R::copyLocalMapBand(band2,4,2,1,2,3,pixels));
    const std::uint8_t expected[] = {0xd0,0xe0,0xf0,0x10,0x11,0x22,0x33,0x08,
        0x70,0x80,0x90,0x40,0xa0,0xb0,0xc0,0x20,0x10,0x20,0x30,0xff,0x40,0x50,0x60,0x80};
    assert(std::memcmp(pixels.data(),expected,sizeof(expected))==0);
    const auto saved=pixels;
    assert(!R::copyLocalMapBand(band1,1,0,2,2,3,pixels));
    assert(!R::copyLocalMapBand(band1,4,2,2,2,3,pixels));
    assert(!R::copyLocalMapBand(band1,4,0,0,2,3,pixels));
    assert(!R::copyLocalMapBand({band1,5},4,0,2,2,3,pixels));
    assert(!R::copyLocalMapBand(band1,4,0,2,2,3,{pixels.data(),23}));
    assert(pixels==saved);

    // Fog images are byte-addressed RGBA, including saved PNGs and padded rows.
    // A big-endian 0xff000000 word would instead store {255,0,0,0} here.
    std::vector<unsigned char> fogStorage(64,0xcc);
    osg::ref_ptr<osg::Image> fog=new osg::Image;
    fog->setImage(3,2,1,GL_RGBA,GL_RGBA,GL_UNSIGNED_BYTE,fogStorage.data(),osg::Image::NO_DELETE,8,7);
    assert(O::initializeLocalMapFog(*fog));
    for(int y=0;y<2;++y)
    {
        for(int x=0;x<3;++x)
        { const auto* p=fog->data(x,y); assert(p[0]==0 && p[1]==0 && p[2]==0 && p[3]==255); }
        for(int i=12;i<32;++i) assert(fogStorage[y*32+i]==0xcc);
    }
    assert(O::revealLocalMapFog(fog->data(1,1),120));
    assert(O::localMapFogAlpha(fog->data(1,1))==120);
    assert(!O::revealLocalMapFog(fog->data(1,1),200));
    assert(O::revealLocalMapFog(fog->data(1,1),0));
    assert(O::localMapFogAlpha(fog->data(1,1))==0);
    osg::ref_ptr<osg::Image> badFog=new osg::Image;
    badFog->allocateImage(2,2,1,GL_RGB,GL_UNSIGNED_BYTE);
    assert(!O::initializeLocalMapFog(*badFog));

    Targets targets;
    R::installNativeWorldBackend(nullptr,&targets);
    osg::ref_ptr<osg::Camera> camera=new osg::Camera;
    osg::ref_ptr<osg::Texture2D> texture=new osg::Texture2D;
    texture->setTextureSize(2,3);
    texture->setFilter(osg::Texture::MIN_FILTER,osg::Texture::LINEAR);
    texture->setFilter(osg::Texture::MAG_FILTER,osg::Texture::LINEAR);
    camera->attach(osg::Camera::COLOR_BUFFER,texture);
    camera->attach(osg::Camera::PACKED_DEPTH_STENCIL_BUFFER,GL_DEPTH24_STENCIL8);
    auto capture=O::installLocalMapCapture(*camera,*texture);
    assert(capture && O::localMapCapture(camera)==capture);
    assert(camera->getBufferAttachmentMap().empty());
    assert(camera->getRenderTargetImplementation()==osg::Camera::FRAME_BUFFER && camera->getClearMask()==0);
    assert(!O::installLocalMapCapture(*camera,*texture)); // no callback replacement.
    osg::RenderInfo info;
    targets.admit=false;
    camera->getPreDrawCallback()->run(info);
    assert(!capture->drawing() && !texture->getImage());
    camera->getPostDrawCallback()->run(info);
    assert(!capture->finished() && targets.ends==0);
    targets.admit=true;
    camera->getPreDrawCallback()->run(info);
    assert(capture->drawing() && targets.active && !texture->getImage());
    capture->record(false);
    camera->getPostDrawCallback()->run(info);
    assert(!targets.active && !capture->finished() && !texture->getImage() && targets.cancellations==1);
    camera->getPreDrawCallback()->run(info);
    capture->record(true);
    camera->getPostDrawCallback()->run(info);
    assert(capture->finished() && capture->published() && !targets.active);
    assert(texture->getImage() && texture->getImage()->s()==2 && texture->getImage()->t()==3);
    assert(!texture->getUnRefImageDataAfterApply());
    assert(targets.current.clearDepthStencil==0xffffff00U);
    for (int i=0;i<5;++i) { camera->getPreDrawCallback()->run(info); camera->getPostDrawCallback()->run(info); }
    assert(targets.begins==3 && targets.ends==2); // no recurring map rendering.

    // The real MyGUI bridge sees the published texture and caches it on later frames.
    UiBackend ui;
    R::installNativeUiBackend(&ui);
    {
        O::OsgMyGuiBridge bridge;
        osg::ref_ptr<osg::UByteArray> vertices=new osg::UByteArray(6*sizeof(MyGUI::Vertex));
        auto* data=reinterpret_cast<MyGUI::Vertex*>(&(*vertices)[0]);
        for (int i=0;i<6;++i) { data[i]={}; data[i].colour=0xffffffffU; }
        osg::ref_ptr<osg::Viewport> viewport=new osg::Viewport(0,0,1280,720);
        assert(bridge.submit(data,6,vertices,texture,nullptr,viewport));
        assert(bridge.submit(data,6,vertices,texture,nullptr,viewport));
        assert(ui.uploads==1 && bridge.stats().textureHits==1);
        const auto firstHandle=ui.last.texture;
        assert(ui.textures.at(firstHandle)[0]==0xff0a4678U);
        // Rerender an empty segment: it must publish an opaque black image,
        // even if no native draw callback ever ran for any geometry.
        osg::ref_ptr<osg::Camera> nextCamera=new osg::Camera;
        nextCamera->setClearDepth(0.0);
        auto next=O::installLocalMapCapture(*nextCamera,*texture);
        targets.empty=true;
        nextCamera->getPreDrawCallback()->run(info);
        nextCamera->getPostDrawCallback()->run(info);
        assert(next->published() && targets.current.clearDepthStencil==0);
        assert(bridge.submit(data,6,vertices,texture,nullptr,viewport));
        assert(bridge.submit(data,6,vertices,texture,nullptr,viewport));
        assert(ui.uploads==2 && bridge.stats().textureHits==2 && ui.last.texture!=firstHandle);
        for (auto p:ui.textures.at(ui.last.texture)) assert(p==0xff000000U);
        // Exhausted allocation retries preserve a previously published image.
        auto* good=texture->getImage();
        osg::ref_ptr<osg::Camera> failedCamera=new osg::Camera;
        auto failed=O::installLocalMapCapture(*failedCamera,*texture);
        targets.admit=false;
        for(int i=0;i<4;++i) { failedCamera->getPreDrawCallback()->run(info); failedCamera->getPostDrawCallback()->run(info); }
        assert(failed->finished() && !failed->published() && texture->getImage()==good);
        assert(targets.begins==7 && !targets.active);
    }
    assert(ui.textures.empty());
    R::installNativeUiBackend(nullptr);

    // A missed camera post callback is cancelled by the frame owner. Its next
    // traversal must reacquire a target, never draw onto the restored scene.
    osg::ref_ptr<osg::Camera> interruptedCamera=new osg::Camera;
    auto interrupted=O::installLocalMapCapture(*interruptedCamera,*texture);
    targets.admit=true;
    interruptedCamera->getPreDrawCallback()->run(info);
    assert(interrupted->drawing());
    assert(!targets.endLocalMap(targets.current,{},false));
    assert(!interrupted->drawing());
    interruptedCamera->getPreDrawCallback()->run(info);
    assert(interrupted->drawing());
    interruptedCamera->getPostDrawCallback()->run(info);
    assert(interrupted->published() && !targets.active);
    R::installNativeWorldBackend(nullptr);
    osg::ref_ptr<osg::Camera> invalidCamera=new osg::Camera;
    osg::ref_ptr<osg::Texture2D> invalidTexture=new osg::Texture2D;
    invalidTexture->setTextureSize(1025,1);
    auto invalid=O::installLocalMapCapture(*invalidCamera,*invalidTexture);
    for(int i=0;i<3;++i) { invalidCamera->getPreDrawCallback()->run(info); invalidCamera->getPostDrawCallback()->run(info); }
    assert(invalid->finished() && !invalid->published() && !invalidTexture->getImage());
    std::cout<<"WP1364_LOCAL_MAP_HOST_PASS orientation=1 bands=1 lifecycle=1 empty=1 retry=1 interrupted=1 fog_rgba=1 ui_cache=1 gpu_rendering_tested=0\n";
}
