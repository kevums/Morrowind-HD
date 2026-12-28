#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <set>
#include <osg/Geode>
#include <osg/Geometry>
#include <osg/Image>
#include <osg/Texture2D>

// The exact candidate method is appended by the host runner. Real OSG parents
// and refcounts drive its decisions; the backend records resource releases.
constexpr unsigned InvalidNativeResource=0;
struct Backend {
    std::set<unsigned> geometry,texture;
    void releaseGeometry(unsigned h) { assert(geometry.insert(h).second); }
    void releaseTexture(unsigned h) { assert(texture.insert(h).second); }
};
struct OsgNativeResourceSink {
    struct GeometryEntry { osg::ref_ptr<const osg::Geometry> geometry; unsigned handle=0; std::size_t nativeBytes=0; };
    struct TextureEntry { osg::ref_ptr<const osg::Image> image; unsigned handle=0; std::size_t nativeBytes=0; };
    struct Stats { std::size_t residentGeometryBytes=0,residentTextureBytes=0;
        unsigned geometryResidents=0,textureResidents=0,geometryInvalidations=0,textureInvalidations=0; } mStats;
    Backend mBackend;
    std::array<GeometryEntry,8> mGeometry {};
    std::array<TextureEntry,8> mTextures {};
    std::array<unsigned,8> mGeometryFront {},mTextureFront {};
    std::size_t mGeometryScanLength=0,mTextureScanLength=0;
    void pruneUnused();
};

int main()
{
    OsgNativeResourceSink sink;
    osg::ref_ptr<osg::Geometry> live=new osg::Geometry;
    osg::ref_ptr<osg::Geode> first=new osg::Geode,second=new osg::Geode;
    first->addDrawable(live); second->addDrawable(live);
    osg::ref_ptr<osg::Geometry> orphan=new osg::Geometry;
    sink.mGeometry[0]={live,1,100}; sink.mGeometry[1]={orphan,2,200}; sink.mGeometry[2]={orphan,3,300};
    orphan=nullptr; // Still owned by two cache entries, but has no scene parent.
    sink.mGeometryScanLength=3; sink.mStats.geometryResidents=3; sink.mStats.residentGeometryBytes=600;
    osg::ref_ptr<osg::Texture2D> texture=new osg::Texture2D;
    texture->setImage(new osg::Image);
    sink.mTextures[0]={texture->getImage(),4,400}; sink.mTextures[1]={new osg::Image,5,500};
    sink.mTextureScanLength=2; sink.mStats.textureResidents=2; sink.mStats.residentTextureBytes=900;
    sink.mGeometryFront.fill(7); sink.mTextureFront.fill(7);
    sink.pruneUnused();
    assert((sink.mBackend.geometry==std::set<unsigned>{2,3}));
    assert((sink.mBackend.texture==std::set<unsigned>{5}));
    assert(sink.mGeometry[0].handle==1 && sink.mTextures[0].handle==4);
    assert(sink.mStats.geometryResidents==1 && sink.mStats.residentGeometryBytes==100);
    assert(sink.mStats.textureResidents==1 && sink.mStats.residentTextureBytes==400);
    assert(sink.mGeometryFront[0]==0 && sink.mTextureFront[0]==0);
    for(unsigned i=0;i<100;++i) sink.pruneUnused(); // No double release or live invalidation.
    first->removeDrawable(live); sink.pruneUnused(); assert(sink.mGeometry[0].handle==1);
    second->removeDrawable(live); texture=nullptr;
    sink.pruneUnused();
    assert(sink.mStats.geometryResidents==0 && sink.mStats.textureResidents==0);
    assert(sink.mStats.residentGeometryBytes==0 && sink.mStats.residentTextureBytes==0);
    sink.pruneUnused();
    assert(sink.mBackend.geometry.size()==3 && sink.mBackend.texture.size()==2);
    std::puts("WP1435_PRUNE_PASS real_osg_parents=1 shared_orphans_released=1 live_handles_preserved=1 repeated_prunes=100");
}
