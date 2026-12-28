/**
 * OpenAL cross platform audio library
 * Copyright (C) 2026 OpenMW PS3 contributors
 *
 * This library is free software; you can redistribute it and/or modify it
 * under the terms of the GNU Library General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or (at your
 * option) any later version.
 */

#include "config.h"

#include "ps3.h"

#include <audio/audio.h>
#include <sys/event_queue.h>

#include <atomic>
#include <cstdint>
#include <cstring>
#include <exception>
#include <functional>
#include <thread>

#include "almalloc.h"
#include "core/device.h"
#include "core/helpers.h"
#include "threads.h"

namespace
{
    constexpr char sDeviceName[] = "PS3 System Audio";
    constexpr uint sSampleRate = 48000;
    constexpr uint sUpdateFrames = AUDIO_BLOCK_SAMPLES;

    struct Ps3Backend final : public BackendBase
    {
        explicit Ps3Backend(DeviceBase* device) noexcept
            : BackendBase{device}
        {
        }

        ~Ps3Backend() override;

        int mixerProc();
        void close() noexcept;

        void open(const char* name) override;
        bool reset() override;
        void start() override;
        void stop() override;

        audioPortConfig mConfig{};
        sys_event_queue_t mQueue{};
        sys_ipc_key_t mQueueKey{};
        u32 mPort{};
        std::atomic<bool> mKillNow{true};
        std::thread mThread;
        bool mAudioInitialized{};
        bool mPortOpen{};
        bool mQueueCreated{};
        bool mQueueAttached{};
        bool mPortStarted{};

        DEF_NEWDEL(Ps3Backend)
    };

    Ps3Backend::~Ps3Backend()
    {
        close();
    }

    int Ps3Backend::mixerProc()
    {
        SetRTPriority();
        althrd_setname(MIXER_THREAD_NAME);

        uint writeBlock = 0;
        while (!mKillNow.load(std::memory_order_acquire)
            && mDevice->Connected.load(std::memory_order_acquire))
        {
            sys_event_t event{};
            if (sysEventQueueReceive(mQueue, &event, 20000) != 0)
                continue;
            if (mKillNow.load(std::memory_order_acquire))
                break;

            auto* const audio = reinterpret_cast<float*>(
                static_cast<std::uintptr_t>(mConfig.audioDataStart));
            float* const block = audio
                + writeBlock * mConfig.channelCount * sUpdateFrames;
            mDevice->renderSamples(block, sUpdateFrames, mDevice->channelsFromFmt());
            writeBlock = (writeBlock + 1) % static_cast<uint>(mConfig.numBlocks);
        }
        return 0;
    }

    void Ps3Backend::close() noexcept
    {
        stop();
        if (mQueueAttached)
        {
            static_cast<void>(audioRemoveNotifyEventQueue(mQueueKey));
            mQueueAttached = false;
        }
        if (mQueueCreated)
        {
            static_cast<void>(sysEventQueueDestroy(mQueue, SYS_EVENT_QUEUE_FORCE_DESTROY));
            mQueueCreated = false;
        }
        if (mPortOpen)
        {
            static_cast<void>(audioPortClose(mPort));
            mPortOpen = false;
        }
        if (mAudioInitialized)
        {
            static_cast<void>(audioQuit());
            mAudioInitialized = false;
        }
    }

    void Ps3Backend::open(const char* name)
    {
        if (name != nullptr && std::strcmp(name, sDeviceName) != 0)
            throw al::backend_exception{al::backend_error::NoDevice,
                "Device name \"%s\" not found", name};

        if (audioInit() != 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioInit failed"};
        mAudioInitialized = true;

        audioPortParam params{};
        params.numChannels = AUDIO_PORT_2CH;
        params.numBlocks = AUDIO_BLOCK_8;
        params.attrib = AUDIO_PORT_INITLEVEL;
        params.level = 1.0F;
        if (audioPortOpen(&params, &mPort) != 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioPortOpen failed"};
        mPortOpen = true;

        if (audioGetPortConfig(mPort, &mConfig) != 0
            || mConfig.channelCount != AUDIO_PORT_2CH
            || mConfig.numBlocks != AUDIO_BLOCK_8
            || mConfig.audioDataStart == 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioGetPortConfig returned an invalid port"};

        if (audioCreateNotifyEventQueue(&mQueue, &mQueueKey) != 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioCreateNotifyEventQueue failed"};
        mQueueCreated = true;
        if (audioSetNotifyEventQueue(mQueueKey) != 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioSetNotifyEventQueue failed"};
        mQueueAttached = true;
        static_cast<void>(sysEventQueueDrain(mQueue));

        auto* const audio = reinterpret_cast<float*>(
            static_cast<std::uintptr_t>(mConfig.audioDataStart));
        const std::size_t sampleCount = static_cast<std::size_t>(mConfig.numBlocks)
            * static_cast<std::size_t>(mConfig.channelCount) * sUpdateFrames;
        std::memset(audio, 0, sampleCount * sizeof(float));
        mDevice->DeviceName = sDeviceName;
    }

    bool Ps3Backend::reset()
    {
        mDevice->Frequency = sSampleRate;
        mDevice->FmtChans = DevFmtStereo;
        mDevice->FmtType = DevFmtFloat;
        mDevice->UpdateSize = sUpdateFrames;
        mDevice->BufferSize = sUpdateFrames * static_cast<uint>(mConfig.numBlocks);
        setDefaultChannelOrder();
        return true;
    }

    void Ps3Backend::start()
    {
        if (mPortStarted)
            return;
        if (audioPortStart(mPort) != 0)
            throw al::backend_exception{al::backend_error::DeviceError,
                "audioPortStart failed"};
        mPortStarted = true;
        try
        {
            mKillNow.store(false, std::memory_order_release);
            mThread = std::thread{std::mem_fn(&Ps3Backend::mixerProc), this};
        }
        catch (std::exception& exception)
        {
            mKillNow.store(true, std::memory_order_release);
            static_cast<void>(audioPortStop(mPort));
            mPortStarted = false;
            throw al::backend_exception{al::backend_error::DeviceError,
                "Failed to start PS3 mixer thread: %s", exception.what()};
        }
    }

    void Ps3Backend::stop()
    {
        mKillNow.store(true, std::memory_order_release);
        if (mThread.joinable())
            mThread.join();
        if (mPortStarted)
        {
            static_cast<void>(audioPortStop(mPort));
            mPortStarted = false;
        }
    }
}

bool Ps3BackendFactory::init()
{
    return true;
}

bool Ps3BackendFactory::querySupport(BackendType type)
{
    return type == BackendType::Playback;
}

std::string Ps3BackendFactory::probe(BackendType type)
{
    std::string names;
    if (type == BackendType::Playback)
        names.append(sDeviceName, sizeof(sDeviceName));
    return names;
}

BackendPtr Ps3BackendFactory::createBackend(DeviceBase* device, BackendType type)
{
    if (type == BackendType::Playback)
        return BackendPtr{new Ps3Backend{device}};
    return nullptr;
}

BackendFactory& Ps3BackendFactory::getFactory()
{
    static Ps3BackendFactory factory{};
    return factory;
}
