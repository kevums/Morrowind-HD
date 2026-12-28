#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <iomanip>
#include <sstream>
#include <string>
#include <vector>

struct rsxVertexProgram { unsigned id; };
struct rsxFragmentProgram { unsigned id; };
struct rsxProgramConst { unsigned index; };
struct rsxProgramAttrib { unsigned index; };
struct gcmContextData { std::uint32_t* current; std::uint32_t* end; };
inline constexpr unsigned GCM_FALSE=0, GCM_TRUE=1, GCM_FUNC_ADD=10,
    GCM_ONE=11, GCM_SRC_ALPHA=12, GCM_ONE_MINUS_SRC_ALPHA=13,
    GCM_LOCATION_RSX=14, GCM_INVALIDATE_TEXTURE=15,
    GCM_VERTEX_DATA_TYPE_F32=16, GCM_TYPE_TRIANGLES=17,
    GCM_COLOR_MASK_R=1, GCM_COLOR_MASK_G=2, GCM_COLOR_MASK_B=4, GCM_COLOR_MASK_A=8,
    GCM_COLOR_MASK_MRT1_R=16, GCM_COLOR_MASK_MRT1_G=32,
    GCM_COLOR_MASK_MRT1_B=64, GCM_COLOR_MASK_MRT1_A=128;
// This recorder models command submission, not GPU execution or timing.
struct UiCommandRecorder
{
    unsigned vertex=999, fragment=999, vertexLoads=0, fragmentLoads=0, matrixLoads=0, draws=0;
    int callbackResult=0;
    std::array<float,16> matrix{};
    std::vector<std::string> commands;
    template<class... T> void record(const char* name, T... values)
    {
        std::ostringstream text;
        text << std::setprecision(9) << name;
        ((text << ' ' << values), ...);
        commands.push_back(text.str());
    }
};
inline UiCommandRecorder trace;
inline void rsxLoadVertexProgram(gcmContextData*, rsxVertexProgram* p, void*)
{ trace.vertex=p->id; ++trace.vertexLoads; }
inline void rsxLoadFragmentProgramLocation(gcmContextData*, rsxFragmentProgram* p, unsigned offset, unsigned location)
{ trace.fragment=p->id; ++trace.fragmentLoads; if(offset!=p->id*64 || location!=GCM_LOCATION_RSX) std::abort(); }
inline void rsxSetVertexProgramParameter(gcmContextData*, rsxVertexProgram*, rsxProgramConst*, const float* values)
{ std::copy_n(values,16,trace.matrix.begin()); ++trace.matrixLoads; }
inline void rsxSetViewport(gcmContextData*, unsigned x,unsigned y,unsigned w,unsigned h,float near,float far,
    const float* scale,const float* offset)
{
    trace.record("viewport",x,y,w,h,near,far);
    trace.record("viewport_transform",scale[0],scale[1],scale[2],scale[3],offset[0],offset[1],offset[2],offset[3]);
}
inline void rsxSetColorMask(gcmContextData*, unsigned value) { trace.record("mask",value); }
inline void rsxSetColorMaskMrt(gcmContextData*, unsigned value) { trace.record("mrt_mask",value); }
inline void rsxSetScissor(gcmContextData*,unsigned x,unsigned y,unsigned w,unsigned h) { trace.record("scissor",x,y,w,h); }
inline void rsxSetDepthTestEnable(gcmContextData*,unsigned value) { trace.record("depth_test",value); }
inline void rsxSetDepthWriteEnable(gcmContextData*,unsigned value) { trace.record("depth_write",value); }
inline void rsxSetCullFaceEnable(gcmContextData*,unsigned value) { trace.record("cull",value); }
inline void rsxSetAlphaTestEnable(gcmContextData*,unsigned value) { trace.record("alpha_test",value); }
inline void rsxSetBlendEnable(gcmContextData*,unsigned value) { trace.record("blend",value); }
inline void rsxSetBlendEnableMrt(gcmContextData*,unsigned a,unsigned b,unsigned c) { trace.record("mrt_blend",a,b,c); }
inline void rsxSetBlendEquation(gcmContextData*,unsigned a,unsigned b) { trace.record("blend_equation",a,b); }
inline void rsxSetBlendFunc(gcmContextData*,unsigned a,unsigned b,unsigned c,unsigned d) { trace.record("blend_func",a,b,c,d); }
inline void rsxInvalidateTextureCache(gcmContextData*,unsigned value) { trace.record("invalidate_texture",value); }
inline void rsxBindVertexArrayAttrib(gcmContextData*,unsigned index,unsigned frequency,unsigned offset,
    unsigned stride,unsigned count,unsigned type,unsigned location)
{ trace.record("array",index,frequency,offset,stride,count,type,location); }
inline void rsxDrawVertexArray(gcmContextData*, unsigned primitive, unsigned first, unsigned count)
{
    ++trace.draws;
    trace.record("draw", primitive,first,count,trace.vertex,trace.fragment);
    for (float value:trace.matrix) trace.record("matrix_component",value);
}
inline int rsxContextCallback(gcmContextData*,unsigned words)
{ trace.record("callback",words); return trace.callbackResult; }
inline void rsxFlushBuffer(gcmContextData*) { trace.record("flush"); }
inline void rsxFinish(gcmContextData*,unsigned value) { trace.record("finish",value); }
