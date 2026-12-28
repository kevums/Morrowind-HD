#include "BoostContract.hpp"

#include <boost/config.hpp>
#include <boost/iostreams/device/file_descriptor.hpp>
#include <boost/iostreams/stream.hpp>
#include <boost/program_options.hpp>
#include <boost/version.hpp>

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <sstream>
#include <string>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr char sPayload[] = "openmw-ps3-wp435-boost-contract\n";

#ifdef __PSL1GHT__
    constexpr char sPayloadPath[] = "/dev_hdd0/tmp/openmw_ps3_wp435_boost_payload.txt";
    constexpr char sResultPath[] = "/dev_hdd0/tmp/openmw_ps3_wp435_boost.txt";
#else
    constexpr char sPayloadPath[] = "/tmp/openmw_ps3_wp435_boost_payload.txt";
#endif

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    bool commandLineContract()
    {
        namespace po = boost::program_options;
        int width = 0;
        std::string content;
        bool safeMode = false;
        po::options_description options("wp435");
        options.add_options()
            ("width", po::value<int>(&width)->required())
            ("content", po::value<std::string>(&content)->required())
            ("safe", po::bool_switch(&safeMode));
        const char* arguments[] = {
            "probe", "--width", "1280", "--content", "Morrowind.esm", "--safe"
        };
        po::variables_map values;
        po::store(po::parse_command_line(6, arguments, options), values);
        po::notify(values);
        return width == 1280 && content == "Morrowind.esm" && safeMode;
    }

    bool configFileContract()
    {
        namespace po = boost::program_options;
        int workerCount = 0;
        std::string profile;
        po::options_description options("wp435-config");
        options.add_options()
            ("workers", po::value<int>(&workerCount)->required())
            ("profile", po::value<std::string>(&profile)->required());
        std::istringstream input("workers=2\nprofile=move\n");
        po::variables_map values;
        po::store(po::parse_config_file(input, options, false), values);
        po::notify(values);
        return workerCount == 2 && profile == "move";
    }

    bool invalidOptionContract()
    {
        namespace po = boost::program_options;
        po::options_description options("wp435-invalid");
        options.add_options()("valid", "known option");
        const char* arguments[] = { "probe", "--invalid" };
        try
        {
            (void)po::parse_command_line(2, arguments, options);
        }
        catch (const po::unknown_option&)
        {
            return true;
        }
        return false;
    }

    bool iostreamsContract(std::uint32_t& payloadBytes)
    {
        namespace io = boost::iostreams;
        {
            io::file_descriptor_sink sink(sPayloadPath,
                std::ios_base::out | std::ios_base::binary);
            io::stream<io::file_descriptor_sink> output(sink);
            output.write(sPayload, static_cast<std::streamsize>(sizeof(sPayload) - 1));
            output.close();
            if (!output)
                return false;
        }

        std::ifstream input(sPayloadPath, std::ios::in | std::ios::binary);
        std::ostringstream bytes;
        bytes << input.rdbuf();
        const std::string value = bytes.str();
        payloadBytes = static_cast<std::uint32_t>(value.size());
        const bool passed = input.good() || input.eof();
        const bool matches = value.size() == sizeof(sPayload) - 1
            && std::memcmp(value.data(), sPayload, sizeof(sPayload) - 1) == 0;
        input.close();
        (void)std::remove(sPayloadPath);
        return passed && matches;
    }

    void printResult(std::FILE* output, const OpenMWPS3BoostContractResult& result)
    {
        std::fprintf(output,
            "boost_result passed=%u version=%u platform=%u threads=%u "
            "pthreads=%u command_line=%u config_file=%u invalid_option=%u "
            "iostreams=%u payload_bytes=%u hash=%016llx\n",
            result.passed, result.version, result.platformPassed,
            result.threadsPassed, result.pthreadsPassed,
            result.commandLinePassed, result.configFilePassed,
            result.invalidOptionPassed, result.iostreamsPassed,
            result.payloadBytes,
            static_cast<unsigned long long>(result.semanticHash));
    }

    void writeResult(const OpenMWPS3BoostContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(sResultPath, "wb");
        if (file == nullptr)
            return;
        printResult(file, result);
        std::fprintf(file, "OPENMW_PS3_WP435_BOOST_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3BoostContractResult openmwPs3RunBoostContract()
{
    OpenMWPS3BoostContractResult result;
    result.version = BOOST_VERSION;
#ifdef __PSL1GHT__
    result.platformPassed
        = std::strcmp(BOOST_PLATFORM, "PSL1GHT Cell PPU") == 0 ? 1U : 0U;
#else
    result.platformPassed = 1;
#endif
#if defined(BOOST_HAS_THREADS) && !defined(BOOST_DISABLE_THREADS)
    result.threadsPassed = 1;
#endif
#if defined(BOOST_HAS_PTHREADS)
    result.pthreadsPassed = 1;
#endif
    try
    {
        result.commandLinePassed = commandLineContract() ? 1U : 0U;
        result.configFilePassed = configFileContract() ? 1U : 0U;
        result.invalidOptionPassed = invalidOptionContract() ? 1U : 0U;
        result.iostreamsPassed
            = iostreamsContract(result.payloadBytes) ? 1U : 0U;
    }
    catch (...)
    {
    }
    result.passed = result.version == 107500 && result.platformPassed != 0
            && result.threadsPassed != 0 && result.pthreadsPassed != 0
            && result.commandLinePassed != 0 && result.configFilePassed != 0
            && result.invalidOptionPassed != 0 && result.iostreamsPassed != 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.version);
    hashU32(result.semanticHash, result.platformPassed);
    hashU32(result.semanticHash, result.threadsPassed);
    hashU32(result.semanticHash, result.pthreadsPassed);
    hashU32(result.semanticHash, result.commandLinePassed);
    hashU32(result.semanticHash, result.configFilePassed);
    hashU32(result.semanticHash, result.invalidOptionPassed);
    hashU32(result.semanticHash, result.iostreamsPassed);
    hashU32(result.semanticHash, result.payloadBytes);
    return result;
}

int main()
{
    const OpenMWPS3BoostContractResult result = openmwPs3RunBoostContract();
    std::printf("OPENMW_PS3_WP435_BOOST schema=1\n");
    printResult(stdout, result);
    writeResult(result);
    std::printf("OPENMW_PS3_WP435_BOOST_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
