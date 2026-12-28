#!/usr/bin/env python3
"""Exercise actual legacy sink methods with recorded RSX commands, without a GPU."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'platform/ps3/rsx/LegacyGlRsxCommandSink.cpp'
SOURCE_SHA = 'bd5018289ef8e47377f22915fab0b8937552951c0d65bedc5d851d276945e76f'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def block(text, signature):
    assert text.count(signature) == 1, signature
    start = text.index(signature)
    brace = text.index('{', start)
    depth = 1
    end = brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


SUPPORT = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>
#define __PSL1GHT__ 1
#include "ABI_PATH"
// Symbolic clear-bit tokens suffice: the test records calls, not GPU execution.
constexpr unsigned GCM_CLEAR_R=1, GCM_CLEAR_G=2, GCM_CLEAR_B=4, GCM_CLEAR_A=8,
    GCM_CLEAR_Z=16, GCM_CLEAR_S=32;
constexpr std::uint32_t SupportedClearMask
    = GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_STENCIL_BUFFER_BIT;
struct Rect { unsigned x=0,y=0,w=0,h=0; };
struct Clear { unsigned target,color,depth,mask; Rect scissor; };
struct Gpu {
    unsigned target=1, color=0, depth=0;
    Rect viewport,scissor;
    std::vector<Clear> clears;
};
void rsxSetScissor(Gpu* g,unsigned x,unsigned y,unsigned w,unsigned h)
{ g->scissor={x,y,w,h}; }
void rsxSetClearColor(Gpu* g,unsigned c) { g->color=c; }
void rsxSetClearDepthStencil(Gpu* g,unsigned d) { g->depth=d; }
void rsxClearSurface(Gpu* g,unsigned mask)
{ g->clears.push_back({g->target,g->color,g->depth,mask,g->scissor}); }
struct WorldStats { std::uint32_t worldDrawsSubmitted=0; };
struct NativeWorld { WorldStats value; WorldStats stats() const { return value; } };
struct RsxRenderDevice {
    Gpu gpu;
    bool mInitialized=true, mGameFrameActive=true;
    Gpu* mContext=&gpu;
    std::uint32_t mWidth=1280,mHeight=720,mGameFrameWorldDrawBaseline=0;
    NativeWorld mNativeWorld;
    void setViewport(unsigned x,unsigned y,unsigned w,unsigned h)
    { gpu.viewport={x,y,w,h}; }
};
STATS_BODY;
class LegacyGlRsxCommandSink {
public:
    explicit LegacyGlRsxCommandSink(RsxRenderDevice& d):mDevice(d){}
    bool validRectangle(int,int,int,int) const;
    void reject();
    bool setViewport(int,int,int,int);
    bool setScissor(int,int,int,int,bool);
    bool clear(std::uint32_t,const float[4],double,std::uint32_t);
    RsxRenderDevice& mDevice;
    LegacyGlRsxSinkStats mStats;
};
'''

CASES = r'''
unsigned areaWithinEye(Rect r) {
    const unsigned right=std::min(1280U,r.x+r.w), bottom=std::min(720U,r.y+r.h);
    return (right>r.x ? right-r.x : 0U)*(bottom>r.y ? bottom-r.y : 0U);
}
void run(const char* name,unsigned physicalHeight,unsigned x,unsigned w,
    bool scissorEnabled,unsigned priorWorldDraws,unsigned expectedY,unsigned expectedArea,
    unsigned expectedClears) {
    RsxRenderDevice d;
    d.mHeight=physicalHeight;
    d.mNativeWorld.value.worldDrawsSubmitted=priorWorldDraws;
    // clearStereoEyeTargets ends with the right eye selected; no GPU is simulated.
    d.gpu.target=1;
    LegacyGlRsxCommandSink sink(d);
    assert(sink.setViewport(x,0,w,720));
    assert(sink.setScissor(x,0,w,720,scissorEnabled));
    const float fog[4]={245.0F/255,235.0F/255,224.0F/255,1};
    assert(sink.clear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_STENCIL_BUFFER_BIT,
        fog,1.0,0));
    assert(d.gpu.viewport.y==physicalHeight-720);
    assert(d.gpu.scissor.y==expectedY);
    assert(d.gpu.clears.size()==expectedClears);
    const unsigned area=expectedClears ? areaWithinEye(d.gpu.clears.back().scissor) : 0;
    assert(area==expectedArea);
    for (const auto& c:d.gpu.clears) {
        assert(c.target==1 && c.color==0xfff5ebe0 && c.depth==0xffffff00);
        assert(c.mask==(GCM_CLEAR_R|GCM_CLEAR_G|GCM_CLEAR_B|GCM_CLEAR_A|GCM_CLEAR_Z|GCM_CLEAR_S));
    }
    assert(sink.mStats.rejectedCommands==0);
    assert(sink.mStats.suppressedClearsAfterNativeWorld==(priorWorldDraws ? 1U : 0U));
    std::printf("WP1377_WITNESS {\"case\":\"%s\",\"display_height\":%u,"
        "\"viewport_y\":%u,\"scissor_y\":%u,\"clear_calls\":%u,"
        "\"selected_surface_scissor_intersection_pixels\":%u,\"other_surface_clear_calls\":0}\n",
        name,physicalHeight,d.gpu.viewport.y,d.gpu.scissor.y,expectedClears,area);
}
int main() {
    run("mono_full_rect",720,0,1280,true,0,0,1280*720,1);
    run("frame_packed_full_rect",1470,0,1280,true,0,750,0,1);
    run("frame_packed_left_half",1470,0,640,true,0,750,0,1);
    run("frame_packed_scissor_disabled",1470,0,1280,false,0,0,1280*720,1);
    run("sequential_full_rect",720,0,1280,true,0,0,1280*720,1);
    run("sequential_left_half",720,0,640,true,0,0,640*720,1);
    run("sequential_right_half",720,640,640,true,0,0,640*720,1);
    run("later_clear_suppressed",1470,0,1280,true,1,750,0,0);
    RsxRenderDevice d; LegacyGlRsxCommandSink s(d);
    assert(!s.setViewport(-1,0,1,1));
    assert(!s.setScissor(0,0,1281,720,true));
    const float color[4]={0,0,0,1};
    assert(!s.clear(0x80000000U,color,1,0));
    assert(d.gpu.clears.empty() && s.mStats.rejectedCommands==3);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    assert not output.exists() and not args.report.exists()
    assert digest(SOURCE) == SOURCE_SHA
    audit = json.loads((ROOT/'reports/renderer/wp1372-rsx-wait-native-audit-v1.json').read_bytes())
    assert audit['verification_passed'] and audit['checked_files_sha256'][str(SOURCE)] == SOURCE_SHA
    text = SOURCE.read_text()
    names = ['std::uint8_t colorByte(', 'std::uint32_t packColor(',
        'std::uint32_t packDepthStencil(', 'bool LegacyGlRsxCommandSink::validRectangle(',
        'void LegacyGlRsxCommandSink::reject()', 'bool LegacyGlRsxCommandSink::setViewport(',
        'bool LegacyGlRsxCommandSink::setScissor(', 'bool LegacyGlRsxCommandSink::clear(']
    functions = [block(text,name) for name in names]
    header = ROOT/'platform/ps3/rsx/LegacyGlRsxCommandSink.hpp'
    stats = block(header.read_text(),'struct LegacyGlRsxSinkStats')
    abi = ROOT/'platform/ps3/compat/LegacyGlAbi.hpp'
    support = SUPPORT.replace('ABI_PATH', str(abi)).replace('STATS_BODY', stats)
    output.mkdir(parents=True)
    source = output/'legacy-clear-witness.cpp'
    source.write_bytes((support+'\n'+'\n\n'.join(functions)+'\n'+CASES).encode())
    compiler = shutil.which('clang++') or shutil.which('g++')
    assert compiler
    binary = output/'legacy-clear-witness'
    command = [compiler,'-std=c++17','-Wall','-Wextra','-Werror','-O1','-g',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer',str(source),'-o',str(binary)]
    build = subprocess.run(command, text=True, capture_output=True)
    (output/'compile.log').write_bytes((build.stdout+build.stderr).encode())
    assert build.returncode == 0, build.stderr
    run = subprocess.run([str(binary)], text=True, capture_output=True)
    (output/'run.log').write_bytes((run.stdout+run.stderr).encode())
    assert run.returncode == 0, run.stdout+run.stderr
    rows = [json.loads(line.split(' ',1)[1]) for line in run.stdout.splitlines()
        if line.startswith('WP1377_WITNESS ')]
    assert len(rows)==8 and not run.stderr
    files = [SOURCE,header,abi,Path(__file__).resolve(),source,binary,
        output/'compile.log',output/'run.log']
    report = dict(work_package='WP-1377',host_witness_passed=True,
        actual_methods_extracted=len(functions),case_results=rows,invalid_input_cases=3,
        compiler_command=command,compiler_version=subprocess.check_output([compiler,'--version'],text=True),
        extracted_function_sha256={n:hashlib.sha256(f.encode()).hexdigest() for n,f in zip(names,functions)},
        scoped_mock='Record RSX clear/scissor/viewport calls; intersect submitted rectangle with a 1280x720 eye.',
        actual_runtime_gl_call_order_observed=False,rsx_gpu_executed=False,
        source_changed=False,hardware_boot_freeze_explained=False,
        warning='Conditional source witness only. Caller order, masks and bound surfaces still require runtime evidence.',
        checked_files_sha256={str(p):digest(p) for p in files})
    args.report.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(run.stdout,end='')
    print('WP1377_LEGACY_CLEAR_WITNESS_PASS methods=8 cases=8 invalid_cases=3 gpu_executed=0')


if __name__=='__main__':
    main()
