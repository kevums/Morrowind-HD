#if !defined(__PSL1GHT__)
#error "The newlib filesystem compatibility layer is only for PSL1GHT Cell builds"
#endif

#include <cerrno>
#include <cstddef>
#include <sys/stat.h>
#include <unistd.h>

#include <lv2/sysfs.h>

namespace
{
    constexpr long sPs3PathMax = 1024;
    constexpr long sPs3NameMax = 255;
}

extern "C" long pathconf(const char* path, int name)
{
    if (path == nullptr)
    {
        errno = EINVAL;
        return -1;
    }

    switch (name)
    {
        case _PC_NAME_MAX:
            return sPs3NameMax;
        case _PC_PATH_MAX:
            return sPs3PathMax;
        case _PC_FILESIZEBITS:
            return 64;
        case _PC_2_SYMLINKS:
        case _PC_SYMLINK_MAX:
            return 0;
        default:
            errno = EINVAL;
            return -1;
    }
}

extern "C" ssize_t readlink(const char*, char*, std::size_t)
{
    // LV2 exposes no native symbolic-link operation. Matching POSIX's error for
    // a non-symbolic-link path lets std::filesystem fall back predictably.
    errno = EINVAL;
    return -1;
}

extern "C" int fchmod(int descriptor, mode_t mode)
{
    sysFSStat status{};
    if (sysFsFstat(descriptor, &status) != 0)
    {
        errno = EBADF;
        return -1;
    }

    constexpr mode_t permissionMask = 0777;
    if ((static_cast<mode_t>(status.st_mode) & permissionMask)
        == (mode & permissionMask))
        return 0;

    // LV2 provides path-based chmod only; it cannot safely mutate an arbitrary
    // open descriptor without an fd-to-path registry.
    errno = ENOTSUP;
    return -1;
}
