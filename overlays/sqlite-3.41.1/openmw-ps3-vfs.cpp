#include "openmw-ps3-vfs.hpp"

#include <sqlite3.h>

#include <algorithm>
#include <array>
#include <cstdint>
#include <stdio.h>
#include <cstring>

#ifdef __PSL1GHT__
#include <lv2/system.h>
#include <sys/file.h>
#include <sys/systime.h>
#else
#include <cerrno>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <unistd.h>
#endif

namespace
{
    constexpr char sVfsName[] = "openmw-ps3";
    constexpr int sMaxPath = 512;
    constexpr std::size_t sMaxLockEntries = 32;

    struct Ps3SqliteFile;

    struct LockEntry
    {
        std::array<char, sMaxPath> path{};
        int references = 0;
        int sharedCount = 0;
        Ps3SqliteFile* reserved = nullptr;
        Ps3SqliteFile* pending = nullptr;
        Ps3SqliteFile* exclusive = nullptr;
    };

    struct Ps3SqliteFile
    {
        sqlite3_file base{};
        int descriptor = -1;
        int lockLevel = SQLITE_LOCK_NONE;
        int openFlags = 0;
        bool deleteOnClose = false;
        LockEntry* lockEntry = nullptr;
        std::array<char, sMaxPath> path{};
    };

    std::array<LockEntry, sMaxLockEntries> sLockEntries{};
    std::uint32_t sTemporaryCounter = 0;

    bool copyText(char* output, std::size_t capacity, const char* text)
    {
        const std::size_t length = std::strlen(text);
        if (length >= capacity)
            return false;
        std::memcpy(output, text, length + 1);
        return true;
    }

    void writeHex8(char* output, std::uint32_t value)
    {
        constexpr char digits[] = "0123456789abcdef";
        for (unsigned int index = 0; index < 8; ++index)
            output[index] = digits[(value >> ((7U - index) * 4U)) & 0xfU];
    }

    sqlite3_mutex* lockRegistryMutex()
    {
        return sqlite3_mutex_alloc(SQLITE_MUTEX_STATIC_APP1);
    }

    bool platformSeek(int descriptor, sqlite3_int64 offset)
    {
#ifdef __PSL1GHT__
        u64 position = 0;
        return offset >= 0
            && sysLv2FsLSeek64(descriptor, static_cast<u64>(offset), SEEK_SET,
                   &position)
                == 0
            && position == static_cast<u64>(offset);
#else
        return offset >= 0 && ::lseek(descriptor, static_cast<off_t>(offset),
                                  SEEK_SET)
                == static_cast<off_t>(offset);
#endif
    }

    int platformRead(int descriptor, void* data, int amount)
    {
#ifdef __PSL1GHT__
        u64 bytesRead = 0;
        if (sysLv2FsRead(descriptor, data, static_cast<u64>(amount), &bytesRead)
            != 0)
            return -1;
        return static_cast<int>(bytesRead);
#else
        return static_cast<int>(::read(descriptor, data,
            static_cast<std::size_t>(amount)));
#endif
    }

    int platformWrite(int descriptor, const void* data, int amount)
    {
#ifdef __PSL1GHT__
        u64 bytesWritten = 0;
        if (sysLv2FsWrite(descriptor, data, static_cast<u64>(amount),
                &bytesWritten)
            != 0)
            return -1;
        return static_cast<int>(bytesWritten);
#else
        return static_cast<int>(::write(descriptor, data,
            static_cast<std::size_t>(amount)));
#endif
    }

    int platformClose(int descriptor)
    {
#ifdef __PSL1GHT__
        return sysLv2FsClose(descriptor);
#else
        return ::close(descriptor);
#endif
    }

    int platformTruncate(int descriptor, sqlite3_int64 size)
    {
#ifdef __PSL1GHT__
        return size >= 0
            ? sysLv2FsFtruncate(descriptor, static_cast<u64>(size))
            : -1;
#else
        return size >= 0
            ? ::ftruncate(descriptor, static_cast<off_t>(size))
            : -1;
#endif
    }

    int platformSync(int descriptor)
    {
#ifdef __PSL1GHT__
        return sysLv2FsFsync(descriptor);
#else
        return ::fsync(descriptor);
#endif
    }

    bool platformFileSize(int descriptor, sqlite3_int64& size)
    {
#ifdef __PSL1GHT__
        sysFSStat status{};
        if (sysLv2FsFStat(descriptor, &status) != 0)
            return false;
        size = static_cast<sqlite3_int64>(status.st_size);
#else
        struct stat status
        {
        };
        if (::fstat(descriptor, &status) != 0)
            return false;
        size = static_cast<sqlite3_int64>(status.st_size);
#endif
        return true;
    }

    bool platformExists(const char* path)
    {
#ifdef __PSL1GHT__
        sysFSStat status{};
        return sysLv2FsStat(path, &status) == 0;
#else
        return ::access(path, F_OK) == 0;
#endif
    }

    int platformDelete(const char* path)
    {
#ifdef __PSL1GHT__
        return sysLv2FsUnlink(path);
#else
        return ::unlink(path);
#endif
    }

    int platformOpen(const char* path, int flags, int& outputFlags)
    {
        const bool requestReadWrite = (flags & SQLITE_OPEN_READWRITE) != 0;
        const bool create = (flags & SQLITE_OPEN_CREATE) != 0;
        const bool exclusive = (flags & SQLITE_OPEN_EXCLUSIVE) != 0;
        int descriptor = -1;
#ifdef __PSL1GHT__
        int openFlags = requestReadWrite ? SYS_O_RDWR : SYS_O_RDONLY;
        if (create)
            openFlags |= SYS_O_CREAT;
        if (exclusive)
            openFlags |= SYS_O_EXCL;
        if (sysLv2FsOpen(path, openFlags, &descriptor, 0666, nullptr, 0) != 0)
            descriptor = -1;
#else
        int openFlags = requestReadWrite ? O_RDWR : O_RDONLY;
        if (create)
            openFlags |= O_CREAT;
        if (exclusive)
            openFlags |= O_EXCL;
        descriptor = ::open(path, openFlags, 0666);
#endif
        if (descriptor >= 0)
        {
            outputFlags = requestReadWrite ? SQLITE_OPEN_READWRITE
                                           : SQLITE_OPEN_READONLY;
            return descriptor;
        }

        if (!requestReadWrite || create)
            return -1;
#ifdef __PSL1GHT__
        if (sysLv2FsOpen(path, SYS_O_RDONLY, &descriptor, 0, nullptr, 0) != 0)
            return -1;
#else
        descriptor = ::open(path, O_RDONLY);
        if (descriptor < 0)
            return -1;
#endif
        outputFlags = SQLITE_OPEN_READONLY;
        return descriptor;
    }

    LockEntry* acquireLockEntry(const char* path)
    {
        sqlite3_mutex* const mutex = lockRegistryMutex();
        sqlite3_mutex_enter(mutex);
        LockEntry* empty = nullptr;
        for (auto& entry : sLockEntries)
        {
            if (entry.references > 0 && std::strcmp(entry.path.data(), path) == 0)
            {
                ++entry.references;
                sqlite3_mutex_leave(mutex);
                return &entry;
            }
            if (empty == nullptr && entry.references == 0)
                empty = &entry;
        }
        if (empty != nullptr)
        {
            empty->path.fill('\0');
            copyText(empty->path.data(), empty->path.size(), path);
            empty->references = 1;
            empty->sharedCount = 0;
            empty->reserved = nullptr;
            empty->pending = nullptr;
            empty->exclusive = nullptr;
        }
        sqlite3_mutex_leave(mutex);
        return empty;
    }

    void releaseLockEntry(Ps3SqliteFile& file)
    {
        if (file.lockEntry == nullptr)
            return;
        sqlite3_mutex* const mutex = lockRegistryMutex();
        sqlite3_mutex_enter(mutex);
        LockEntry& entry = *file.lockEntry;
        if (--entry.references == 0)
        {
            entry.path.fill('\0');
            entry.sharedCount = 0;
            entry.reserved = nullptr;
            entry.pending = nullptr;
            entry.exclusive = nullptr;
        }
        file.lockEntry = nullptr;
        sqlite3_mutex_leave(mutex);
    }

    int vfsUnlock(sqlite3_file* rawFile, int targetLevel);

    int vfsClose(sqlite3_file* rawFile)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        vfsUnlock(rawFile, SQLITE_LOCK_NONE);
        const int closeResult = file.descriptor >= 0
            ? platformClose(file.descriptor)
            : 0;
        file.descriptor = -1;
        releaseLockEntry(file);
        if (file.deleteOnClose && file.path[0] != '\0')
            platformDelete(file.path.data());
        file.base.pMethods = nullptr;
        return closeResult == 0 ? SQLITE_OK : SQLITE_IOERR_CLOSE;
    }

    int vfsRead(sqlite3_file* rawFile, void* data, int amount,
        sqlite3_int64 offset)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (!platformSeek(file.descriptor, offset))
            return SQLITE_IOERR_SEEK;
        auto* output = static_cast<unsigned char*>(data);
        int remaining = amount;
        while (remaining > 0)
        {
            const int read = platformRead(file.descriptor, output, remaining);
            if (read < 0)
                return SQLITE_IOERR_READ;
            if (read == 0)
            {
                std::memset(output, 0, static_cast<std::size_t>(remaining));
                return SQLITE_IOERR_SHORT_READ;
            }
            output += read;
            remaining -= read;
        }
        return SQLITE_OK;
    }

    int vfsWrite(sqlite3_file* rawFile, const void* data, int amount,
        sqlite3_int64 offset)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (!platformSeek(file.descriptor, offset))
            return SQLITE_IOERR_SEEK;
        const auto* input = static_cast<const unsigned char*>(data);
        int remaining = amount;
        while (remaining > 0)
        {
            const int written = platformWrite(file.descriptor, input, remaining);
            if (written <= 0)
                return SQLITE_IOERR_WRITE;
            input += written;
            remaining -= written;
        }
        return SQLITE_OK;
    }

    int vfsTruncate(sqlite3_file* rawFile, sqlite3_int64 size)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        return platformTruncate(file.descriptor, size) == 0 ? SQLITE_OK
                                                            : SQLITE_IOERR_TRUNCATE;
    }

    int vfsSync(sqlite3_file* rawFile, int)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        return platformSync(file.descriptor) == 0 ? SQLITE_OK
                                                  : SQLITE_IOERR_FSYNC;
    }

    int vfsFileSize(sqlite3_file* rawFile, sqlite3_int64* size)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        return platformFileSize(file.descriptor, *size) ? SQLITE_OK
                                                        : SQLITE_IOERR_FSTAT;
    }

    int vfsLock(sqlite3_file* rawFile, int requestedLevel)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (requestedLevel <= file.lockLevel)
            return SQLITE_OK;
        if (file.lockEntry == nullptr)
            return SQLITE_IOERR_LOCK;

        sqlite3_mutex* const mutex = lockRegistryMutex();
        sqlite3_mutex_enter(mutex);
        LockEntry& entry = *file.lockEntry;
        int result = SQLITE_OK;
        if (requestedLevel == SQLITE_LOCK_SHARED)
        {
            if ((entry.exclusive != nullptr && entry.exclusive != &file)
                || (entry.pending != nullptr && entry.pending != &file))
                result = SQLITE_BUSY;
            else if (file.lockLevel < SQLITE_LOCK_SHARED)
                ++entry.sharedCount;
        }
        else if (requestedLevel == SQLITE_LOCK_RESERVED)
        {
            if (file.lockLevel < SQLITE_LOCK_SHARED
                || (entry.reserved != nullptr && entry.reserved != &file))
                result = SQLITE_BUSY;
            else
                entry.reserved = &file;
        }
        else if (requestedLevel == SQLITE_LOCK_PENDING)
        {
            if (file.lockLevel < SQLITE_LOCK_SHARED
                || (entry.pending != nullptr && entry.pending != &file))
                result = SQLITE_BUSY;
            else
            {
                entry.reserved = &file;
                entry.pending = &file;
            }
        }
        else if (requestedLevel == SQLITE_LOCK_EXCLUSIVE)
        {
            const int ownShared = file.lockLevel >= SQLITE_LOCK_SHARED ? 1 : 0;
            if (file.lockLevel < SQLITE_LOCK_SHARED
                || (entry.exclusive != nullptr && entry.exclusive != &file)
                || (entry.pending != nullptr && entry.pending != &file)
                || entry.sharedCount > ownShared)
                result = SQLITE_BUSY;
            else
            {
                entry.reserved = &file;
                entry.pending = &file;
                entry.exclusive = &file;
            }
        }
        else
            result = SQLITE_IOERR_LOCK;

        if (result == SQLITE_OK)
            file.lockLevel = requestedLevel;
        sqlite3_mutex_leave(mutex);
        return result;
    }

    int vfsUnlock(sqlite3_file* rawFile, int targetLevel)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (targetLevel >= file.lockLevel || file.lockEntry == nullptr)
            return SQLITE_OK;
        sqlite3_mutex* const mutex = lockRegistryMutex();
        sqlite3_mutex_enter(mutex);
        LockEntry& entry = *file.lockEntry;
        if (targetLevel < SQLITE_LOCK_EXCLUSIVE && entry.exclusive == &file)
            entry.exclusive = nullptr;
        if (targetLevel < SQLITE_LOCK_PENDING && entry.pending == &file)
            entry.pending = nullptr;
        if (targetLevel < SQLITE_LOCK_RESERVED && entry.reserved == &file)
            entry.reserved = nullptr;
        if (targetLevel < SQLITE_LOCK_SHARED
            && file.lockLevel >= SQLITE_LOCK_SHARED && entry.sharedCount > 0)
            --entry.sharedCount;
        file.lockLevel = targetLevel;
        sqlite3_mutex_leave(mutex);
        return SQLITE_OK;
    }

    int vfsCheckReservedLock(sqlite3_file* rawFile, int* reserved)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (file.lockEntry == nullptr)
            return SQLITE_IOERR_CHECKRESERVEDLOCK;
        sqlite3_mutex* const mutex = lockRegistryMutex();
        sqlite3_mutex_enter(mutex);
        const LockEntry& entry = *file.lockEntry;
        *reserved = entry.reserved != nullptr || entry.pending != nullptr
                || entry.exclusive != nullptr
            ? 1
            : 0;
        sqlite3_mutex_leave(mutex);
        return SQLITE_OK;
    }

    int vfsFileControl(sqlite3_file* rawFile, int operation, void* argument)
    {
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        if (operation == SQLITE_FCNTL_LOCKSTATE)
        {
            *static_cast<int*>(argument) = file.lockLevel;
            return SQLITE_OK;
        }
        if (operation == SQLITE_FCNTL_SYNC)
            return vfsSync(rawFile, SQLITE_SYNC_NORMAL);
        return SQLITE_NOTFOUND;
    }

    int vfsSectorSize(sqlite3_file*)
    {
        return 4096;
    }

    int vfsDeviceCharacteristics(sqlite3_file*)
    {
        return 0;
    }

    const sqlite3_io_methods sIoMethods{
        1,
        &vfsClose,
        &vfsRead,
        &vfsWrite,
        &vfsTruncate,
        &vfsSync,
        &vfsFileSize,
        &vfsLock,
        &vfsUnlock,
        &vfsCheckReservedLock,
        &vfsFileControl,
        &vfsSectorSize,
        &vfsDeviceCharacteristics,
        nullptr,
        nullptr,
        nullptr,
        nullptr,
        nullptr,
        nullptr,
    };

    std::uint64_t currentUnixMilliseconds()
    {
#ifdef __PSL1GHT__
        u64 seconds = 0;
        u64 nanoseconds = 0;
        if (sysGetCurrentTime(&seconds, &nanoseconds) != 0)
            return 0;
        return seconds * UINT64_C(1000) + nanoseconds / UINT64_C(1000000);
#else
        timeval value{};
        if (::gettimeofday(&value, nullptr) != 0)
            return 0;
        return static_cast<std::uint64_t>(value.tv_sec) * UINT64_C(1000)
            + static_cast<std::uint64_t>(value.tv_usec / 1000);
#endif
    }

    void fallbackRandomness(void* output, int amount)
    {
        auto* bytes = static_cast<unsigned char*>(output);
        std::uint64_t state = currentUnixMilliseconds()
            ^ (static_cast<std::uint64_t>(++sTemporaryCounter) << 32)
            ^ UINT64_C(0x9e3779b97f4a7c15);
        for (int index = 0; index < amount; ++index)
        {
            state ^= state << 13;
            state ^= state >> 7;
            state ^= state << 17;
            bytes[index] = static_cast<unsigned char>(state >> 24);
        }
    }

    int vfsRandomness(sqlite3_vfs*, int amount, char* output)
    {
#ifdef __PSL1GHT__
        if (sysGetRandomNumber(output, static_cast<u64>(amount)) != 0)
            fallbackRandomness(output, amount);
#else
        const int descriptor = ::open("/dev/urandom", O_RDONLY);
        int received = descriptor >= 0 ? platformRead(descriptor, output, amount)
                                       : -1;
        if (descriptor >= 0)
            platformClose(descriptor);
        if (received != amount)
            fallbackRandomness(output, amount);
#endif
        return amount;
    }

    int makeTemporaryPath(char* output, std::size_t capacity)
    {
        std::uint32_t random = 0;
        vfsRandomness(nullptr, sizeof(random),
            reinterpret_cast<char*>(&random));
#ifdef __PSL1GHT__
        constexpr char prefix[] = "/dev_hdd0/tmp/openmw-sqlite";
#else
        constexpr char prefix[] = "/tmp/openmw-sqlite";
#endif
        constexpr std::size_t suffixLength = 1 + 8 + 1 + 8 + 4;
        const std::size_t prefixLength = sizeof(prefix) - 1;
        if (prefixLength + suffixLength >= capacity)
            return SQLITE_CANTOPEN;
        std::memcpy(output, prefix, prefixLength);
        std::size_t position = prefixLength;
        output[position++] = '-';
        writeHex8(output + position, random);
        position += 8;
        output[position++] = '-';
        writeHex8(output + position, ++sTemporaryCounter);
        position += 8;
        std::memcpy(output + position, ".tmp", 5);
        return SQLITE_OK;
    }

    int vfsOpen(sqlite3_vfs*, const char* name, sqlite3_file* rawFile, int flags,
        int* outputFlags)
    {
        std::memset(rawFile, 0, sizeof(Ps3SqliteFile));
        auto& file = *reinterpret_cast<Ps3SqliteFile*>(rawFile);
        file.descriptor = -1;
        file.openFlags = flags;
        file.deleteOnClose = (flags & SQLITE_OPEN_DELETEONCLOSE) != 0;

        if (name == nullptr)
        {
            if (makeTemporaryPath(file.path.data(), file.path.size()) != SQLITE_OK)
                return SQLITE_CANTOPEN;
            name = file.path.data();
            flags |= SQLITE_OPEN_CREATE | SQLITE_OPEN_READWRITE
                | SQLITE_OPEN_EXCLUSIVE | SQLITE_OPEN_DELETEONCLOSE;
            file.deleteOnClose = true;
        }
        else if (std::strlen(name) >= file.path.size())
            return SQLITE_CANTOPEN;
        else
            copyText(file.path.data(), file.path.size(), name);

        int actualFlags = 0;
        file.descriptor = platformOpen(name, flags, actualFlags);
        if (file.descriptor < 0)
            return SQLITE_CANTOPEN;
        file.lockEntry = acquireLockEntry(file.path.data());
        if (file.lockEntry == nullptr)
        {
            platformClose(file.descriptor);
            file.descriptor = -1;
            return SQLITE_CANTOPEN;
        }
        if (outputFlags != nullptr)
            *outputFlags = actualFlags;
        file.base.pMethods = &sIoMethods;
        return SQLITE_OK;
    }

    int vfsDelete(sqlite3_vfs*, const char* name, int)
    {
        if (!platformExists(name))
            return SQLITE_OK;
        return platformDelete(name) == 0 ? SQLITE_OK : SQLITE_IOERR_DELETE;
    }

    int vfsAccess(sqlite3_vfs*, const char* name, int, int* result)
    {
        *result = platformExists(name) ? 1 : 0;
        return SQLITE_OK;
    }

    int vfsFullPathname(sqlite3_vfs*, const char* name, int capacity,
        char* output)
    {
        if (name == nullptr || static_cast<int>(std::strlen(name)) >= capacity)
            return SQLITE_CANTOPEN;
        return copyText(output, static_cast<std::size_t>(capacity), name)
            ? SQLITE_OK
            : SQLITE_CANTOPEN;
    }

    void* vfsDlOpen(sqlite3_vfs*, const char*)
    {
        return nullptr;
    }

    void vfsDlError(sqlite3_vfs*, int capacity, char* output)
    {
        if (capacity > 0)
            copyText(output, static_cast<std::size_t>(capacity),
                "dynamic SQLite extensions are disabled");
    }

    void (*vfsDlSym(sqlite3_vfs*, void*, const char*))(void)
    {
        return nullptr;
    }

    void vfsDlClose(sqlite3_vfs*, void*) {}

    int vfsSleep(sqlite3_vfs*, int microseconds)
    {
        const int bounded = std::max(microseconds, 0);
#ifdef __PSL1GHT__
        sysUsleep(static_cast<u32>(bounded));
#else
        ::usleep(static_cast<useconds_t>(bounded));
#endif
        return bounded;
    }

    int vfsCurrentTimeInt64(sqlite3_vfs*, sqlite3_int64* value)
    {
        constexpr sqlite3_int64 unixEpochJulianMilliseconds
            = INT64_C(210866760000000);
        const std::uint64_t milliseconds = currentUnixMilliseconds();
        if (milliseconds == 0)
            return SQLITE_IOERR;
        *value = unixEpochJulianMilliseconds
            + static_cast<sqlite3_int64>(milliseconds);
        return SQLITE_OK;
    }

    int vfsCurrentTime(sqlite3_vfs* vfs, double* value)
    {
        sqlite3_int64 milliseconds = 0;
        const int result = vfsCurrentTimeInt64(vfs, &milliseconds);
        *value = static_cast<double>(milliseconds) / 86400000.0;
        return result;
    }

    int vfsGetLastError(sqlite3_vfs*, int capacity, char* output)
    {
        if (capacity > 0 && output != nullptr)
            output[0] = '\0';
        return 0;
    }

    sqlite3_vfs sVfs{
        2,
        static_cast<int>(sizeof(Ps3SqliteFile)),
        sMaxPath,
        nullptr,
        sVfsName,
        nullptr,
        &vfsOpen,
        &vfsDelete,
        &vfsAccess,
        &vfsFullPathname,
        &vfsDlOpen,
        &vfsDlError,
        &vfsDlSym,
        &vfsDlClose,
        &vfsRandomness,
        &vfsSleep,
        &vfsCurrentTime,
        &vfsGetLastError,
        &vfsCurrentTimeInt64,
        nullptr,
        nullptr,
        nullptr,
    };
}

const char* openmwPs3SqliteVfsName() noexcept
{
    return sVfsName;
}

extern "C" int sqlite3_os_init(void)
{
    return sqlite3_vfs_register(&sVfs, 1);
}

extern "C" int sqlite3_os_end(void)
{
    return sqlite3_vfs_unregister(&sVfs);
}
