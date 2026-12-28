#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <limits>
#include <locale>
#include <malloc.h>
#include <mutex>
#include <optional>
#include <span>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>
#include <thread>
#include <typeinfo>
#include <type_traits>
#include <variant>
#include <vector>

#include <cerrno>
#include <cstdio>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/process.h>
#include <sys/tty.h>
#include <sys/types.h>
#include <unistd.h>

extern "C" {
#include <net/net.h>
#include <net/socket.h>
}

#ifndef OPENMW_PS3_EVIDENCE_LABEL
#define OPENMW_PS3_EVIDENCE_LABEL "not_tested"
#endif

SYS_PROCESS_PARAM(1001, 1024 * 1024);

namespace
{
std::atomic<int> gFailures{0};
std::atomic<bool> gStaticConstructed{false};
thread_local int gTlsValue = 7;
void* gInitialProgramBreak = nullptr;

void writeTty(const std::string_view text) noexcept
{
    std::size_t offset = 0;
    while (offset < text.size())
    {
        u32 written = 0;
        const std::size_t remaining = text.size() - offset;
        const u32 chunk = static_cast<u32>(std::min<std::size_t>(
            remaining, std::numeric_limits<u32>::max()));
        const int result = sysTtyWrite(0, text.data() + offset, chunk, &written);
        if (result != 0 || written == 0)
            return;
        offset += written;
    }
}

std::string escapeJson(const std::string& input)
{
    std::string escaped;
    escaped.reserve(input.size());
    for (const unsigned char value : input)
    {
        switch (value)
        {
            case '\\': escaped += "\\\\"; break;
            case '"': escaped += "\\\""; break;
            case '\n': escaped += "\\n"; break;
            case '\r': escaped += "\\r"; break;
            case '\t': escaped += "\\t"; break;
            default:
                if (value < 0x20)
                {
                    char buffer[7]{};
                    ::snprintf(buffer, sizeof(buffer), "\\u%04x", value);
                    escaped += buffer;
                }
                else
                    escaped += static_cast<char>(value);
        }
    }
    return escaped;
}

void emit(const std::string& name, const bool passed, const std::string& detail)
{
    if (!passed)
        ++gFailures;
    std::ostringstream record;
    record << "OPENMW_PS3_PROBE {\"name\":\"" << escapeJson(name)
           << "\",\"status\":\"" << OPENMW_PS3_EVIDENCE_LABEL
           << "\",\"passed\":" << (passed ? "true" : "false")
           << ",\"detail\":\"" << escapeJson(detail) << "\"}\n";
    writeTty(record.str());
}

template <class Callable>
void guarded(const std::string& name, Callable&& callable)
{
    try
    {
        callable();
    }
    catch (const std::exception& error)
    {
        emit(name, false, std::string("std::exception: ") + error.what());
    }
    catch (...)
    {
        emit(name, false, "unknown exception");
    }
}

struct StaticLifetimeProbe
{
    StaticLifetimeProbe()
    {
        gStaticConstructed.store(true, std::memory_order_release);
    }

    ~StaticLifetimeProbe()
    {
        std::ostringstream record;
        record << "OPENMW_PS3_PROBE {\"name\":\"static_destruction\","
                  "\"status\":\"" << OPENMW_PS3_EVIDENCE_LABEL
               << "\",\"passed\":true,\"detail\":\"global destructor reached\"}\n";
        writeTty(record.str());
    }
};

StaticLifetimeProbe gStaticLifetimeProbe;

struct PolymorphicBase
{
    virtual ~PolymorphicBase() = default;
};

struct PolymorphicDerived final : PolymorphicBase
{
    int marker = 42;
};

void probeLanguageAndRuntime()
{
    std::ostringstream details;
    details << "__cplusplus=" << __cplusplus;
#ifdef __cpp_exceptions
    details << ",__cpp_exceptions=" << __cpp_exceptions;
#endif
#ifdef __cpp_rtti
    details << ",__cpp_rtti=" << __cpp_rtti;
#endif
    emit("cxx20_language_mode", __cplusplus >= 202002L, details.str());
    emit("static_initialization", gStaticConstructed.load(std::memory_order_acquire),
         "global constructor ran before main");

    guarded("exceptions", [] {
        bool caught = false;
        try
        {
            throw std::runtime_error("probe");
        }
        catch (const std::runtime_error& error)
        {
            caught = std::strcmp(error.what(), "probe") == 0;
        }
        emit("exceptions", caught, "throw/catch and stack unwinding returned normally");
    });

    guarded("rtti_dynamic_cast", [] {
        PolymorphicDerived derived;
        PolymorphicBase* base = &derived;
        auto* recovered = dynamic_cast<PolymorphicDerived*>(base);
        emit("rtti_dynamic_cast", recovered != nullptr && recovered->marker == 42,
             std::string("type=") + typeid(*base).name());
    });

    const std::array<int, 4> values{1, 2, 3, 4};
    const std::span<const int> view(values);
    const std::optional<int> optionalValue = 9;
    const std::variant<int, std::string> variantValue = std::string("variant");
    using SelectedType = std::conditional_t<(sizeof(void*) == 4), std::uint32_t, std::uint64_t>;
    const bool spanPassed = view.size() == 4;
    const bool optionalPassed = optionalValue.value_or(0) == 9;
    const bool variantPassed = std::get<std::string>(variantValue) == "variant";
    const bool traitsPassed = sizeof(void*) == 4
        ? std::is_same_v<SelectedType, std::uint32_t>
        : std::is_same_v<SelectedType, std::uint64_t>;
    std::ostringstream libraryDetails;
    libraryDetails << "span=" << spanPassed << ",optional=" << optionalPassed
                   << ",variant=" << variantPassed << ",type_traits=" << traitsPassed
                   << ",sizeof_pointer=" << sizeof(void*);
    emit("cxx20_library_types",
         spanPassed && optionalPassed && variantPassed && traitsPassed,
         libraryDetails.str());
}

void probeThreadsAndAtomics()
{
    guarded("threads_mutex_condition_tls", [] {
        std::mutex mutex;
        std::recursive_mutex recursiveMutex;
        std::condition_variable condition;
        std::atomic<int> counter{0};
        bool ready = false;
        int workerTls = 0;

        std::thread worker([&] {
            gTlsValue = 99;
            workerTls = gTlsValue;
            {
                std::lock_guard<std::recursive_mutex> first(recursiveMutex);
                std::lock_guard<std::recursive_mutex> second(recursiveMutex);
                counter.fetch_add(2, std::memory_order_relaxed);
            }
            {
                std::lock_guard<std::mutex> lock(mutex);
                ready = true;
            }
            condition.notify_one();
        });

        {
            std::unique_lock<std::mutex> lock(mutex);
            condition.wait_for(lock, std::chrono::seconds(2), [&] { return ready; });
        }
        worker.join();
        const bool passed = ready && counter.load(std::memory_order_relaxed) == 2
            && workerTls == 99 && gTlsValue == 7;
        emit("threads_mutex_condition_tls", passed,
             "std::thread,mutex,recursive_mutex,condition_variable,thread_local");
    });

    std::ostringstream atomics;
    atomics << "u32_always_lock_free=" << std::atomic<std::uint32_t>::is_always_lock_free
            << ",u64_always_lock_free=" << std::atomic<std::uint64_t>::is_always_lock_free
            << ",u32_runtime_lock_free=" << std::atomic<std::uint32_t>{}.is_lock_free()
            << ",u64_runtime_lock_free=" << std::atomic<std::uint64_t>{}.is_lock_free();
    emit("atomics", true, atomics.str());
}

void probeTime()
{
    guarded("chrono_and_sleep", [] {
        const auto begin = std::chrono::steady_clock::now();
        std::this_thread::sleep_for(std::chrono::milliseconds(20));
        const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now() - begin).count();
        std::ostringstream details;
        details << "steady=" << std::chrono::steady_clock::is_steady
                << ",requested_us=20000,observed_us=" << elapsed;
        emit("chrono_and_sleep", elapsed >= 15000 && elapsed < 2000000, details.str());
    });
}

void probeFilesystem()
{
    guarded("filesystem", [] {
        namespace fs = std::filesystem;
        const fs::path root("/dev_hdd0/tmp/openmw_ps3_probe");
        const fs::path first = root / "first.bin";
        const fs::path second = root / "renamed.bin";
        std::error_code error;
        fs::remove_all(root, error);
        error.clear();
        fs::create_directories(root, error);
        if (error)
        {
            emit("filesystem", false, "create_directories: " + error.message());
            return;
        }

        const std::array<unsigned char, 8> bytes{0, 1, 2, 3, 4, 5, 6, 7};
        {
            std::ofstream output(first, std::ios::binary | std::ios::trunc);
            output.write(reinterpret_cast<const char*>(bytes.data()),
                         static_cast<std::streamsize>(bytes.size()));
        }

        const auto size = fs::file_size(first, error);
        std::size_t entries = 0;
        for (const auto& unused : fs::directory_iterator(root))
        {
            static_cast<void>(unused);
            ++entries;
        }
        fs::rename(first, second, error);
        const bool renamed = !error && fs::exists(second);
        fs::remove(second, error);
        fs::remove(root, error);
        std::ostringstream details;
        details << "size=" << size << ",entries=" << entries << ",renamed=" << renamed;
        emit("filesystem", size == bytes.size() && entries == 1 && renamed, details.str());
    });
}

void probeMemoryAndEndian()
{
    guarded("aligned_allocation", [] {
        const std::array<std::size_t, 4> alignments{16, 64, 128, 256};
        bool passed = true;
        std::ostringstream details;
        for (const std::size_t alignment : alignments)
        {
            void* const memory = memalign(alignment, alignment * 2);
            const bool aligned = memory != nullptr
                && (reinterpret_cast<std::uintptr_t>(memory) % alignment) == 0;
            details << alignment << ':' << aligned << ' ';
            passed = passed && aligned;
            std::free(memory);
        }
        emit("aligned_allocation", passed, details.str());
    });

    const bool isBig = std::endian::native == std::endian::big;
    emit("endian", isBig, isBig ? "std::endian::big" : "unexpected non-big-endian target");

    const bool largeFiles = sizeof(off_t) >= 8;
    std::ostringstream fileDetails;
    fileDetails << "sizeof(off_t)=" << sizeof(off_t)
                << ",max=" << std::numeric_limits<off_t>::max();
    emit("large_file_offsets", largeFiles, fileDetails.str());

    void* const programBreak = sbrk(0);
    const auto initialAddress = reinterpret_cast<std::uintptr_t>(gInitialProgramBreak);
    const auto currentAddress = reinterpret_cast<std::uintptr_t>(programBreak);
    const auto heapDelta = currentAddress >= initialAddress ? currentAddress - initialAddress : 0;
    std::ostringstream memoryDetails;
    memoryDetails << "initial_sbrk=" << gInitialProgramBreak
                  << ",current_sbrk=" << programBreak
                  << ",heap_delta_bytes=" << heapDelta
                  << ",method=sbrk_samples_plus_linker_map_and_ppu_size";
    emit("process_memory_usage",
         gInitialProgramBreak != reinterpret_cast<void*>(-1)
             && programBreak != reinterpret_cast<void*>(-1),
         memoryDetails.str());
}

std::uint64_t readFloatingPointStatusAndControlRegister()
{
    double registerImage = 0.0;
    asm volatile("mffs %0" : "=f"(registerImage));
    std::uint64_t bits = 0;
    static_assert(sizeof(bits) == sizeof(registerImage));
    std::memcpy(&bits, &registerImage, sizeof(bits));
    return bits;
}

void probeFloatingPointAndLocale()
{
    const float quietNan = std::numeric_limits<float>::quiet_NaN();
    volatile const float smallestSubnormal = std::numeric_limits<float>::denorm_min();
    volatile const float preservedSubnormal = smallestSubnormal + smallestSubnormal;
    const bool subnormalArithmetic = preservedSubnormal != 0.0f
        && std::fpclassify(static_cast<float>(preservedSubnormal)) == FP_SUBNORMAL;
    const std::uint64_t fpscr = readFloatingPointStatusAndControlRegister();
    const bool floatingPassed = std::isnan(quietNan)
        && std::numeric_limits<float>::is_iec559
        && std::numeric_limits<float>::has_denorm != std::denorm_absent
        && subnormalArithmetic;
    std::ostringstream floatingDetails;
    floatingDetails << "iec559=" << std::numeric_limits<float>::is_iec559
                    << ",has_denorm=" << (std::numeric_limits<float>::has_denorm
                                            != std::denorm_absent)
                    << ",subnormal_arithmetic=" << subnormalArithmetic
                    << ",round_style=" << std::numeric_limits<float>::round_style
                    << ",fpscr_raw=0x" << std::hex << fpscr
                    << ",method=PowerPC_mffs"
                    << ",c_fenv_api=unavailable_in_bundled_newlib";
    emit("floating_point_environment", floatingPassed, floatingDetails.str());

    guarded("locale_utf", [] {
        const std::string utf8 = "Morrowind \xe2\x98\x85";
        const std::locale classic = std::locale::classic();
        bool defaultLocaleAvailable = false;
        try
        {
            const std::locale environmentLocale("");
            defaultLocaleAvailable = !environmentLocale.name().empty();
        }
        catch (const std::runtime_error&)
        {
            defaultLocaleAvailable = false;
        }
        std::ostringstream details;
        details << "classic=" << classic.name()
                << ",environment_locale=" << defaultLocaleAvailable
                << ",utf8_bytes=" << utf8.size();
        emit("locale_utf", !classic.name().empty() && utf8.size() == 13, details.str());
    });
}

void probeNetworking()
{
    guarded("udp_socket", [] {
        const int initializeResult = netInitialize();
        int descriptor = -1;
        ssize_t bytesSent = -1;
        if (initializeResult == 0)
            descriptor = socket(AF_INET, SOCK_DGRAM, 0);
        if (descriptor >= 0)
        {
            sockaddr_in endpoint{};
            endpoint.sin_len = sizeof(endpoint);
            endpoint.sin_family = AF_INET;
            endpoint.sin_port = htons(31337);
            endpoint.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
            constexpr char message[] = "openmw-ps3-probe";
            bytesSent = sendto(descriptor, message, sizeof(message) - 1, 0,
                               reinterpret_cast<const sockaddr*>(&endpoint), sizeof(endpoint));
        }
        if (descriptor >= 0)
            netClose(descriptor & ~SOCKET_FD_MASK);
        if (initializeResult == 0)
            netDeinitialize();
        std::ostringstream details;
        details << "netInitialize=" << initializeResult << ",socket=" << descriptor
                << ",loopback_bytes_sent=" << bytesSent;
        emit("udp_socket", initializeResult == 0 && descriptor >= 0
                 && bytesSent == static_cast<ssize_t>(sizeof("openmw-ps3-probe") - 1),
             details.str());
    });
}
}

int main()
{
    writeTty("OPENMW_PS3_PROBE_BEGIN label=" OPENMW_PS3_EVIDENCE_LABEL "\n");
    gInitialProgramBreak = sbrk(0);
    probeLanguageAndRuntime();
    probeThreadsAndAtomics();
    probeTime();
    probeFilesystem();
    probeMemoryAndEndian();
    probeFloatingPointAndLocale();
    probeNetworking();
    const int failures = gFailures.load(std::memory_order_relaxed);
    std::ostringstream ending;
    ending << "OPENMW_PS3_PROBE_END failures=" << failures << '\n';
    writeTty(ending.str());
    return failures == 0 ? 0 : 1;
}
