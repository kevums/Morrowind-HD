#include "UiProgramFixture.hpp"
#include <fstream>
#include <limits>
#include <memory>

static void require(bool condition, const char* message)
{
    if (!condition) { std::fprintf(stderr,"FAIL: %s\n",message); std::exit(1); }
}

int main(int argc, char** argv)
{
    using namespace OpenMWPS3;
    require(argc==2,"trace destination supplied");
    auto owner=std::make_unique<Rsx::RsxNativeWorldBackend>();
    auto& backend=*owner;
    std::array<std::uint32_t,8192> words{};
    gcmContextData context{words.data(),words.data()+words.size()};
    rsxVertexProgram vertex{1}; rsxFragmentProgram mono{2}, stereo{3};
    rsxProgramAttrib position{0}, uv{8}, color{3}, sampler{0}, mrtSampler{1};
    rsxProgramConst matrix{0};
    backend.mContext=&context;
    backend.mInitialized=backend.mFrameActive=true;
    backend.mFrameWidth=1280; backend.mFrameHeight=720;
    backend.mUiVertexProgram=&vertex;
    backend.mUiVertexMicrocode=words.data();
    backend.mUiFragmentProgram=&mono; backend.mUiStereoMrtFragmentProgram=&stereo;
    backend.mUiFragmentMicrocodeOffset=128; backend.mUiStereoMrtFragmentMicrocodeOffset=192;
    backend.mUiPositionAttribute=&position; backend.mUiTexcoordAttribute=&uv;
    backend.mUiColorAttribute=&color; backend.mUiDiffuseSampler=&sampler;
    backend.mUiStereoMrtDiffuseSampler=&mrtSampler; backend.mUiTextureMatrix=&matrix;
    for(unsigned i=0;i<2;++i)
    {
        auto& g=backend.mGeometry[i]; g.valid=true; g.generation=1; g.vertexCount=300; g.vertexOffset=4096*(i+1);
        auto& t=backend.mTextures[i]; t.valid=true; t.generation=1; t.owned=true;
        t.resourceClass=Renderer::NativeResourceClass::FixedUi;
        t.offset=32768*(i+1); t.width=t.height=64; t.pitch=256;
    }
    Renderer::NativeDrawPacket packet;
    packet.program=ShaderPack::ProgramId::UiTextured;
    packet.geometry=backend.makeHandle(0,1); packet.texture=backend.makeHandle(0,1);
    packet.count=6; packet.indexed=packet.depthTest=packet.depthWrite=packet.alphaTest=false;
    packet.blendMode=Renderer::NativeBlendMode::Alpha;
    packet.viewport={0,0,1280,720,true};
    const auto ordinary=packet;
    const auto draw=[&](bool mrt=false)
    {
        backend.mHaveConstantState=true; backend.mBoundWorldFragmentVariant=0;
        require(backend.submitUi(packet,mrt),"valid UI draw admitted");
        require(!backend.mHaveConstantState && backend.mBoundWorldFragmentVariant==backend.MaxWorldFragmentVariants,
            "every UI draw invalidates both world caches");
        require(trace.vertex==1 && trace.fragment==(mrt?3U:2U),"correct shader at draw boundary");
        for(unsigned i=0;i<16;++i) require(trace.matrix[i]==((i%5)==0?1.f:0.f),"identity restored");
    };
    // Match the recorded inventory draw count, varying all remaining packet state.
    for(unsigned i=0;i<537;++i)
    {
        packet.geometry=backend.makeHandle(i%2,1); packet.texture=backend.makeHandle((i/2)%2,1);
        packet.first=(i%20)*3; packet.count=3+(i%4)*3;
        packet.viewport={static_cast<std::uint16_t>(i%30),static_cast<std::uint16_t>(i%20),900,600,true};
        packet.scissor={static_cast<std::uint16_t>(i%40),static_cast<std::uint16_t>(i%50),300,200,bool(i%2)};
        packet.colorWriteMask=i%16;
        packet.blendMode=i%3==0?Renderer::NativeBlendMode::Additive:
            i%3==1?Renderer::NativeBlendMode::PremultipliedAlpha:Renderer::NativeBlendMode::Alpha;
        packet.wrapS=static_cast<Renderer::NativeWrapMode>(i%3);
        packet.wrapT=static_cast<Renderer::NativeWrapMode>((i+1)%3);
        packet.minFilter=static_cast<Renderer::NativeFilterMode>(i%2);
        packet.magFilter=static_cast<Renderer::NativeFilterMode>((i+1)%2);
        packet.maxAnisotropy=1.f+float(i%4); packet.lodBias=float(i%5)/4.f;
        draw();
    }
    const unsigned inventoryLoads=trace.vertexLoads;
    require(inventoryLoads==(WP1373_CANDIDATE?1U:537U),"one immutable program bind for contiguous inventory draws");
    packet=ordinary;
    draw(true); draw(true); draw(false); draw(false); draw(true);
    const auto foreign=[&](unsigned kind)
    {
        // GPU poison represents world/preview/composition writes. Invalidation
        // is either an actual extracted boundary or the actual inline method.
        trace.vertex=77; trace.fragment=88; trace.matrix.fill(2.f);
        if(kind==0) backend.invalidateDrawSurfaceBinding();
        else if(kind==1) backend.observeRsxSurface(Rsx::ObservedRsxSurfaceKind::MainDisplay,0,100,5120,200,5120,1280,720);
        else {
#if WP1373_CANDIDATE
            backend.invalidateUiProgramBinding();
#endif
        }
        trace.record("foreign_program",kind);
    };
    for(unsigned i=0;i<120;++i)
    {
        foreign(i%3); draw(bool(i%2)); draw(bool(i%2));
    }
    // A preview remains borrowed and must be registered for the current frame.
    auto& texture=backend.mTextures[0]; texture.owned=false;
    auto& frame=backend.mFrameTextures[0]; frame.valid=true; frame.handle=packet.texture;
    frame.request.role=Renderer::NativeFrameTextureRole::Preview;
    draw(); require(!texture.owned,"borrowed texture ownership retained");
    const auto reject=[&](Renderer::NativeBackendRejectReason reason)
    {
        const auto count=trace.draws;
        require(!backend.submitUi(packet),"negative case rejected");
        require(trace.draws==count && backend.mLastRejectReason==reason,"rejection does not draw");
        trace.record("rejected",static_cast<unsigned>(reason));
    };
    frame.valid=false; reject(Renderer::NativeBackendRejectReason::ResourceMissing); frame.valid=true;
    texture.depth=true; reject(Renderer::NativeBackendRejectReason::ResourceMissing); texture.depth=false;
    texture.generation=2; reject(Renderer::NativeBackendRejectReason::ResourceMissing); texture.generation=1;
    backend.mFrameActive=false; reject(Renderer::NativeBackendRejectReason::FrameInactive); backend.mFrameActive=true;
    backend.mShadowCascadeActive=true; reject(Renderer::NativeBackendRejectReason::FrameInactive); backend.mShadowCascadeActive=false;
    packet.count=4; reject(Renderer::NativeBackendRejectReason::InvalidPacket); packet=ordinary;
    packet.depthWrite=true; reject(Renderer::NativeBackendRejectReason::InvalidPacket); packet=ordinary;
    packet.viewport.width=2000; reject(Renderer::NativeBackendRejectReason::InvalidPacket); packet=ordinary;
    packet.scissor={1270,0,100,100,true}; reject(Renderer::NativeBackendRejectReason::InvalidPacket); packet=ordinary;
    context.current=context.end-1; trace.callbackResult=-1;
    reject(Renderer::NativeBackendRejectReason::CommandBuffer);
    trace.callbackResult=0; draw(); context.current=words.data();
    foreign(2);
    packet.maxAnisotropy=std::numeric_limits<float>::quiet_NaN();
    reject(Renderer::NativeBackendRejectReason::TextureBinding);
    packet=ordinary; draw(); draw();
    // Invalid requests and command-ring rotation cannot silently change programs.
    require(trace.vertexLoads==trace.fragmentLoads && trace.vertexLoads==trace.matrixLoads,"complete program binds");
    std::ofstream output(argv[1]);
    for(const auto& line:trace.commands) output<<line<<'\n';
    output.close(); require(bool(output),"command trace persisted");
    std::printf("{\"program_binds\":%u,\"inventory_program_binds\":%u,\"draws\":%u,\"commands\":%zu}\n",
        trace.vertexLoads,inventoryLoads,trace.draws,trace.commands.size());
}
