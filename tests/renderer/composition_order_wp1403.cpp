// Execute the retained/candidate composition bodies against a call recorder.
// This models shader binding visibility; it does not emulate RSX execution.
#include <array>
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>
#include WP1403_CONSTANTS

struct Attribute { unsigned index = 0; };
struct gcmTexture
{
    std::uint32_t format{}, mipmap{}, dimension{}, cubemap{}, remap{}, width{}, height{},
        depth{}, location{}, pitch{}, offset{};
};
struct Event
{
    std::string kind;
    float lod = 0;
    std::uint32_t offset = 0;
    bool operator==(const Event&) const = default;
};
struct Context
{
    std::vector<Event> events;
    unsigned patchGeneration = 0, boundGeneration = 0, violations = 0, draws = 0;
    float requestedLod = 3, boundLod = 3;
    gcmTexture texture{};
};
void rsxSetFragmentProgramParameter(Context* c, const void*, const void*, const float* lod,
    std::uint32_t offset, std::uint32_t)
{
    ++c->patchGeneration;
    c->requestedLod = lod[0];
    c->events.push_back({"constant", lod[0], offset});
}
void rsxLoadFragmentProgramLocation(Context* c, const void*, std::uint32_t offset, std::uint32_t)
{
    c->boundGeneration = c->patchGeneration;
    c->boundLod = c->requestedLod;
    c->events.push_back({"fragment", c->boundLod, offset});
}
template<class... Args> void rsxLoadVertexProgram(Context* c, Args...)
{ c->events.push_back({"vertex"}); }
template<class... Args> void rsxBindVertexArrayAttrib(Context* c, Args...)
{ c->events.push_back({"attribute"}); }
template<class... Args> void rsxInvalidateTextureCache(Context* c, Args...)
{ c->events.push_back({"invalidate"}); }
void rsxLoadTexture(Context* c, std::uint8_t, const gcmTexture* texture)
{ c->texture = *texture; c->events.push_back({"texture", 0, texture->offset}); }
template<class... Args> void rsxTextureControl(Context*, Args...) {}
template<class... Args> void rsxTextureFilter(Context*, Args...) {}
template<class... Args> void rsxTextureWrapMode(Context*, Args...) {}
void rsxDrawIndexArray(Context* c, std::uint32_t, std::uint32_t offset, unsigned count,
    std::uint32_t, std::uint32_t)
{
    assert(count == 6);
    ++c->draws;
    if (c->boundGeneration != c->patchGeneration || c->boundLod != 0) ++c->violations;
    c->events.push_back({"draw", c->boundLod, offset});
}

class RsxRenderDevice
{
public:
    struct TexturedVertex { float position[4], texcoord[2], color[4]; };
    struct RenderTarget
    {
        std::uint32_t width=1280, height=720, colorPitch=5120, depthPitch=5120,
            colorOffset=0, depthOffset=0;
    };
    Context context;
    Context* mContext = &context;
    Attribute attr;
    Attribute* mTexturedPositionAttribute=&attr;
    Attribute* mTexturedTexcoordAttribute=&attr;
    Attribute* mTexturedColorAttribute=&attr;
    Attribute* mTextureSamplerAttribute=&attr;
    const void* mTexturedVertexProgram=nullptr;
    const void* mTexturedVertexMicrocode=nullptr;
    const void* mTexturedFragmentProgram=nullptr;
    const void* mTextureLodConstant=nullptr;
    std::uint32_t mTexturedFragmentMicrocodeOffset=0x1000;
    std::uint32_t mCompositionVertexOffset=0x2000, mCompositionIndexOffset=0x3000;
    void bindCompositionPipeline();
    void bindTexture(const RenderTarget&, bool);
    void drawCompositionQuad(const RenderTarget&, std::uint32_t, bool);
};
#include WP1403_BODY

int main(int argc, char** argv)
{
    assert(argc==2);
    const bool candidate = std::string(argv[1])=="candidate";
    unsigned cases=0, detected=0;
    // Single-eye submissions, paired eyes, depth witness, and a rebind after
    // another user changed the shared LOD. Exercise 720p and 1080p targets.
    for (unsigned count : {1U,2U}) for (bool depth : {false,true})
        for (unsigned width : {1280U,1920U}) for (unsigned repeats : {1U,3U})
    {
        RsxRenderDevice d;
        unsigned draws=0, patches=0;
        for (unsigned repeat=0; repeat<repeats; ++repeat)
        {
            const float previousLod[4]={float(repeat+1),0,0,0};
            rsxSetFragmentProgramParameter(d.mContext,nullptr,nullptr,previousLod,0x1000,0);
            ++patches;
            d.bindCompositionPipeline();
            patches += candidate ? 1 : count;
            for (unsigned eye=0; eye<count; ++eye)
            {
                RsxRenderDevice::RenderTarget target;
                target.width=width; target.height=width==1280 ? 720 : 1080;
                target.colorOffset=0x4000 + eye*0x10000;
                target.depthOffset=0x8000 + eye*0x10000;
                d.drawCompositionQuad(target,eye,depth);
                assert(d.context.texture.offset==(depth ? target.depthOffset : target.colorOffset));
                assert(d.context.texture.width==width && d.context.texture.mipmap==1);
                assert(d.context.events.back().offset==d.mCompositionIndexOffset+eye*12);
                ++draws;
            }
        }
        assert(d.context.draws==draws && d.context.patchGeneration==patches);
        assert(d.context.violations==(candidate ? 0 : draws));
        detected += d.context.violations;
        ++cases;
    }
    std::cout << "WP1403_COMPOSITION_HOST_PASS variant=" << argv[1]
              << " cases=" << cases << " ordering_violations=" << detected << '\n';
}
