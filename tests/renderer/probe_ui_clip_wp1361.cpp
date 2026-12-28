#include "platform/ps3/osg/OsgMyGuiBridge.hpp"
#include <MyGUI_VertexData.h>
#include <osg/Array>
#include <osg/Viewport>
#include <cassert>
#include <iostream>
#include <map>
#include <set>
#include <vector>

namespace R = OpenMWPS3::Renderer;
namespace O = OpenMWPS3::OSG;
namespace
{
    class Backend final : public R::NativeResourceBackend
    {
    public:
        unsigned draws = 0, uploads = 0, textureUploads = 0;
        R::NativeResourceHandle next = 1;
        std::map<R::NativeResourceHandle, std::vector<R::NativeWorldVertex>> geometry;
        std::set<R::NativeResourceHandle> textures;
        R::NativeDrawPacket last;
        bool uploadGeometry(const R::GeometryLoweringPlan&, std::span<const R::NativeWorldVertex> data,
            std::span<const std::uint16_t>, R::NativeResourceHandle& handle) override
        { handle = next++; geometry[handle] = {data.begin(), data.end()}; ++uploads; return true; }
        bool uploadTexture(const R::TextureLoweringPlan&, std::span<const std::uint32_t>, R::NativeResourceHandle& handle) override
        { handle = next++; textures.insert(handle); ++textureUploads; return true; }
        R::NativeResourceHandle resolveFrameTexture(const R::NativeFrameTextureRequest&) override { return 0; }
        bool submit(const R::NativeDrawPacket& packet) override
        { assert(geometry.contains(packet.geometry) && textures.contains(packet.texture)); last = packet; ++draws; return true; }
        void releaseGeometry(R::NativeResourceHandle handle) override { assert(geometry.erase(handle) == 1); }
        void releaseTexture(R::NativeResourceHandle handle) override { assert(textures.erase(handle) == 1); }
    };
}

int main()
{
    constexpr bool clips = WP1361_CLIP_CANDIDATE != 0;
    Backend backend;
    R::installNativeUiBackend(&backend);
    {
        O::OsgMyGuiBridge bridge;
        osg::ref_ptr<osg::UByteArray> array = new osg::UByteArray(6 * sizeof(MyGUI::Vertex));
        auto* vertices = reinterpret_cast<MyGUI::Vertex*>(&(*array)[0]);
        osg::ref_ptr<osg::Viewport> viewport = new osg::Viewport(0, 0, 1280, 720);
        auto rectangle = [&](float left, float bottom, float right, float top) {
            const float xs[] = {left,right,right,left,right,left};
            const float ys[] = {bottom,bottom,top,bottom,top,top};
            for (unsigned i=0; i<6; ++i) {
                vertices[i] = {}; vertices[i].x = xs[i]; vertices[i].y = ys[i]; vertices[i].colour = 0xffffffffU;
            }
            array->dirty();
        };
        auto draw = [&] { assert(bridge.submit(vertices, 6, array, nullptr, nullptr, viewport)); };
        rectangle(2.f,-.5f,3.f,.5f); draw();
        assert(backend.draws == (clips ? 0U : 1U));
        assert(backend.uploads == (clips ? 0U : 1U) && backend.textureUploads == (clips ? 0U : 1U));
        // The same inactive pane can move into view. It must upload current
        // coordinates, then retain an unchanged upload for the next frame.
        rectangle(-.5f,-.5f,.5f,.5f); draw();
        assert(backend.geometry.at(backend.last.geometry).front().position[0] == -.5f);
        auto uploads = backend.uploads; draw(); assert(backend.uploads == uploads);
        auto draws = backend.draws;
        rectangle(-.5f,-3.f,.5f,-2.f); draw();
        assert(backend.draws == draws + (clips ? 0U : 1U));
        assert(backend.uploads == uploads + (clips ? 0U : 1U));
        rectangle(-.25f,-.25f,.25f,.25f); draw();
        assert(backend.geometry.at(backend.last.geometry).front().position[0] == -.25f);
        // Partly clipped geometry and clip-plane contacts remain drawable.
        draws = backend.draws;
        rectangle(-2.f,-.5f,0.f,.5f); draw();
        rectangle(1.f,-.5f,2.f,.5f); draw();
        assert(backend.draws == draws + 2);
        // Bounds checks must still precede any inspection/culling of vertices.
        assert(!bridge.submit(vertices + 1, 6, array, nullptr, nullptr, viewport));
        assert(!bridge.submit(vertices, 9, array, nullptr, nullptr, viewport));
        assert(bridge.stats().batchesRejected == 2);
    }
    assert(backend.geometry.empty() && backend.textures.empty());
    R::installNativeUiBackend(nullptr);
    std::cout << "WP1361_UI_CLIP_HOST_PASS candidate=" << clips
        << " offscreen_upload_avoided=" << clips << " reentry_current_vertices=1 partial_and_edge_retained=1 bounds_checked=1\n";
}
