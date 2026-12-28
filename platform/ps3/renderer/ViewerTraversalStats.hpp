#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

#include <osg/Camera>
#include <osg/Stats>

namespace OpenMWPS3::Renderer
{
    // Bounded observer of OSG's existing CPU traversal statistics. It never
    // changes the threading model or enables scene/GPU statistics. Collection
    // is supported only on the existing single-threaded viewer: adding camera
    // intervals across concurrent threads would not form a wall-time partition.
    class ViewerTraversalStats
    {
    public:
        static constexpr unsigned Capacity = 8;
        struct CameraSample
        {
            osg::ref_ptr<osg::Camera> camera;
            osg::ref_ptr<osg::Stats> stats;
            bool previouslyCollecting = false;
            bool valid = false;
            std::array<double, 6> seconds {};
        };

        template<class Viewer>
        void begin(Viewer& viewer, unsigned frame, bool enabled)
        {
            if (!enabled) return;
            mRequested = true;
            const auto started = now();
            mFrame = frame;
            mThreadingModel = static_cast<unsigned>(viewer.getThreadingModel());
            mSingleThreaded = viewer.getThreadingModel() == Viewer::SingleThreaded;
            std::vector<osg::Camera*> cameras;
            viewer.getCameras(cameras);
            mCameraCount = static_cast<unsigned>(cameras.size());
            mOverflow = cameras.size() > Capacity;
            mValid = mSingleThreaded && !mOverflow && !cameras.empty();
            if (mValid)
            {
                for (unsigned i = 0; i < mCameraCount; ++i)
                {
                    auto& sample = mSamples[i];
                    sample.camera = cameras[i];
                    sample.stats = cameras[i] ? cameras[i]->getStats() : nullptr;
                    if (!sample.stats) mValid = false;
                    for (unsigned j = 0; j < i; ++j)
                        if (sample.stats == mSamples[j].stats) mValid = false;
                }
                // Validate the whole set before touching any collection flag.
                if (mValid)
                {
                    for (unsigned i = 0; i < mCameraCount; ++i)
                    {
                        auto& sample = mSamples[i];
                        sample.previouslyCollecting = sample.stats->collectStats("rendering");
                        sample.stats->collectStats("rendering", true);
                        ++mEnabledCount;
                    }
                }
            }
            mSetupUs = now() - started;
        }

        void finish(unsigned endFrame)
        {
            if (!mRequested || mFinished) return;
            const auto started = now();
            mFinished = true;
            mValid = mValid && mFrame == endFrame;
            constexpr std::array<const char*, 6> Keys {
                "Cull traversal begin time", "Cull traversal end time", "Cull traversal time taken",
                "Draw traversal begin time", "Draw traversal end time", "Draw traversal time taken"
            };
            for (unsigned i = 0; i < mEnabledCount; ++i)
            {
                auto& sample = mSamples[i];
                sample.valid = sample.camera->getStats() == sample.stats;
                for (unsigned k = 0; k < Keys.size(); ++k)
                    sample.valid = sample.stats->getAttribute(mFrame, Keys[k], sample.seconds[k])
                        && std::isfinite(sample.seconds[k]) && sample.valid;
                for (unsigned k : { 0U, 3U })
                    sample.valid = sample.valid && sample.seconds[k] >= 0
                        && sample.seconds[k + 1] >= sample.seconds[k] && sample.seconds[k + 2] >= 0
                        && std::fabs(sample.seconds[k + 1] - sample.seconds[k] - sample.seconds[k + 2]) <= 0.000002;
                // One camera's draw must follow its cull on this supported path.
                sample.valid = sample.valid && sample.seconds[3] >= sample.seconds[1];
                mValid = mValid && sample.valid;
            }
            restore();
            mReadRestoreUs = now() - started;
        }

        void report(unsigned sample, unsigned frame, unsigned endFrame) const
        {
            if (!mRequested) return;
            std::printf("OPENMW_PS3_WP1351_VIEWER_STATS schema=1 sample=%u frame=%u end_frame=%u "
                "valid=%u cameras=%u capacity=%u overflow=%u single_threaded=%u threading_model=%u "
                "setup_us=%lld read_restore_us=%lld flags_restored=%u\n", sample, frame, endFrame,
                valid() && frame == mFrame && endFrame == mFrame ? 1U : 0U, mCameraCount, Capacity,
                mOverflow ? 1U : 0U, mSingleThreaded ? 1U : 0U, mThreadingModel,
                static_cast<long long>(mSetupUs), static_cast<long long>(mReadRestoreUs), mRestored ? 1U : 0U);
            for (unsigned i = 0; i < mCameraCount && i < Capacity; ++i)
            {
                const auto& camera = mSamples[i];
                std::printf("OPENMW_PS3_WP1351_CAMERA_STATS schema=1 sample=%u frame=%u camera=%u "
                    "valid=%u collected_before=%u cull_begin_us=%.3f cull_end_us=%.3f cull_us=%.3f "
                    "draw_begin_us=%.3f draw_end_us=%.3f draw_us=%.3f\n", sample, frame, i,
                    camera.valid ? 1U : 0U, camera.previouslyCollecting ? 1U : 0U,
                    camera.seconds[0] * 1e6, camera.seconds[1] * 1e6, camera.seconds[2] * 1e6,
                    camera.seconds[3] * 1e6, camera.seconds[4] * 1e6, camera.seconds[5] * 1e6);
            }
        }

        ~ViewerTraversalStats() { restore(); }
        ViewerTraversalStats() = default;
        ViewerTraversalStats(const ViewerTraversalStats&) = delete;
        ViewerTraversalStats& operator=(const ViewerTraversalStats&) = delete;
        bool valid() const { return mRequested && mFinished && mValid && mRestored; }
        unsigned cameraCount() const { return mCameraCount; }
        const CameraSample& camera(unsigned index) const { return mSamples.at(index); }

        bool traversalTotals(double& cullSeconds, double& drawSeconds) const
        {
            if (!valid()) return false;
            std::array<std::array<double, 2>, Capacity * 2> intervals {};
            auto end = intervals.begin();
            cullSeconds = drawSeconds = 0;
            for (unsigned i = 0; i < mCameraCount; ++i)
            {
                const auto& time = mSamples[i].seconds;
                *end++ = {time[0], time[1]};
                *end++ = {time[3], time[4]};
                cullSeconds += time[2];
                drawSeconds += time[5];
            }
            std::sort(intervals.begin(), end);
            return std::adjacent_find(intervals.begin(), end, [](const auto& first, const auto& next) {
                return first[1] > next[0];
            }) == end;
        }

    private:
        static std::int64_t now()
        {
            return std::chrono::duration_cast<std::chrono::microseconds>(
                std::chrono::steady_clock::now().time_since_epoch()).count();
        }

        void restore()
        {
            if (mRestored) return;
            for (unsigned i = 0; i < mEnabledCount; ++i)
                mSamples[i].stats->collectStats("rendering", mSamples[i].previouslyCollecting);
            mRestored = true;
        }

        std::array<CameraSample, Capacity> mSamples {};
        unsigned mFrame = 0, mCameraCount = 0, mEnabledCount = 0, mThreadingModel = 0;
        bool mRequested = false, mFinished = false, mValid = false;
        bool mSingleThreaded = false, mOverflow = false, mRestored = false;
        std::int64_t mSetupUs = 0, mReadRestoreUs = 0;
    };
}
