#include <Animation.hpp>
#include <NifFile.hpp>

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace
{
    enum class ValueKind : std::uint32_t
    {
        Float = 1,
        Vector3 = 2,
        Quaternion = 3,
    };

    struct Track
    {
        ValueKind kind {};
        nifly::NiKeyType interpolation = nifly::NO_INTERP;
        std::size_t keyCount = 0;
        std::size_t compactBytes = 0;
        bool allValuesIdentical = false;
        std::vector<std::uint32_t> timeSignature;
        std::vector<std::uint32_t> valueWords;
        std::vector<std::uint32_t> trackSignature;
    };

    struct Aggregate
    {
        std::size_t tracks = 0;
        std::size_t keys = 0;
        std::size_t compactBytes = 0;
    };

    std::uint32_t floatBits(float value)
    {
        std::uint32_t result = 0;
        static_assert(sizeof(result) == sizeof(value));
        std::memcpy(&result, &value, sizeof(result));
        return result;
    }

    void appendValue(std::vector<std::uint32_t>& output, float value)
    {
        output.push_back(floatBits(value));
    }

    void appendValue(std::vector<std::uint32_t>& output, const nifly::Vector3& value)
    {
        appendValue(output, value.x);
        appendValue(output, value.y);
        appendValue(output, value.z);
    }

    void appendValue(std::vector<std::uint32_t>& output, const nifly::Quaternion& value)
    {
        appendValue(output, value.w);
        appendValue(output, value.x);
        appendValue(output, value.y);
        appendValue(output, value.z);
    }

    bool sameValue(float left, float right)
    {
        return floatBits(left) == floatBits(right);
    }

    bool sameValue(const nifly::Vector3& left, const nifly::Vector3& right)
    {
        return sameValue(left.x, right.x) && sameValue(left.y, right.y)
            && sameValue(left.z, right.z);
    }

    bool sameValue(const nifly::Quaternion& left, const nifly::Quaternion& right)
    {
        return sameValue(left.w, right.w) && sameValue(left.x, right.x)
            && sameValue(left.y, right.y) && sameValue(left.z, right.z);
    }

    std::size_t primaryElementBytes(ValueKind kind)
    {
        switch (kind)
        {
            case ValueKind::Float: return 8;
            case ValueKind::Vector3: return 16;
            case ValueKind::Quaternion: return 20;
        }
        throw std::logic_error("unknown keyframe value kind");
    }

    std::size_t valueWordCount(ValueKind kind)
    {
        switch (kind)
        {
            case ValueKind::Float: return 1;
            case ValueKind::Vector3: return 3;
            case ValueKind::Quaternion: return 4;
        }
        throw std::logic_error("unknown keyframe value kind");
    }

    std::size_t tangentElementBytes(ValueKind kind, nifly::NiKeyType interpolation)
    {
        if (interpolation != nifly::QUADRATIC_KEY && interpolation != nifly::TBC_KEY)
            return 0;
        switch (kind)
        {
            case ValueKind::Float: return 8;
            case ValueKind::Vector3: return 24;
            case ValueKind::Quaternion: return 0;
        }
        throw std::logic_error("unknown keyframe value kind");
    }

    template <class T>
    Track makeTrack(ValueKind kind, nifly::NiKeyType interpolation,
        const std::vector<nifly::NiAnimationKey<T>>& keys)
    {
        Track result;
        result.kind = kind;
        result.interpolation = interpolation;
        result.keyCount = keys.size();
        result.compactBytes = keys.size()
            * (primaryElementBytes(kind) + tangentElementBytes(kind, interpolation));
        result.allValuesIdentical = keys.size() > 1
            && (interpolation == nifly::LINEAR_KEY || interpolation == nifly::CONST_KEY);
        result.timeSignature.reserve(keys.size());
        result.valueWords.reserve(keys.size() * valueWordCount(kind));
        result.trackSignature.reserve(3 + keys.size() * 8);
        result.trackSignature.push_back(static_cast<std::uint32_t>(kind));
        result.trackSignature.push_back(static_cast<std::uint32_t>(interpolation));
        result.trackSignature.push_back(static_cast<std::uint32_t>(keys.size()));
        for (std::size_t index = 0; index < keys.size(); ++index)
        {
            const auto& key = keys[index];
            const std::uint32_t time = floatBits(key.time);
            result.timeSignature.push_back(time);
            result.trackSignature.push_back(time);
            appendValue(result.valueWords, key.value);
            appendValue(result.trackSignature, key.value);
            if (interpolation == nifly::QUADRATIC_KEY)
            {
                appendValue(result.trackSignature, key.forward);
                appendValue(result.trackSignature, key.backward);
            }
            else if (interpolation == nifly::TBC_KEY)
            {
                appendValue(result.trackSignature, key.tbc.tension);
                appendValue(result.trackSignature, key.tbc.bias);
                appendValue(result.trackSignature, key.tbc.continuity);
            }
            if (index != 0 && result.allValuesIdentical
                && !sameValue(keys.front().value, key.value))
                result.allValuesIdentical = false;
        }
        return result;
    }

    template <class T>
    void appendGroup(std::vector<Track>& output, ValueKind kind,
        const nifly::NiAnimationKeyGroup<T>& group)
    {
        std::vector<nifly::NiAnimationKey<T>> keys;
        keys.reserve(group.GetNumKeys());
        for (std::uint32_t index = 0; index < group.GetNumKeys(); ++index)
            keys.push_back(group.GetKey(static_cast<int>(index)));
        if (!keys.empty())
            output.push_back(makeTrack(kind, group.GetInterpolationType(), keys));
    }

    std::string kindName(ValueKind kind)
    {
        switch (kind)
        {
            case ValueKind::Float: return "float";
            case ValueKind::Vector3: return "vector3";
            case ValueKind::Quaternion: return "quaternion";
        }
        throw std::logic_error("unknown keyframe value kind");
    }

    void writeAggregate(std::ostream& output, const Aggregate& aggregate)
    {
        output << "{\"tracks\":" << aggregate.tracks
               << ",\"keys\":" << aggregate.keys
               << ",\"compact_bytes\":" << aggregate.compactBytes << '}';
    }

    int run(const std::filesystem::path& inputPath, const std::filesystem::path& outputPath)
    {
        nifly::NifFile nif;
        const int loadResult = nif.Load(inputPath);
        if (loadResult != 0)
            throw std::runtime_error("nifly rejected the input with code " + std::to_string(loadResult));
        if (!nif.GetHeader().GetVersion().IsMW())
            throw std::runtime_error("analyzer accepts only Morrowind-family NIF versions");

        std::size_t keyframeDataBlocks = 0;
        std::vector<Track> tracks;
        for (std::uint32_t block = 0; block < nif.GetHeader().GetNumBlocks(); ++block)
        {
            const auto* data = nif.GetHeader().GetBlock<nifly::NiKeyframeData>(block);
            if (data == nullptr)
                continue;
            ++keyframeDataBlocks;
            if (!data->quaternionKeys.empty())
                tracks.push_back(makeTrack(
                    ValueKind::Quaternion, data->rotationType, data->quaternionKeys));
            if (data->rotationType == nifly::XYZ_ROTATION_KEY)
            {
                appendGroup(tracks, ValueKind::Float, data->xRotations);
                appendGroup(tracks, ValueKind::Float, data->yRotations);
                appendGroup(tracks, ValueKind::Float, data->zRotations);
            }
            appendGroup(tracks, ValueKind::Vector3, data->translations);
            appendGroup(tracks, ValueKind::Float, data->scales);
        }

        Aggregate total;
        std::map<ValueKind, Aggregate> byKind;
        std::size_t identicalTracks = 0;
        std::size_t identicalKeys = 0;
        std::size_t identicalCollapseSavings = 0;
        std::map<std::vector<std::uint32_t>, std::vector<const Track*>> duplicateTracks;
        std::map<std::vector<std::uint32_t>, std::vector<const Track*>> duplicateTimes;
        std::set<std::uint32_t> uniqueTimes;
        std::map<ValueKind, std::set<std::vector<std::uint32_t>>> uniqueValues;
        std::map<ValueKind, std::size_t> valueCounts;
        for (const Track& track : tracks)
        {
            ++total.tracks;
            total.keys += track.keyCount;
            total.compactBytes += track.compactBytes;
            Aggregate& kind = byKind[track.kind];
            ++kind.tracks;
            kind.keys += track.keyCount;
            kind.compactBytes += track.compactBytes;
            if (track.allValuesIdentical)
            {
                ++identicalTracks;
                identicalKeys += track.keyCount;
                identicalCollapseSavings += (track.keyCount - 1)
                    * primaryElementBytes(track.kind);
            }
            duplicateTracks[track.trackSignature].push_back(&track);
            duplicateTimes[track.timeSignature].push_back(&track);
            uniqueTimes.insert(track.timeSignature.begin(), track.timeSignature.end());
            const std::size_t words = valueWordCount(track.kind);
            valueCounts[track.kind] += track.keyCount;
            for (std::size_t offset = 0; offset < track.valueWords.size(); offset += words)
            {
                uniqueValues[track.kind].emplace(
                    track.valueWords.begin() + static_cast<std::ptrdiff_t>(offset),
                    track.valueWords.begin() + static_cast<std::ptrdiff_t>(offset + words));
            }
        }

        std::size_t duplicateTrackGroups = 0;
        std::size_t duplicateTrackCount = 0;
        std::size_t duplicateTrackSavings = 0;
        for (const auto& [signature, group] : duplicateTracks)
        {
            static_cast<void>(signature);
            if (group.size() < 2)
                continue;
            ++duplicateTrackGroups;
            duplicateTrackCount += group.size();
            duplicateTrackSavings += (group.size() - 1) * group.front()->compactBytes;
        }

        std::size_t duplicateTimeGroups = 0;
        std::size_t duplicateTimeTrackCount = 0;
        std::size_t duplicateTimeSavings = 0;
        std::size_t largestTimeGroupTracks = 0;
        std::size_t largestTimeGroupKeys = 0;
        for (const auto& [signature, group] : duplicateTimes)
        {
            if (group.size() < 2 || signature.empty())
                continue;
            ++duplicateTimeGroups;
            duplicateTimeTrackCount += group.size();
            duplicateTimeSavings += (group.size() - 1) * signature.size() * sizeof(std::uint32_t);
            if (group.size() > largestTimeGroupTracks)
            {
                largestTimeGroupTracks = group.size();
                largestTimeGroupKeys = signature.size();
            }
        }

        const std::size_t timeIndexBytes = uniqueTimes.size() <= 65535 ? 2 : 4;
        const std::size_t currentTimeBytes = total.keys * sizeof(float);
        const std::size_t dictionaryTimeBytes
            = uniqueTimes.size() * sizeof(float) + total.keys * timeIndexBytes;
        const std::size_t timeDictionarySavings
            = currentTimeBytes > dictionaryTimeBytes ? currentTimeBytes - dictionaryTimeBytes : 0;

        struct DictionaryValueResult
        {
            std::size_t values = 0;
            std::size_t unique = 0;
            std::size_t indexBytes = 0;
            std::size_t currentBytes = 0;
            std::size_t dictionaryBytes = 0;
            std::size_t savings = 0;
        };
        std::map<ValueKind, DictionaryValueResult> valueDictionary;
        std::size_t valueDictionarySavings = 0;
        for (const auto& [kind, count] : valueCounts)
        {
            DictionaryValueResult value;
            value.values = count;
            value.unique = uniqueValues[kind].size();
            value.indexBytes = value.unique <= 65535 ? 2 : 4;
            const std::size_t sourceValueBytes = valueWordCount(kind) * sizeof(std::uint32_t);
            value.currentBytes = value.values * sourceValueBytes;
            value.dictionaryBytes
                = value.unique * sourceValueBytes + value.values * value.indexBytes;
            value.savings = value.currentBytes > value.dictionaryBytes
                ? value.currentBytes - value.dictionaryBytes
                : 0;
            valueDictionarySavings += value.savings;
            valueDictionary[kind] = value;
        }

        std::ofstream output(outputPath, std::ios::binary | std::ios::trunc);
        if (!output)
            throw std::runtime_error("failed to open output file: " + outputPath.string());
        output << "{\n  \"schema_version\": 1,\n"
               << "  \"source_name\": \"" << inputPath.filename().string() << "\",\n"
               << "  \"keyframe_data_blocks\": " << keyframeDataBlocks << ",\n"
               << "  \"total\": ";
        writeAggregate(output, total);
        output << ",\n  \"by_kind\": {";
        bool first = true;
        for (const auto& [kind, aggregate] : byKind)
        {
            if (!first)
                output << ',';
            first = false;
            output << "\n    \"" << kindName(kind) << "\": ";
            writeAggregate(output, aggregate);
        }
        output << "\n  },\n"
               << "  \"all_identical_linear_or_constant\": {\"tracks\":" << identicalTracks
               << ",\"keys\":" << identicalKeys
               << ",\"collapse_savings_bytes\":" << identicalCollapseSavings << "},\n"
               << "  \"exact_duplicate_tracks\": {\"groups\":" << duplicateTrackGroups
               << ",\"tracks\":" << duplicateTrackCount
               << ",\"sharing_savings_bytes\":" << duplicateTrackSavings << "},\n"
               << "  \"exact_duplicate_time_sequences\": {\"groups\":" << duplicateTimeGroups
               << ",\"tracks\":" << duplicateTimeTrackCount
               << ",\"sharing_savings_bytes\":" << duplicateTimeSavings
               << ",\"largest_group_tracks\":" << largestTimeGroupTracks
               << ",\"largest_group_keys\":" << largestTimeGroupKeys << "},\n"
               << "  \"global_time_dictionary\": {\"values\":" << total.keys
               << ",\"unique\":" << uniqueTimes.size()
               << ",\"index_bytes\":" << timeIndexBytes
               << ",\"current_bytes\":" << currentTimeBytes
               << ",\"dictionary_bytes\":" << dictionaryTimeBytes
               << ",\"savings_bytes\":" << timeDictionarySavings << "},\n"
               << "  \"global_value_dictionaries\": {";
        first = true;
        for (const auto& [kind, value] : valueDictionary)
        {
            if (!first)
                output << ',';
            first = false;
            output << "\n    \"" << kindName(kind) << "\": {\"values\":" << value.values
                   << ",\"unique\":" << value.unique
                   << ",\"index_bytes\":" << value.indexBytes
                   << ",\"current_bytes\":" << value.currentBytes
                   << ",\"dictionary_bytes\":" << value.dictionaryBytes
                   << ",\"savings_bytes\":" << value.savings << '}';
        }
        output << "\n  },\n"
               << "  \"combined_time_and_value_dictionary_savings_bytes\": "
               << (timeDictionarySavings + valueDictionarySavings) << "\n}\n";
        if (!output)
            throw std::runtime_error("failed while writing output file: " + outputPath.string());

        std::cout << "OPENMW_PS3_KEYFRAME_CONTENT_ANALYSIS blocks=" << keyframeDataBlocks
                  << " tracks=" << total.tracks << " keys=" << total.keys
                  << " compact_bytes=" << total.compactBytes
                  << " identical_savings=" << identicalCollapseSavings
                  << " duplicate_track_savings=" << duplicateTrackSavings
                  << " duplicate_time_savings=" << duplicateTimeSavings
                  << " time_dictionary_savings=" << timeDictionarySavings
                  << " value_dictionary_savings=" << valueDictionarySavings << '\n';
        return 0;
    }
}

int main(int argc, char** argv)
{
    if (argc != 3)
    {
        std::cerr << "usage: openmw_ps3_keyframe_content_analyzer INPUT.kf OUTPUT.json\n";
        return 2;
    }
    try
    {
        return run(argv[1], argv[2]);
    }
    catch (const std::exception& error)
    {
        std::cerr << "openmw_ps3_keyframe_content_analyzer: " << error.what() << '\n';
        return 1;
    }
}
