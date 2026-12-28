"""The key reader's edits. A track of 500 keys was 1,000 to 4,000 reads of 4 to 16 bytes; now it is one."""


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:90])
    return text.replace(old, new)


def nifkey(text):
    """components/nif/nifkey.hpp, the port's version (compact keys, tangents apart)."""
    text = once(text, '''#if defined(__PSL1GHT__)
        using TangentType = std::pair<T, T>;
        std::vector<TangentType> mTangents;
#endif
''', '''#if defined(__PSL1GHT__)
        using TangentType = std::pair<T, T>;
        std::vector<TangentType> mTangents;

        // Floats of one value; 0: the value is not made of floats and is read as before.
        static constexpr std::size_t sPs3Floats = std::is_same_v<T, float> ? 1
            : std::is_same_v<T, osg::Vec3f>                               ? 3
            : std::is_same_v<T, osg::Vec4f> || std::is_same_v<T, osg::Quat> ? 4
                                                                            : 0;

        // Time and value lie in the file as they do in memory, so a whole track is one read. A quaternion's w comes first
        // in the file and last in memory.
        void ps3ReadTrack(NIFStream& nif, std::uint32_t count)
        {
            static_assert(sizeof(typename MapType::value_type) == (1 + sPs3Floats) * sizeof(float));
            mKeys.clear();
            mKeys.resize(count);
            nif.read(reinterpret_cast<float*>(mKeys.data()), std::size_t{ count } * (1 + sPs3Floats));
            if constexpr (std::is_same_v<T, osg::Quat>)
            {
                for (auto& key : mKeys)
                {
                    Ps3CompactQuat& value = key.second.mValue;
                    const float w = value.mX;
                    value.mX = value.mY;
                    value.mY = value.mZ;
                    value.mZ = value.mW;
                    value.mW = w;
                }
            }
        }

        // Time, value, incoming and outgoing tangent: some keys at a time, for the tangents are kept apart.
        void ps3ReadTangentTrack(NIFStream& nif, std::uint32_t count)
        {
            constexpr std::size_t width = 1 + 3 * sPs3Floats;
            constexpr std::size_t atOnce = 32;
            static_assert(sizeof(T) == sPs3Floats * sizeof(float));
            float raw[width * atOnce];
            mKeys.resize(count);
            mTangents.resize(count);
            for (std::size_t first = 0; first < count; first += atOnce)
            {
                const std::size_t some = std::min<std::size_t>(atOnce, count - first);
                nif.read(raw, some * width);
                for (std::size_t i = 0; i < some; ++i)
                {
                    const float* from = raw + i * width;
                    auto& key = mKeys[first + i];
                    key.first = *from++;
                    for (T* to : { &key.second.mValue, &mTangents[first + i].first, &mTangents[first + i].second })
                    {
                        std::copy_n(from, sPs3Floats, reinterpret_cast<float*>(to));
                        from += sPs3Floats;
                    }
                }
            }
        }
#endif
''')
    text = once(text, '''                nif->readVectorOfRecords(count, readValuePair, mKeys);
''', '''#if defined(__PSL1GHT__)
                if constexpr (sPs3Floats != 0)
                    ps3ReadTrack(*nif, count);
                else
#endif
                    nif->readVectorOfRecords(count, readValuePair, mKeys);
''')
    a = text.index('''                if constexpr (!std::is_same_v<T, osg::Quat>)
                    mTangents.reserve(count);
                for (std::uint32_t i = 0; i < count; ++i)
''')
    b = text.index('#else', a)
    old = text[a:b]
    assert old.count('mKeys.emplace_back(std::move(value));') == 1 and old.rstrip().endswith('}')
    text = text[:a] + '''                if constexpr (std::is_same_v<T, osg::Quat>)
                    ps3ReadTrack(*nif, count);
                else if constexpr (sPs3Floats != 0)
                    ps3ReadTangentTrack(*nif, count);
                else
                {
''' + ''.join('    ' + line + '\n' if line.strip() else '\n' for line in old.rstrip().split('\n')) + '''                }
''' + text[b:]
    return once(text, '#include <utility>\n#include <vector>\n', '#include <algorithm>\n#include <cstddef>\n#include <type_traits>\n#include <utility>\n#include <vector>\n')


def niffile(text):
    """components/nif/niffile.cpp of claude's v412 unit: files over 256 KB are read a second time for a checksum that only
    meshes need (navmesh cache, bulletnifloader.cpp and nifloader.cpp). Key-frame files go through loadKf, which does not."""
    return once(text, '''            ? ps3Prebuffer.mHash
            : Files::getHash(mFilename, *stream);
''', '''            ? ps3Prebuffer.mHash
            : mFilename.ends_with(".kf") ? std::array<std::uint64_t, 2>{ 0, 0 }
                                         : Files::getHash(mFilename, *stream);
''')
