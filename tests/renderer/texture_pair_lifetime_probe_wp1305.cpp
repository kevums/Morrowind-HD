// Reuse the real OSG fixtures and recording backend without changing their test.
#define main original_resource_lowering_main
#include "test_osg_resource_lowering.cpp"
#undef main
#include <unordered_set>
#include <string_view>

namespace
{
    class TextureLifetimeBackend final : public OpenMWPS3::OSG::NativeResourceBackend
    {
    public:
        using Handle = OpenMWPS3::OSG::NativeResourceHandle;
        RecordingBackend storage;
        std::unordered_set<Handle> liveTextures;
        unsigned staleSubmissions = 0;
        bool updateWorldFrameState(const OpenMWPS3::Renderer::NativeWorldFrameState& state) override
        { return storage.updateWorldFrameState(state); }
        bool uploadGeometry(const OpenMWPS3::OSG::GeometryLoweringPlan& plan,
            std::span<const OpenMWPS3::OSG::NativeWorldVertex> vertices,
            std::span<const std::uint16_t> indices, Handle& handle) override
        { return storage.uploadGeometry(plan, vertices, indices, handle); }
        bool uploadTexture(const OpenMWPS3::OSG::TextureLoweringPlan& plan,
            std::span<const std::uint32_t> pixels, Handle& handle) override
        {
            if (!storage.uploadTexture(plan, pixels, handle)) return false;
            liveTextures.insert(handle);
            return true;
        }
        Handle resolveFrameTexture(const OpenMWPS3::OSG::NativeFrameTextureRequest& request) override
        { return storage.resolveFrameTexture(request); }
        bool submit(const OpenMWPS3::OSG::NativeDrawPacket& packet) override
        {
            if (!liveTextures.contains(packet.texture) || !liveTextures.contains(packet.blendTexture))
            {
                ++staleSubmissions;
                storage.lastBackendRejectReason = OpenMWPS3::Renderer::NativeBackendRejectReason::ResourceMissing;
                return false;
            }
            return storage.submit(packet);
        }
        OpenMWPS3::Renderer::NativeBackendRejectReason lastRejectReason() const override
        { return storage.lastRejectReason(); }
        void releaseGeometry(Handle handle) override { storage.releaseGeometry(handle); }
        void releaseTexture(Handle handle) override
        {
            liveTextures.erase(handle);
            storage.releaseTexture(handle);
        }
    };
}

int main(int argc, char** argv)
{
    using namespace OpenMWPS3;
    const bool expectBug = argc == 2 && std::string_view(argv[1]) == "--expect-bug";
    require(argc == 1 || expectBug, "Expected no arguments or --expect-bug");
    GeometryFixture fixture;
    std::array<osg::ref_ptr<osg::Image>, 3> images;
    std::array<OSG::ResolvedDraw, 3> textures;
    for (std::size_t i = 0; i < images.size(); ++i)
    {
        images[i] = new osg::Image;
        images[i]->allocateImage(1, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE);
        std::fill_n(images[i]->data(), 4, static_cast<unsigned char>(100 + i));
        textures[i] = makeTextureDraw(images[i]);
    }
    fixture.draw.baseTexture = textures[0].baseTexture;
    fixture.draw.textureIdentity = textures[0].textureIdentity;
    fixture.draw.blendTexture = textures[1].baseTexture;
    fixture.draw.blendTextureIdentity = textures[1].textureIdentity;
    fixture.draw.activeTextureUnitMask = 3;
    fixture.draw.environmentRoute = OSG::EnvironmentRouteCategory::TerrainBase;
    fixture.draw.blendMode = Renderer::NativeBlendMode::WeightedReplace;
    fixture.draw.depthTest = fixture.draw.depthWrite = true;
    fixture.draw.depthCompare = Renderer::DepthCompare::LessOrEqual;
    const auto* program = ShaderPack::findPermutation(ShaderPack::ProgramId::TerrainBlend);
    require(program != nullptr, "Terrain blend program must exist");
    TextureLifetimeBackend backend;
    backend.storage.maximumTextureResources = 2;
    auto sink = std::make_unique<OSG::OsgNativeResourceSink>(backend,
        Renderer::NativeResourceBudget { 1024U * 1024U, 1024U * 1024U });
    const bool first = sink->emit(fixture.draw, *program);
    require(first && backend.storage.packets.size() == 1 && backend.liveTextures.size() == 2,
        "Initial diffuse/blend pair must submit within capacity");
    // The next draw reuses diffuse A and needs blend C. Blend B can be evicted;
    // diffuse A must survive until this packet has been submitted.
    fixture.draw.blendTexture = textures[2].baseTexture;
    fixture.draw.blendTextureIdentity = textures[2].textureIdentity;
    const bool second = sink->emit(fixture.draw, *program);
    const bool bug = !second && backend.staleSubmissions == 1 && backend.storage.packets.size() == 1;
    const auto initialEvictions = sink->stats().textureCapacityEvictions;
    const auto initialSubmissions = sink->stats().drawsSubmitted;
    const auto initialStatus = sink->lastResourceStatus();
    unsigned additionalCases = 0;
    if (!expectBug)
    {
        require(second && backend.staleSubmissions == 0,
            "Loading a new blend map must preserve the pending diffuse handle");
        const auto uploads = backend.storage.textureUploads;
        require(sink->emit(fixture.draw, *program) && backend.storage.textureUploads == uploads,
            "Reusing the complete pair must not upload either texture");
        ++additionalCases;
        // Change both roles across capacity pressure. Protection applies only to
        // the pending draw; an old diffuse may become a later eviction victim.
        constexpr std::array<std::array<std::size_t, 2>, 6> pairs {{
            {{0, 1}}, {{1, 2}}, {{2, 0}}, {{0, 2}}, {{1, 0}}, {{2, 1}}
        }};
        for (const auto& pair : pairs)
        {
            fixture.draw.baseTexture = textures[pair[0]].baseTexture;
            fixture.draw.textureIdentity = textures[pair[0]].textureIdentity;
            fixture.draw.blendTexture = textures[pair[1]].baseTexture;
            fixture.draw.blendTextureIdentity = textures[pair[1]].textureIdentity;
            require(sink->emit(fixture.draw, *program) && backend.staleSubmissions == 0
                    && backend.liveTextures.size() == 2 && sink->stats().textureResidents == 2
                    && sink->stats().residentTextureBytes == 8,
                "Rotating texture pairs must submit live handles within the same capacity");
            ++additionalCases;
        }
        sink->clear();
        require(backend.liveTextures.empty() && sink->stats().residentTextureBytes == 0,
            "Clearing the sink must release every remaining texture");
        backend.storage.maximumTextureResources = 1;
        fixture.draw.baseTexture = textures[0].baseTexture;
        fixture.draw.textureIdentity = textures[0].textureIdentity;
        fixture.draw.blendTexture = textures[0].baseTexture;
        fixture.draw.blendTextureIdentity = textures[0].textureIdentity;
        require(sink->emit(fixture.draw, *program) && backend.liveTextures.size() == 1
                && backend.storage.packets.back().texture == backend.storage.packets.back().blendTexture,
            "One image used in both sampler roles needs only one resident slot");
        ++additionalCases;
        const auto sharedHandle = backend.storage.packets.back().texture;
        const auto packetsBeforeFailure = backend.storage.packets.size();
        const auto releasesBeforeFailure = backend.storage.textureReleases;
        fixture.draw.blendTexture = textures[1].baseTexture;
        fixture.draw.blendTextureIdentity = textures[1].textureIdentity;
        require(!sink->emit(fixture.draw, *program)
                && sink->lastResourceStatus() == OSG::ResourceLowerStatus::BackendRejected
                && backend.storage.packets.size() == packetsBeforeFailure
                && backend.storage.textureReleases == releasesBeforeFailure
                && backend.liveTextures.contains(sharedHandle) && backend.staleSubmissions == 0,
            "Insufficient pair capacity must reject before submission without evicting the pending diffuse");
        ++additionalCases;
        fixture.draw.blendTexture = textures[0].baseTexture;
        fixture.draw.blendTextureIdentity = textures[0].textureIdentity;
        require(sink->emit(fixture.draw, *program)
                && backend.storage.packets.back().texture == sharedHandle,
            "A rejected pair must leave the cached texture reusable by a subsequent draw");
        ++additionalCases;
    }
    std::cout << "{\"first_accepted\":" << first << ",\"second_accepted\":" << second
        << ",\"stale_submissions\":" << backend.staleSubmissions
        << ",\"capacity\":2,\"capacity_evictions\":" << initialEvictions
        << ",\"submitted\":" << initialSubmissions
        << ",\"resource_status\":" << static_cast<unsigned>(initialStatus)
        << ",\"additional_cases_passed\":" << additionalCases
        << ",\"control_bug_reproduced\":" << bug << "}\n";
    for (auto& texture : textures) releaseTextureDraw(texture);
    return expectBug ? (bug ? 0 : 1) : (second && backend.staleSubmissions == 0 ? 0 : 1);
}
