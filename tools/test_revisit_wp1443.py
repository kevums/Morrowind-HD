"""Exercise real OSG ownership and the exact candidate cleanup functions."""
import json
import subprocess
from pathlib import Path
from build_working_set_wp1442 import ROOT, ART, digest

SOURCE = ART / 'wp1443-revisit-source-v2'
OUT = ART / 'wp1443-revisit-host-v2'


def main():
    assert not (OUT / 'result.json').exists()
    OUT.mkdir(exist_ok=True)
    sink = (SOURCE / 'platform/ps3/osg/OsgNativeResourceSink.cpp').read_text()
    resources = (SOURCE / 'components/resource/resourcesystem.cpp').read_text()
    start = resources.index('        double liveResourceExpiry')
    expiry = resources[start:resources.index('\n    }\n', start)]
    start = sink.index('    void OsgNativeResourceSink::pruneUnused()')
    prune = sink[start:sink.index('    void OsgNativeResourceSink::clear()', start)]
    start = sink.index('            if (!entry.image.valid()\n')
    recycle = sink[start:sink.index('\n        }\n        if (destination', start)]
    fixture = (ROOT / 'tests/renderer/test_native_stream_prune_wp1435.cpp').read_text().split('int main()')[0]
    fixture = fixture.replace('osg::ref_ptr<const osg::Image> image;',
        'osg::observer_ptr<const osg::Image> image;')
    fixture = fixture.replace('    void pruneUnused();', '''    void pruneUnused();
    void recycle(unsigned protectedHandle) {
        TextureEntry* destination = nullptr;
        auto& entry = mTextures[0];
''' + recycle + '''
        assert((destination != nullptr) == (entry.handle == 0));
    }
''')
    fixture = '#include <osg/observer_ptr>\n#include "objectcache.hpp"\n' + expiry + '\n' + fixture
    fixture += prune + r'''
int main() {
    using Cache = Resource::GenericObjectCache<std::string>;
    Cache meshes, images;
    osg::ref_ptr<osg::Node> visible = new osg::Node;
    meshes.addEntryToObjectCache("live", visible);
    unsigned misses = 0;
    for (unsigned i=0; i<200; ++i) {
        meshes.update(10.0+i, liveResourceExpiry(0.0));
        if (meshes.getRefFromObjectCache("live").get() != visible.get()) ++misses;
    }
    assert(misses == 0); // Zero-expiry baseline drops this identity every update.
    assert(liveResourceExpiry(0.5) == 0.5);
    visible = nullptr;
    meshes.update(300.0, liveResourceExpiry(0.0));
    assert(meshes.getStats().mSize == 0);

    OsgNativeResourceSink native;
    native.mGeometryScanLength = native.mTextureScanLength = 1;
    for (unsigned visit=1; visit<=256; ++visit) {
        osg::ref_ptr<osg::Geode> parent = new osg::Geode;
        osg::ref_ptr<osg::Geometry> geometry = new osg::Geometry;
        parent->addDrawable(geometry);
        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D;
        texture->setImage(new osg::Image);
        images.addEntryToObjectCache("returning-texture", texture->getImage());
        native.mTextures[0] = {texture->getImage(), visit, 4096};
        native.mGeometry[0] = {geometry, visit, 1024};
        native.mStats.textureResidents = native.mStats.geometryResidents = 1;
        native.mStats.residentTextureBytes = 4096;
        native.mStats.residentGeometryBytes = 1024;
        const double t = 400.0 + visit;
        images.update(t, liveResourceExpiry(0.0));
        native.pruneUnused();
        assert(native.mTextures[0].handle == visit && native.mGeometry[0].handle == visit);
        // Simulate a render pass retaining a departing scene for one update.
        osg::ref_ptr<osg::Geode> deferred = parent;
        parent = nullptr;
        images.update(t+0.1, liveResourceExpiry(0.0));
        native.pruneUnused();
        assert(native.mGeometry[0].handle == visit);
        deferred = nullptr;
        texture = nullptr;
        images.update(t+0.2, liveResourceExpiry(0.0));
        native.pruneUnused();
        assert(images.getStats().mSize == 0);
        assert(native.mStats.textureResidents == 0 && native.mStats.geometryResidents == 0);
        assert(native.mStats.residentTextureBytes == 0 && native.mStats.residentGeometryBytes == 0);
        native.pruneUnused(); // Repeated cleanup cannot double release.
    }
    assert(native.mBackend.texture.size() == 256 && native.mBackend.geometry.size() == 256);
    // Weak identities can expire between sweeps. Recycle their GPU handle once.
    osg::ref_ptr<osg::Image> image = new osg::Image;
    native.mTextures[0] = {image.get(), 300, 128};
    native.mStats.textureResidents = 1; native.mStats.residentTextureBytes = 128;
    image = nullptr;
    native.recycle(300); // A packet's first texture is protected during its second upload.
    assert(native.mTextures[0].handle == 300);
    native.recycle(0);
    assert(native.mTextures[0].handle == 0 && native.mStats.textureResidents == 0);
    native.recycle(0); // Empty slots must remain reusable with the default protected handle.
    assert(native.mStats.residentTextureBytes == 0 && native.mBackend.texture.size() == 257);
    std::puts("PASS visits=256 live_identity_checks=200 deferred_release=1 stale_slot_recycle=1");
}
'''
    osg = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    results = []
    for name, code, expected in [('candidate', fixture, 0),
        ('zero-expiry-control', fixture.replace('return std::max(0.05, requested);', 'return requested;'), -1),
        ('strong-image-control', fixture.replace('osg::observer_ptr<const osg::Image> image;',
             'osg::ref_ptr<const osg::Image> image;'), -1)]:
        src = OUT / (name + '.cpp'); src.write_text(code)
        command = ['g++', '-std=c++20', '-D__PSL1GHT__', '-O1', '-g', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
            '-I' + str(SOURCE / 'components/resource'),
            '-isystem', str(osg/'build-host/include'), '-isystem',
            str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(src), str(osg/'build-host/lib/libosg.a'), str(osg/'build-host/lib/libOpenThreads.a'),
            '-lGL', '-pthread', '-ldl', '-o', str(OUT/name)]
        subprocess.run(command, check=True)
        run = subprocess.run([str(OUT/name)], capture_output=True, text=True)
        (OUT/(name+'.log')).write_text(run.stdout + run.stderr)
        if expected == 0:
            assert run.returncode == 0, run.stderr
        else:
            assert run.returncode != 0 and 'Assertion' in run.stderr, run.stderr
        print(name, run.returncode, run.stdout, flush=True)
        results.append(dict(name=name, expected_failure=expected != 0, returncode=run.returncode,
            source_sha256=digest(src), command=command))
    report = dict(passed=True, asan_ubsan=True, real_osg=True, visits=256, tests=results,
        tested_source_sha256={n:digest(SOURCE/n) for n in ('components/resource/resourcesystem.cpp',
            'platform/ps3/osg/OsgNativeResourceSink.cpp', 'platform/ps3/osg/OsgNativeResourceSink.hpp',
            'apps/openmw/mwworld/scene.cpp', 'platform/ps3/osg/OsgNativeWorldBridge.cpp')})
    (OUT/'result.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
