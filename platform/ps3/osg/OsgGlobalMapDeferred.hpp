#pragma once

#include "OsgGlobalMapPublication.hpp"
#include "OsgLocalMapPublicationState.hpp"
#include <osg/observer_ptr>
#include <map>
#include <utility>

namespace OpenMWPS3::OSG
{
    class GlobalMapDeferred
    {
    public:
        enum class Result { Updated, Queued, Invalid, FailedSource };
        struct Drain
        {
            unsigned published = 0, expired = 0, stale = 0, failed = 0, invalid = 0;
            bool changed() const { return published || expired || stale || failed || invalid; }
        };

        GlobalMapDeferred(osg::Texture2D& texture, osg::Image& image, osg::Image* mask, int cellSize)
            : mTexture(&texture), mImage(&image), mMask(mask), mHasMask(mask != nullptr),
              mCellSize(cellSize), mWidth(image.s()), mHeight(image.t()) {}
        using Publisher = bool (*)(void*, int, int, int, int, const osg::Texture2D*, bool,
            float, float, float, float);
        GlobalMapDeferred(int width, int height, int cellSize, void* context, Publisher publisher)
            : mHasMask(false), mCellSize(cellSize), mWidth(width), mHeight(height),
              mContext(context), mPublisher(publisher) {}

        std::size_t pending() const { return mPending.size(); }
        void cancel() { mPending.clear(); }
        bool matches(osg::Texture2D& texture, osg::Image& image, osg::Image* mask, int cellSize) const
        {
            osg::ref_ptr<osg::Texture2D> previousTexture;
            osg::ref_ptr<osg::Image> previousImage, previousMask;
            return destination(previousTexture, previousImage, previousMask)
                && previousTexture.get() == &texture && previousImage.get() == &image
                && previousMask.get() == mask && mCellSize == cellSize;
        }

        Result request(int x, int top, int width, int height, osg::Texture2D* source,
            bool clear, float left = 0.f, float sourceTop = 0.f, float right = 1.f, float bottom = 1.f)
        {
            osg::ref_ptr<osg::Texture2D> texture;
            osg::ref_ptr<osg::Image> image, mask;
            if (!destination(texture, image, mask)) { cancel(); return Result::Invalid; }
            if (clear) cancel();
            const auto key = std::make_pair(x, top);
            const auto* state = source ? localMapPublicationState(*source) : nullptr;
            if (state && state->status() == LocalMapPublicationState::Status::Failed)
            { mPending.erase(key); return Result::FailedSource; }
            if (state && state->status() == LocalMapPublicationState::Status::Pending)
            {
                // Only native exploration cells may defer. Their unique grid
                // coordinates bound the queue by the destination's cell count.
                // Weak source references do not keep unloaded cells resident.
                Detail::RgbaCopyLayout layout;
                if (clear || (!mPublisher && (image->getPixelFormat() != GL_RGBA || !Detail::mapByteLayout(*image, 4, layout)))
                    || mCellSize <= 0 || width != mCellSize || height != mCellSize
                    || x < 0 || top < 0 || x % mCellSize || top % mCellSize
                    || x >= mWidth || top >= mHeight
                    || width > mWidth - x || height > mHeight - top
                    || left != 0.f || sourceTop != 0.f || right != 1.f || bottom != 1.f)
                    return Result::Invalid;
                mPending.insert_or_assign(key, Entry { source, state });
                return Result::Queued;
            }
            if (!publish(texture, image, mask, x, top, width, height, source, clear,
                left, sourceTop, right, bottom)) return Result::Invalid;
            mPending.erase(key);
            return Result::Updated;
        }

        Drain process()
        {
            Drain result;
            if (mPending.empty()) return result;
            osg::ref_ptr<osg::Texture2D> texture;
            osg::ref_ptr<osg::Image> image, mask;
            if (!destination(texture, image, mask))
            { result.expired = static_cast<unsigned>(mPending.size()); cancel(); return result; }
            for (auto it = mPending.begin(); it != mPending.end();)
            {
                osg::ref_ptr<osg::Texture2D> source;
                if (!it->second.source.lock(source)) ++result.expired;
                else if (localMapPublicationState(*source) != it->second.state.get()) ++result.stale;
                else if (it->second.state->status() == LocalMapPublicationState::Status::Pending)
                { ++it; continue; }
                else if (it->second.state->status() == LocalMapPublicationState::Status::Failed) ++result.failed;
                else if (publish(texture, image, mask, it->first.first, it->first.second,
                    mCellSize, mCellSize, source, false, 0.f, 0.f, 1.f, 1.f)) ++result.published;
                else ++result.invalid;
                it = mPending.erase(it);
            }
            return result;
        }

    private:
        struct Entry
        {
            osg::observer_ptr<osg::Texture2D> source;
            osg::ref_ptr<const LocalMapPublicationState> state;
        };
        bool publish(osg::Texture2D* texture, osg::Image* image, osg::Image* mask,
            int x, int top, int w, int h, const osg::Texture2D* source, bool clear,
            float l, float t, float r, float b)
        {
            if (mPublisher) return mPublisher(mContext, x, top, w, h, source, clear, l, t, r, b);
            return publishGlobalMapImage(*texture, *image, x, top, w, h, source, mask, clear, l, t, r, b)
                == GlobalMapPublication::Updated;
        }
        bool destination(osg::ref_ptr<osg::Texture2D>& texture, osg::ref_ptr<osg::Image>& image,
            osg::ref_ptr<osg::Image>& mask) const
        {
            return mPublisher || (mTexture.lock(texture) && mImage.lock(image) && (!mHasMask || mMask.lock(mask))
                && texture->getImage() == image.get() && image->s() == mWidth && image->t() == mHeight);
        }
        osg::observer_ptr<osg::Texture2D> mTexture;
        osg::observer_ptr<osg::Image> mImage, mMask;
        bool mHasMask;
        int mCellSize, mWidth, mHeight;
        void* mContext = nullptr;
        Publisher mPublisher = nullptr;
        std::map<std::pair<int, int>, Entry> mPending;
    };
}
