#include "OsgResourceLowering.hpp"
#include "OsgConstantDiffuse.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>

#include <osg/Image>
#include <osg/PrimitiveSet>
#include <osg/Texture>
#include <osg/Texture2D>

namespace OpenMWPS3::OSG
{
    namespace
    {
        constexpr std::uint32_t MaxTextureDimension = 4096;
        constexpr std::uint32_t MaxVertices = 1U << 16U;

        std::uint32_t argb(std::uint8_t red, std::uint8_t green, std::uint8_t blue, std::uint8_t alpha)
        {
            return (static_cast<std::uint32_t>(alpha) << 24U)
                | (static_cast<std::uint32_t>(red) << 16U)
                | (static_cast<std::uint32_t>(green) << 8U)
                | static_cast<std::uint32_t>(blue);
        }

        std::uint16_t little16(const std::uint8_t* source)
        {
            return static_cast<std::uint16_t>(source[0])
                | static_cast<std::uint16_t>(static_cast<std::uint16_t>(source[1]) << 8U);
        }

        std::uint32_t little32(const std::uint8_t* source)
        {
            return static_cast<std::uint32_t>(source[0])
                | (static_cast<std::uint32_t>(source[1]) << 8U)
                | (static_cast<std::uint32_t>(source[2]) << 16U)
                | (static_cast<std::uint32_t>(source[3]) << 24U);
        }

        std::array<std::uint8_t, 4> rgb565(std::uint16_t value)
        {
            const std::uint32_t red = (value >> 11U) & 31U;
            const std::uint32_t green = (value >> 5U) & 63U;
            const std::uint32_t blue = value & 31U;
            return {
                static_cast<std::uint8_t>((red << 3U) | (red >> 2U)),
                static_cast<std::uint8_t>((green << 2U) | (green >> 4U)),
                static_cast<std::uint8_t>((blue << 3U) | (blue >> 2U)),
                255U,
            };
        }

        std::array<std::array<std::uint8_t, 4>, 4> bcColorTable(
            const std::uint8_t* block, bool forceFourColor, bool transparentBlack)
        {
            const std::uint16_t endpoint0 = little16(block);
            const std::uint16_t endpoint1 = little16(block + 2);
            std::array<std::array<std::uint8_t, 4>, 4> colors {};
            colors[0] = rgb565(endpoint0);
            colors[1] = rgb565(endpoint1);
            if (forceFourColor || endpoint0 > endpoint1)
            {
                for (std::size_t channel = 0; channel < 3; ++channel)
                {
                    colors[2][channel] = static_cast<std::uint8_t>(
                        (2U * colors[0][channel] + colors[1][channel]) / 3U);
                    colors[3][channel] = static_cast<std::uint8_t>(
                        (colors[0][channel] + 2U * colors[1][channel]) / 3U);
                }
                colors[2][3] = 255U;
                colors[3][3] = 255U;
            }
            else
            {
                for (std::size_t channel = 0; channel < 3; ++channel)
                    colors[2][channel] = static_cast<std::uint8_t>(
                        (colors[0][channel] + colors[1][channel]) / 2U);
                colors[2][3] = 255U;
                colors[3] = { 0U, 0U, 0U,
                    static_cast<std::uint8_t>(transparentBlack ? 0U : 255U) };
            }
            return colors;
        }

        void writeBlockPixel(std::span<std::uint32_t> destination,
            std::uint32_t width, std::uint32_t height, std::uint32_t blockX,
            std::uint32_t blockY, std::uint32_t pixel, const std::array<std::uint8_t, 4>& color)
        {
            const std::uint32_t x = blockX * 4U + pixel % 4U;
            const std::uint32_t y = blockY * 4U + pixel / 4U;
            if (x < width && y < height)
                destination[y * width + x] = argb(color[0], color[1], color[2], color[3]);
        }

        void decodeBc1Block(const std::uint8_t* block, bool transparentBlack,
            std::span<std::uint32_t> destination, std::uint32_t width, std::uint32_t height,
            std::uint32_t blockX, std::uint32_t blockY)
        {
            const auto colors = bcColorTable(block, false, transparentBlack);
            const std::uint32_t indices = little32(block + 4);
            for (std::uint32_t pixel = 0; pixel < 16; ++pixel)
                writeBlockPixel(destination, width, height, blockX, blockY, pixel,
                    colors[(indices >> (pixel * 2U)) & 3U]);
        }

        void decodeBc2Block(const std::uint8_t* block, std::span<std::uint32_t> destination,
            std::uint32_t width, std::uint32_t height, std::uint32_t blockX, std::uint32_t blockY)
        {
            auto colors = bcColorTable(block + 8, true, false);
            const std::uint32_t indices = little32(block + 12);
            for (std::uint32_t pixel = 0; pixel < 16; ++pixel)
            {
                auto color = colors[(indices >> (pixel * 2U)) & 3U];
                const std::uint8_t alphaByte = block[pixel / 2U];
                const std::uint8_t alpha4 = static_cast<std::uint8_t>(
                    (alphaByte >> ((pixel & 1U) * 4U)) & 0x0fU);
                color[3] = static_cast<std::uint8_t>(alpha4 * 17U);
                writeBlockPixel(destination, width, height, blockX, blockY, pixel, color);
            }
        }

        void decodeBc3Block(const std::uint8_t* block, std::span<std::uint32_t> destination,
            std::uint32_t width, std::uint32_t height, std::uint32_t blockX, std::uint32_t blockY)
        {
            std::array<std::uint8_t, 8> alpha {};
            alpha[0] = block[0];
            alpha[1] = block[1];
            if (alpha[0] > alpha[1])
            {
                for (std::uint32_t index = 1; index <= 6; ++index)
                    alpha[index + 1] = static_cast<std::uint8_t>(
                        ((7U - index) * alpha[0] + index * alpha[1]) / 7U);
            }
            else
            {
                for (std::uint32_t index = 1; index <= 4; ++index)
                    alpha[index + 1] = static_cast<std::uint8_t>(
                        ((5U - index) * alpha[0] + index * alpha[1]) / 5U);
                alpha[6] = 0U;
                alpha[7] = 255U;
            }

            std::uint64_t alphaIndices = 0;
            for (std::uint32_t byte = 0; byte < 6; ++byte)
                alphaIndices |= static_cast<std::uint64_t>(block[2 + byte]) << (byte * 8U);
            const auto colors = bcColorTable(block + 8, true, false);
            const std::uint32_t colorIndices = little32(block + 12);
            for (std::uint32_t pixel = 0; pixel < 16; ++pixel)
            {
                auto color = colors[(colorIndices >> (pixel * 2U)) & 3U];
                color[3] = alpha[(alphaIndices >> (pixel * 3U)) & 7U];
                writeBlockPixel(destination, width, height, blockX, blockY, pixel, color);
            }
        }

        ResourceLowerStatus translateWrap(osg::Texture::WrapMode source, NativeWrapMode& destination)
        {
            switch (source)
            {
                case osg::Texture::REPEAT:
                    destination = NativeWrapMode::Repeat;
                    return ResourceLowerStatus::Ready;
                case osg::Texture::MIRROR:
                    destination = NativeWrapMode::MirroredRepeat;
                    return ResourceLowerStatus::Ready;
                case osg::Texture::CLAMP:
                case osg::Texture::CLAMP_TO_EDGE:
                    destination = NativeWrapMode::ClampToEdge;
                    return ResourceLowerStatus::Ready;
                case osg::Texture::CLAMP_TO_BORDER:
                    return ResourceLowerStatus::UnsupportedWrapMode;
            }
            return ResourceLowerStatus::UnsupportedWrapMode;
        }

        ResourceLowerStatus translateFilter(const osg::Texture& texture,
            osg::Texture::FilterParameter parameter, NativeFilterMode& destination)
        {
            switch (texture.getFilter(parameter))
            {
                case osg::Texture::NEAREST:
                case osg::Texture::NEAREST_MIPMAP_NEAREST:
                case osg::Texture::NEAREST_MIPMAP_LINEAR:
                    destination = NativeFilterMode::Nearest;
                    return ResourceLowerStatus::Ready;
                case osg::Texture::LINEAR:
                case osg::Texture::LINEAR_MIPMAP_LINEAR:
                    destination = NativeFilterMode::Linear;
                    return ResourceLowerStatus::Ready;
                case osg::Texture::LINEAR_MIPMAP_NEAREST:
                    destination = parameter == osg::Texture::MIN_FILTER
                        ? NativeFilterMode::LinearMipmapNearest : NativeFilterMode::Linear;
                    return ResourceLowerStatus::Ready;
            }
            return ResourceLowerStatus::UnsupportedFilterMode;
        }

        ResourceLowerStatus sourceEncoding(const osg::Image& image, SourceTextureEncoding& encoding)
        {
            switch (image.getPixelFormat())
            {
                case GL_RGBA:
                    encoding = SourceTextureEncoding::Rgba8;
                    break;
                case GL_BGRA:
                    encoding = SourceTextureEncoding::Bgra8;
                    break;
                case GL_RGB:
                    encoding = SourceTextureEncoding::Rgb8;
                    break;
                case GL_BGR:
                    encoding = SourceTextureEncoding::Bgr8;
                    break;
                case GL_LUMINANCE:
                    encoding = SourceTextureEncoding::Luminance8;
                    break;
                case GL_LUMINANCE_ALPHA:
                    encoding = SourceTextureEncoding::LuminanceAlpha8;
                    break;
                case GL_ALPHA:
                    encoding = SourceTextureEncoding::Alpha8;
                    break;
                case GL_COMPRESSED_RGB_S3TC_DXT1_EXT:
                    encoding = SourceTextureEncoding::Bc1Rgb;
                    break;
                case GL_COMPRESSED_RGBA_S3TC_DXT1_EXT:
                    encoding = SourceTextureEncoding::Bc1Rgba;
                    break;
                case GL_COMPRESSED_RGBA_S3TC_DXT3_EXT:
                    encoding = SourceTextureEncoding::Bc2;
                    break;
                case GL_COMPRESSED_RGBA_S3TC_DXT5_EXT:
                    encoding = SourceTextureEncoding::Bc3;
                    break;
                default:
                    return ResourceLowerStatus::UnsupportedPixelFormat;
            }
            return image.getDataType() == GL_UNSIGNED_BYTE
                ? ResourceLowerStatus::Ready
                : ResourceLowerStatus::UnsupportedDataType;
        }

        std::size_t compressedBlockBytes(SourceTextureEncoding encoding)
        {
            return encoding == SourceTextureEncoding::Bc1Rgb
                    || encoding == SourceTextureEncoding::Bc1Rgba
                ? 8U
                : 16U;
        }

        bool isCompressed(SourceTextureEncoding encoding)
        {
            switch (encoding)
            {
                case SourceTextureEncoding::Bc1Rgb:
                case SourceTextureEncoding::Bc1Rgba:
                case SourceTextureEncoding::Bc2:
                case SourceTextureEncoding::Bc3:
                    return true;
                default:
                    return false;
            }
        }

        NativeTextureEncoding nativeCompressedEncoding(SourceTextureEncoding encoding)
        {
            switch (encoding)
            {
                case SourceTextureEncoding::Bc1Rgb:
                case SourceTextureEncoding::Bc1Rgba:
                    return NativeTextureEncoding::Dxt1;
                case SourceTextureEncoding::Bc2:
                    return NativeTextureEncoding::Dxt23;
                case SourceTextureEncoding::Bc3:
                    return NativeTextureEncoding::Dxt45;
                default:
                    return NativeTextureEncoding::Argb8;
            }
        }

        std::uint8_t completeCompressedMipLevels(
            std::uint16_t width, std::uint16_t height)
        {
            std::uint8_t levels = 0;
            while (width >= 4 && height >= 4 && levels < 15)
            {
                ++levels;
                width = static_cast<std::uint16_t>(width / 2U);
                height = static_cast<std::uint16_t>(height / 2U);
            }
            return levels;
        }
    }

    ResourceLowerStatus describeGeometry(const ResolvedDraw& draw, GeometryLoweringPlan& plan)
    {
        plan = {};
        if (draw.constantWhiteDiffuse && !hasConstantWhiteDiffuseInputs(draw))
            return ResourceLowerStatus::InvalidGeometryData;
        const osg::Image* const baseImage
            = draw.baseTexture != nullptr ? draw.baseTexture->getImage() : nullptr;
        const bool constantSkyTexCoords
            = draw.environmentRoute == EnvironmentRouteCategory::Sky
            && draw.skyPass == 0 && draw.texCoords == nullptr
            && baseImage != nullptr && baseImage->s() == 1
            && baseImage->t() == 1;
        if (draw.geometry == nullptr || draw.positions == nullptr || draw.normals == nullptr
            || (!constantSkyTexCoords && !draw.constantWhiteDiffuse && draw.texCoords == nullptr)
            || draw.primitives == nullptr)
            return ResourceLowerStatus::NullResource;
        if (draw.positions->empty() || draw.positions->size() > MaxVertices
            || draw.positions->size() > std::numeric_limits<std::uint32_t>::max())
            return ResourceLowerStatus::ResourceTooLarge;
        if (draw.normals->size() < draw.positions->size()
            || (draw.texCoords != nullptr
                && draw.texCoords->size() < draw.positions->size())
            || (draw.colors != nullptr && draw.colors->getNumElements() < draw.positions->size()))
            return ResourceLowerStatus::InvalidGeometryData;
        if (draw.normals->getBinding() != osg::Array::BIND_PER_VERTEX
            || (draw.texCoords != nullptr
                && draw.texCoords->getBinding()
                    != osg::Array::BIND_PER_VERTEX)
            || (draw.colors != nullptr
                && draw.colors->getBinding() != osg::Array::BIND_PER_VERTEX))
            return ResourceLowerStatus::InvalidGeometryData;
        if (draw.primitives->getMode() != osg::PrimitiveSet::TRIANGLES
            || draw.primitives->getNumInstances() != 0)
            return ResourceLowerStatus::UnsupportedPrimitiveType;
        if (draw.count == 0 || draw.count % 3U != 0)
            return ResourceLowerStatus::InvalidGeometryData;

        plan.identity = draw.meshIdentity;
        plan.primitiveIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(draw.primitives));
        plan.vertexCount = static_cast<std::uint32_t>(draw.positions->size());
        plan.vertexBytes = draw.positions->size() * sizeof(NativeWorldVertex);
        plan.first = draw.first;
        plan.indexCount = draw.count;
        plan.indexed = draw.indexed;
        plan.positionsModifiedCount = draw.positions->getModifiedCount();
        plan.normalsModifiedCount = draw.normals->getModifiedCount();
        plan.texCoordsModifiedCount
            = draw.texCoords != nullptr ? draw.texCoords->getModifiedCount() : 0;
        plan.colorsModifiedCount = draw.colors != nullptr ? draw.colors->getModifiedCount() : 0;
        plan.primitivesModifiedCount = draw.primitives->getModifiedCount();
        if (draw.indexed)
        {
            const auto* indices = dynamic_cast<const osg::DrawElementsUShort*>(draw.primitives);
            if (indices == nullptr || indices->empty())
                return ResourceLowerStatus::UnsupportedPrimitiveType;
            if (draw.first != 0 || indices->size() != draw.count)
                return ResourceLowerStatus::InvalidGeometryData;
            for (std::uint16_t index : *indices)
            {
                if (index >= plan.vertexCount)
                    return ResourceLowerStatus::InvalidGeometryData;
            }
            plan.indices = &(*indices)[0];
            plan.indexBytes = indices->size() * sizeof(std::uint16_t);
        }
        else
        {
            const auto* arrays = dynamic_cast<const osg::DrawArrays*>(draw.primitives);
            if (arrays == nullptr)
                return ResourceLowerStatus::UnsupportedPrimitiveType;
            if (arrays->getFirst() < 0 || arrays->getCount() < 0
                || static_cast<std::uint32_t>(arrays->getFirst()) != plan.first
                || static_cast<std::uint32_t>(arrays->getCount()) != plan.indexCount
                || plan.first > plan.vertexCount
                || plan.indexCount > plan.vertexCount - plan.first)
                return ResourceLowerStatus::InvalidGeometryData;
        }
        return ResourceLowerStatus::Ready;
    }

    ResourceLowerStatus writeGeometryVertices(
        const ResolvedDraw& draw, std::span<NativeWorldVertex> destination)
    {
        GeometryLoweringPlan plan;
        const ResourceLowerStatus status = describeGeometry(draw, plan);
        if (status != ResourceLowerStatus::Ready)
            return status;
        if (destination.size() < plan.vertexCount)
            return ResourceLowerStatus::DestinationTooSmall;

        const auto* floatColors = dynamic_cast<const osg::Vec4Array*>(draw.colors);
        const auto* byteColors = dynamic_cast<const osg::Vec4ubArray*>(draw.colors);
        if (draw.colors != nullptr && floatColors == nullptr && byteColors == nullptr)
            return ResourceLowerStatus::UnsupportedColorArray;
        for (std::size_t index = 0; index < plan.vertexCount; ++index)
        {
            const osg::Vec3& position = (*draw.positions)[index];
            const osg::Vec3& normal = (*draw.normals)[index];
            NativeWorldVertex& vertex = destination[index];
            vertex.position[0] = position.x();
            vertex.position[1] = position.y();
            vertex.position[2] = position.z();
            vertex.position[3] = 1.f;
            vertex.normal[0] = normal.x();
            vertex.normal[1] = normal.y();
            vertex.normal[2] = normal.z();
            if (draw.texCoords != nullptr)
            {
                const osg::Vec2& texCoord = (*draw.texCoords)[index];
                vertex.texCoord[0] = texCoord.x();
                vertex.texCoord[1] = texCoord.y();
            }
            else
            {
                vertex.texCoord[0] = 0.f;
                vertex.texCoord[1] = 0.f;
            }
            if (floatColors != nullptr)
            {
                const osg::Vec4& color = (*floatColors)[index];
                std::copy(color.ptr(), color.ptr() + 4, vertex.color);
            }
            else if (byteColors != nullptr)
            {
                const osg::Vec4ub& color = (*byteColors)[index];
                for (std::size_t channel = 0; channel < 4; ++channel)
                    vertex.color[channel] = static_cast<float>(color[channel]) / 255.f;
            }
            else
            {
                std::fill(vertex.color, vertex.color + 4, 1.f);
            }
        }
        return ResourceLowerStatus::Ready;
    }

    ResourceLowerStatus describeTexture(const ResolvedDraw& draw, TextureLoweringPlan& plan)
    {
        plan = {};
        if (draw.baseTexture == nullptr || draw.baseTexture->getImage() == nullptr)
            return ResourceLowerStatus::NullResource;
        const osg::Image& image = *draw.baseTexture->getImage();
        if (!image.valid())
            return ResourceLowerStatus::InvalidImageData;
        if (image.s() <= 0 || image.t() <= 0)
            return ResourceLowerStatus::InvalidDimensions;
        if (image.s() > static_cast<int>(MaxTextureDimension)
            || image.t() > static_cast<int>(MaxTextureDimension))
            return ResourceLowerStatus::ResourceTooLarge;
        if (image.r() != 1)
            return ResourceLowerStatus::UnsupportedImageDepth;

        ResourceLowerStatus status = sourceEncoding(image, plan.sourceEncoding);
        if (status != ResourceLowerStatus::Ready)
            return status;
        status = translateWrap(draw.baseTexture->getWrap(osg::Texture::WRAP_S), plan.wrapS);
        if (status != ResourceLowerStatus::Ready)
            return status;
        status = translateWrap(draw.baseTexture->getWrap(osg::Texture::WRAP_T), plan.wrapT);
        if (status != ResourceLowerStatus::Ready)
            return status;
        status = translateFilter(*draw.baseTexture, osg::Texture::MIN_FILTER, plan.minFilter);
        if (status != ResourceLowerStatus::Ready)
            return status;
        status = translateFilter(*draw.baseTexture, osg::Texture::MAG_FILTER, plan.magFilter);
        if (status != ResourceLowerStatus::Ready)
            return status;
        const osg::Vec4i& swizzle = draw.baseTexture->getSwizzle();
        if (draw.baseTexture->getBorderWidth() != 0
            || swizzle != osg::Vec4i(GL_RED, GL_GREEN, GL_BLUE, GL_ALPHA))
            return ResourceLowerStatus::UnsupportedTextureParameters;
        plan.maxAnisotropy = draw.baseTexture->getMaxAnisotropy();
        plan.minLod = draw.baseTexture->getMinLOD();
        plan.maxLod = draw.baseTexture->getMaxLOD();
        plan.lodBias = draw.baseTexture->getLODBias();
        if (!std::isfinite(plan.maxAnisotropy) || plan.maxAnisotropy < 1.f
            || !std::isfinite(plan.minLod) || !std::isfinite(plan.maxLod)
            || !std::isfinite(plan.lodBias))
            return ResourceLowerStatus::UnsupportedTextureParameters;

        plan.imageIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(&image));
        plan.textureIdentity = draw.textureIdentity;
        plan.width = static_cast<std::uint16_t>(image.s());
        plan.height = static_cast<std::uint16_t>(image.t());
        plan.sourceMipLevels = static_cast<std::uint8_t>(
            std::min(image.getNumMipmapLevels(), 255U));
        plan.sourceTopLeft = image.getOrigin() == osg::Image::TOP_LEFT;
        plan.imageModifiedCount = image.getModifiedCount();

        const bool compressed = isCompressed(plan.sourceEncoding);
        if (compressed)
        {
            const std::size_t blocksX = (plan.width + 3U) / 4U;
            const std::size_t blocksY = (plan.height + 3U) / 4U;
            const std::size_t blockBytes = compressedBlockBytes(plan.sourceEncoding);
            plan.sourceBaseBytes = blocksX * blocksY * blockBytes;
            const std::uint8_t completeLevels
                = completeCompressedMipLevels(plan.width, plan.height);
            if (completeLevels != 0)
            {
                plan.nativeEncoding = nativeCompressedEncoding(plan.sourceEncoding);
                plan.nativeMipLevels = std::min(plan.sourceMipLevels, completeLevels);
                const std::size_t basePitch = blocksX * blockBytes;
                if (basePitch > std::numeric_limits<std::uint16_t>::max())
                    return ResourceLowerStatus::ResourceTooLarge;
                plan.pitch = static_cast<std::uint16_t>(basePitch);
                std::uint16_t mipHeight = plan.height;
                for (std::uint8_t level = 0; level < plan.nativeMipLevels; ++level)
                {
                    const std::size_t blockRows = (mipHeight + 3U) / 4U;
                    if (blockRows > (std::numeric_limits<std::size_t>::max()
                            - plan.nativeBytes) / basePitch)
                        return ResourceLowerStatus::ResourceTooLarge;
                    plan.nativeBytes += basePitch * blockRows;
                    mipHeight = std::max<std::uint16_t>(1, mipHeight / 2U);
                }
            }
        }
        else
        {
            plan.sourceBaseBytes = osg::Image::computeImageSizeInBytes(
                image.s(), image.t(), 1, image.getPixelFormat(), image.getDataType(), image.getPacking());
        }
        if (plan.nativeEncoding == NativeTextureEncoding::Argb8)
        {
            plan.pitch = static_cast<std::uint16_t>(plan.width * sizeof(std::uint32_t));
            plan.nativeMipLevels = 1;
            const std::size_t pixels = static_cast<std::size_t>(plan.width) * plan.height;
            if (pixels > std::numeric_limits<std::size_t>::max() / sizeof(std::uint32_t))
                return ResourceLowerStatus::ResourceTooLarge;
            plan.nativeBytes = pixels * sizeof(std::uint32_t);
        }
        plan.discardedSourceMipChain = plan.sourceMipLevels > plan.nativeMipLevels;
        if (plan.sourceBaseBytes == 0 || image.getTotalSizeInBytesIncludingMipmaps() < plan.sourceBaseBytes)
            return ResourceLowerStatus::InvalidImageData;
        return ResourceLowerStatus::Ready;
    }

    ResourceLowerStatus forceTexturePlanArgb8(TextureLoweringPlan& plan)
    {
        if (plan.width == 0 || plan.height == 0 || plan.sourceMipLevels == 0)
            return ResourceLowerStatus::InvalidDimensions;
        const std::size_t pitch
            = static_cast<std::size_t>(plan.width) * sizeof(std::uint32_t);
        const std::size_t pixels
            = static_cast<std::size_t>(plan.width) * plan.height;
        if (pitch > std::numeric_limits<std::uint16_t>::max()
            || pixels > std::numeric_limits<std::size_t>::max()
                / sizeof(std::uint32_t))
            return ResourceLowerStatus::ResourceTooLarge;

        plan.nativeEncoding = NativeTextureEncoding::Argb8;
        plan.pitch = static_cast<std::uint16_t>(pitch);
        plan.nativeMipLevels = 1;
        plan.nativeBytes = pixels * sizeof(std::uint32_t);
        plan.discardedSourceMipChain = plan.sourceMipLevels > 1;
        return ResourceLowerStatus::Ready;
    }

    ResourceLowerStatus writeTextureArgb8(const ResolvedDraw& draw,
        const TextureLoweringPlan& plan, std::span<std::uint32_t> destination)
    {
        TextureLoweringPlan expected;
        const ResourceLowerStatus status = describeTexture(draw, expected);
        if (status != ResourceLowerStatus::Ready)
            return status;
        if (expected.imageIdentity != plan.imageIdentity || expected.width != plan.width
            || expected.height != plan.height || expected.sourceEncoding != plan.sourceEncoding
            || expected.imageModifiedCount != plan.imageModifiedCount)
            return ResourceLowerStatus::InvalidImageData;
        const std::size_t pixelCount = static_cast<std::size_t>(plan.width) * plan.height;
        if (destination.size() < pixelCount)
            return ResourceLowerStatus::DestinationTooSmall;

        const osg::Image& image = *draw.baseTexture->getImage();
        const std::uint8_t* source = image.data();
        if (source == nullptr)
            return ResourceLowerStatus::InvalidImageData;
        if (isCompressed(plan.sourceEncoding))
        {
            const std::size_t blockBytes = compressedBlockBytes(plan.sourceEncoding);
            const std::uint32_t blocksX = (plan.width + 3U) / 4U;
            const std::uint32_t blocksY = (plan.height + 3U) / 4U;
            for (std::uint32_t blockY = 0; blockY < blocksY; ++blockY)
            {
                for (std::uint32_t blockX = 0; blockX < blocksX; ++blockX)
                {
                    const std::uint8_t* block
                        = source + (static_cast<std::size_t>(blockY) * blocksX + blockX) * blockBytes;
                    switch (plan.sourceEncoding)
                    {
                        case SourceTextureEncoding::Bc1Rgb:
                            decodeBc1Block(block, false, destination, plan.width, plan.height, blockX, blockY);
                            break;
                        case SourceTextureEncoding::Bc1Rgba:
                            decodeBc1Block(block, true, destination, plan.width, plan.height, blockX, blockY);
                            break;
                        case SourceTextureEncoding::Bc2:
                            decodeBc2Block(block, destination, plan.width, plan.height, blockX, blockY);
                            break;
                        case SourceTextureEncoding::Bc3:
                            decodeBc3Block(block, destination, plan.width, plan.height, blockX, blockY);
                            break;
                        default:
                            return ResourceLowerStatus::InvalidCompressedPayload;
                    }
                }
            }
            return ResourceLowerStatus::Ready;
        }

        for (std::uint32_t y = 0; y < plan.height; ++y)
        {
            const std::uint8_t* row = image.data(0, y);
            for (std::uint32_t x = 0; x < plan.width; ++x)
            {
                std::uint8_t red = 255U;
                std::uint8_t green = 255U;
                std::uint8_t blue = 255U;
                std::uint8_t alpha = 255U;
                switch (plan.sourceEncoding)
                {
                    case SourceTextureEncoding::Rgba8:
                        red = row[x * 4U]; green = row[x * 4U + 1U];
                        blue = row[x * 4U + 2U]; alpha = row[x * 4U + 3U];
                        break;
                    case SourceTextureEncoding::Bgra8:
                        blue = row[x * 4U]; green = row[x * 4U + 1U];
                        red = row[x * 4U + 2U]; alpha = row[x * 4U + 3U];
                        break;
                    case SourceTextureEncoding::Rgb8:
                        red = row[x * 3U]; green = row[x * 3U + 1U]; blue = row[x * 3U + 2U];
                        break;
                    case SourceTextureEncoding::Bgr8:
                        blue = row[x * 3U]; green = row[x * 3U + 1U]; red = row[x * 3U + 2U];
                        break;
                    case SourceTextureEncoding::Luminance8:
                        red = green = blue = row[x];
                        break;
                    case SourceTextureEncoding::LuminanceAlpha8:
                        red = green = blue = row[x * 2U]; alpha = row[x * 2U + 1U];
                        break;
                    case SourceTextureEncoding::Alpha8:
                        red = green = blue = 255U; alpha = row[x];
                        break;
                    default:
                        return ResourceLowerStatus::UnsupportedPixelFormat;
                }
                destination[static_cast<std::size_t>(y) * plan.width + x]
                    = argb(red, green, blue, alpha);
            }
        }
        return ResourceLowerStatus::Ready;
    }

    ResourceLowerStatus writeTextureNative(const ResolvedDraw& draw,
        const TextureLoweringPlan& plan, std::span<std::uint32_t> destination)
    {
        TextureLoweringPlan expected;
        const ResourceLowerStatus status = describeTexture(draw, expected);
        if (status != ResourceLowerStatus::Ready)
            return status;
        if (expected.imageIdentity != plan.imageIdentity
            || expected.width != plan.width || expected.height != plan.height
            || expected.sourceEncoding != plan.sourceEncoding
            || expected.nativeEncoding != plan.nativeEncoding
            || expected.sourceMipLevels != plan.sourceMipLevels
            || expected.nativeMipLevels != plan.nativeMipLevels
            || expected.pitch != plan.pitch || expected.nativeBytes != plan.nativeBytes
            || expected.imageModifiedCount != plan.imageModifiedCount)
            return ResourceLowerStatus::InvalidImageData;
        if (destination.size_bytes() < plan.nativeBytes)
            return ResourceLowerStatus::DestinationTooSmall;
        if (plan.nativeEncoding == NativeTextureEncoding::Argb8)
            return writeTextureArgb8(draw, plan, destination);

        const osg::Image& image = *draw.baseTexture->getImage();
        const std::uint8_t* const source = image.data();
        if (source == nullptr || !isCompressed(plan.sourceEncoding))
            return ResourceLowerStatus::InvalidCompressedPayload;
        std::span<std::byte> destinationBytes = std::as_writable_bytes(destination);
        std::fill(destinationBytes.begin(), destinationBytes.end(), std::byte { 0 });
        const std::size_t totalSourceBytes = image.getTotalSizeInBytesIncludingMipmaps();
        const std::size_t blockBytes = compressedBlockBytes(plan.sourceEncoding);
        std::size_t destinationOffset = 0;
        std::uint16_t mipWidth = plan.width;
        std::uint16_t mipHeight = plan.height;
        for (std::uint8_t level = 0; level < plan.nativeMipLevels; ++level)
        {
            const std::size_t tightPitch = ((mipWidth + 3U) / 4U) * blockBytes;
            const std::size_t blockRows = (mipHeight + 3U) / 4U;
            const std::size_t requiredSourceBytes = tightPitch * blockRows;
            const std::size_t sourceOffset = image.getMipmapOffset(level);
            const std::size_t sourceEnd = level + 1U < plan.sourceMipLevels
                ? image.getMipmapOffset(level + 1U) : totalSourceBytes;
            if (sourceOffset > sourceEnd || sourceEnd > totalSourceBytes
                || sourceEnd - sourceOffset < requiredSourceBytes
                || destinationOffset > plan.nativeBytes
                || blockRows > (plan.nativeBytes - destinationOffset) / plan.pitch)
                return ResourceLowerStatus::InvalidCompressedPayload;
            for (std::size_t row = 0; row < blockRows; ++row)
            {
                std::memcpy(destinationBytes.data() + destinationOffset + row * plan.pitch,
                    source + sourceOffset + row * tightPitch, tightPitch);
            }
            destinationOffset += static_cast<std::size_t>(plan.pitch) * blockRows;
            mipWidth = std::max<std::uint16_t>(1, mipWidth / 2U);
            mipHeight = std::max<std::uint16_t>(1, mipHeight / 2U);
        }
        return destinationOffset == plan.nativeBytes
            ? ResourceLowerStatus::Ready
            : ResourceLowerStatus::InvalidCompressedPayload;
    }
}
