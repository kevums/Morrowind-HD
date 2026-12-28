#include "OpenAlContract.hpp"

#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alext.h>
#include <AL/efx.h>

#ifdef __PSL1GHT__
#include <sys/systime.h>
#else
#include <chrono>
#include <thread>
#endif

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr ALsizei sSampleRate = 48000;
    constexpr ALsizei sFramesPerBuffer = 1024;
    constexpr int sBufferCount = 2;

#ifdef __PSL1GHT__
    constexpr char sResultPath[] = "/dev_hdd0/tmp/openmw_ps3_wp445_openal.txt";
    constexpr char sPlaybackDevice[] = "PS3 System Audio";
#endif

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    [[maybe_unused]] void waitMilliseconds(unsigned int milliseconds)
    {
#ifdef __PSL1GHT__
        static_cast<void>(sysUsleep(milliseconds * 1000U));
#else
        std::this_thread::sleep_for(std::chrono::milliseconds(milliseconds));
#endif
    }

    void printStage(const char* stage)
    {
        std::printf("OPENMW_PS3_WP445_OPENAL_STAGE %s\n", stage);
        std::fflush(stdout);
    }

    [[maybe_unused]] bool alSucceeded()
    {
        return alGetError() == AL_NO_ERROR;
    }

    [[maybe_unused]] void clearAlErrors()
    {
        while (alGetError() != AL_NO_ERROR)
        {
        }
    }

    [[maybe_unused]] bool extensionContract(ALCdevice* device)
    {
        const bool alExtensions = alIsExtensionPresent("AL_SOFT_events") == AL_TRUE
            && alIsExtensionPresent("AL_SOFT_source_spatialize") == AL_TRUE;
        const bool alcExtensions = alcIsExtensionPresent(device, "ALC_EXT_EFX") == ALC_TRUE
            && alcIsExtensionPresent(device, "ALC_SOFT_HRTF") == ALC_TRUE
            && alcIsExtensionPresent(device, "ALC_SOFT_pause_device") == ALC_TRUE
            && alcIsExtensionPresent(device, "ALC_SOFT_reopen_device") == ALC_TRUE;
        const bool entryPoints = alGetProcAddress("alEventCallbackSOFT") != nullptr
            && alGetProcAddress("alEventControlSOFT") != nullptr
            && alcGetProcAddress(device, "alcDevicePauseSOFT") != nullptr
            && alcGetProcAddress(device, "alcDeviceResumeSOFT") != nullptr
            && alcGetProcAddress(device, "alcReopenDeviceSOFT") != nullptr
            && alcGetProcAddress(device, "alcGetStringiSOFT") != nullptr;
        return alExtensions && alcExtensions && entryPoints;
    }

    [[maybe_unused]] void fillTone(
        std::array<ALshort, sFramesPerBuffer>& samples, int phase)
    {
        // A quiet 375 Hz square wave has an exact 128-frame period at 48 kHz.
        // It exercises non-zero mixing without making the probe intrusive.
        for (int frame = 0; frame < sFramesPerBuffer; ++frame)
            samples[static_cast<std::size_t>(frame)]
                = ((frame + phase) % 128) < 64 ? ALshort{512} : ALshort{-512};
    }

    void printResult(std::FILE* output, const OpenMWPS3OpenAlContractResult& result,
        const char* deviceName)
    {
        std::fprintf(output,
            "openal_result passed=%u static=%u device=%u context=%u frequency=%u "
            "extensions=%u buffer=%u efx=%u queue=%u playback=%u hz=%u "
            "hash=%016llx backend=\"%s\"\n",
            result.passed, result.staticBuildPassed, result.devicePassed,
            result.contextPassed, result.frequencyPassed,
            result.coreExtensionsPassed, result.bufferPassed, result.efxPassed,
            result.queuePassed, result.playbackPassed, result.frequency,
            static_cast<unsigned long long>(result.semanticHash),
            deviceName != nullptr ? deviceName : "");
    }

    void writeResult(const OpenMWPS3OpenAlContractResult& result, const char* deviceName)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(sResultPath, "wb");
        if (file == nullptr)
            return;
        printResult(file, result, deviceName);
        std::fprintf(file, "OPENMW_PS3_WP445_OPENAL_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        static_cast<void>(result);
        static_cast<void>(deviceName);
#endif
    }
}

OpenMWPS3OpenAlContractResult openmwPs3RunOpenAlContract()
{
    OpenMWPS3OpenAlContractResult result;
#ifdef AL_LIBTYPE_STATIC
    result.staticBuildPassed = 1;
#endif

    ALCdevice* device = nullptr;
    ALCcontext* context = nullptr;
    ALuint source = 0;
    std::array<ALuint, sBufferCount> buffers{};
    ALuint effect = 0;
    ALuint filter = 0;
    ALuint slot = 0;
    std::array<char, 128> deviceName{};

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 1
    printStage("device");
#ifdef __PSL1GHT__
    // Naming the backend makes the Cell contract fail closed instead of
    // allowing OpenAL Soft's always-built null fallback to satisfy the probe.
    device = alcOpenDevice(sPlaybackDevice);
#else
    device = alcOpenDevice(nullptr);
#endif
    result.devicePassed = device != nullptr ? 1U : 0U;
    if (device != nullptr)
    {
        const char* name = alcGetString(device, ALC_DEVICE_SPECIFIER);
        if (name != nullptr)
            ::snprintf(deviceName.data(), deviceName.size(), "%s", name);
    }
#else
    result.devicePassed = 1;
#endif

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 2
    if (device != nullptr)
    {
        printStage("context");
        const std::array<ALCint, 3> attributes{{ALC_FREQUENCY, sSampleRate, 0}};
        context = alcCreateContext(device, attributes.data());
        result.contextPassed = context != nullptr
                && alcMakeContextCurrent(context) == ALC_TRUE
            ? 1U
            : 0U;
        if (result.contextPassed != 0)
        {
            ALCint frequency = 0;
            alcGetIntegerv(device, ALC_FREQUENCY, 1, &frequency);
            result.frequency = frequency > 0 ? static_cast<std::uint32_t>(frequency) : 0U;
            result.frequencyPassed = frequency == sSampleRate ? 1U : 0U;
            const char* version = reinterpret_cast<const char*>(alGetString(AL_VERSION));
            const char* renderer = reinterpret_cast<const char*>(alGetString(AL_RENDERER));
            result.contextPassed = version != nullptr && std::strncmp(version, "1.1", 3) == 0
                    && renderer != nullptr && std::strstr(renderer, "OpenAL Soft") != nullptr
                ? 1U
                : 0U;
        }
    }
#else
    result.contextPassed = 1;
    result.frequencyPassed = 1;
    result.frequency = sSampleRate;
#endif

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 3
    if (result.contextPassed != 0)
    {
        printStage("extensions");
        result.coreExtensionsPassed = extensionContract(device) ? 1U : 0U;
    }
#else
    result.coreExtensionsPassed = 1;
#endif

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 4
    if (result.contextPassed != 0)
    {
        printStage("objects");
        clearAlErrors();
        alGenSources(1, &source);
        alGenBuffers(sBufferCount, buffers.data());
        std::array<ALshort, sFramesPerBuffer> samples{};
        for (int index = 0; index < sBufferCount; ++index)
        {
            fillTone(samples, index * 32);
            alBufferData(buffers[static_cast<std::size_t>(index)], AL_FORMAT_MONO16,
                samples.data(), static_cast<ALsizei>(samples.size() * sizeof(ALshort)),
                sSampleRate);
        }
        ALint size = 0;
        ALint frequency = 0;
        alGetBufferi(buffers.front(), AL_SIZE, &size);
        alGetBufferi(buffers.front(), AL_FREQUENCY, &frequency);
        result.bufferPassed = source != 0 && buffers.front() != 0
                && size == static_cast<ALint>(samples.size() * sizeof(ALshort))
                && frequency == sSampleRate && alSucceeded()
            ? 1U
            : 0U;

        clearAlErrors();
        alGenEffects(1, &effect);
        alEffecti(effect, AL_EFFECT_TYPE, AL_EFFECT_REVERB);
        alEffectf(effect, AL_REVERB_GAIN, 0.25F);
        alGenFilters(1, &filter);
        alFilteri(filter, AL_FILTER_TYPE, AL_FILTER_LOWPASS);
        alFilterf(filter, AL_LOWPASS_GAINHF, 0.75F);
        alGenAuxiliaryEffectSlots(1, &slot);
        alAuxiliaryEffectSloti(slot, AL_EFFECTSLOT_EFFECT, static_cast<ALint>(effect));
        alSource3i(source, AL_AUXILIARY_SEND_FILTER, static_cast<ALint>(slot), 0,
            static_cast<ALint>(filter));
        alSource3f(source, AL_POSITION, 1.0F, 0.0F, -2.0F);
        alSourcei(source, AL_SOURCE_SPATIALIZE_SOFT, AL_AUTO_SOFT);
        result.efxPassed = effect != 0 && filter != 0 && slot != 0 && alSucceeded()
            ? 1U
            : 0U;
    }
#else
    result.bufferPassed = 1;
    result.efxPassed = 1;
#endif

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 5
    if (result.bufferPassed != 0 && result.efxPassed != 0)
    {
        printStage("playback");
        clearAlErrors();
        alSourceQueueBuffers(source, sBufferCount, buffers.data());
        ALint queued = 0;
        alGetSourcei(source, AL_BUFFERS_QUEUED, &queued);
        result.queuePassed = queued == sBufferCount && alSucceeded() ? 1U : 0U;
        alSourcePlay(source);
        ALint processed = 0;
        for (unsigned int attempt = 0; attempt < 300 && processed == 0; ++attempt)
        {
            waitMilliseconds(10);
            alGetSourcei(source, AL_BUFFERS_PROCESSED, &processed);
        }
        result.playbackPassed = processed > 0 && alSucceeded() ? 1U : 0U;
    }
#else
    result.queuePassed = 1;
    result.playbackPassed = 1;
#endif

    if (source != 0)
    {
        alSourceStop(source);
        ALint queued = 0;
        alGetSourcei(source, AL_BUFFERS_QUEUED, &queued);
        while (queued-- > 0)
        {
            ALuint buffer = 0;
            alSourceUnqueueBuffers(source, 1, &buffer);
        }
        alDeleteSources(1, &source);
    }
    if (slot != 0)
        alDeleteAuxiliaryEffectSlots(1, &slot);
    if (filter != 0)
        alDeleteFilters(1, &filter);
    if (effect != 0)
        alDeleteEffects(1, &effect);
    if (buffers.front() != 0)
        alDeleteBuffers(sBufferCount, buffers.data());
    if (context != nullptr)
    {
        alcMakeContextCurrent(nullptr);
        alcDestroyContext(context);
    }
    if (device != nullptr)
        alcCloseDevice(device);

#if OPENMW_PS3_OPENAL_STARTUP_LEVEL >= 5
    result.passed = result.staticBuildPassed != 0 && result.devicePassed != 0
            && result.contextPassed != 0 && result.frequencyPassed != 0
            && result.coreExtensionsPassed != 0 && result.bufferPassed != 0
            && result.efxPassed != 0 && result.queuePassed != 0
            && result.playbackPassed != 0
        ? 1U
        : 0U;
#else
    result.passed = 0;
#endif

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.staticBuildPassed);
    hashU32(result.semanticHash, result.devicePassed);
    hashU32(result.semanticHash, result.contextPassed);
    hashU32(result.semanticHash, result.frequencyPassed);
    hashU32(result.semanticHash, result.coreExtensionsPassed);
    hashU32(result.semanticHash, result.bufferPassed);
    hashU32(result.semanticHash, result.efxPassed);
    hashU32(result.semanticHash, result.queuePassed);
    hashU32(result.semanticHash, result.playbackPassed);
    hashU32(result.semanticHash, result.frequency);

    printStage("complete");
    printResult(stdout, result, deviceName.data());
    writeResult(result, deviceName.data());
    return result;
}

int main()
{
    std::printf("OPENMW_PS3_WP445_OPENAL schema=1\n");
    const OpenMWPS3OpenAlContractResult result = openmwPs3RunOpenAlContract();
    std::printf("OPENMW_PS3_WP445_OPENAL_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
