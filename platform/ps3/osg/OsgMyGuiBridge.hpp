#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

#include <osg/observer_ptr>

#include "../renderer/NativeUiBackendBinding.hpp"

namespace MyGUI
{
    struct Vertex;
}

namespace osg
{
    class Array;
    class Image;
    class StateSet;
    class Texture2D;
    class Viewport;
}

namespace OpenMWPS3::OSG
{
    enum class NativeUiSubmitStatus : std::uint8_t
    {
        Ready,
        BackendUnavailable,
        InvalidGeometry,
        InvalidViewport,
        UnsupportedBlendState,
        UnsupportedScissor,
        ResourceCacheFull,
        StagingAllocationFailed,
        TextureLoweringFailed,
        BackendRejected,
        GeometryUploadRejected,
        DummyTextureUploadRejected,
        TextureUploadRejected,
        DrawRejected,
    };

    struct NativeUiBridgeStats
    {
        std::uint32_t batchesVisited = 0;
        std::uint32_t batchesSubmitted = 0;
        std::uint32_t batchesRejected = 0;
        std::uint32_t geometryUploads = 0;
        std::uint32_t geometryHits = 0;
        std::uint32_t geometryInvalidations = 0;
        std::uint32_t textureUploads = 0;
        std::uint32_t textureHits = 0;
        std::uint32_t textureInvalidations = 0;
        std::uint32_t cursorFramesRequested = 0;
        std::uint32_t cursorFramesSuppressed = 0;
        std::uint32_t cursorGeometryUploads = 0;
        std::uint32_t cursorTextureUploads = 0;
        std::uint32_t cursorPacketsSubmitted = 0;
        std::uint32_t cursorPacketsRejected = 0;
        std::size_t stagedVertexBytes = 0;
        std::size_t stagedTextureBytes = 0;
    };

    class OsgMyGuiBridge
    {
    public:
        // A live menu traversal currently emits close to one hundred distinct
        // geometry arrays. Stereo defers those packets until both world eyes
        // are complete, so keep the complete traversal resident until replay.
        static constexpr std::size_t MaxGeometryResidents = 128;
        static constexpr std::size_t MaxTextureResidents = 128;

        OsgMyGuiBridge() = default;
        ~OsgMyGuiBridge();

        OsgMyGuiBridge(const OsgMyGuiBridge&) = delete;
        OsgMyGuiBridge& operator=(const OsgMyGuiBridge&) = delete;

        bool submit(const MyGUI::Vertex* vertices, std::size_t vertexCount,
            const osg::Array* array, const osg::Texture2D* texture,
            const osg::StateSet* injectedState, const osg::Viewport* viewport);
        bool submitSoftwareCursor(const osg::Viewport* viewport);
        void clear();

        [[nodiscard]] const NativeUiBridgeStats& stats() const { return mStats; }
        [[nodiscard]] NativeUiSubmitStatus lastStatus() const { return mLastStatus; }
        [[nodiscard]] Renderer::NativeBackendRejectReason lastBackendRejectReason() const
        {
            return mBackend == nullptr
                ? Renderer::NativeBackendRejectReason::Unknown
                : mBackend->lastRejectReason();
        }

    private:
        struct GeometryEntry
        {
            osg::observer_ptr<const osg::Array> array;
            Renderer::NativeResourceHandle handle = Renderer::InvalidNativeResource;
            std::uint32_t modifiedCount = 0;
            std::uint32_t vertexCount = 0;
        };

        struct TextureEntry
        {
            osg::observer_ptr<const osg::Texture2D> texture;
            osg::observer_ptr<const osg::Image> image;
            Renderer::NativeResourceHandle handle = Renderer::InvalidNativeResource;
            std::uint32_t modifiedCount = 0;
        };

        bool synchronizeBackend();
        bool ensureGeometry(const MyGUI::Vertex* vertices, std::size_t vertexCount,
            const osg::Array* array, Renderer::NativeResourceHandle& handle);
        bool ensureTexture(const osg::Texture2D* texture,
            Renderer::TextureLoweringPlan& plan, Renderer::NativeResourceHandle& handle);
        bool ensureSoftwareCursorGeometry(int x, int y, int viewWidth, int viewHeight);
        bool ensureSoftwareCursorTexture();
        void reject(NativeUiSubmitStatus status);
        void resetEntries();

        Renderer::NativeResourceBackend* mBackend = nullptr;
        std::uint32_t mBindingGeneration = 0;
        std::array<GeometryEntry, MaxGeometryResidents> mGeometry {};
        std::array<TextureEntry, MaxTextureResidents> mTextures {};
        std::size_t mGeometryEvictionCursor = 0;
        std::size_t mTextureEvictionCursor = 0;
        std::vector<Renderer::NativeWorldVertex> mStagedVertices;
        std::vector<std::uint32_t> mStagedPixels;
        Renderer::NativeResourceHandle mDummyTexture = Renderer::InvalidNativeResource;
        Renderer::NativeResourceHandle mCursorGeometry = Renderer::InvalidNativeResource;
        Renderer::NativeResourceHandle mCursorTexture = Renderer::InvalidNativeResource;
        const void* mCursorGeometryImage = nullptr;
        const void* mCursorTextureImage = nullptr;
        int mCursorX = -1;
        int mCursorY = -1;
        int mCursorViewWidth = 0;
        int mCursorViewHeight = 0;
        std::uint32_t mCursorGeometryRevision = 0;
        NativeUiBridgeStats mStats {};
        NativeUiSubmitStatus mLastStatus = NativeUiSubmitStatus::Ready;
    };
}
