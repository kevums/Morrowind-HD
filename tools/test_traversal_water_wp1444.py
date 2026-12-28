"""Run the actual water routing function through OSG and native bin extraction."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
SOURCE = ART / 'wp1444-traversal-source-v9'
OUT = ART / 'wp1444-water-order-host-v1'


def main():
    OUT.mkdir(exist_ok=False)
    water = (SOURCE / 'apps/openmw/mwrender/water.cpp').read_text()
    a = water.index('        void routePs3BoundedWater(')
    b = water.index('\n    }\n#endif', a)
    route = water[a:b]
    shared = (ROOT / 'tests/renderer/test_osg_render_leaf_bridge.cpp').read_text()
    shared = shared[:shared.index('    void testExactRenderBinOrderAndResolvedState()')] + '}\n'
    header = (SOURCE / 'apps/openmw/mwrender/renderbin.hpp').read_text()
    body = r'''
int main() {
    Scene opaque, terrain, water;
    water.depth->setFunction(osg::Depth::LEQUAL);
    water.depth->setWriteMask(false);
    water.commonState->setMode(GL_CULL_FACE, osg::StateAttribute::OFF);
    water.commonState->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA));
    MWRender::routePs3BoundedWater(*water.commonState);
    osg::ref_ptr<osgUtil::RenderBin> root = new osgUtil::RenderBin;
    root->getRenderLeafList().push_back(opaque.addLeaf("opaque"));
    root->find_or_insert(1,"RenderBin")->getRenderLeafList().push_back(terrain.addLeaf("terrain-layer"));
    root->find_or_insert(water.commonState->getBinNumber(),"RenderBin")->getRenderLeafList().push_back(
        water.addLeaf("water",osg::StateAttribute::ON));
    osg::ref_ptr<osg::State> state = new osg::State;
    osgUtil::RenderLeaf* previous = nullptr;
    CollectingSink sink;
    auto result=OpenMWPS3::OSG::extractRenderBin(*root,*state,previous,sink);
    require(result.passed && result.leavesRejected==0,"all water/terrain leaves accepted");
    require(sink.names==std::vector<std::string>{"opaque","terrain-layer","water"},
        "water must follow terrain layers");
    const auto& last=sink.draws.back();
    require(last.simpleWater && last.depthTest && !last.depthWrite
        && last.blendMode==OpenMWPS3::Renderer::NativeBlendMode::Alpha,"water preserves blend/depth");
    clearStateStack(*state);
    std::puts("PASS native_water_order terrain_before_water=1 depth_preserved=1");
}
'''
    osg = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    bridge = SOURCE / 'platform/ps3/osg/OsgRenderLeafBridge.cpp'
    rows = []
    for name, selected in [('candidate', route), ('bin-zero-control', route.replace('RenderBin_Water, "OpenMWPS3WorldBin"', '0, "OpenMWPS3WorldBin"'))]:
        source = OUT / (name + '.cpp')
        source.write_text(shared + header + '\nnamespace MWRender {\n' + selected + '\n}\n' + body)
        command = ['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined',
            '-fno-omit-frame-pointer','-I'+str(ROOT),'-I'+str(SOURCE/'platform/ps3/osg'),
            '-isystem',str(osg/'build-host/include'),'-isystem',str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(source),str(bridge),str(osg/'build-host/lib/libosgUtil.a'),str(osg/'build-host/lib/libosg.a'),
            str(osg/'build-host/lib/libOpenThreads.a'),'-lGL','-pthread','-ldl','-o',str(OUT/name)]
        subprocess.run(command,check=True)
        run = subprocess.run([str(OUT/name)],capture_output=True,text=True)
        (OUT/(name+'.log')).write_text(run.stdout+run.stderr)
        assert run.returncode==0 if name=='candidate' else 'FAIL: water must follow terrain layers' in run.stderr,run.stderr
        print(name,run.returncode,run.stdout,flush=True)
        rows.append(dict(name=name,command=command,returncode=run.returncode))
    (OUT/'result.json').write_text(json.dumps(dict(passed=True,asan_ubsan=True,tests=rows,
        water_sha256=hashlib.sha256((SOURCE/'apps/openmw/mwrender/water.cpp').read_bytes()).hexdigest()),indent=2)+'\n')


if __name__=='__main__': main()
