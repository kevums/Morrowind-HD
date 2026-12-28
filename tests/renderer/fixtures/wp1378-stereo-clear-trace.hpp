#pragma once
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>

#ifndef OPENMW_PS3_CLEAR_TRACE_PATH
#define OPENMW_PS3_CLEAR_TRACE_PATH "/dev_hdd0/tmp/openmw_ps3_w1378_stereo_clear.txt"
#endif
#ifndef OPENMW_PS3_CLEAR_TRACE_OPEN
#define OPENMW_PS3_CLEAR_TRACE_OPEN std::fopen
#endif

namespace OpenMWPS3::Diagnostic::StereoClearTrace
{
    struct Rect { unsigned x=0, y=0, width=0, height=0; };
    struct Raster
    {
        const void* context=nullptr;
        const char* surfaceWriter="unknown";
        const char* viewportWriter="unknown";
        const char* scissorWriter="unknown";
        unsigned known=0, width=0, height=0, target=0, depth=0;
        std::array<unsigned,4> colors {};
        Rect viewport, scissor;
    };
    struct Sample
    {
        Raster raster;
        unsigned ordinal=0, frame=0, worldDraws=0, baseline=0;
        unsigned flags=0, phase=0, displayWidth=0, displayHeight=0;
        unsigned glMask=0, color=0, depthStencil=0, suppressed=0;
        unsigned leftColor=0, rightColor=0, contextMatch=0;
        Rect legacyViewport, legacyScissor;
    };
    struct State
    {
        Raster raster;
        std::array<Sample,16> history {};
        unsigned next=0, count=0, ordinal=0, post=0;
        bool started=false, done=false;
    };
    inline State& state() { static State value; return value; }

    inline Raster& raster(const void* context)
    {
        auto& value=state().raster;
        if (value.context!=context) { value={}; value.context=context; }
        return value;
    }

    // These wrappers forward the original command once, then record CPU state.
    // They add no RSX commands, synchronization or GPU reads.
    template<class Context,class Surface>
    inline void surface(const char* writer,Context* context,const Surface* value)
    {
        ::rsxSetSurface(context,value);
        if (state().done) return;
        auto& r=raster(context);
        r.surfaceWriter=writer; r.known|=1;
        r.width=value->width; r.height=value->height;
        r.target=value->colorTarget; r.depth=value->depthOffset;
        for (unsigned i=0;i<4;++i) r.colors[i]=value->colorOffset[i];
    }
    template<class Context,class... Rest>
    inline void viewport(const char* writer,Context* context,
        std::uint16_t x,std::uint16_t y,std::uint16_t width,std::uint16_t height,Rest... rest)
    {
        ::rsxSetViewport(context,x,y,width,height,rest...);
        if (state().done) return;
        auto& r=raster(context);
        r.viewportWriter=writer; r.known|=2; r.viewport={x,y,width,height};
    }
    template<class Context>
    inline void scissor(const char* writer,Context* context,
        std::uint16_t x,std::uint16_t y,std::uint16_t width,std::uint16_t height)
    {
        ::rsxSetScissor(context,x,y,width,height);
        if (state().done) return;
        auto& r=raster(context);
        r.scissorWriter=writer; r.known|=4; r.scissor={x,y,width,height};
    }

    inline void write(std::FILE* file,const Sample& s)
    {
        const auto& r=s.raster;
        std::fprintf(file,
            "OPENMW_PS3_STEREO_CLEAR schema=1 ordinal=%u frame=%u world_draws=%u baseline=%u "
            "flags=%u phase=%u display=%u,%u gl_mask=0x%x color=0x%08x depth_stencil=0x%08x "
            "suppressed=%u eye_colors=%u,%u context_match=%u known=%u "
            "surface=%u,%u target=%u colors=%u,%u,%u,%u depth=%u surface_writer=%s "
            "viewport=%u,%u,%u,%u viewport_writer=%s scissor=%u,%u,%u,%u scissor_writer=%s "
            "legacy_viewport=%u,%u,%u,%u legacy_scissor=%u,%u,%u,%u\n",
            s.ordinal,s.frame,s.worldDraws,s.baseline,s.flags,s.phase,s.displayWidth,s.displayHeight,
            s.glMask,s.color,s.depthStencil,s.suppressed,s.leftColor,s.rightColor,s.contextMatch,
            r.known,r.width,r.height,r.target,r.colors[0],r.colors[1],r.colors[2],r.colors[3],
            r.depth,r.surfaceWriter,r.viewport.x,r.viewport.y,r.viewport.width,r.viewport.height,
            r.viewportWriter,r.scissor.x,r.scissor.y,r.scissor.width,r.scissor.height,r.scissorWriter,
            s.legacyViewport.x,s.legacyViewport.y,s.legacyViewport.width,s.legacyViewport.height,
            s.legacyScissor.x,s.legacyScissor.y,s.legacyScissor.width,s.legacyScissor.height);
    }

    inline void capture(const void* context,Sample sample)
    {
        auto& value=state();
        if (value.done) return;
        const int savedErrno=errno;
        sample.ordinal=++value.ordinal;
        sample.raster=value.raster;
        sample.contextMatch=context==value.raster.context;
        if (!value.started)
        {
            value.history[value.next]=sample;
            value.next=(value.next+1)%value.history.size();
            if (value.count<value.history.size()) ++value.count;
            if (sample.worldDraws==0) { errno=savedErrno; return; }
            auto* file=OPENMW_PS3_CLEAR_TRACE_OPEN(OPENMW_PS3_CLEAR_TRACE_PATH,"w");
            if (!file) { value.done=true; errno=savedErrno; return; }
            const unsigned first=(value.next+value.history.size()-value.count)%value.history.size();
            for (unsigned i=0;i<value.count;++i)
                write(file,value.history[(first+i)%value.history.size()]);
            value.started=true;
            if (std::ferror(file)) value.done=true;
            if (std::fclose(file)!=0) value.done=true;
        }
        else
        {
            auto* file=OPENMW_PS3_CLEAR_TRACE_OPEN(OPENMW_PS3_CLEAR_TRACE_PATH,"a");
            if (!file) { value.done=true; errno=savedErrno; return; }
            write(file,sample);
            if (std::ferror(file)) value.done=true;
            if (std::fclose(file)!=0) value.done=true;
            if (++value.post==32) value.done=true;
        }
        errno=savedErrno;
    }
}

#define rsxSetSurface(...) ::OpenMWPS3::Diagnostic::StereoClearTrace::surface(__func__,__VA_ARGS__)
#define rsxSetViewport(...) ::OpenMWPS3::Diagnostic::StereoClearTrace::viewport(__func__,__VA_ARGS__)
#define rsxSetScissor(...) ::OpenMWPS3::Diagnostic::StereoClearTrace::scissor(__func__,__VA_ARGS__)
