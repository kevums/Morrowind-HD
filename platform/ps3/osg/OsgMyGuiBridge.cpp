#include "OsgMyGuiBridge.hpp"
#include "../renderer/RenderWorkTiming.hpp"

#include <algorithm>
#include <cstdio>
#include <limits>
#include <new>
#include <span>
#include <vector>

#include <MyGUI_VertexData.h>
#include <MyGUI_InputManager.h>
#include <MyGUI_RenderManager.h>

#include <osg/Array>
#include <osg/BlendFunc>
#include <osg/Image>
#include <osg/Scissor>
#include <osg/StateSet>
#include <osg/Texture2D>
#include <osg/Viewport>

#include "OsgResourceLowering.hpp"
#include "../renderer/NativeUiCursorState.hpp"
#include "../renderer/NativeUiCursorImage.hpp"

namespace OpenMWPS3::OSG
{
    namespace
    {
        constexpr std::array<std::uint32_t, 1> DummyBlack = { 0xff000000U };
        constexpr std::uint16_t CursorTextureWidth = 16;
        constexpr std::uint16_t CursorTextureHeight = 24;
        constexpr float CursorWidthAt720p = 24.f;
        constexpr float CursorHeightAt720p = 36.f;
        constexpr std::size_t RetainedTextureStagingBytes = 256U * 1024U;

        bool cursorInterior(int x, int y)
        {
            // A compact, conventional northwest-pointing arrow with a short stem.
            // The surrounding one-pixel outline is generated separately below.
            if (y >= 1 && y <= 16 && x >= 1 && x <= 1 + y / 2)
                return true;
            if (y >= 11 && y <= 21 && x >= 5 && x <= 8)
                return true;
            if (y >= 13 && y <= 20 && x >= 8 && x <= 11
                && x - 8 <= (20 - y) / 2)
                return true;
            return false;
        }

        std::array<std::uint32_t,
            static_cast<std::size_t>(CursorTextureWidth) * CursorTextureHeight>
        makeCursorPixels()
        {
            std::array<std::uint32_t,
                static_cast<std::size_t>(CursorTextureWidth) * CursorTextureHeight> pixels {};
            for (int y = 0; y < CursorTextureHeight; ++y)
            {
                for (int x = 0; x < CursorTextureWidth; ++x)
                {
                    bool outline = false;
                    for (int offsetY = -1; offsetY <= 1 && !outline; ++offsetY)
                    {
                        for (int offsetX = -1; offsetX <= 1; ++offsetX)
                        {
                            if (cursorInterior(x + offsetX, y + offsetY))
                            {
                                outline = true;
                                break;
                            }
                        }
                    }
                    pixels[static_cast<std::size_t>(y) * CursorTextureWidth + x]
                        = cursorInterior(x, y) ? 0xffffffffU
                        : outline ? 0xff000000U : 0x00000000U;
                }
            }
            return pixels;
        }

        void writeCursorVertex(Renderer::NativeWorldVertex& vertex,
            float x, float y, float u, float v)
        {
            vertex = {};
            vertex.position[0] = x;
            vertex.position[1] = y;
            vertex.position[2] = 0.f;
            vertex.position[3] = 1.f;
            vertex.normal[2] = 1.f;
            vertex.texCoord[0] = u;
            vertex.texCoord[1] = v;
            vertex.color[0] = 1.f;
            vertex.color[1] = 1.f;
            vertex.color[2] = 1.f;
            vertex.color[3] = 1.f;
        }

        void releaseOversizedTextureStaging(std::vector<std::uint32_t>& pixels)
        {
            if (pixels.capacity() * sizeof(std::uint32_t) > RetainedTextureStagingBytes)
                std::vector<std::uint32_t>().swap(pixels);
            else
                pixels.clear();
        }

        Renderer::NativeBlendMode blendMode(const osg::StateSet* stateSet)
        {
            if (stateSet == nullptr)
                return Renderer::NativeBlendMode::Alpha;
            const auto* blend = dynamic_cast<const osg::BlendFunc*>(
                stateSet->getAttribute(osg::StateAttribute::BLENDFUNC));
            if (blend == nullptr)
                return Renderer::NativeBlendMode::Alpha;
            const GLenum source = blend->getSourceRGB();
            const GLenum destination = blend->getDestinationRGB();
            if (source == osg::BlendFunc::ONE
                && destination == osg::BlendFunc::ONE_MINUS_SRC_ALPHA)
                return Renderer::NativeBlendMode::PremultipliedAlpha;
            if (source != osg::BlendFunc::SRC_ALPHA)
                return Renderer::NativeBlendMode::Disabled;
            if (destination == osg::BlendFunc::ONE)
                return Renderer::NativeBlendMode::Additive;
            if (destination == osg::BlendFunc::ONE_MINUS_SRC_ALPHA)
                return Renderer::NativeBlendMode::Alpha;
            return Renderer::NativeBlendMode::Disabled;
        }

        float channel(std::uint32_t color, std::uint32_t shift)
        {
            return static_cast<float>((color >> shift) & 0xffU) / 255.f;
        }
    }

    OsgMyGuiBridge::~OsgMyGuiBridge()
    {
        const Renderer::NativeUiBackendBinding binding
            = Renderer::nativeUiBackendBinding();
        if (binding.backend == mBackend)
            clear();
    }

    bool OsgMyGuiBridge::synchronizeBackend()
    {
        const Renderer::NativeUiBackendBinding binding
            = Renderer::nativeUiBackendBinding();
        if (binding.generation != mBindingGeneration)
        {
            resetEntries();
            mBackend = binding.backend;
            mBindingGeneration = binding.generation;
        }
        if (mBackend != nullptr)
            return true;
        reject(NativeUiSubmitStatus::BackendUnavailable);
        return false;
    }

    bool OsgMyGuiBridge::ensureGeometry(const MyGUI::Vertex* vertices,
        std::size_t vertexCount, const osg::Array* array,
        Renderer::NativeResourceHandle& handle)
    {
        GeometryEntry* destination = nullptr;
        const std::uint32_t modifiedCount = array->getModifiedCount();
        for (GeometryEntry& entry : mGeometry)
        {
            if (entry.handle != Renderer::InvalidNativeResource
                && !entry.array.valid())
            {
                mBackend->releaseGeometry(entry.handle);
                entry = {};
                ++mStats.geometryInvalidations;
                if (destination == nullptr)
                    destination = &entry;
                continue;
            }
            if (entry.array.get() == array)
            {
                if (entry.modifiedCount == modifiedCount
                    && entry.vertexCount == vertexCount)
                {
                    handle = entry.handle;
                    ++mStats.geometryHits;
                    return true;
                }
                mBackend->releaseGeometry(entry.handle);
                entry = {};
                ++mStats.geometryInvalidations;
                destination = &entry;
                break;
            }
            if (!entry.array.valid() && destination == nullptr)
                destination = &entry;
        }
        if (destination == nullptr)
        {
            destination = &mGeometry[mGeometryEvictionCursor];
            mGeometryEvictionCursor
                = (mGeometryEvictionCursor + 1) % mGeometry.size();
            mBackend->releaseGeometry(destination->handle);
            *destination = {};
            ++mStats.geometryInvalidations;
        }

        try
        {
            mStagedVertices.resize(vertexCount);
        }
        catch (const std::bad_alloc&)
        {
            std::fprintf(stderr,
                "OPENMW_PS3_UI_STAGING_OOM kind=geometry vertices=%zu "
                "requested_bytes=%zu capacity_bytes=%zu\n",
                vertexCount,
                vertexCount * sizeof(Renderer::NativeWorldVertex),
                mStagedVertices.capacity()
                    * sizeof(Renderer::NativeWorldVertex));
            reject(NativeUiSubmitStatus::StagingAllocationFailed);
            return false;
        }
        for (std::size_t index = 0; index < vertexCount; ++index)
        {
            const MyGUI::Vertex& source = vertices[index];
            Renderer::NativeWorldVertex& vertex = mStagedVertices[index];
            // MyGUI applies RenderTargetInfo::pixScale and emits clip-space
            // coordinates before handing the batch to the render manager.
            vertex.position[0] = source.x;
            vertex.position[1] = source.y;
            vertex.position[2] = source.z;
            vertex.position[3] = 1.f;
            vertex.normal[0] = 0.f;
            vertex.normal[1] = 0.f;
            vertex.normal[2] = 1.f;
            vertex.texCoord[0] = source.u;
            vertex.texCoord[1] = source.v;
            vertex.color[0] = channel(source.colour, 0);
            vertex.color[1] = channel(source.colour, 8);
            vertex.color[2] = channel(source.colour, 16);
            vertex.color[3] = channel(source.colour, 24);
        }

        Renderer::GeometryLoweringPlan plan;
        plan.identity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(array));
        plan.primitiveIdentity = plan.identity;
        plan.vertexCount = static_cast<std::uint32_t>(vertexCount);
        plan.indexCount = static_cast<std::uint32_t>(vertexCount);
        plan.vertexBytes = mStagedVertices.size() * sizeof(Renderer::NativeWorldVertex);
        plan.positionsModifiedCount = modifiedCount;
        plan.texCoordsModifiedCount = modifiedCount;
        plan.colorsModifiedCount = modifiedCount;
        plan.resourceClass = Renderer::NativeResourceClass::FixedUi;
        if (!mBackend->uploadGeometry(plan, mStagedVertices, {}, handle)
            || handle == Renderer::InvalidNativeResource)
        {
            reject(NativeUiSubmitStatus::GeometryUploadRejected);
            return false;
        }
        destination->array = array;
        destination->handle = handle;
        destination->modifiedCount = modifiedCount;
        destination->vertexCount = static_cast<std::uint32_t>(vertexCount);
        ++mStats.geometryUploads;
        mStats.stagedVertexBytes += plan.vertexBytes;
        return true;
    }

    bool OsgMyGuiBridge::ensureTexture(const osg::Texture2D* texture,
        Renderer::TextureLoweringPlan& plan,
        Renderer::NativeResourceHandle& handle)
    {
        if (texture == nullptr || texture->getImage() == nullptr)
        {
            plan = {};
            plan.imageIdentity = 1;
            plan.textureIdentity = 1;
            plan.sourceEncoding = Renderer::SourceTextureEncoding::Rgba8;
            plan.nativeEncoding = Renderer::NativeTextureEncoding::Argb8;
            plan.wrapS = Renderer::NativeWrapMode::ClampToEdge;
            plan.wrapT = Renderer::NativeWrapMode::ClampToEdge;
            plan.width = 1;
            plan.height = 1;
            plan.pitch = sizeof(std::uint32_t);
            plan.sourceMipLevels = 1;
            plan.nativeMipLevels = 1;
            plan.sourceBaseBytes = sizeof(DummyBlack);
            plan.nativeBytes = sizeof(DummyBlack);
            plan.resourceClass = Renderer::NativeResourceClass::FixedUi;
            if (mDummyTexture == Renderer::InvalidNativeResource
                && (!mBackend->uploadTexture(plan, DummyBlack, mDummyTexture)
                    || mDummyTexture == Renderer::InvalidNativeResource))
            {
                reject(NativeUiSubmitStatus::DummyTextureUploadRejected);
                return false;
            }
            handle = mDummyTexture;
            return true;
        }

        ResolvedDraw draw;
        draw.textureIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(texture));
        draw.baseTexture = texture;
        const ResourceLowerStatus status = describeTexture(draw, plan);
        if (status != ResourceLowerStatus::Ready)
        {
            reject(NativeUiSubmitStatus::TextureLoweringFailed);
            return false;
        }
        // World textures retain their authored BC mip chains, but MyGUI's
        // staging path intentionally decodes every source into one ARGB level.
        // Keep that UI contract explicit so a compressed menu texture cannot
        // size the staging buffer as BC data and then overflow the ARGB decode.
        if (forceTexturePlanArgb8(plan) != ResourceLowerStatus::Ready)
        {
            reject(NativeUiSubmitStatus::TextureLoweringFailed);
            return false;
        }
        plan.resourceClass = Renderer::NativeResourceClass::FixedUi;

        const osg::Image* image = texture->getImage();
        TextureEntry* destination = nullptr;
        for (TextureEntry& entry : mTextures)
        {
            if (entry.handle != Renderer::InvalidNativeResource
                && (!entry.texture.valid() || !entry.image.valid()))
            {
                mBackend->releaseTexture(entry.handle);
                entry = {};
                ++mStats.textureInvalidations;
                if (destination == nullptr)
                    destination = &entry;
                continue;
            }
            if (entry.texture.get() == texture)
            {
                if (entry.image.get() == image
                    && entry.modifiedCount == plan.imageModifiedCount)
                {
                    handle = entry.handle;
                    ++mStats.textureHits;
                    return true;
                }
                mBackend->releaseTexture(entry.handle);
                entry = {};
                ++mStats.textureInvalidations;
                destination = &entry;
                break;
            }
            if (!entry.texture.valid() && destination == nullptr)
                destination = &entry;
        }
        if (destination == nullptr)
        {
            destination = &mTextures[mTextureEvictionCursor];
            mTextureEvictionCursor
                = (mTextureEvictionCursor + 1) % mTextures.size();
            mBackend->releaseTexture(destination->handle);
            *destination = {};
            ++mStats.textureInvalidations;
        }

        try
        {
            mStagedPixels.resize(plan.nativeBytes / sizeof(std::uint32_t));
        }
        catch (const std::bad_alloc&)
        {
            std::fprintf(stderr,
                "OPENMW_PS3_UI_STAGING_OOM kind=texture width=%u height=%u "
                "requested_bytes=%zu capacity_bytes=%zu\n",
                plan.width, plan.height, plan.nativeBytes,
                mStagedPixels.capacity() * sizeof(std::uint32_t));
            reject(NativeUiSubmitStatus::StagingAllocationFailed);
            return false;
        }
        if (writeTextureArgb8(draw, plan, mStagedPixels) != ResourceLowerStatus::Ready)
        {
            releaseOversizedTextureStaging(mStagedPixels);
            reject(NativeUiSubmitStatus::TextureLoweringFailed);
            return false;
        }
        const bool uploaded = mBackend->uploadTexture(plan, mStagedPixels, handle);
        releaseOversizedTextureStaging(mStagedPixels);
        if (!uploaded || handle == Renderer::InvalidNativeResource)
        {
            reject(NativeUiSubmitStatus::TextureUploadRejected);
            return false;
        }
        destination->texture = texture;
        destination->image = image;
        destination->handle = handle;
        destination->modifiedCount = plan.imageModifiedCount;
        ++mStats.textureUploads;
        mStats.stagedTextureBytes += plan.nativeBytes;
        return true;
    }

    bool OsgMyGuiBridge::submit(const MyGUI::Vertex* vertices,
        std::size_t vertexCount, const osg::Array* array,
        const osg::Texture2D* texture, const osg::StateSet* injectedState,
        const osg::Viewport* viewport)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::UiSubmit);
        ++mStats.batchesVisited;
        if (!synchronizeBackend())
            return false;
        if (vertices == nullptr || array == nullptr || vertexCount == 0
            || vertexCount % 3 != 0
            || vertexCount > std::numeric_limits<std::uint32_t>::max()
            || array->getDataPointer() != vertices
            || array->getTotalDataSize() < vertexCount * sizeof(MyGUI::Vertex))
        {
            reject(NativeUiSubmitStatus::InvalidGeometry);
            return false;
        }
        if (viewport == nullptr || viewport->x() < 0.0 || viewport->y() < 0.0
            || viewport->width() < 1.0 || viewport->height() < 1.0
            || viewport->x() > std::numeric_limits<std::uint16_t>::max()
            || viewport->y() > std::numeric_limits<std::uint16_t>::max()
            || viewport->width() > std::numeric_limits<std::uint16_t>::max()
            || viewport->height() > std::numeric_limits<std::uint16_t>::max())
        {
            reject(NativeUiSubmitStatus::InvalidViewport);
            return false;
        }
        const Renderer::NativeBlendMode blend = blendMode(injectedState);
        if (blend == Renderer::NativeBlendMode::Disabled)
        {
            reject(NativeUiSubmitStatus::UnsupportedBlendState);
            return false;
        }

        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        if (!ensureGeometry(vertices, vertexCount, array, geometry))
            return false;
        Renderer::TextureLoweringPlan texturePlan;
        Renderer::NativeResourceHandle nativeTexture = Renderer::InvalidNativeResource;
        if (!ensureTexture(texture, texturePlan, nativeTexture))
            return false;

        Renderer::NativeDrawPacket packet;
        packet.program = ShaderPack::ProgramId::UiTextured;
        packet.geometry = geometry;
        packet.texture = nativeTexture;
        packet.count = static_cast<std::uint32_t>(vertexCount);
        packet.depthTest = false;
        packet.depthWrite = false;
        packet.wrapS = texturePlan.wrapS;
        packet.wrapT = texturePlan.wrapT;
        packet.minFilter = texturePlan.minFilter;
        packet.magFilter = texturePlan.magFilter;
        packet.maxAnisotropy = texturePlan.maxAnisotropy;
        packet.lodBias = texturePlan.lodBias;
        packet.blendMode = blend;
        packet.viewport = {
            static_cast<std::uint16_t>(viewport->x()),
            static_cast<std::uint16_t>(viewport->y()),
            static_cast<std::uint16_t>(viewport->width()),
            static_cast<std::uint16_t>(viewport->height()),
            true,
        };

        if (injectedState != nullptr)
        {
            const auto* scissor = dynamic_cast<const osg::Scissor*>(
                injectedState->getAttribute(osg::StateAttribute::SCISSOR));
            if (scissor != nullptr)
            {
                if (scissor->x() < 0 || scissor->y() < 0
                    || scissor->width() <= 0 || scissor->height() <= 0
                    || scissor->x() > std::numeric_limits<std::uint16_t>::max()
                    || scissor->y() > std::numeric_limits<std::uint16_t>::max()
                    || scissor->width() > std::numeric_limits<std::uint16_t>::max()
                    || scissor->height() > std::numeric_limits<std::uint16_t>::max())
                {
                    reject(NativeUiSubmitStatus::UnsupportedScissor);
                    return false;
                }
                packet.scissor = {
                    static_cast<std::uint16_t>(scissor->x()),
                    static_cast<std::uint16_t>(scissor->y()),
                    static_cast<std::uint16_t>(scissor->width()),
                    static_cast<std::uint16_t>(scissor->height()),
                    true,
                };
            }
        }

        if (!mBackend->submit(packet))
        {
            reject(NativeUiSubmitStatus::DrawRejected);
            return false;
        }
        ++mStats.batchesSubmitted;
        mLastStatus = NativeUiSubmitStatus::Ready;
        return true;
    }

    bool OsgMyGuiBridge::ensureSoftwareCursorGeometry(
        int x, int y, int viewWidth, int viewHeight)
    {
        const auto* image = Renderer::nativeUiCursorImageStorage();
        if (mCursorGeometry != Renderer::InvalidNativeResource
            && image == mCursorGeometryImage
            && x == mCursorX && y == mCursorY
            && viewWidth == mCursorViewWidth && viewHeight == mCursorViewHeight)
            return true;

        const float scale = std::max(1.f, static_cast<float>(viewHeight) / 720.f);
        const float left = -1.f + 2.f * static_cast<float>(x - (image ? image->hotspotX * scale : 0.f))
            / static_cast<float>(viewWidth);
        const float top = 1.f - 2.f * static_cast<float>(y - (image ? image->hotspotY * scale : 0.f))
            / static_cast<float>(viewHeight);
        const float right = left + 2.f * (image ? image->width : CursorWidthAt720p) * scale
            / static_cast<float>(viewWidth);
        const float bottom = top - 2.f * (image ? image->height : CursorHeightAt720p) * scale
            / static_cast<float>(viewHeight);
        std::array<Renderer::NativeWorldVertex, 6> vertices {};
        writeCursorVertex(vertices[0], left, top, 0.f, 0.f);
        writeCursorVertex(vertices[1], left, bottom, 0.f, 1.f);
        writeCursorVertex(vertices[2], right, bottom, 1.f, 1.f);
        writeCursorVertex(vertices[3], left, top, 0.f, 0.f);
        writeCursorVertex(vertices[4], right, bottom, 1.f, 1.f);
        writeCursorVertex(vertices[5], right, top, 1.f, 0.f);

        Renderer::GeometryLoweringPlan plan;
        plan.identity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(this)) ^ 0x435552534f52ULL;
        plan.primitiveIdentity = plan.identity;
        plan.vertexCount = static_cast<std::uint32_t>(vertices.size());
        plan.indexCount = plan.vertexCount;
        plan.vertexBytes = sizeof(vertices);
        plan.positionsModifiedCount = ++mCursorGeometryRevision;
        plan.texCoordsModifiedCount = plan.positionsModifiedCount;
        plan.colorsModifiedCount = plan.positionsModifiedCount;
        plan.resourceClass = Renderer::NativeResourceClass::FixedUi;

        Renderer::NativeResourceHandle replacement = Renderer::InvalidNativeResource;
        if (!mBackend->uploadGeometry(plan, vertices, {}, replacement)
            || replacement == Renderer::InvalidNativeResource)
        {
            reject(NativeUiSubmitStatus::GeometryUploadRejected);
            return false;
        }
        if (mCursorGeometry != Renderer::InvalidNativeResource)
            mBackend->releaseGeometry(mCursorGeometry);
        mCursorGeometry = replacement;
        mCursorGeometryImage = image;
        mCursorX = x;
        mCursorY = y;
        mCursorViewWidth = viewWidth;
        mCursorViewHeight = viewHeight;
        ++mStats.cursorGeometryUploads;
        return true;
    }

    bool OsgMyGuiBridge::ensureSoftwareCursorTexture()
    {
        const auto* image = Renderer::nativeUiCursorImageStorage();
        if (mCursorTexture != Renderer::InvalidNativeResource && image == mCursorTextureImage)
            return true;
        const auto fallback = makeCursorPixels();
        const std::span<const std::uint32_t> pixels = image
            ? std::span<const std::uint32_t>(image->pixels)
            : std::span<const std::uint32_t>(fallback);
        Renderer::TextureLoweringPlan plan;
        plan.imageIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(this)) ^ 0x435552534f525458ULL;
        plan.textureIdentity = plan.imageIdentity;
        plan.sourceEncoding = Renderer::SourceTextureEncoding::Rgba8;
        plan.nativeEncoding = Renderer::NativeTextureEncoding::Argb8;
        plan.wrapS = Renderer::NativeWrapMode::ClampToEdge;
        plan.wrapT = Renderer::NativeWrapMode::ClampToEdge;
        plan.minFilter = Renderer::NativeFilterMode::Nearest;
        plan.magFilter = Renderer::NativeFilterMode::Nearest;
        plan.width = image ? image->width : CursorTextureWidth;
        plan.height = image ? image->height : CursorTextureHeight;
        plan.pitch = plan.width * sizeof(std::uint32_t);
        plan.sourceMipLevels = 1;
        plan.nativeMipLevels = 1;
        plan.sourceBaseBytes = pixels.size_bytes();
        plan.nativeBytes = pixels.size_bytes();
        plan.resourceClass = Renderer::NativeResourceClass::FixedUi;
        // Distinct image identity prevents a cache hit on the previous pointer.
        if (image)
            plan.textureIdentity = plan.imageIdentity = reinterpret_cast<std::uintptr_t>(image);
        Renderer::NativeResourceHandle replacement = Renderer::InvalidNativeResource;
        if (!mBackend->uploadTexture(plan, pixels, replacement)
            || replacement == Renderer::InvalidNativeResource)
        {
            reject(NativeUiSubmitStatus::TextureUploadRejected);
            return false;
        }
        if (mCursorTexture != Renderer::InvalidNativeResource)
            mBackend->releaseTexture(mCursorTexture);
        mCursorTexture = replacement;
        mCursorTextureImage = image;
        ++mStats.cursorTextureUploads;
        return true;
    }

    bool OsgMyGuiBridge::submitSoftwareCursor(const osg::Viewport* viewport)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::UiSubmit);
        const Renderer::NativeUiCursorState cursorState
            = Renderer::nativeUiCursorState();
        if (!cursorState.visible || !cursorState.active)
        {
            ++mStats.cursorFramesSuppressed;
            return true;
        }
        ++mStats.cursorFramesRequested;
        if (!synchronizeBackend())
        {
            ++mStats.cursorPacketsRejected;
            return false;
        }
        const MyGUI::IntSize& viewSize
            = MyGUI::RenderManager::getInstance().getViewSize();
        const MyGUI::IntPoint& mousePosition
            = MyGUI::InputManager::getInstance().getMousePosition();
        if (viewport == nullptr || viewSize.width <= 0 || viewSize.height <= 0
            || viewport->x() < 0.0 || viewport->y() < 0.0
            || viewport->width() < 1.0 || viewport->height() < 1.0
            || viewport->x() > std::numeric_limits<std::uint16_t>::max()
            || viewport->y() > std::numeric_limits<std::uint16_t>::max()
            || viewport->width() > std::numeric_limits<std::uint16_t>::max()
            || viewport->height() > std::numeric_limits<std::uint16_t>::max())
        {
            reject(NativeUiSubmitStatus::InvalidViewport);
            ++mStats.cursorPacketsRejected;
            return false;
        }
        const int x = std::clamp(mousePosition.left, 0, viewSize.width - 1);
        const int y = std::clamp(mousePosition.top, 0, viewSize.height - 1);
        if (!ensureSoftwareCursorGeometry(x, y, viewSize.width, viewSize.height)
            || !ensureSoftwareCursorTexture())
        {
            ++mStats.cursorPacketsRejected;
            return false;
        }

        Renderer::NativeDrawPacket packet;
        packet.program = ShaderPack::ProgramId::UiTextured;
        packet.geometry = mCursorGeometry;
        packet.texture = mCursorTexture;
        packet.count = 6;
        packet.depthTest = false;
        packet.depthWrite = false;
        packet.wrapS = Renderer::NativeWrapMode::ClampToEdge;
        packet.wrapT = Renderer::NativeWrapMode::ClampToEdge;
        packet.minFilter = Renderer::NativeFilterMode::Nearest;
        packet.magFilter = Renderer::NativeFilterMode::Nearest;
        packet.blendMode = Renderer::NativeBlendMode::Alpha;
        packet.softwareCursor = true;
        packet.viewport = {
            static_cast<std::uint16_t>(viewport->x()),
            static_cast<std::uint16_t>(viewport->y()),
            static_cast<std::uint16_t>(viewport->width()),
            static_cast<std::uint16_t>(viewport->height()),
            true,
        };
        if (!mBackend->submit(packet))
        {
            reject(NativeUiSubmitStatus::DrawRejected);
            ++mStats.cursorPacketsRejected;
            return false;
        }
        ++mStats.cursorPacketsSubmitted;
        mLastStatus = NativeUiSubmitStatus::Ready;
#if defined(__PSL1GHT__)
        static bool reported = false;
        if (!reported)
        {
            std::printf(
                "OPENMW_PS3_SOFTWARE_CURSOR_SUBMIT schema=2 visible=1 active=1 "
                "position=%d,%d view=%dx%d viewport=%u,%u,%u,%u "
                "vertices=6 geometry_uploads=%u texture_uploads=%u accepted=1\n",
                x, y, viewSize.width, viewSize.height,
                packet.viewport.x, packet.viewport.y,
                packet.viewport.width, packet.viewport.height,
                mStats.cursorGeometryUploads, mStats.cursorTextureUploads);
            std::fflush(stdout);
            reported = true;
        }
#endif
        return true;
    }

    void OsgMyGuiBridge::reject(NativeUiSubmitStatus status)
    {
        ++mStats.batchesRejected;
        mLastStatus = status;
    }

    void OsgMyGuiBridge::resetEntries()
    {
        for (GeometryEntry& entry : mGeometry)
            entry = {};
        for (TextureEntry& entry : mTextures)
            entry = {};
        mGeometryEvictionCursor = 0;
        mTextureEvictionCursor = 0;
        mDummyTexture = Renderer::InvalidNativeResource;
        mCursorGeometry = Renderer::InvalidNativeResource;
        mCursorTexture = Renderer::InvalidNativeResource;
        mCursorX = -1;
        mCursorY = -1;
        mCursorViewWidth = 0;
        mCursorViewHeight = 0;
    }

    void OsgMyGuiBridge::clear()
    {
        if (mBackend != nullptr)
        {
            for (GeometryEntry& entry : mGeometry)
            {
                if (entry.handle != Renderer::InvalidNativeResource)
                    mBackend->releaseGeometry(entry.handle);
            }
            for (TextureEntry& entry : mTextures)
            {
                if (entry.handle != Renderer::InvalidNativeResource)
                    mBackend->releaseTexture(entry.handle);
            }
            if (mDummyTexture != Renderer::InvalidNativeResource)
                mBackend->releaseTexture(mDummyTexture);
            if (mCursorGeometry != Renderer::InvalidNativeResource)
                mBackend->releaseGeometry(mCursorGeometry);
            if (mCursorTexture != Renderer::InvalidNativeResource)
                mBackend->releaseTexture(mCursorTexture);
        }
        resetEntries();
    }
}
