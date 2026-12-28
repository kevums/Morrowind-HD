#include "PreviewUiGateFixture.hpp"
#include <cstdio>
#include <cstdlib>

namespace
{
    void require(bool ok, const char* message)
    { if (!ok) { std::fprintf(stderr, "FAIL: %s\n", message); std::exit(1); } }
}

int main()
{
    using namespace OpenMWPS3;
    RSX::RsxNativeWorldBackend backend;
    auto& geometry = backend.mGeometry[0];
    geometry.valid = true; geometry.generation = 1; geometry.vertexCount = 3;
    auto& texture = backend.mTextures[0];
    texture.valid = true; texture.generation = 1;
    texture.owned = true; texture.resourceClass = Renderer::NativeResourceClass::FixedUi;
    Renderer::NativeDrawPacket packet;
    packet.geometry = backend.makeHandle(0, 1); packet.texture = backend.makeHandle(0, 1);
    packet.count = 3; packet.indexed = false; packet.depthTest = false; packet.depthWrite = false;
    packet.alphaTest = false; packet.blendMode = Renderer::NativeBlendMode::PremultipliedAlpha;
    packet.viewport = {0, 0, 1280, 720, true};
    require(backend.submitUiGate(packet), "ordinary owned UI resource admitted");
    texture.owned = false;
    auto& frame = backend.mFrameTextures[0];
    frame.valid = true; frame.handle = packet.texture;
    frame.request.role = Renderer::NativeFrameTextureRole::Preview;
    const auto validPreview = [&] { return backend.submitUiGate(packet); };
    require(validPreview() == bool(WP1368_UI_CANDIDATE),
        "control rejects and candidate admits a registered borrowed preview");
    require(!texture.owned && texture.valid && frame.valid,
        "admission never converts borrowed storage to owned storage");
    frame.valid = false;
    require(!validPreview(), "unregistered borrowed resource rejected");
    frame.valid = true;
    frame.handle = backend.makeHandle(0, 2);
    require(!validPreview(), "registration from another generation rejected");
    frame.handle = packet.texture;
    frame.request.role = Renderer::NativeFrameTextureRole::ShadowCascade;
    require(!validPreview(), "shadow registration rejected as UI texture");
    frame.request.role = Renderer::NativeFrameTextureRole::Preview;
    texture.depth = true;
    require(!validPreview(), "depth preview rejected");
    texture.depth = false;
    texture.resourceClass = Renderer::NativeResourceClass::World;
    require(!validPreview(), "borrowed world resource rejected");
    texture.resourceClass = Renderer::NativeResourceClass::FixedUi;
    texture.generation = 2;
    require(!validPreview(), "actual texture lookup rejects stale generation");
    texture.generation = 1; texture.valid = false;
    require(!validPreview(), "expired texture rejected");
    texture.valid = true;
    geometry.valid = false;
    require(!validPreview(), "missing geometry rejected");
    geometry.valid = true;
    backend.mFrameActive = false;
    require(!validPreview(), "outside-frame UI rejected");
    backend.mFrameActive = true; backend.mShadowCascadeActive = true;
    require(!validPreview(), "shadow pass cannot submit UI");
    backend.mShadowCascadeActive = false;
    backend.mInitialized = false;
    require(!validPreview(), "uninitialized backend rejected");
    backend.mInitialized = true;
    packet.alphaTest = true;
    require(!validPreview(), "invalid UI raster contract remains rejected");
    packet.alphaTest = false;
    require(validPreview() == bool(WP1368_UI_CANDIDATE), "valid preview recovers after negative cases");
    texture.owned = true; frame.valid = false;
    require(backend.submitUiGate(packet), "ordinary owned resource still works afterward");
    std::printf("WP1368_UI_GATE_PASS candidate=%d actual_resource_gate=1 generation=1 ownership_unchanged=1\n", WP1368_UI_CANDIDATE);
}
