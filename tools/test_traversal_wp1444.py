"""ASan/UBSan checks for distance, heap accounting and real OSG ownership."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/diagnostics'
SOURCE=ART/'wp1444-traversal-source-v15'
OUT=ART/'wp1444-traversal-host-v10'

def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=False)
    source=(SOURCE/'platform/ps3/osg/OsgNativeResourceSink.cpp').read_text()
    a=source.index('    void OsgNativeResourceSink::pruneUnused()')
    prune=source[a:source.index('    void OsgNativeResourceSink::clear()',a)]
    fixture=(ROOT/'tests/renderer/test_native_stream_prune_wp1435.cpp').read_text().split('int main()')[0]
    fixture=fixture.replace('osg::ref_ptr<const osg::Geometry> geometry;', 'osg::observer_ptr<const osg::Geometry> geometry;')
    fixture=fixture.replace('osg::ref_ptr<const osg::Image> image;', 'osg::observer_ptr<const osg::Image> image;')
    fixture='#include <osg/observer_ptr>\n#include "objectcache.hpp"\n'+fixture+prune+r'''
int main() {
 Resource::GenericObjectCache<std::string> images;
 OsgNativeResourceSink native;
 native.mGeometryScanLength=native.mTextureScanLength=1;
 for(unsigned trip=1;trip<=4096;++trip) {
  osg::ref_ptr<osg::Geode> parent=new osg::Geode;
  osg::ref_ptr<osg::Geometry> geometry=new osg::Geometry;
  osg::ref_ptr<osg::Texture2D> texture=new osg::Texture2D;
  texture->setImage(new osg::Image);
  geometry->getOrCreateStateSet()->setTextureAttributeAndModes(0,texture);
  parent->addDrawable(geometry);
  images.addEntryToObjectCache("asset",texture->getImage());
  native.mTextures[0]={texture->getImage(),trip,4096};
  native.mGeometry[0]={geometry.get(),trip,1024};
  native.mStats.textureResidents=native.mStats.geometryResidents=1;
  native.mStats.residentTextureBytes=4096;native.mStats.residentGeometryBytes=1024;
  geometry=nullptr;texture=nullptr;
  native.pruneUnused();
  assert(native.mGeometry[0].handle==trip && native.mTextures[0].handle==trip);
  parent=nullptr;
  // Native uploaded geometry must not pin the CPU geometry and its image tree.
  assert(!native.mGeometry[0].geometry.valid());
  images.update(trip*2,.05);images.update(trip*2+.1,.05);
  assert(images.getStats().mSize==0);
  native.pruneUnused();native.pruneUnused();
  assert(native.mStats.geometryResidents==0 && native.mStats.textureResidents==0);
 }
 assert(native.mBackend.geometry.size()==4096 && native.mBackend.texture.size()==4096);
 std::puts("PASS real_osg_ownership_cycles=4096 double_release=0");
}
'''
    osg=Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    ownership=OUT/'ownership.cpp';ownership.write_text(fixture)
    control=OUT/'strong-geometry-control.cpp';control.write_text(fixture.replace(
        'osg::observer_ptr<const osg::Geometry> geometry;', 'osg::ref_ptr<const osg::Geometry> geometry;'))
    scene=(SOURCE/'apps/openmw/mwworld/scene.cpp').read_text()
    a=scene.index('    void Scene::updateObjectScale(')
    scale_method=scene[a:scene.index('    void Scene::update(float',a)]
    scale_fixture=r'''
#include <osg/Vec3f>
#include <cassert>
struct Ptr {
 struct Data { bool visible=false; const void* getBaseNode() const { return visible?this:nullptr; } } data;
 struct Ref { float getScale() const { return .5f; } } ref;
 struct Class { void adjustScale(const Ptr&,osg::Vec3f& v,bool) const { v*=2; } } cls;
 const Data& getRefData() const { return data; }
 const Ref& getCellRef() const { return ref; }
 const Class& getClass() const { return cls; }
};
struct Rendering { unsigned calls=0; void scaleObject(const Ptr& p,const osg::Vec3f& v) {
 assert(p.getRefData().getBaseNode()); assert(v.x()==1 && v.y()==1 && v.z()==1); ++calls; } };
struct Physics { unsigned calls=0; void updateScale(const Ptr&) { ++calls; } };
struct Scene { Rendering mRendering; Physics physics; Physics* mPhysics=&physics; void updateObjectScale(const Ptr&); };
'''+scale_method+r'''
int main() {
 Scene scene; Ptr marker; scene.updateObjectScale(marker);
 assert(scene.mRendering.calls==0 && scene.physics.calls==1);
 marker.data.visible=true; scene.updateObjectScale(marker);
 assert(scene.mRendering.calls==1 && scene.physics.calls==2);
}
'''
    scale=OUT/'scale.cpp';scale.write_text(scale_fixture)
    scale_control=OUT/'scale-null-control.cpp';scale_control.write_text(scale_fixture.replace(
        'if (ptr.getRefData().getBaseNode())','if (true)'))
    ui=(SOURCE/'platform/ps3/osg/OsgMyGuiBridge.cpp').read_text()
    limit=next(line.strip() for line in ui.splitlines() if 'constexpr std::size_t RetainedTextureStagingBytes =' in line)
    a=ui.index('        void releaseOversizedTextureStaging(')
    b=ui.index('        Renderer::NativeBlendMode blendMode(',a)
    staging_fixture='#include <vector>\n#include <cstdint>\n#include <cassert>\n'+limit+'\n'+ui[a:b]+r'''
int main() {
 std::vector<std::uint32_t> pixels(512*512);
 auto* storage=pixels.data();
 for(unsigned upload=0;upload<1024;++upload) {
  pixels.resize(upload%2 ? 128*128 : 512*512);
  for(auto& p:pixels) p=upload;
  releaseOversizedTextureStaging(pixels);
  assert(pixels.empty() && pixels.capacity()==512*512);
  assert(pixels.data()==storage); // No new contiguous allocation after startup.
 }
 pixels.resize(1024*1024);
 releaseOversizedTextureStaging(pixels);
 assert(pixels.empty() && pixels.capacity()==0); // Oversized mod UI stays bounded.
}
'''
    staging=OUT/'ui-staging.cpp';staging.write_text(staging_fixture)
    staging_control=OUT/'ui-staging-control.cpp';staging_control.write_text(staging_fixture.replace(
        limit,'constexpr std::size_t RetainedTextureStagingBytes = 256U * 1024U;'))
    results=[]
    for src,expected in [(ROOT/'tests/world/test_exterior_traversal_wp1444.cpp',0),(ownership,0),(control,-1),
                         (scale,0),(scale_control,-1),(staging,0),(staging_control,-1)]:
        exe=OUT/src.stem
        command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-I'+str(ROOT),'-I'+str(SOURCE/'components/resource'),
            '-isystem',str(osg/'build-host/include'),'-isystem',str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(src),str(osg/'build-host/lib/libosg.a'),str(osg/'build-host/lib/libOpenThreads.a'),'-lGL','-pthread','-ldl','-o',str(exe)]
        subprocess.run(command,check=True)
        run=subprocess.run([str(exe)],capture_output=True,text=True)
        (OUT/(src.stem+'.log')).write_text(run.stdout+run.stderr)
        assert (run.returncode==0 if expected==0 else run.returncode!=0 and 'Assertion' in run.stderr),run.stderr
        print(src.name,run.returncode,run.stdout,flush=True)
        results.append(dict(test=src.name,expected_failure=expected!=0,returncode=run.returncode,sha256=digest(src),command=command))
    report=dict(passed=True,asan_ubsan=True,tests=results,gameplay_cycles=0,
        tested_source_sha256={name:digest(SOURCE/name) for name in json.loads((SOURCE/'wp1444-source.json').read_text())})
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': main()
