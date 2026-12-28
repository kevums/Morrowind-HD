// Host test: wave FILE... prints "bytes rate channels hash-of-samples" for a file the new reader takes, "-" for others;
// with --old the reader of 5.35.
#include <cstdio>
#include <fstream>
#include <string>
#include OLD_OR_NEW
int main(int argc, char** argv)
{
    for (int i = 1; i < argc; ++i)
    {
        std::ifstream f(argv[i], std::ios::binary);
        const auto wave = OpenMWPS3::Audio::readPcm16WaveHeader(f);
        if (!wave) { std::printf("-\n"); continue; }
        std::string data(wave->bytes, 0);
        if (!OpenMWPS3::Audio::readPcm16WaveSamples(f, data.data(), data.size())) { std::printf("short\n"); continue; }
        unsigned long long h = 14695981039346656037ull;
        for (unsigned char c : data) h = (h ^ c) * 1099511628211ull;
        std::printf("%zu %d %u %016llx\n", wave->bytes, wave->sampleRate, wave->channels, h);
    }
}
