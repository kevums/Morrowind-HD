#!/usr/bin/env python3
"""Test actual candidate sink methods and real OSG main-stage callback ownership."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from prepare_main_scene_clear_wp1379 import ROOT,digest
from probe_legacy_stereo_clear_wp1377 import SUPPORT,CASES,block

EXTRA = r'''
std::optional<Renderer::MainSceneClearRequest> consumeMainSceneClearAcrossTu()
{ return Renderer::consumeMainSceneClear(); }
void runMainSceneCallbackTests();
void legacyCases();
int main() {
    legacyCases();
    runMainSceneCallbackTests();
    const float fog[4]={206.f/255,227.f/255,1,1};
    const float black[4]={0,0,0,1};
    for (unsigned mode=0;mode<3;++mode) {
        RsxRenderDevice d;
        d.mStereoActive=true; d.mWidth=mode==2?1920:1280; d.mHeight=mode==0?1470:mode==2?1080:720;
        d.logicalWidth=d.mWidth;d.logicalHeight=mode==2?1080:720;
        const unsigned width=mode==2?960:1280,height=d.logicalHeight;
        d.mEyeTargets={Target{width,height,10},Target{width,height,11}};
        LegacyGlRsxCommandSink s(d);
        Renderer::MainSceneClearRequest r;
        r.camera=&d;r.frameNumber=42;r.mask=GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_STENCIL_BUFFER_BIT;
        r.sourceWidth=d.logicalWidth/2;r.sourceHeight=height;
        auto clear=[&](unsigned eye,unsigned mask) {
            r.eye=eye;r.mask=mask;
            assert(s.setViewport(0,0,r.sourceWidth,r.sourceHeight));
            assert(s.setScissor(0,0,r.sourceWidth,r.sourceHeight,true));
            const Renderer::MainSceneClearScope scope(r);
            return s.clear(mask,fog,.25,0x5a);
        };
        assert(clear(0,r.mask));
        assert(d.gpu.clears.size()==1 && d.gpu.clears.back().target==10);
        assert(d.gpu.clears.back().color==0xffcee3ff && d.gpu.clears.back().depth==0x4000005a);
        assert(d.gpu.clears.back().scissor.x==0 && d.gpu.clears.back().scissor.y==0);
        assert(d.gpu.clears.back().scissor.w==width && d.gpu.clears.back().scissor.h==height);
        // Even a completely empty main scene owns its background. A later
        // unowned UI clear cannot erase that completed eye.
        assert(s.clear(GL_COLOR_BUFFER_BIT,black,1,0) && d.gpu.clears.size()==1);
        d.mNativeWorld.value.worldDrawsSubmitted=100;
        assert(clear(1,r.mask) && d.gpu.clears.size()==2 && d.gpu.clears.back().target==11);
        assert(clear(0,r.mask) && d.gpu.clears.size()==2);
        assert(d.mNativeWorld.invalidations==2 && d.gpu.depthWrite);
        ++d.mFrameLifecycleStats.framesBegun;
        d.mGameFrameWorldDrawBaseline=100;
        r.frameNumber=43;r.colorMask=Renderer::ColorWriteRed|Renderer::ColorWriteBlue;
        assert(clear(1,GL_COLOR_BUFFER_BIT));
        assert(d.gpu.clears.back().mask==(GCM_CLEAR_R|GCM_CLEAR_B));
        r.camera=&s;assert(!clear(0,GL_COLOR_BUFFER_BIT));r.camera=&d;
        ++d.mFrameLifecycleStats.framesBegun;
        for (unsigned state=0;state<4;++state) {
            d.mGameShadowCascadeActive=state==0;d.mLocalMapActive=state==1;
            d.mActivePreview=state==2;d.mFirstPersonPhase=state==3?Renderer::FirstPersonPhase::Color:Renderer::FirstPersonPhase::Idle;
            assert(!clear(0,GL_DEPTH_BUFFER_BIT));
        }
        d.mGameShadowCascadeActive=false;d.mLocalMapActive=false;d.mActivePreview=false;d.mFirstPersonPhase=Renderer::FirstPersonPhase::Idle;
        assert(clear(0,GL_DEPTH_BUFFER_BIT));assert(d.gpu.clears.back().mask==GCM_CLEAR_Z);
        ++d.mFrameLifecycleStats.framesBegun;
        r.sourceHeight=1;assert(!clear(0,GL_COLOR_BUFFER_BIT));r.sourceHeight=height;
        r.sourceX=17;assert(!clear(0,GL_COLOR_BUFFER_BIT));r.sourceX=0;
        r.eye=0;r.mask=GL_COLOR_BUFFER_BIT;
        { const Renderer::MainSceneClearScope scope(r);
          assert(!s.clear(GL_DEPTH_BUFFER_BIT,fog,1,0));
          assert(!Renderer::consumeMainSceneClear()); }
        assert(d.gpu.clears.size()==4);
    }
    std::puts("WP1379_MAIN_SCENE_HOST_PASS profiles=3 legacy_cases=8 real_osg_callback=1 empty_scene=1 ownership=1 masks=1");
}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();assert not out.exists()
    manifest_path=args.source_root/'source-manifest.json'
    m=json.loads(manifest_path.read_bytes());assert m['work_package']=='WP-1379'
    checked={str(manifest_path.resolve()):digest(manifest_path)}
    for row in m['files']:
        for role in ('control','candidate'):
            assert digest(row[role])==row[role+'_sha256'];checked[row[role]]=row[role+'_sha256']
    for row in m['helpers'].values():
        assert digest(row['path'])==row['sha256'];checked[row['path']]=row['sha256']
    sink=args.source_root/'candidate/platform/ps3/rsx/LegacyGlRsxCommandSink.cpp'
    header=args.source_root/'candidate/platform/ps3/rsx/LegacyGlRsxCommandSink.hpp'
    names=['std::uint8_t colorByte(', 'std::uint32_t packColor(', 'std::uint32_t packDepthStencil(',
        'bool LegacyGlRsxCommandSink::validRectangle(', 'void LegacyGlRsxCommandSink::reject()',
        'bool LegacyGlRsxCommandSink::setViewport(', 'bool LegacyGlRsxCommandSink::setScissor(',
        'bool LegacyGlRsxCommandSink::clear(']
    methods='\n\n'.join(block(sink.read_text(),name) for name in names)
    support=SUPPORT.replace('ABI_PATH',str(ROOT/'platform/ps3/compat/LegacyGlAbi.hpp')).replace(
        'STATS_BODY',block(header.read_text(),'struct LegacyGlRsxSinkStats'))
    support=support.replace('#define __PSL1GHT__ 1', '#include "platform/ps3/renderer/MainSceneClear.hpp"\n'
        '#include "platform/ps3/renderer/NativeFirstPersonTargets.hpp"\n'
        'namespace Renderer=OpenMWPS3::Renderer;\n#define __PSL1GHT__ 1')
    support=support.replace('struct NativeWorld { WorldStats value; WorldStats stats() const { return value; } };',
        'struct NativeWorld { WorldStats value; unsigned invalidations=0; WorldStats stats() const { return value; }'
        ' void invalidateDrawSurfaceBinding() { ++invalidations; } };\nstruct Target { unsigned width=1280,height=720,id=0; };')
    support=support.replace('    Rect viewport,scissor;', '    bool depthWrite=false;\n    Rect viewport,scissor;')
    support=support.replace('struct WorldStats', 'constexpr unsigned GCM_TRUE=1;\n'
        'void rsxSetDepthWriteEnable(Gpu* g,unsigned value) { g->depthWrite=value; }\nstruct WorldStats')
    support=support.replace('    NativeWorld mNativeWorld;', '    NativeWorld mNativeWorld;\n'
        '    bool mStereoActive=false,mGameShadowCascadeActive=false,mLocalMapActive=false,mActivePreview=false;\n'
        '    Renderer::FirstPersonPhase mFirstPersonPhase=Renderer::FirstPersonPhase::Idle;\n'
        '    struct { unsigned framesBegun=1; } mFrameLifecycleStats;\n'
        '    unsigned logicalWidth=1280,logicalHeight=720;\n'
        '    std::array<Target,2> mEyeTargets;\n'
        '    Target frameSurface() const { return {logicalWidth,logicalHeight,0}; }\n'
        '    void setSurface(const Target& t) { gpu.target=t.id; }\n'
        '    void setDrawState(unsigned w,unsigned h) { gpu.viewport={0,0,w,h};gpu.scissor={0,0,w,h}; }')
    members=header.read_text().split('        const void* mMainSceneClearCamera',1)[1].split('\n    };',1)[0]
    support=support.replace('    LegacyGlRsxSinkStats mStats;',
        '    LegacyGlRsxSinkStats mStats;\n    const void* mMainSceneClearCamera'+members)
    out.mkdir(parents=True)
    source=out/'sink.cpp';source.write_bytes((support+'\n'+methods+'\n'+CASES.replace('int main()', 'void legacyCases()')+EXTRA).encode())
    osg=Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    callback=ROOT/'tests/renderer/probe_main_scene_callback_wp1379.cpp'
    binary=out/'probe'
    libs=[osg/'build-host/lib'/p for p in ('libosgUtil.a','libosg.a','libOpenThreads.a')]
    command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(ROOT),
        '-isystem',str(osg/'build-host/include'),'-isystem',str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
        str(source),str(callback),'-Wl,--gc-sections',*[str(p) for p in libs],'-lGL','-pthread','-ldl','-o',str(binary)]
    build=subprocess.run(command,text=True,capture_output=True)
    (out/'compile.log').write_bytes((build.stdout+build.stderr).encode());assert build.returncode==0,build.stderr
    env=os.environ.copy();env.update(ASAN_OPTIONS='detect_leaks=1',UBSAN_OPTIONS='halt_on_error=1')
    run=subprocess.run([str(binary)],text=True,capture_output=True,env=env)
    (out/'run.log').write_bytes((run.stdout+run.stderr).encode());assert run.returncode==0,run.stdout+run.stderr
    assert 'WP1379_MAIN_SCENE_HOST_PASS' in run.stdout
    for p in [Path(__file__),ROOT/'tools/probe_legacy_stereo_clear_wp1377.py',callback,source,binary,out/'compile.log',out/'run.log',*libs]:
        checked[str(p.resolve())]=digest(p)
    result=dict(work_package='WP-1379',source_manifest_sha256=digest(manifest_path),
        actual_sink_methods=True,real_osg_callback=True,asan_ubsan_passed=True,
        profiles=3,legacy_cases=8,empty_scene_owned=True,one_clear_scope=True,
        camera_eye_frame_and_offscreen_guards=True,color_depth_stencil_masks=True,
        callback_composition_and_unwind=True,shared_context_across_translation_units=True,
        compiler_command=command,checked_files_sha256=checked,
        rsx_gpu_executed=False,hardware_freeze_resolved=False)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(run.stdout)


if __name__=='__main__':main()
