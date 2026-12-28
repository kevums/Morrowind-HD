#include <algorithm>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <span>
#include <string>
#include <string_view>
#include <vector>

#include <osg/Image>
#include <osg/Texture2D>
#include <osgDB/ReadFile>
#include <osgDB/Registry>

#include "OsgResourceLowering.hpp"
#include "Sha256.hpp"

USE_OSGPLUGIN(dds)

namespace
{
    using OpenMWPS3::OSG::ResourceLowerStatus;
    using OpenMWPS3::OSG::NativeTextureEncoding;
    using OpenMWPS3::OSG::SourceTextureEncoding;

    std::string_view statusName(ResourceLowerStatus status)
    {
        switch (status)
        {
            case ResourceLowerStatus::Ready: return "ready";
            case ResourceLowerStatus::NullResource: return "null-resource";
            case ResourceLowerStatus::InvalidDimensions: return "invalid-dimensions";
            case ResourceLowerStatus::ResourceTooLarge: return "resource-too-large";
            case ResourceLowerStatus::UnsupportedImageDepth: return "unsupported-image-depth";
            case ResourceLowerStatus::UnsupportedPixelFormat: return "unsupported-pixel-format";
            case ResourceLowerStatus::UnsupportedDataType: return "unsupported-data-type";
            case ResourceLowerStatus::InvalidImageData: return "invalid-image-data";
            case ResourceLowerStatus::InvalidCompressedPayload: return "invalid-compressed-payload";
            case ResourceLowerStatus::UnsupportedWrapMode: return "unsupported-wrap-mode";
            case ResourceLowerStatus::UnsupportedFilterMode: return "unsupported-filter-mode";
            case ResourceLowerStatus::UnsupportedTextureParameters: return "unsupported-texture-parameters";
            case ResourceLowerStatus::DestinationTooSmall: return "destination-too-small";
            case ResourceLowerStatus::InvalidGeometryData: return "invalid-geometry-data";
            case ResourceLowerStatus::UnsupportedColorArray: return "unsupported-color-array";
            case ResourceLowerStatus::UnsupportedPrimitiveType: return "unsupported-primitive-type";
            case ResourceLowerStatus::UnsupportedProgram: return "unsupported-program";
            case ResourceLowerStatus::UnsupportedAuxiliaryTextures: return "unsupported-auxiliary-textures";
            case ResourceLowerStatus::UnresolvedFrameTexture: return "unresolved-frame-texture";
            case ResourceLowerStatus::CacheFull: return "cache-full";
            case ResourceLowerStatus::BudgetExceeded: return "budget-exceeded";
            case ResourceLowerStatus::StagingAllocationFailed: return "staging-allocation-failed";
            case ResourceLowerStatus::BackendRejected: return "backend-rejected";
        }
        return "unknown";
    }

    std::string_view encodingName(SourceTextureEncoding encoding)
    {
        switch (encoding)
        {
            case SourceTextureEncoding::Rgba8: return "rgba8";
            case SourceTextureEncoding::Bgra8: return "bgra8";
            case SourceTextureEncoding::Rgb8: return "rgb8";
            case SourceTextureEncoding::Bgr8: return "bgr8";
            case SourceTextureEncoding::Luminance8: return "l8";
            case SourceTextureEncoding::LuminanceAlpha8: return "la8";
            case SourceTextureEncoding::Alpha8: return "a8";
            case SourceTextureEncoding::Bc1Rgb: return "bc1-rgb";
            case SourceTextureEncoding::Bc1Rgba: return "bc1-rgba";
            case SourceTextureEncoding::Bc2: return "bc2";
            case SourceTextureEncoding::Bc3: return "bc3";
        }
        return "unknown";
    }

    std::string_view nativeEncodingName(NativeTextureEncoding encoding)
    {
        switch (encoding)
        {
            case NativeTextureEncoding::Argb8: return "argb8";
            case NativeTextureEncoding::Dxt1: return "dxt1";
            case NativeTextureEncoding::Dxt23: return "dxt23";
            case NativeTextureEncoding::Dxt45: return "dxt45";
        }
        return "unknown";
    }

    std::string canonicalArgbSha256(std::span<const std::uint32_t> pixels)
    {
        std::string bytes;
        bytes.resize(pixels.size() * sizeof(std::uint32_t));
        for (std::size_t index = 0; index < pixels.size(); ++index)
        {
            const std::uint32_t pixel = pixels[index];
            bytes[index * 4] = static_cast<char>((pixel >> 24U) & 0xffU);
            bytes[index * 4 + 1] = static_cast<char>((pixel >> 16U) & 0xffU);
            bytes[index * 4 + 2] = static_cast<char>((pixel >> 8U) & 0xffU);
            bytes[index * 4 + 3] = static_cast<char>(pixel & 0xffU);
        }
        return OpenMWPS3::Hash::sha256LowerHex(bytes).data();
    }

    std::uint32_t osgReferencePixel(const osg::Vec4& color)
    {
        const auto byte = [](float value) {
            return static_cast<std::uint32_t>(
                std::clamp(std::lround(value * 255.f), 0L, 255L));
        };
        return (byte(color.a()) << 24U) | (byte(color.r()) << 16U)
            | (byte(color.g()) << 8U) | byte(color.b());
    }

    std::vector<std::filesystem::path> collectInputs(int argc, char** argv)
    {
        std::vector<std::filesystem::path> inputs;
        for (int index = 1; index < argc; ++index)
        {
            const std::filesystem::path path(argv[index]);
            std::error_code error;
            if (std::filesystem::is_directory(path, error))
            {
                for (const auto& entry : std::filesystem::directory_iterator(path))
                {
                    if (entry.is_regular_file() && entry.path().extension() == ".dds")
                        inputs.push_back(entry.path());
                }
            }
            else
                inputs.push_back(path);
        }
        std::sort(inputs.begin(), inputs.end());
        return inputs;
    }
}

int main(int argc, char** argv)
{
    const std::vector<std::filesystem::path> inputs = collectInputs(argc, argv);
    if (inputs.empty())
    {
        std::cerr << "usage: osg_dds_corpus_probe <dds-file-or-directory> [...]\n";
        return 2;
    }

    std::uint64_t sourceBytes = 0;
    std::uint64_t nativeBytes = 0;
    std::uint32_t passed = 0;
    for (const std::filesystem::path& path : inputs)
    {
        osg::ref_ptr<osg::Image> image = osgDB::readRefImageFile(path.string());
        if (!image)
        {
            std::cout << "OPENMW_PS3_DDS path=" << std::quoted(path.filename().string())
                      << " status=load-failed\n";
            continue;
        }

        osg::ref_ptr<osg::Texture2D> texture = new osg::Texture2D(image);
        OpenMWPS3::OSG::ResolvedDraw draw;
        draw.baseTexture = texture.get();
        draw.textureIdentity = static_cast<std::uint64_t>(
            reinterpret_cast<std::uintptr_t>(texture.get()));
        OpenMWPS3::OSG::TextureLoweringPlan plan;
        ResourceLowerStatus status = OpenMWPS3::OSG::describeTexture(draw, plan);
        ResourceLowerStatus nativeStatus = status;
        std::vector<std::uint32_t> pixels;
        std::vector<std::uint32_t> nativeWords;
        std::string digest = "-";
        std::uint64_t osgCpu565Mismatches = 0;
        if (status == ResourceLowerStatus::Ready)
        {
            nativeWords.resize(
                (plan.nativeBytes + sizeof(std::uint32_t) - 1U)
                    / sizeof(std::uint32_t));
            nativeStatus = OpenMWPS3::OSG::writeTextureNative(
                draw, plan, nativeWords);
            pixels.resize(static_cast<std::size_t>(plan.width) * plan.height);
            status = OpenMWPS3::OSG::writeTextureArgb8(draw, plan, pixels);
            if (status == ResourceLowerStatus::Ready
                && nativeStatus == ResourceLowerStatus::Ready)
            {
                digest = canonicalArgbSha256(pixels);
                for (std::uint32_t y = 0; y < plan.height; ++y)
                {
                    for (std::uint32_t x = 0; x < plan.width; ++x)
                    {
                        if (pixels[static_cast<std::size_t>(y) * plan.width + x]
                            != osgReferencePixel(image->getColor(x, y, 0)))
                            ++osgCpu565Mismatches;
                    }
                }
                sourceBytes += plan.sourceBaseBytes;
                nativeBytes += plan.nativeBytes;
                ++passed;
            }
        }

        std::cout << "OPENMW_PS3_DDS path=" << std::quoted(path.filename().string())
                  << " status=" << statusName(status)
                  << " width=" << plan.width
                  << " height=" << plan.height
                  << " gl_format=0x" << std::hex << image->getPixelFormat() << std::dec
                  << " encoding=" << encodingName(plan.sourceEncoding)
                  << " native_encoding=" << nativeEncodingName(plan.nativeEncoding)
                  << " source_mips=" << static_cast<unsigned>(plan.sourceMipLevels)
                  << " native_mips=" << static_cast<unsigned>(plan.nativeMipLevels)
                  << " native_pitch=" << plan.pitch
                  << " native_write=" << statusName(nativeStatus)
                  << " source_origin=" << (plan.sourceTopLeft ? "top-left" : "bottom-left")
                  << " source_base_bytes=" << plan.sourceBaseBytes
                  << " native_bytes=" << plan.nativeBytes
                  << " osg_cpu_565_mismatches=" << osgCpu565Mismatches
                  << " argb_sha256=" << digest << '\n';
    }

    std::cout << "OPENMW_PS3_DDS_SUMMARY passed=" << passed
              << " total=" << inputs.size()
              << " source_base_bytes=" << sourceBytes
              << " native_bytes=" << nativeBytes << '\n';
    return passed == inputs.size() ? 0 : 1;
}
