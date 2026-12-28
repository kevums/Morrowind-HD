// Helpers are extracted from the existing FILE-backed WP410 decoder contract.
#include "media-codec-functions.inc"
#include <cstdarg>

#ifndef WP1415_INTRO_PATH
#define WP1415_INTRO_PATH "/app_home/wp1415-intro.bik"
#endif

namespace
{
    std::FILE* report = nullptr;
    void emit(const char* format, ...)
    {
        va_list args;
        va_start(args, format);
        std::vprintf(format, args);
        va_end(args);
        if (report)
        {
            va_start(args, format);
            std::vfprintf(report, format, args);
            va_end(args);
        }
    }
    bool transformBoundary(AVTXType type, int inverse, int length, bool expected)
    {
        AVTXContext* context = nullptr;
        av_tx_fn function = nullptr;
        const float scale = 1.f;
        const double doubleScale = 1.;
        const void* scalePointer = type == AV_TX_DOUBLE_RDFT
            ? static_cast<const void*>(&doubleScale) : static_cast<const void*>(&scale);
        const int status = av_tx_init(&context, &function, type, inverse, length, scalePointer, 0);
        const bool valid = expected ? status == 0 && context && function
                                    : status == AVERROR(EINVAL) && !context && !function;
        av_tx_uninit(&context);
        emit("WP1415_TRANSFORM type=%d inverse=%d length=%d expected=%d status=%d valid=%d\n",
            static_cast<int>(type), inverse, length, expected ? 1 : 0, status, valid ? 1 : 0);
        return valid;
    }
    bool checkMedia(const char* name, const char* path, bool video, AVCodecID audio,
        std::uint32_t videoLimit, std::uint32_t audioLimit, bool fullAudio)
    {
        emit("WP1415_MEDIA_BEGIN name=%s full_audio=%d video_limit=%u\n",name,fullAudio ? 1 : 0,videoLimit);
        const MediaResult r = decodeMedia(path, video, audio, videoLimit, audioLimit, fullAudio);
        const bool valid = r.passed && signalQualityContract(r)
            && (!video || (r.videoWidth == 640 && r.videoHeight == 480 && r.videoFrames >= 30))
            && (!fullAudio || r.demuxEof);
        emit("WP1415_MEDIA name=%s passed=%d frames=%u width=%u height=%u audio_frames=%u "
            "audio_samples=%u nonzero=%u abs_sum=%llu errors=%u bytes=%llu eof=%u "
            "video_hash=%016llx audio_hash=%016llx\n", name, valid ? 1 : 0, r.videoFrames,
            r.videoWidth,r.videoHeight,r.audioFrames,r.audioSamples,r.audioNonZero,
            static_cast<unsigned long long>(r.audioAbsSum),r.apiErrors,
            static_cast<unsigned long long>(r.bytesRead),r.demuxEof,
            static_cast<unsigned long long>(r.videoHash),static_cast<unsigned long long>(r.audioHash));
        return valid;
    }
}

int main(int argc, char** argv)
{
    std::setvbuf(stdout,nullptr,_IONBF,0);
#if defined(__PSL1GHT__)
    report=std::fopen("/dev_hdd0/tmp/openmw_ps3_wp1415_media_probe.txt","wb");
    if (!report) return 2;
    std::setvbuf(report,nullptr,_IONBF,0);
#endif
    av_log_set_level(AV_LOG_ERROR);
    const bool fullVideo=argc==2 && std::strcmp(argv[1],"--full-video")==0;
    const std::uint32_t unlimited=std::numeric_limits<std::uint32_t>::max();
    emit("OPENMW_PS3_WP1415_MEDIA_BEGIN schema=1 full_video=%d\n",fullVideo ? 1 : 0);
    int failures=0;
    const bool rdft=avcodec_find_decoder(AV_CODEC_ID_BINKAUDIO_RDFT)!=nullptr;
    const bool version=LIBAVCODEC_VERSION_MAJOR==60 && (avcodec_version()>>16)==60
        && (avformat_version()>>16)==60 && (avutil_version()>>16)==58;
    emit("WP1415_REGISTRY rdft=%d version=%d\n",rdft ? 1 : 0,version ? 1 : 0);
    failures += !rdft || !version;
    failures += !boundedTransformContract();
    failures += !transformBoundary(AV_TX_FLOAT_FFT,0,2048,true);
    failures += !transformBoundary(AV_TX_FLOAT_FFT,1,4096,false);
    failures += !transformBoundary(AV_TX_FLOAT_RDFT,1,4096,true);
    failures += !transformBoundary(AV_TX_FLOAT_RDFT,0,4096,false);
    failures += !transformBoundary(AV_TX_FLOAT_RDFT,1,8192,false);
    failures += !transformBoundary(AV_TX_DOUBLE_RDFT,1,4096,false);
    failures += !transformBoundary(AV_TX_INT32_RDFT,1,4096,false);
    failures += !checkMedia("intro",WP1415_INTRO_PATH,true,AV_CODEC_ID_BINKAUDIO_RDFT,
        fullVideo ? unlimited : 30,unlimited,true);
    failures += !checkMedia("dct",OPENMW_PS3_FFMPEG_BINK_PATH,true,AV_CODEC_ID_BINKAUDIO_DCT,30,128,false);
    failures += !checkMedia("mp3",OPENMW_PS3_FFMPEG_MP3_PATH,false,AV_CODEC_ID_MP3,0,unlimited,true);
    failures += !checkMedia("wav",OPENMW_PS3_FFMPEG_WAV_PATH,false,AV_CODEC_ID_PCM_S16LE,0,unlimited,true);
    emit("OPENMW_PS3_WP1415_MEDIA_END failures=%d\n",failures);
    if (report) std::fclose(report);
    return failures ? 1 : 0;
}
