#include "OsgNativeShadowHandoff.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <string_view>

#include <osg/Texture2D>
#include <osg/Uniform>

namespace OpenMWPS3::OSG
{
    namespace
    {
        bool finiteMatrix(const std::array<float, 16>& matrix)
        {
            return std::all_of(matrix.begin(), matrix.end(),
                [](float value) { return std::isfinite(value); });
        }

        bool sameProjection(
            const std::array<float, 16>& left, const std::array<float, 16>& right)
        {
            for (std::size_t index = 0; index < left.size(); ++index)
            {
                const float scale = 1.f + std::max(std::fabs(left[index]), std::fabs(right[index]));
                if (std::fabs(left[index] - right[index]) > 1e-5f * scale)
                    return false;
            }
            return true;
        }

        int shadowMatrixIndex(std::string_view name)
        {
            constexpr std::array<std::string_view, 3> Names = {
                "shadowSpaceMatrix0", "shadowSpaceMatrix1", "shadowSpaceMatrix2"
            };
            for (std::size_t index = 0; index < Names.size(); ++index)
            {
                if (name == Names[index])
                    return static_cast<int>(index);
            }
            return -1;
        }

        template <class Matrix>
        std::array<float, 16> copyMatrix(const Matrix& matrix)
        {
            std::array<float, 16> result {};
            std::transform(matrix.ptr(), matrix.ptr() + result.size(), result.begin(),
                [](auto value) { return static_cast<float>(value); });
            return result;
        }
    }

    NativeShadowHandoffRegistry::PublishedView*
    NativeShadowHandoffRegistry::findPublication(std::uint32_t traversalNumber)
    {
        PublishedView* selected = nullptr;
        for (PublishedView& view : mViews)
        {
            if (view.valid && view.traversalNumber == traversalNumber
                && (selected == nullptr || view.serial > selected->serial))
                selected = &view;
        }
        return selected;
    }

    void NativeShadowHandoffRegistry::beginPublication(std::uint32_t traversalNumber)
    {
        std::lock_guard lock(mMutex);
        // A traversal number can be shared by multiple cull visitors (notably
        // stereo views). Keep each sequential publication distinct, while the
        // subsequent value calls target the newest one for that traversal.
        PublishedView* destination = &*std::min_element(mViews.begin(), mViews.end(),
            [](const PublishedView& left, const PublishedView& right)
            {
                if (left.valid != right.valid)
                    return !left.valid;
                return left.serial < right.serial;
            });
        *destination = {};
        destination->traversalNumber = traversalNumber;
        destination->serial = mNextSerial++;
        if (mNextSerial == 0)
            mNextSerial = 1;
        destination->valid = true;
        ++mStats.publications;
    }

    bool NativeShadowHandoffRegistry::publishMatrix(std::uint32_t traversalNumber,
        std::uint8_t cascade, const std::array<float, 16>& matrix)
    {
        if (cascade >= 3 || !finiteMatrix(matrix))
            return false;
        std::lock_guard lock(mMutex);
        PublishedView* view = findPublication(traversalNumber);
        if (view == nullptr)
            return false;
        view->matrices[cascade] = matrix;
        view->matrixMask |= static_cast<std::uint8_t>(1U << cascade);
        ++mStats.matricesPublished;
        return true;
    }

    bool NativeShadowHandoffRegistry::publishCascade(std::uint32_t traversalNumber,
        const Renderer::NativeShadowCascadeRequest& request,
        const std::array<float, 16>& projection)
    {
        const Renderer::NativeFrameTextureRequest& texture = request.texture;
        if (texture.role != Renderer::NativeFrameTextureRole::ShadowCascade
            || texture.roleIndex >= 3 || texture.textureIdentity == 0
            || texture.sourceTextureUnit == 0 || texture.sourceTextureUnit >= 64
            || request.sourceWidth == 0 || request.sourceHeight == 0
            || !finiteMatrix(projection))
            return false;
        std::lock_guard lock(mMutex);
        PublishedView* view = findPublication(traversalNumber);
        if (view == nullptr)
            return false;
        const std::uint8_t bit = static_cast<std::uint8_t>(1U << texture.roleIndex);
        view->cascades[texture.roleIndex] = request;
        view->projections[texture.roleIndex] = projection;
        view->cascadeMask |= bit;
        ++mStats.cascadesPublished;
        return true;
    }

    bool NativeShadowHandoffRegistry::matchCascade(const std::array<float, 16>& projection,
        Renderer::NativeShadowCascadeRequest& request,
        const bool updateStatistics) const
    {
        if (!finiteMatrix(projection))
            return false;
        std::lock_guard lock(mMutex);
        const PublishedView* matchedView = nullptr;
        std::uint8_t matchedCascade = 0;
        bool ambiguous = false;
        for (const PublishedView& view : mViews)
        {
            if (!view.valid)
                continue;
            for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
            {
                if ((view.cascadeMask & (1U << cascade)) == 0
                    || !sameProjection(view.projections[cascade], projection))
                    continue;
                if (matchedView == nullptr || view.serial > matchedView->serial)
                {
                    matchedView = &view;
                    matchedCascade = cascade;
                    ambiguous = false;
                }
                else if (view.serial == matchedView->serial)
                    ambiguous = true;
            }
        }
        if (matchedView == nullptr || ambiguous)
        {
            if (updateStatistics)
                ++mStats.cascadeMatchMisses;
            return false;
        }
        request = matchedView->cascades[matchedCascade];
        if (updateStatistics)
            ++mStats.cascadeMatches;
        return true;
    }

    const NativeShadowHandoffRegistry::PublishedView*
    NativeShadowHandoffRegistry::selectWorldPublication(const ResolvedDraw& draw) const
    {
        const PublishedView* selected = nullptr;
        std::uint8_t selectedScore = 0;
        for (const PublishedView& view : mViews)
        {
            if (!view.valid)
                continue;
            std::uint8_t score = 0;
            for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
            {
                if ((view.cascadeMask & (1U << cascade)) != 0
                    && draw.shadowBindings[cascade].textureIdentity
                        == view.cascades[cascade].texture.textureIdentity)
                    ++score;
            }
            if (selected == nullptr || score > selectedScore
                || (score == selectedScore && view.serial > selected->serial))
            {
                selected = &view;
                selectedScore = score;
            }
        }
        return selectedScore == draw.shadowBindings.size() ? selected : nullptr;
    }

    bool NativeShadowHandoffRegistry::prepareWorldDraw(
        ResolvedDraw& draw, Renderer::NativeWorldFrameGraph& frameGraph)
    {
        if (draw.shadowBindingCount == 0)
            return true;
        if (draw.shadowBindingCount != draw.shadowBindings.size()
            || draw.shadowSamplerValueMask != 0x7U || draw.shadowTextureMask != 0x7U)
        {
            std::lock_guard lock(mMutex);
            ++mStats.worldDrawFailures;
            return false;
        }

        {
            std::lock_guard lock(mMutex);
            const PublishedView* view = selectWorldPublication(draw);
            if (view != nullptr)
            {
                for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
                {
                    const std::uint8_t bit = static_cast<std::uint8_t>(1U << cascade);
                    if ((draw.shadowMatrixValueMask & bit) == 0
                        && (view->matrixMask & bit) != 0)
                    {
                        draw.shadowBindings[cascade].matrix = view->matrices[cascade];
                        draw.shadowMatrixValueMask |= bit;
                        draw.shadowPublishedMatrixMask |= bit;
                        ++mStats.matricesApplied;
                    }
                }
            }
            if (draw.shadowMatrixValueMask != 0x7U)
            {
                ++mStats.worldDrawFailures;
                return false;
            }
        }

        for (std::uint8_t cascade = 0; cascade < 3; ++cascade)
        {
            const ResolvedShadowBinding& binding = draw.shadowBindings[cascade];
            if (!frameGraph.ensureShadowCascade({
                    Renderer::NativeFrameTextureRole::ShadowCascade,
                    binding.textureIdentity,
                    binding.sourceTextureUnit,
                    cascade,
                }))
            {
                std::lock_guard lock(mMutex);
                ++mStats.worldDrawFailures;
                return false;
            }
        }
        std::lock_guard lock(mMutex);
        ++mStats.worldDrawsPrepared;
        mStats.cascadeEnsures += 3;
        return true;
    }

    void NativeShadowHandoffRegistry::clear()
    {
        std::lock_guard lock(mMutex);
        mViews = {};
        mNextSerial = 1;
        mStats = {};
    }

    NativeShadowHandoffStats NativeShadowHandoffRegistry::stats() const
    {
        std::lock_guard lock(mMutex);
        return mStats;
    }

    NativeShadowHandoffRegistry& nativeShadowHandoffRegistry()
    {
        static NativeShadowHandoffRegistry registry;
        return registry;
    }

    void beginNativeShadowPublication(std::uint32_t traversalNumber)
    {
        nativeShadowHandoffRegistry().beginPublication(traversalNumber);
    }

    void publishNativeShadowUniform(
        std::uint32_t traversalNumber, const osg::Uniform& uniform)
    {
        const int cascade = shadowMatrixIndex(uniform.getName());
        if (cascade < 0)
            return;
        osg::Matrixf matrix;
        if (!uniform.get(matrix))
            return;
        nativeShadowHandoffRegistry().publishMatrix(traversalNumber,
            static_cast<std::uint8_t>(cascade), copyMatrix(matrix));
    }

    void publishNativeShadowCascade(std::uint32_t traversalNumber,
        std::uint32_t sourceTextureUnit, std::uint8_t cascade,
        const osg::Texture2D& texture, const osg::Matrixd& projection)
    {
        const int width = texture.getTextureWidth();
        const int height = texture.getTextureHeight();
        if (width <= 0 || height <= 0
            || width > std::numeric_limits<std::uint16_t>::max()
            || height > std::numeric_limits<std::uint16_t>::max())
            return;
        nativeShadowHandoffRegistry().publishCascade(traversalNumber, {
            {
                Renderer::NativeFrameTextureRole::ShadowCascade,
                static_cast<std::uint64_t>(reinterpret_cast<std::uintptr_t>(&texture)),
                sourceTextureUnit,
                cascade,
            },
            static_cast<std::uint16_t>(width),
            static_cast<std::uint16_t>(height),
        }, copyMatrix(projection));
    }
}
