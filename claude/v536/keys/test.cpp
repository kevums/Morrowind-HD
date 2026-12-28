// The port's key reader (namespace-renamed) against the new one on random and real tracks. Built by test.py.
#include <cstdio>
#include <cstring>
#include <memory>
#include <random>
#include <sstream>
#include <string>
#include <components/nif/exception.hpp>
#include <components/nif/niffile.hpp>
#include <components/nif/nifstream.hpp>
#include "old_nifkey.hpp"
#undef OPENMW_COMPONENTS_NIF_NIFKEY_HPP
#include "new_nifkey.hpp"

namespace Nif
{
    std::atomic_bool Reader::sLoadUnsupportedFiles = false;
    std::atomic_bool Reader::sWriteNifDebugLog = false;
    Reader::Reader(NIFFile& file, const ToUTF8::StatelessUtf8Encoder* encoder)
        : mVersion(file.mVersion), mUserVersion(file.mUserVersion), mBethVersion(file.mBethVersion), mFilename(file.mPath)
        , mHash(file.mHash), mRecords(file.mRecords), mRoots(file.mRoots), mUseSkinning(file.mUseSkinning), mEncoder(encoder) {}
    std::string Reader::getString(std::uint32_t) const { return "s"; }
}

static unsigned long tracks, keys, thrown;

template <class Old, class New>
static void compare(const std::string& bytes, unsigned version, bool morph, const char* what)
{
    Nif::NIFFile file(VFS::Path::NormalizedView("x.kf"));
    Nif::Reader reader(file, nullptr);
    file.mVersion = version;
    Old a; New b;
    a.mLegacyWeight = b.mLegacyWeight = 0;
    long at[2];
    std::string error[2];
    for (int i = 0; i < 2; ++i)
    {
        auto raw = std::make_unique<std::istringstream>(bytes);
        std::istream* view = raw.get();
        Nif::NIFStream stream(reader, std::move(raw), nullptr);
        try { i ? b.read(&stream, morph) : a.read(&stream, morph); at[i] = long(view->tellg()); }
        catch (const std::exception& e) { error[i] = "x"; at[i] = -2; ++thrown; }
    }
    bool same = at[0] == at[1] && error[0] == error[1] && a.mInterpolationType == b.mInterpolationType;
    if (error[0].empty() && same)
    {
        same = a.mKeys.size() == b.mKeys.size() && a.mTangents.size() == b.mTangents.size() && a.mKeys.capacity() == b.mKeys.capacity()
            && a.mTangents.capacity() == b.mTangents.capacity() && a.mFrameName == b.mFrameName
            && std::memcmp(&a.mLegacyWeight, &b.mLegacyWeight, 4) == 0;
        // bool keys have padding; they take the old way and are compared by value
        for (std::size_t i = 0; same && i < a.mKeys.size(); ++i)
            if constexpr (std::is_same_v<typename Old::ValueType, bool>)
                same = std::memcmp(&a.mKeys[i].first, &b.mKeys[i].first, 4) == 0 && a.mKeys[i].second.mValue == b.mKeys[i].second.mValue;
            else
                same = std::memcmp(&a.mKeys[i], &b.mKeys[i], sizeof a.mKeys[i]) == 0;
        if constexpr (!std::is_same_v<typename Old::ValueType, bool>)
            same = same && (a.mTangents.empty() || std::memcmp(a.mTangents.data(), b.mTangents.data(), a.mTangents.size() * sizeof a.mTangents[0]) == 0);
        keys += a.mKeys.size();
    }
    ++tracks;
    if (!same)
    {
        std::printf("DIFFERENT %s: %zu bytes, end %ld / %ld, keys %zu / %zu, tangents %zu / %zu\n", what, bytes.size(), at[0], at[1],
            a.mKeys.size(), b.mKeys.size(), a.mTangents.size(), b.mTangents.size());
        std::exit(1);
    }
}

int main(int argc, char** argv)
{
    std::mt19937 rnd(std::atoi(argv[1]));
    auto below = [&](unsigned n) { return unsigned(rnd() % n); };
    for (int round = 0; round < 60000; ++round)
    {
        const int kind = below(5);
        const unsigned type = below(12) ? 1 + below(3) : below(8);          // linear, quadratic, tension; now and then others
        const unsigned count = below(9) ? below(90) : below(3) ? below(1500) : 0;
        static const unsigned width[] = { 1, 3, 4, 4, 1 };
        const unsigned floats = width[kind];
        const unsigned version = below(6) ? 0x04000002 : below(2) ? 0x0A010000 : 0x14000005;
        const bool morph = kind == 0 && below(3) == 0;
        std::string bytes;
        auto put = [&](std::uint32_t v) { bytes.append(reinterpret_cast<char*>(&v), 4); };
        // numbers as in files, and any bits at all (no signalling NaN: those are quieted by the old way's double)
        auto number = [&] { std::uint32_t v; float f = float(int(rnd() % 200001) - 100000) / 977.f; std::memcpy(&v, &f, 4);
            if (below(20) == 0) { v = rnd(); if ((v & 0x7f800000) == 0x7f800000) v |= 0x00400000; } put(v); };
        put(count);
        put(type);
        const unsigned each = type == 2 && kind != 3 ? 1 + 3 * floats : type == 3 ? 4 + floats : 1 + floats;
        for (unsigned i = 0; i < count * each; ++i) number();
        for (unsigned i = below(6); i > 0; --i) put(rnd());                // what follows the track
        if (below(8) == 0) bytes.resize(below(unsigned(bytes.size()) + 1)); // a file that ends too early
        switch (kind)
        {
            case 0: compare<NifOld::FloatKeyMap, Nif::FloatKeyMap>(bytes, version, morph, "float"); break;
            case 1: compare<NifOld::Vector3KeyMap, Nif::Vector3KeyMap>(bytes, version, morph, "vector 3"); break;
            case 2: compare<NifOld::Vector4KeyMap, Nif::Vector4KeyMap>(bytes, version, morph, "vector 4"); break;
            case 3: compare<NifOld::QuaternionKeyMap, Nif::QuaternionKeyMap>(bytes, version, morph, "quaternion"); break;
            default: compare<NifOld::BoolKeyMap, Nif::BoolKeyMap>(bytes, version, morph, "bool"); break;
        }
    }
    std::printf("seed %s: %lu tracks, %lu keys equal, %lu broken files refused alike\n", argv[1], tracks, keys, thrown / 2);
}
