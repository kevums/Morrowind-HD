#include <cassert>
#include <cerrno>
#include <cstdio>
#include <cstring>

#include <platform/ps3/diagnostics/NewGameProgress.hpp>

extern void secondTranslationUnit();
static const char* destination;
static bool allOpenFailures;
static bool firstOpenFailure;
static unsigned clocks, opens, closes;

long long sysGetSystemTime()
{
    errno = EIO;
    return static_cast<long long>(++clocks) * 100;
}

extern "C" std::FILE* __real_fopen(const char*, const char*);
extern "C" int __real_fclose(std::FILE*);
extern "C" std::FILE* __wrap_fopen(const char* path, const char* mode)
{
    assert(std::strcmp(path, "/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt") == 0);
    ++opens;
    const bool needsTruncation = allOpenFailures || opens == 1 || (firstOpenFailure && opens == 2);
    assert(std::strcmp(mode, needsTruncation ? "w" : "a") == 0);
    if (allOpenFailures || opens == (firstOpenFailure ? 1U : 2U))
    {
        errno = ENOSPC;
        return nullptr;
    }
    return __real_fopen(destination, mode);
}

extern "C" int __wrap_fclose(std::FILE* file)
{
    ++closes;
    const int result = __real_fclose(file);
    if (closes == 2)
    {
        errno = EIO;
        return EOF;
    }
    return result;
}

int main(int argc, char** argv)
{
    assert(argc == 3);
    destination = argv[1];
    allOpenFailures = std::strcmp(argv[2], "fail") == 0;
    firstOpenFailure = std::strcmp(argv[2], "recover") == 0;
    for (unsigned i = 0; i < 128; ++i)
    {
        errno = ERANGE;
        if (i % 2)
            secondTranslationUnit();
        else
            OPENMW_PS3_NEW_GAME_STAGE("first_translation_unit");
        assert(errno == ERANGE);
    }
    assert(clocks == 96 && opens == 96);
    assert(closes == (allOpenFailures ? 0 : 95));
    std::puts("WP1375_HELPER_PASS cross_translation_unit_limit=1 errno_preserved=1");
}
