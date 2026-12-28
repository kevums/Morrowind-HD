#include "FfmpegContract.hpp"

extern "C"
{
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/channel_layout.h>
#include <libavutil/error.h>
#include <libavutil/mem.h>
#include <libavutil/tx.h>
#include <libavutil/version.h>
#include <libswresample/swresample.h>
#include <libswscale/swscale.h>
}

#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <limits>
#include <vector>

#ifndef OPENMW_PS3_FFMPEG_BINK_PATH
#define OPENMW_PS3_FFMPEG_BINK_PATH ""
#endif
#ifndef OPENMW_PS3_FFMPEG_MP3_PATH
#define OPENMW_PS3_FFMPEG_MP3_PATH ""
#endif
#ifndef OPENMW_PS3_FFMPEG_WAV_PATH
#define OPENMW_PS3_FFMPEG_WAV_PATH ""
#endif

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);
    constexpr std::uint32_t sVideoFrameLimit = 30;
    constexpr std::uint32_t sAudioFrameLimit = 128;
    constexpr int sIoBufferBytes = 32768;

    struct FileInput
    {
        std::FILE* file = nullptr;
        std::int64_t size = 0;
        std::uint64_t bytesRead = 0;
        std::uint32_t seeks = 0;
    };

    struct Decoder
    {
        int streamIndex = -1;
        AVCodecContext* context = nullptr;
        SwsContext* scaler = nullptr;
        SwrContext* resampler = nullptr;
        AVChannelLayout outputLayout = {};
    };

    struct MediaResult
    {
        std::uint32_t passed = 0;
        std::uint32_t videoFrames = 0;
        std::uint32_t videoWidth = 0;
        std::uint32_t videoHeight = 0;
        std::uint32_t audioFrames = 0;
        std::uint32_t audioSamples = 0;
        std::uint32_t audioNonZero = 0;
        std::uint32_t apiErrors = 0;
        std::uint64_t bytesRead = 0;
        std::uint64_t audioAbsSum = 0;
        std::uint64_t videoHash = sFnvOffset;
        std::uint64_t audioHash = sFnvOffset;
    };

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    void hashBytes(std::uint64_t& hash, const std::uint8_t* bytes,
        std::size_t size)
    {
        for (std::size_t index = 0; index < size; ++index)
        {
            hash ^= bytes[index];
            hash *= sFnvPrime;
        }
    }

    void inspectSamples(MediaResult& result, const std::uint8_t* bytes,
        std::size_t samples)
    {
        for (std::size_t sample = 0; sample < samples; ++sample)
        {
            std::int16_t value = 0;
            std::memcpy(&value, bytes + sample * sizeof(value), sizeof(value));
            hashU32(result.audioHash, static_cast<std::uint16_t>(value));
            const std::int32_t wide = value;
            const std::uint32_t magnitude = static_cast<std::uint32_t>(
                wide < 0 ? -wide : wide);
            if (magnitude != 0)
                ++result.audioNonZero;
            result.audioAbsSum += magnitude;
        }
    }

    bool signalQualityContract(const MediaResult& result)
    {
        return result.audioSamples != 0
            && static_cast<std::uint64_t>(result.audioNonZero) * 100
                >= result.audioSamples
            && result.audioAbsSum >= result.audioSamples;
    }

    void traceError(const char* phase, int error)
    {
        std::array<char, AV_ERROR_MAX_STRING_SIZE> text = {};
        av_strerror(error, text.data(), text.size());
        std::printf("ffmpeg_phase phase=%s status=%d name=%s\n", phase,
            error, text.data());
    }

    int readPacket(void* opaque, std::uint8_t* buffer, int bytes)
    {
        FileInput& input = *static_cast<FileInput*>(opaque);
        const std::size_t read = std::fread(buffer, 1,
            static_cast<std::size_t>(bytes), input.file);
        input.bytesRead += read;
        if (read != 0)
            return static_cast<int>(read);
        return std::feof(input.file) != 0 ? AVERROR_EOF : AVERROR(EIO);
    }

    std::int64_t seek(void* opaque, std::int64_t offset, int whence)
    {
        FileInput& input = *static_cast<FileInput*>(opaque);
        if ((whence & AVSEEK_SIZE) != 0)
            return input.size;

        const int cleanWhence = whence & ~AVSEEK_FORCE;
        int origin = SEEK_SET;
        if (cleanWhence == SEEK_CUR)
            origin = SEEK_CUR;
        else if (cleanWhence == SEEK_END)
            origin = SEEK_END;
        else if (cleanWhence != SEEK_SET)
            return AVERROR(EINVAL);
        if (offset < std::numeric_limits<long>::min()
            || offset > std::numeric_limits<long>::max()
            || std::fseek(input.file, static_cast<long>(offset), origin) != 0)
            return AVERROR(EIO);
        const long position = std::ftell(input.file);
        if (position < 0)
            return AVERROR(EIO);
        ++input.seeks;
        return position;
    }

    void closeDecoder(Decoder& decoder)
    {
        sws_freeContext(decoder.scaler);
        swr_free(&decoder.resampler);
        av_channel_layout_uninit(&decoder.outputLayout);
        avcodec_free_context(&decoder.context);
    }

    bool boundedTransformContract()
    {
        AVTXContext* context = nullptr;
        av_tx_fn transform = nullptr;
        const float scale = 1.0F;
        const int status = av_tx_init(&context, &transform, AV_TX_FLOAT_FFT,
            0, 4096, &scale, 0);
        av_tx_uninit(&context);
        return status == AVERROR(EINVAL) && transform == nullptr;
    }

    bool openDecoder(AVFormatContext* format, AVMediaType type,
        Decoder& decoder, AVCodecID expectedCodec)
    {
        const int streamIndex = av_find_best_stream(format, type, -1, -1,
            nullptr, 0);
        if (streamIndex < 0)
        {
            traceError(type == AVMEDIA_TYPE_VIDEO ? "find_video" : "find_audio",
                streamIndex);
            return false;
        }
        AVStream* stream = format->streams[streamIndex];
        if (stream->codecpar->codec_id != expectedCodec)
            return false;
        const AVCodec* codec = avcodec_find_decoder(expectedCodec);
        if (codec == nullptr)
            return false;
        decoder.context = avcodec_alloc_context3(codec);
        if (decoder.context == nullptr)
            return false;
        int status = avcodec_parameters_to_context(decoder.context,
            stream->codecpar);
        if (status < 0)
        {
            traceError("codec_parameters", status);
            return false;
        }
        decoder.context->pkt_timebase = stream->time_base;
        status = avcodec_open2(decoder.context, codec, nullptr);
        if (status < 0)
        {
            traceError("codec_open", status);
            return false;
        }
        decoder.streamIndex = streamIndex;
        return true;
    }

    bool scaleVideo(Decoder& decoder, AVFrame* frame, MediaResult& result)
    {
        if (frame->width <= 0 || frame->height <= 0)
            return false;
        if (decoder.scaler == nullptr)
        {
            decoder.scaler = sws_getContext(frame->width, frame->height,
                static_cast<AVPixelFormat>(frame->format), frame->width,
                frame->height, AV_PIX_FMT_RGBA, SWS_BICUBIC, nullptr, nullptr,
                nullptr);
            if (decoder.scaler == nullptr)
                return false;
        }

        const std::size_t rowBytes = static_cast<std::size_t>(frame->width) * 4;
        std::vector<std::uint8_t> rgba(
            rowBytes * static_cast<std::size_t>(frame->height));
        std::array<std::uint8_t*, 4> output = { rgba.data(), nullptr, nullptr,
            nullptr };
        std::array<int, 4> strides = { static_cast<int>(rowBytes), 0, 0, 0 };
        const int rows = sws_scale(decoder.scaler, frame->data,
            frame->linesize, 0, frame->height, output.data(), strides.data());
        if (rows != frame->height)
            return false;
        hashBytes(result.videoHash, rgba.data(), rgba.size());
        result.videoWidth = static_cast<std::uint32_t>(frame->width);
        result.videoHeight = static_cast<std::uint32_t>(frame->height);
        ++result.videoFrames;
        return true;
    }

    bool resampleAudio(Decoder& decoder, AVFrame* frame, MediaResult& result)
    {
        if (frame->sample_rate <= 0 || frame->ch_layout.nb_channels <= 0)
            return false;
        if (decoder.resampler == nullptr)
        {
            if (av_channel_layout_copy(&decoder.outputLayout,
                    &frame->ch_layout) < 0)
                return false;
            int status = swr_alloc_set_opts2(&decoder.resampler,
                &decoder.outputLayout, AV_SAMPLE_FMT_S16, frame->sample_rate,
                &frame->ch_layout, static_cast<AVSampleFormat>(frame->format),
                frame->sample_rate, 0, nullptr);
            if (status < 0 || decoder.resampler == nullptr)
            {
                traceError("swr_alloc", status);
                return false;
            }
            status = swr_init(decoder.resampler);
            if (status < 0)
            {
                traceError("swr_init", status);
                return false;
            }
        }

        const std::int64_t delayed = swr_get_delay(decoder.resampler,
            frame->sample_rate);
        const int outputSamples = static_cast<int>(av_rescale_rnd(
            delayed + frame->nb_samples, frame->sample_rate,
            frame->sample_rate, AV_ROUND_UP));
        const int channels = decoder.outputLayout.nb_channels;
        if (outputSamples <= 0 || channels <= 0)
            return false;
        std::vector<std::uint8_t> output(static_cast<std::size_t>(outputSamples)
            * static_cast<std::size_t>(channels) * sizeof(std::int16_t));
        std::uint8_t* outputData[] = { output.data() };
        const int converted = swr_convert(decoder.resampler, outputData,
            outputSamples, const_cast<const std::uint8_t**>(frame->extended_data),
            frame->nb_samples);
        if (converted < 0)
        {
            traceError("swr_convert", converted);
            return false;
        }
        const std::size_t convertedValues = static_cast<std::size_t>(converted)
            * static_cast<std::size_t>(channels);
        inspectSamples(result, output.data(), convertedValues);
        result.audioSamples += static_cast<std::uint32_t>(convertedValues);
        ++result.audioFrames;
        return true;
    }

    bool receiveFrames(Decoder& decoder, AVFrame* frame, MediaResult& result,
        bool video)
    {
        while (true)
        {
            const int status = avcodec_receive_frame(decoder.context, frame);
            if (status == AVERROR(EAGAIN) || status == AVERROR_EOF)
                return true;
            if (status < 0)
            {
                traceError(video ? "receive_video" : "receive_audio", status);
                return false;
            }
            const bool passed = video ? scaleVideo(decoder, frame, result)
                                      : resampleAudio(decoder, frame, result);
            av_frame_unref(frame);
            if (!passed)
                return false;
        }
    }

    MediaResult decodeMedia(const char* path, bool expectVideo,
        AVCodecID expectedAudioCodec)
    {
        MediaResult result;
        FileInput input;
        input.file = std::fopen(path, "rb");
        if (input.file == nullptr)
        {
            ++result.apiErrors;
            return result;
        }
        if (std::fseek(input.file, 0, SEEK_END) != 0)
            ++result.apiErrors;
        const long fileBytes = std::ftell(input.file);
        if (fileBytes <= 0 || std::fseek(input.file, 0, SEEK_SET) != 0)
            ++result.apiErrors;
        input.size = fileBytes;

        std::uint8_t* ioBuffer = static_cast<std::uint8_t*>(
            av_malloc(sIoBufferBytes));
        AVIOContext* io = ioBuffer != nullptr
            ? avio_alloc_context(ioBuffer, sIoBufferBytes, 0, &input,
                  readPacket, nullptr, seek)
            : nullptr;
        AVFormatContext* format = avformat_alloc_context();
        Decoder videoDecoder;
        Decoder audioDecoder;
        AVPacket* packet = av_packet_alloc();
        AVFrame* frame = av_frame_alloc();
        if (io == nullptr || format == nullptr || packet == nullptr
            || frame == nullptr || result.apiErrors != 0)
        {
            ++result.apiErrors;
        }
        else
        {
            format->pb = io;
            format->flags |= AVFMT_FLAG_CUSTOM_IO;
            int status = avformat_open_input(&format, nullptr, nullptr, nullptr);
            if (status < 0)
            {
                traceError("format_open", status);
                ++result.apiErrors;
            }
            else
            {
                status = avformat_find_stream_info(format, nullptr);
                if (status < 0)
                {
                    traceError("stream_info", status);
                    ++result.apiErrors;
                }
                const bool videoOpened = !expectVideo
                    || openDecoder(format, AVMEDIA_TYPE_VIDEO, videoDecoder,
                        AV_CODEC_ID_BINKVIDEO);
                const bool audioOpened = openDecoder(format,
                    AVMEDIA_TYPE_AUDIO, audioDecoder, expectedAudioCodec);
                if (!videoOpened || !audioOpened)
                    ++result.apiErrors;

                while (result.apiErrors == 0
                    && av_read_frame(format, packet) >= 0)
                {
                    Decoder* decoder = nullptr;
                    bool video = false;
                    if (packet->stream_index == videoDecoder.streamIndex
                        && result.videoFrames < sVideoFrameLimit)
                    {
                        decoder = &videoDecoder;
                        video = true;
                    }
                    else if (packet->stream_index == audioDecoder.streamIndex
                        && result.audioFrames < sAudioFrameLimit)
                    {
                        decoder = &audioDecoder;
                    }
                    if (decoder != nullptr)
                    {
                        status = avcodec_send_packet(decoder->context, packet);
                        if (status < 0
                            || !receiveFrames(*decoder, frame, result, video))
                        {
                            if (status < 0)
                                traceError(video ? "send_video" : "send_audio",
                                    status);
                            ++result.apiErrors;
                        }
                    }
                    av_packet_unref(packet);
                    if ((!expectVideo || result.videoFrames >= sVideoFrameLimit)
                        && result.audioFrames >= sAudioFrameLimit)
                        break;
                }
                if (result.apiErrors == 0)
                {
                    if (expectVideo && result.videoFrames == 0)
                        ++result.apiErrors;
                    if (result.audioSamples == 0)
                        ++result.apiErrors;
                }
            }
        }

        result.bytesRead = input.bytesRead;
        result.passed = result.apiErrors == 0 ? 1U : 0U;
        av_frame_free(&frame);
        av_packet_free(&packet);
        closeDecoder(videoDecoder);
        closeDecoder(audioDecoder);
        avformat_close_input(&format);
        if (io != nullptr)
            avio_context_free(&io);
        else
            av_free(ioBuffer);
        std::fclose(input.file);
        return result;
    }

    void writeResult(const OpenMWPS3FfmpegContractResult& result)
    {
#if defined(__PSL1GHT__)
        std::FILE* file = std::fopen(
            "/dev_hdd0/tmp/openmw_ps3_wp410_ffmpeg.txt", "wb");
        if (file == nullptr)
            return;
        std::fprintf(file,
            "ffmpeg_result passed=%u version=%u bounded_tx=%u bink=%u "
            "mp3=%u wav=%u "
            "video=%u@%ux%u bink_audio=%u mp3_samples=%u wav_samples=%u "
            "api_errors=%u bytes=%llu hash=%016llx\n",
            result.passed, result.versionPassed, result.boundedTxPassed,
            result.binkPassed, result.mp3Passed, result.wavPassed,
            result.videoFrames, result.videoWidth, result.videoHeight,
            result.binkAudioSamples, result.mp3Samples, result.wavSamples,
            result.apiErrors,
            static_cast<unsigned long long>(result.bytesRead),
            static_cast<unsigned long long>(result.semanticHash));
        std::fprintf(file,
            "ffmpeg_hashes video=%016llx bink_audio=%016llx mp3=%016llx "
            "wav=%016llx\n",
            static_cast<unsigned long long>(result.videoHash),
            static_cast<unsigned long long>(result.binkAudioHash),
            static_cast<unsigned long long>(result.mp3Hash),
            static_cast<unsigned long long>(result.wavHash));
        std::fprintf(file,
            "ffmpeg_audio_stats bink_nonzero=%u bink_abs=%llu "
            "mp3_nonzero=%u mp3_abs=%llu wav_nonzero=%u wav_abs=%llu\n",
            result.binkAudioNonZero,
            static_cast<unsigned long long>(result.binkAudioAbsSum),
            result.mp3NonZero,
            static_cast<unsigned long long>(result.mp3AbsSum),
            result.wavNonZero,
            static_cast<unsigned long long>(result.wavAbsSum));
        std::fprintf(file, "OPENMW_PS3_WP410_FFMPEG_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        (void)result;
#endif
    }
}

OpenMWPS3FfmpegContractResult openmwPs3RunFfmpegContract()
{
    av_log_set_level(AV_LOG_ERROR);
    OpenMWPS3FfmpegContractResult result;
    result.versionPassed = LIBAVCODEC_VERSION_MAJOR == 60
            && (avcodec_version() >> 16) == 60
            && LIBAVFORMAT_VERSION_MAJOR == 60
            && (avformat_version() >> 16) == 60
            && LIBAVUTIL_VERSION_MAJOR == 58
            && (avutil_version() >> 16) == 58
        ? 1U
        : 0U;
    result.boundedTxPassed = boundedTransformContract() ? 1U : 0U;

    const MediaResult bink = decodeMedia(OPENMW_PS3_FFMPEG_BINK_PATH, true,
        AV_CODEC_ID_BINKAUDIO_DCT);
    const MediaResult mp3 = decodeMedia(OPENMW_PS3_FFMPEG_MP3_PATH, false,
        AV_CODEC_ID_MP3);
    const MediaResult wav = decodeMedia(OPENMW_PS3_FFMPEG_WAV_PATH, false,
        AV_CODEC_ID_PCM_S16LE);
    result.binkPassed = bink.passed != 0 && signalQualityContract(bink) ? 1U : 0U;
    result.mp3Passed = mp3.passed != 0 && signalQualityContract(mp3) ? 1U : 0U;
    result.wavPassed = wav.passed != 0 && signalQualityContract(wav) ? 1U : 0U;
    result.videoFrames = bink.videoFrames;
    result.videoWidth = bink.videoWidth;
    result.videoHeight = bink.videoHeight;
    result.binkAudioSamples = bink.audioSamples;
    result.mp3Samples = mp3.audioSamples;
    result.wavSamples = wav.audioSamples;
    result.binkAudioNonZero = bink.audioNonZero;
    result.mp3NonZero = mp3.audioNonZero;
    result.wavNonZero = wav.audioNonZero;
    result.apiErrors = bink.apiErrors + mp3.apiErrors + wav.apiErrors;
    result.bytesRead = bink.bytesRead + mp3.bytesRead + wav.bytesRead;
    result.binkAudioAbsSum = bink.audioAbsSum;
    result.mp3AbsSum = mp3.audioAbsSum;
    result.wavAbsSum = wav.audioAbsSum;
    result.videoHash = bink.videoHash;
    result.binkAudioHash = bink.audioHash;
    result.mp3Hash = mp3.audioHash;
    result.wavHash = wav.audioHash;
    result.passed = result.versionPassed != 0 && result.boundedTxPassed != 0
            && result.binkPassed != 0
            && result.mp3Passed != 0 && result.wavPassed != 0
            && result.videoFrames == sVideoFrameLimit
            && result.videoWidth == 640 && result.videoHeight == 480
            && result.binkAudioSamples != 0 && result.mp3Samples != 0
            && result.wavSamples != 0 && result.apiErrors == 0
        ? 1U
        : 0U;

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.boundedTxPassed);
    hashU32(result.semanticHash, result.binkPassed);
    hashU32(result.semanticHash, result.mp3Passed);
    hashU32(result.semanticHash, result.wavPassed);
    hashU32(result.semanticHash, result.videoFrames);
    hashU32(result.semanticHash, result.videoWidth);
    hashU32(result.semanticHash, result.videoHeight);
    hashU32(result.semanticHash, result.binkAudioSamples);
    hashU32(result.semanticHash, result.mp3Samples);
    hashU32(result.semanticHash, result.wavSamples);
    hashU32(result.semanticHash, result.apiErrors);
    hashU32(result.semanticHash, result.passed);
    return result;
}

int main()
{
    const OpenMWPS3FfmpegContractResult result = openmwPs3RunFfmpegContract();
    std::printf("OPENMW_PS3_WP410_FFMPEG schema=1\n");
    std::printf("ffmpeg_version value=%s license=%s configuration=%s\n",
        av_version_info(), avutil_license(), avutil_configuration());
    std::printf(
        "ffmpeg_result passed=%u version=%u bounded_tx=%u bink=%u mp3=%u "
        "wav=%u "
        "video=%u@%ux%u bink_audio=%u mp3_samples=%u wav_samples=%u "
        "api_errors=%u bytes=%llu hash=%016llx\n",
        result.passed, result.versionPassed, result.boundedTxPassed,
        result.binkPassed, result.mp3Passed, result.wavPassed,
        result.videoFrames, result.videoWidth, result.videoHeight,
        result.binkAudioSamples, result.mp3Samples, result.wavSamples,
        result.apiErrors,
        static_cast<unsigned long long>(result.bytesRead),
        static_cast<unsigned long long>(result.semanticHash));
    std::printf(
        "ffmpeg_hashes video=%016llx bink_audio=%016llx mp3=%016llx "
        "wav=%016llx\n",
        static_cast<unsigned long long>(result.videoHash),
        static_cast<unsigned long long>(result.binkAudioHash),
        static_cast<unsigned long long>(result.mp3Hash),
        static_cast<unsigned long long>(result.wavHash));
    std::printf(
        "ffmpeg_audio_stats bink_nonzero=%u bink_abs=%llu "
        "mp3_nonzero=%u mp3_abs=%llu wav_nonzero=%u wav_abs=%llu\n",
        result.binkAudioNonZero,
        static_cast<unsigned long long>(result.binkAudioAbsSum),
        result.mp3NonZero,
        static_cast<unsigned long long>(result.mp3AbsSum),
        result.wavNonZero,
        static_cast<unsigned long long>(result.wavAbsSum));
    writeResult(result);
    std::printf("OPENMW_PS3_WP410_FFMPEG_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
