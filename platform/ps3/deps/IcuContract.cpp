#include "IcuContract.hpp"

#include <unicode/locid.h>
#include <unicode/msgfmt.h>
#include <unicode/normalizer2.h>
#include <unicode/uclean.h>
#include <unicode/udata.h>
#include <unicode/unistr.h>
#include <unicode/ustring.h>
#include <unicode/uversion.h>

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <string>
#include <thread>

#ifndef OPENMW_PS3_ICU_DATA_PATH
#define OPENMW_PS3_ICU_DATA_PATH ""
#endif

extern "C" const char U_IMPORT U_ICUDATA_ENTRY_POINT[];

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr std::uint32_t sWorkerCount = 4;
    constexpr std::uint32_t sIterationsPerWorker = 64;

    struct CommonDataAllocation
    {
        void* allocation = nullptr;
        void* aligned = nullptr;
        std::uint32_t bytes = 0;
    };

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    void traceStatus(const char* phase, UErrorCode status)
    {
        std::printf("icu_phase phase=%s status=%d name=%s\n", phase,
            static_cast<int>(status), u_errorName(status));
    }

    bool loadCommonData(CommonDataAllocation& data, UErrorCode& status)
    {
        if (OPENMW_PS3_ICU_DATA_PATH[0] == '\0')
        {
            udata_setCommonData(&U_ICUDATA_ENTRY_POINT, &status);
            if (U_FAILURE(status))
                return false;
            udata_setFileAccess(UDATA_NO_FILES, &status);
            return U_SUCCESS(status);
        }

        std::FILE* file = std::fopen(OPENMW_PS3_ICU_DATA_PATH, "rb");
        if (file == nullptr)
        {
            status = U_FILE_ACCESS_ERROR;
            return false;
        }
        if (std::fseek(file, 0, SEEK_END) != 0)
        {
            std::fclose(file);
            status = U_FILE_ACCESS_ERROR;
            return false;
        }
        const long fileBytes = std::ftell(file);
        if (fileBytes <= 0 || fileBytes > 0x7fffffffL
            || std::fseek(file, 0, SEEK_SET) != 0)
        {
            std::fclose(file);
            status = U_FILE_ACCESS_ERROR;
            return false;
        }

        const std::size_t bytes = static_cast<std::size_t>(fileBytes);
        data.allocation = std::malloc(bytes + 15);
        if (data.allocation == nullptr)
        {
            std::fclose(file);
            status = U_MEMORY_ALLOCATION_ERROR;
            return false;
        }
        const std::uintptr_t address
            = reinterpret_cast<std::uintptr_t>(data.allocation);
        data.aligned = reinterpret_cast<void*>(
            (address + 15) & ~static_cast<std::uintptr_t>(15));
        const bool readPassed
            = std::fread(data.aligned, 1, bytes, file) == bytes;
        const bool closePassed = std::fclose(file) == 0;
        if (!readPassed || !closePassed)
        {
            status = U_FILE_ACCESS_ERROR;
            return false;
        }

        data.bytes = static_cast<std::uint32_t>(bytes);
        udata_setCommonData(data.aligned, &status);
        if (U_FAILURE(status))
            return false;
        udata_setFileAccess(UDATA_NO_FILES, &status);
        return U_SUCCESS(status);
    }

    bool utfRoundTrip(UErrorCode& status)
    {
        static const char input[]
            = "Morrowind \xc3\xa9 \xf0\x9f\x90\x89";
        std::array<UChar, 64> utf16 = {};
        int32_t utf16Length = 0;
        u_strFromUTF8(utf16.data(), static_cast<int32_t>(utf16.size()),
            &utf16Length, input, -1, &status);
        if (U_FAILURE(status))
            return false;
        std::array<char, 128> output = {};
        int32_t outputLength = 0;
        u_strToUTF8(output.data(), static_cast<int32_t>(output.size()),
            &outputLength, utf16.data(), utf16Length, &status);
        return U_SUCCESS(status)
            && outputLength == static_cast<int32_t>(std::strlen(input))
            && std::memcmp(output.data(), input,
                static_cast<std::size_t>(outputLength)) == 0;
    }

    bool normalize(UErrorCode& status)
    {
        const icu::Normalizer2* normalizer
            = icu::Normalizer2::getNFCInstance(status);
        if (U_FAILURE(status) || normalizer == nullptr)
            return false;
        icu::UnicodeString source;
        source.append(static_cast<UChar32>('e'));
        source.append(static_cast<UChar32>(0x0301));
        icu::UnicodeString normalized;
        normalizer->normalize(source, normalized, status);
        return U_SUCCESS(status) && normalized.length() == 1
            && normalized.charAt(0) == 0x00e9;
    }

    bool localeCase()
    {
        icu::UnicodeString value;
        value.append(static_cast<UChar32>('i'));
        value.append(static_cast<UChar32>(0x0131));
        value.toUpper(icu::Locale("tr"));
        return value.length() == 2 && value.charAt(0) == 0x0130
            && value.charAt(1) == 0x0049;
    }

    bool messageFormat(UErrorCode& status)
    {
        const icu::UnicodeString pattern = icu::UnicodeString::fromUTF8(
            "{count, plural, one {# septim} other {# septims}}");
        UParseError parseError = {};
        const icu::MessageFormat message(
            pattern, icu::Locale::getEnglish(), parseError, status);
        if (U_FAILURE(status))
            return false;

        const icu::UnicodeString argumentNames[]
            = { icu::UnicodeString::fromUTF8("count") };
        const icu::Formattable arguments[]
            = { icu::Formattable(static_cast<int32_t>(2)) };
        icu::UnicodeString output;
        message.format(argumentNames, arguments, 1, output, status);
        std::string outputUtf8;
        output.toUTF8String(outputUtf8);
        return U_SUCCESS(status) && outputUtf8 == "2 septims";
    }

    bool concurrentIteration()
    {
        UErrorCode status = U_ZERO_ERROR;
        const icu::Normalizer2* normalizer
            = icu::Normalizer2::getNFCInstance(status);
        if (U_FAILURE(status) || normalizer == nullptr)
            return false;

        icu::UnicodeString source;
        source.append(static_cast<UChar32>('e'));
        source.append(static_cast<UChar32>(0x0301));
        icu::UnicodeString normalized;
        normalizer->normalize(source, normalized, status);
        icu::UnicodeString upper = icu::UnicodeString::fromUTF8("vivec");
        upper.toUpper(icu::Locale::getEnglish());
        const bool passed = U_SUCCESS(status) && normalized.length() == 1
            && normalized.charAt(0) == 0x00e9
            && upper == icu::UnicodeString::fromUTF8("VIVEC")
            && messageFormat(status) && U_SUCCESS(status);
        return passed;
    }

    void writeResult(const OpenMWPS3IcuContractResult& result)
    {
#if defined(__PSL1GHT__)
        std::FILE* file
            = std::fopen("/dev_hdd0/tmp/openmw_ps3_wp405_icu.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "icu_result passed=%u data=%u bytes=%u version=%u utf=%u norm=%u "
            "case=%u format=%u workers=%u/%u concurrent=%u/%u api_errors=%u "
            "hash=%016llx\n",
            result.passed, result.dataLoaded, result.dataBytes,
            result.versionPassed, result.utfRoundTripPassed,
            result.normalizationPassed, result.localeCasePassed,
            result.messageFormatPassed, result.workersJoined,
            result.workersCreated,
            result.concurrentPasses, result.expectedConcurrentPasses,
            result.apiErrors,
            static_cast<unsigned long long>(result.semanticHash));
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3IcuContractResult openmwPs3RunIcuContract()
{
    OpenMWPS3IcuContractResult result;
    CommonDataAllocation commonData;
    UErrorCode status = U_ZERO_ERROR;
    result.dataLoaded = loadCommonData(commonData, status) ? 1U : 0U;
    result.dataBytes = commonData.bytes;
    traceStatus("common_data", status);
    if (result.dataLoaded == 0)
        ++result.apiErrors;

    UVersionInfo codeVersion = {};
    u_getVersion(codeVersion);
    std::printf("icu_code_version major=%u minor=%u patch=%u build=%u\n",
        static_cast<unsigned int>(codeVersion[0]),
        static_cast<unsigned int>(codeVersion[1]),
        static_cast<unsigned int>(codeVersion[2]),
        static_cast<unsigned int>(codeVersion[3]));
    result.versionPassed = codeVersion[0] == 70 && codeVersion[1] == 1
        ? 1U
        : 0U;

    status = U_ZERO_ERROR;
    result.utfRoundTripPassed = utfRoundTrip(status) ? 1U : 0U;
    traceStatus("utf_roundtrip", status);
    if (U_FAILURE(status))
        ++result.apiErrors;
    status = U_ZERO_ERROR;
    result.normalizationPassed = normalize(status) ? 1U : 0U;
    traceStatus("normalization", status);
    if (U_FAILURE(status))
        ++result.apiErrors;
    result.localeCasePassed = localeCase() ? 1U : 0U;
    status = U_ZERO_ERROR;
    result.messageFormatPassed = messageFormat(status) ? 1U : 0U;
    traceStatus("message_format", status);
    if (U_FAILURE(status))
        ++result.apiErrors;

    std::mutex resultMutex;
    std::array<std::thread, sWorkerCount> workers;
    result.expectedConcurrentPasses = sWorkerCount * sIterationsPerWorker;
    for (std::uint32_t worker = 0; worker < sWorkerCount; ++worker)
    {
        try
        {
            workers[worker] = std::thread([&result, &resultMutex] {
                std::uint32_t localPasses = 0;
                std::uint32_t localErrors = 0;
                for (std::uint32_t iteration = 0;
                     iteration < sIterationsPerWorker; ++iteration)
                {
                    if (concurrentIteration())
                        ++localPasses;
                    else
                        ++localErrors;
                }
                const std::lock_guard<std::mutex> lock(resultMutex);
                result.concurrentPasses += localPasses;
                result.apiErrors += localErrors;
            });
            ++result.workersCreated;
        }
        catch (...)
        {
            ++result.apiErrors;
            break;
        }
    }
    for (std::uint32_t worker = 0; worker < result.workersCreated; ++worker)
    {
        if (workers[worker].joinable())
        {
            workers[worker].join();
            ++result.workersJoined;
        }
    }

    result.passed = result.dataLoaded != 0 && result.versionPassed != 0
            && result.utfRoundTripPassed != 0
            && result.normalizationPassed != 0
            && result.localeCasePassed != 0
            && result.messageFormatPassed != 0
            && result.workersCreated == sWorkerCount
            && result.workersJoined == sWorkerCount
            && result.concurrentPasses == result.expectedConcurrentPasses
            && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.dataLoaded);
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.utfRoundTripPassed);
    hashU32(result.semanticHash, result.normalizationPassed);
    hashU32(result.semanticHash, result.localeCasePassed);
    hashU32(result.semanticHash, result.messageFormatPassed);
    hashU32(result.semanticHash, result.workersCreated);
    hashU32(result.semanticHash, result.workersJoined);
    hashU32(result.semanticHash, result.concurrentPasses);
    hashU32(result.semanticHash, result.expectedConcurrentPasses);
    hashU32(result.semanticHash, result.apiErrors);
    hashU32(result.semanticHash, result.passed);

    u_cleanup();
    std::free(commonData.allocation);
    return result;
}

int main()
{
    const OpenMWPS3IcuContractResult result = openmwPs3RunIcuContract();
    std::printf("OPENMW_PS3_WP405_ICU schema=2\n");
    std::printf(
        "icu_result passed=%u data=%u bytes=%u version=%u utf=%u norm=%u "
        "case=%u format=%u workers=%u/%u concurrent=%u/%u api_errors=%u "
        "hash=%016llx\n",
        result.passed, result.dataLoaded, result.dataBytes, result.versionPassed,
        result.utfRoundTripPassed, result.normalizationPassed,
        result.localeCasePassed, result.messageFormatPassed,
        result.workersJoined, result.workersCreated, result.concurrentPasses,
        result.expectedConcurrentPasses, result.apiErrors,
        static_cast<unsigned long long>(result.semanticHash));
    writeResult(result);
    std::printf("OPENMW_PS3_WP405_ICU_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
