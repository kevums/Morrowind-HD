#!/usr/bin/env python3
"""Check trace bounds, cross-unit state, RSX forwarding and source reconstruction."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from prepare_stereo_clear_trace_wp1378 import ROOT, INCLUDE, CAPTURE, SINK, digest

STUB=r'''
#pragma once
#include <array>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <vector>
struct Context {};
struct Surface {
    unsigned width=1280,height=720,colorTarget=3,depthOffset=33;
    unsigned colorOffset[4]={11,22,0,0};
};
inline std::vector<std::array<unsigned,8>> calls;
inline unsigned opens=0,failMode=0;
inline std::FILE* traceOpen(const char* path,const char* mode) {
    ++opens;
    if (failMode==1 || (failMode==2 && mode[0]=='a')) { errno=ENOSPC; return nullptr; }
    if (failMode==3) return std::fopen("/dev/full",mode);
    return std::fopen(path,mode);
}
inline void rsxSetSurface(Context*,const Surface* s)
{ calls.push_back({1,s->width,s->height,s->colorTarget,s->colorOffset[0],s->colorOffset[1],s->depthOffset,0}); }
inline void rsxSetScissor(Context*,std::uint16_t x,std::uint16_t y,std::uint16_t w,std::uint16_t h)
{ calls.push_back({2,x,y,w,h,0,0,0}); }
inline void rsxSetViewport(Context*,std::uint16_t x,std::uint16_t y,std::uint16_t w,std::uint16_t h,
    float n,float f,const float* scale,const float* offset)
{
    assert(n==.25F && f==.75F && scale[2]==3 && offset[3]==8);
    calls.push_back({3,x,y,w,h,0,0,0});
}
#define OPENMW_PS3_CLEAR_TRACE_PATH "trace.txt"
#define OPENMW_PS3_CLEAR_TRACE_OPEN traceOpen
#include "TRACE_HEADER"
namespace Trace=OpenMWPS3::Diagnostic::StereoClearTrace;
void other(Context*);
Trace::State* otherState();
'''
OTHER=r'''
#include "stub.hpp"
void other(Context* c) {
    Surface s; const float scale[4]={1,2,3,4},offset[4]={5,6,7,8};
    rsxSetSurface(c,&s);
    rsxSetViewport(c,1,750,640,720,.25F,.75F,scale,offset);
    rsxSetScissor(c,0,750,640,720);
}
Trace::State* otherState() { return &Trace::state(); }
'''
MAIN=r'''
#include "stub.hpp"
#include <fstream>
#include <string>
std::vector<std::string> lines() {
    std::ifstream in("trace.txt"); std::vector<std::string> result; std::string s;
    while (std::getline(in,s)) result.push_back(s);
    return result;
}
void reset(unsigned failure=0) { Trace::state()={}; opens=0; failMode=failure; }
void capture(Context* c,unsigned frame,unsigned draws) {
    Trace::Sample s; s.frame=frame;s.worldDraws=draws;s.color=0xffaabbcc;
    errno=EDOM; Trace::capture(c,s); assert(errno==EDOM);
}
int main() {
    static_assert(sizeof(Trace::State)<8192);
    Context c,d;
    assert(&Trace::state()==otherState());
    reset(); other(&c);
    assert(calls.size()==3 && calls[0][0]==1 && calls[1][0]==3 && calls[2][0]==2);
    assert(calls[0][4]==11 && calls[0][5]==22 && calls[0][6]==33);
    assert(calls[1][1]==1 && calls[1][2]==750 && calls[2][3]==640);
    assert(Trace::state().raster.known==7 && Trace::state().raster.colors[1]==22);
    { std::ofstream old("trace.txt");old<<"stale previous run\n"; }
    for (unsigned i=1;i<=20;++i) capture(&c,i,0);
    assert(opens==0 && lines()==std::vector<std::string>{"stale previous run"});
    capture(&c,21,1);
    auto history=lines();assert(history.size()==16 && history.front().find("ordinal=6 ")!=std::string::npos);
    assert(history.back().find("ordinal=21 ")!=std::string::npos);
    assert(history.back().find("context_match=1 known=7")!=std::string::npos);
    assert(history.back().find("colors=11,22,0,0 depth=33")!=std::string::npos);
    assert(history.back().find("scissor=0,750,640,720")!=std::string::npos);
    for (unsigned i=22;i<=100;++i) capture(&c,i,5);
    auto final=lines();assert(final.size()==48 && opens==33 && Trace::state().done);
    assert(final.back().find("ordinal=53 ")!=std::string::npos);
    const auto before=calls.size();other(&c);
    assert(calls.size()==before+3); // Exhausting tracing must never drop RSX commands.
    reset(1);capture(&c,1,1);capture(&c,2,1);
    assert(opens==1 && Trace::state().done && !Trace::state().started);
    assert(lines()==final); // Failed first open never appends to an old run.
    reset();capture(&c,1,1);failMode=2;capture(&c,2,1);capture(&c,3,1);
    assert(opens==2 && Trace::state().done && lines().size()==1);
    reset(3);capture(&c,1,1);assert(opens==1 && Trace::state().done);
    reset();other(&c);rsxSetScissor(&d,10,20,30,40);
    assert(Trace::state().raster.known==4 && Trace::state().raster.width==0);
    capture(&c,1,1);assert(lines()[0].find("context_match=0 known=4")!=std::string::npos);
    std::puts("WP1378_TRACE_HOST_PASS bounds=48 opens=33 shared_state=1 forwarding=1 errno=1 failures=3");
}
'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();out=args.output.resolve();assert not out.exists()
    checked={}
    def watch(p,expected=None):
        p=Path(p).resolve();h=digest(p);assert expected is None or h==expected,str(p)
        checked[str(p)]=h;return p
    manifest_path=watch(args.source_root/'source-manifest.json')
    m=json.loads(manifest_path.read_bytes());assert m['work_package']=='WP-1378'
    for row in m['files']:
        before=watch(row['control'],row['control_sha256']).read_text()
        after=watch(row['candidate'],row['candidate_sha256']).read_text()
        assert after.replace(INCLUDE,'').replace(CAPTURE,'')==before
        assert after.count(CAPTURE)==int(row['relative']==SINK)
        assert after.count(INCLUDE)==1
    header=watch(m['new_header']['candidate'],m['new_header']['candidate_sha256'])
    watch(m['preparer'],m['preparer_sha256']);watch(m['template'],m['template_sha256'])
    out.mkdir(parents=True)
    for name,data in [('stub.hpp',STUB.replace('TRACE_HEADER',str(header))),('other.cpp',OTHER),('main.cpp',MAIN)]:
        (out/name).write_bytes(data.encode());watch(out/name)
    compiler=shutil.which('clang++') or shutil.which('g++');assert compiler
    exe=out/'trace-host'
    command=[compiler,'-std=c++17','-O1','-g','-Wall','-Wextra','-Werror',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer',str(out/'main.cpp'),str(out/'other.cpp'),'-o',str(exe)]
    build=subprocess.run(command,text=True,capture_output=True)
    (out/'compile.log').write_bytes((build.stdout+build.stderr).encode());assert build.returncode==0,build.stderr
    run=subprocess.run([str(exe)],cwd=out,text=True,capture_output=True)
    (out/'run.log').write_bytes((run.stdout+run.stderr).encode());assert run.returncode==0,run.stdout+run.stderr
    assert 'WP1378_TRACE_HOST_PASS' in run.stdout and not run.stderr
    for p in (exe,out/'compile.log',out/'run.log',Path(__file__)):watch(p)
    report=dict(work_package='WP-1378',source_manifest_sha256=digest(manifest_path),
        source_reconstruction_passed=True,asan_ubsan_passed=True,rsx_commands_forwarded=True,
        shared_state_across_translation_units=True,trace_bounded=True,errno_preserved=True,
        no_file_before_world_draws=True,failed_first_open_preserves_old_file=True,
        failed_append_and_flush_stop_trace=True,context_changes_discard_old_raster=True,
        compiler_command=command,checked_files_sha256=checked,rsx_gpu_executed=False,
        runtime_tested=False,hardware_freeze_resolved=False)
    (out/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());print(run.stdout,end='')


if __name__=='__main__':main()
