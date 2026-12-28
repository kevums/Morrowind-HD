#pragma once
// Claude 2026-12-22 (v5.36): where a rower's oar blades meet the water.
//
// The boat mod works this out in Lua every frame, on the main thread for the player's own oars: 28 animation tracks
// are sampled, 14 bones are chained and up to 28 blade corners are turned into the world. This is the same work,
// sum for sum, on the same key values, so the results are the same numbers. Names and order follow oar-motion.lua
// (sample, blend, blades, contact) and rowing-kf.lua (sample).
#include <cmath>
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string_view>
#include <utility>
#include <vector>

// Lua evaluates each product and sum on its own, so none may be fused here.
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize("O2", "no-fast-math", "fp-contract=off")
#endif
namespace ClaudeOar
{
    constexpr int MaxBones = 24, MaxGrids = 4;

    // Place and turn of a bone: x y z, then w x y z.
    struct Bone
    {
        double v[7];
    };
    struct Pose
    {
        Bone bone[MaxBones];
    };
    struct Spot
    {
        double x, y, z;
    };

    class Rig
    {
    public:
        // The two tracks of a bone as the file stores them: 8 bytes, then for every key its time and 4 or 3 values.
        // parent: 0 for the root of the chain, else an earlier bone, counted from 1.
        struct Source
        {
            std::string_view turn, place;
            int keys;
            int parent;
        };
        // root and hands count from 1.
        Rig(const std::vector<Source>& bones, int root, int left, int right, std::vector<Spot> leftBlade,
            std::vector<Spot> rightBlade)
            : mRoot(root)
            , mHand { left, right }
            , mBlade { std::move(leftBlade), std::move(rightBlade) }
        {
            const int count = static_cast<int>(bones.size());
            require(count >= 1 && count <= MaxBones && root >= 1 && root <= count);
            require(left >= 1 && left <= count && right >= 1 && right <= count);
            for (int i = 0; i < count; ++i)
            {
                const Source& bone = bones[std::size_t(i)];
                require(bone.parent >= 0 && bone.parent <= i && bone.keys >= 1 && bone.keys <= 4096);
                Track track;
                track.parent = bone.parent;
                track.grid = grid(bone.turn, bone.keys, 5);
                // The scripts look the time up once for both tracks.
                require(track.grid == grid(bone.place, bone.keys, 4));
                track.turn = values(bone.turn, bone.keys, 4, track.turnStep);
                track.place = values(bone.place, bone.keys, 3, track.placeStep);
                mTracks.push_back(track);
            }
            mValues.shrink_to_fit();
        }
        std::size_t bytes() const
        {
            std::size_t n = mValues.capacity() * sizeof(float);
            for (const std::vector<float>& times : mGrids)
                n += times.capacity() * sizeof(float);
            return n;
        }

        void sample(double time, Pose& pose) const
        {
            At at[MaxGrids];
            for (std::size_t g = 0; g < mGrids.size(); ++g)
                at[g] = find(mGrids[g], time);
            for (std::size_t i = 0; i < mTracks.size(); ++i)
            {
                const Track& track = mTracks[i];
                key(track.place, track.placeStep, 3, at[track.grid], pose.bone[i].v);
                key(track.turn, track.turnStep, 4, at[track.grid], pose.bone[i].v + 3);
            }
            pose.bone[mRoot - 1].v[0] = 0;
            pose.bone[mRoot - 1].v[1] = 0;
        }
        // out may be b.
        void blend(const Pose& a, const Pose& b, double t, Pose& out) const
        {
            for (std::size_t i = 0; i < mTracks.size(); ++i)
                out.bone[i] = mix(a.bone[i], b.bone[i], t);
        }
        // For each hand: world(corner in the rower's space) gives the place of a blade's corner in the world, and
        // wet(side, x, y) gets the middle of the part of the blade at or below level, if there is one.
        template <class World, class Wet>
        void contacts(const Pose& pose, double level, const World& world, const Wet& wet) const
        {
            Bone chain[MaxBones];
            for (std::size_t i = 0; i < mTracks.size(); ++i)
            {
                const int parent = mTracks[i].parent;
                chain[i] = parent == 0 ? pose.bone[i] : compose(chain[parent - 1], pose.bone[i]);
            }
            std::vector<Spot> spots;
            for (int side = 0; side < 2; ++side)
            {
                const Bone& hand = chain[mHand[side] - 1];
                spots.clear();
                for (const Spot& corner : mBlade[side])
                {
                    const Spot v = rotate(hand, corner);
                    spots.push_back(world(Spot { v.x + hand.v[0], v.y + hand.v[1], v.z + hand.v[2] }));
                }
                double x = 0, y = 0;
                int n = 0;
                for (std::size_t i = 0; i < spots.size(); ++i)
                {
                    const Spot& p = spots[i];
                    if (p.z <= level)
                    {
                        x = x + p.x;
                        y = y + p.y;
                        ++n;
                    }
                    for (std::size_t j = i + 1; j < spots.size(); ++j)
                    {
                        const Spot& q = spots[j];
                        if ((p.z < level && q.z > level) || (q.z < level && p.z > level))
                        {
                            const double t = (level - p.z) / (q.z - p.z);
                            x = x + p.x + (q.x - p.x) * t;
                            y = y + p.y + (q.y - p.y) * t;
                            ++n;
                        }
                    }
                }
                if (n != 0)
                    wet(side, x / n, y / n);
            }
        }

    private:
        // A track that never changes keeps one key: its step is 0. The sums below stay the same.
        struct Track
        {
            std::size_t turn = 0, place = 0;
            int turnStep = 0, placeStep = 0;
            int grid = 0, parent = 0;
        };
        struct At
        {
            std::size_t low;      // the last key at or before the time, from 0
            std::size_t next;     // the one after it; the same at the end of the track
            double x, y;
        };

        static void require(bool good)
        {
            if (!good)
                throw std::runtime_error("oar tracks");
        }
        // math.max and math.min with the constant first, as the scripts write them.
        static double larger(double constant, double value) { return value > constant ? value : constant; }
        static double smaller(double constant, double value) { return value < constant ? value : constant; }

        // Little endian; the scripts' decoder has no negative zero.
        static float number(std::string_view raw, std::size_t at)
        {
            std::uint32_t bits = 0;
            for (int i = 3; i >= 0; --i)
                bits = bits << 8 | static_cast<unsigned char>(raw[at + std::size_t(i)]);
            require((bits >> 23 & 255) != 255);
            if (bits == 0x80000000u)
                bits = 0;
            float value;
            static_assert(sizeof(value) == sizeof(bits));
            std::memcpy(&value, &bits, sizeof(value));
            return value;
        }
        int grid(std::string_view raw, int keys, int stride)
        {
            require(raw.size() == 8 + std::size_t(keys) * std::size_t(stride) * 4);
            std::vector<float> times;
            times.reserve(std::size_t(keys));
            for (int i = 0; i < keys; ++i)
                times.push_back(number(raw, 8 + std::size_t(i) * std::size_t(stride) * 4));
            for (std::size_t g = 0; g < mGrids.size(); ++g)
                if (mGrids[g] == times)
                    return static_cast<int>(g);
            require(mGrids.size() < MaxGrids);
            mGrids.push_back(std::move(times));
            return static_cast<int>(mGrids.size()) - 1;
        }
        std::size_t values(std::string_view raw, int keys, int count, int& step)
        {
            const std::size_t begin = mValues.size();
            for (int i = 0; i < keys; ++i)
                for (int j = 1; j <= count; ++j)
                    mValues.push_back(number(raw, 8 + (std::size_t(i) * std::size_t(count + 1) + std::size_t(j)) * 4));
            step = 0;
            for (std::size_t i = begin + std::size_t(count); i < mValues.size() && step == 0; ++i)
                if (mValues[i] != mValues[i - std::size_t(count)])
                    step = count;
            if (step == 0)
                mValues.resize(begin + std::size_t(count));
            return begin;
        }
        static At find(const std::vector<float>& times, double time)
        {
            std::size_t low = 0, high = times.size() - 1;
            while (low < high)
            {
                const std::size_t middle = (low + high + 1) / 2;
                if (double(times[middle]) <= time)
                    low = middle;
                else
                    high = middle - 1;
            }
            const std::size_t next = low + 1 < times.size() ? low + 1 : low;
            const double first = times[low], second = times[next];
            const double t = low == next ? 0 : larger(0, smaller(1, (time - first) / (second - first)));
            return { low, next, 1 - t, t };
        }
        void key(std::size_t begin, int step, int count, const At& at, double* out) const
        {
            const float* const a = mValues.data() + begin + at.low * std::size_t(step);
            const float* const b = mValues.data() + begin + at.next * std::size_t(step);
            double x = at.x, y = at.y, sign = 1;
            if (count == 4)
            {
                double dot = 0;
                for (int j = 0; j < 4; ++j)
                    dot = dot + double(a[j]) * double(b[j]);
                if (dot < 0)
                {
                    dot = -dot;
                    sign = -1;
                }
                if (dot < .9995)
                {
                    const double t = at.y;
                    const double angle = std::acos(larger(-1, smaller(1, dot)));
                    const double s = std::sin(angle);
                    x = std::sin((1 - t) * angle) / s;
                    y = std::sin(t * angle) / s;
                }
            }
            double length = 0;
            for (int j = 0; j < count; ++j)
            {
                const double r = double(a[j]) * x + double(b[j]) * sign * y;
                out[j] = r;
                length = length + r * r;
            }
            if (count == 4)
            {
                length = std::sqrt(length);
                for (int j = 0; j < 4; ++j)
                    out[j] = out[j] / length;
            }
        }
        static Bone mix(const Bone& a, const Bone& b, double t)
        {
            Bone r;
            for (int i = 0; i < 3; ++i)
                r.v[i] = a.v[i] + (b.v[i] - a.v[i]) * t;
            double dot = 0;
            for (int i = 3; i < 7; ++i)
                dot = dot + a.v[i] * b.v[i];
            const double sign = dot < 0 ? -1 : 1;
            dot = std::fabs(dot);
            double x = 1 - t, y = t;
            if (dot < .9995)
            {
                const double angle = std::acos(larger(-1, smaller(1, dot)));
                const double s = std::sin(angle);
                x = std::sin((1 - t) * angle) / s;
                y = std::sin(t * angle) / s;
            }
            double length = 0;
            for (int i = 3; i < 7; ++i)
            {
                r.v[i] = a.v[i] * x + b.v[i] * sign * y;
                length = length + r.v[i] * r.v[i];
            }
            length = std::sqrt(length);
            for (int i = 3; i < 7; ++i)
                r.v[i] = r.v[i] / length;
            return r;
        }
        static Spot rotate(const Bone& q, const Spot& p)
        {
            const double w = q.v[3], x = q.v[4], y = q.v[5], z = q.v[6];
            const double a = 2 * (y * p.z - z * p.y), b = 2 * (z * p.x - x * p.z), c = 2 * (x * p.y - y * p.x);
            return { p.x + w * a + y * c - z * b, p.y + w * b + z * a - x * c, p.z + w * c + x * b - y * a };
        }
        static Bone compose(const Bone& a, const Bone& b)
        {
            const Spot p = rotate(a, Spot { b.v[0], b.v[1], b.v[2] });
            const double w = a.v[3], x = a.v[4], y = a.v[5], z = a.v[6];
            const double v = b.v[3], h = b.v[4], j = b.v[5], k = b.v[6];
            return { { a.v[0] + p.x, a.v[1] + p.y, a.v[2] + p.z, w * v - x * h - y * j - z * k,
                w * h + x * v + y * k - z * j, w * j - x * k + y * v + z * h, w * k + x * j - y * h + z * v } };
        }

        std::vector<Track> mTracks;
        std::vector<std::vector<float>> mGrids;
        std::vector<float> mValues;
        int mRoot;
        int mHand[2];
        std::vector<Spot> mBlade[2];
    };

    // The pose of one rower at the last step, and the one a change of stroke blends from. A pose may come from
    // one rig and be blended on another of the same stroke: they have the same bones.
    class Motion
    {
    public:
        // keep: the last pose is where a blend starts. weight: how far that blend is, or null when there is none.
        const Pose& step(const Rig& rig, double time, bool keep, const double* weight)
        {
            if (keep)
                mFrom = mPose;
            rig.sample(time, mPose);
            if (weight)
                rig.blend(mFrom, mPose, *weight, mPose);
            return mPose;
        }

    private:
        Pose mPose {};
        Pose mFrom {};
    };
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
