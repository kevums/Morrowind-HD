#include "SqliteContract.hpp"

#include "../../../overlays/sqlite-3.41.1/openmw-ps3-vfs.hpp"

#include <sqlite3.h>

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);

#ifdef __PSL1GHT__
    constexpr char sDatabasePath[] = "/dev_hdd0/tmp/openmw_ps3_wp455.db";
    constexpr char sResultPath[] = "/dev_hdd0/tmp/openmw_ps3_wp455_sqlite.txt";
#else
    constexpr char sDatabasePath[] = "/tmp/openmw_ps3_wp455.db";
#endif

    void hashU32(std::uint64_t& hash, std::uint32_t value)
    {
        for (unsigned int byte = 0; byte < 4; ++byte)
        {
            hash ^= static_cast<std::uint8_t>(value >> (byte * 8));
            hash *= sFnvPrime;
        }
    }

    void printStage(const char* stage)
    {
        std::printf("OPENMW_PS3_WP455_SQLITE_STAGE %s\n", stage);
        std::fflush(stdout);
    }

    [[maybe_unused]] bool execute(sqlite3* database, const char* sql)
    {
        char* message = nullptr;
        const int result = sqlite3_exec(database, sql, nullptr, nullptr, &message);
        sqlite3_free(message);
        return result == SQLITE_OK;
    }

    [[maybe_unused]] int executeResult(sqlite3* database, const char* sql)
    {
        char* message = nullptr;
        const int result = sqlite3_exec(database, sql, nullptr, nullptr, &message);
        sqlite3_free(message);
        return result;
    }

    [[maybe_unused]] bool queryInteger(
        sqlite3* database, const char* sql, sqlite3_int64& value)
    {
        sqlite3_stmt* statement = nullptr;
        const bool prepared
            = sqlite3_prepare_v2(database, sql, -1, &statement, nullptr) == SQLITE_OK;
        const bool row = prepared && sqlite3_step(statement) == SQLITE_ROW
            && sqlite3_column_type(statement, 0) == SQLITE_INTEGER;
        if (row)
            value = sqlite3_column_int64(statement, 0);
        const bool finished = statement == nullptr
            || sqlite3_finalize(statement) == SQLITE_OK;
        return row && finished;
    }

    [[maybe_unused]] bool queryText(
        sqlite3* database, const char* sql, const char* expected)
    {
        sqlite3_stmt* statement = nullptr;
        const bool prepared
            = sqlite3_prepare_v2(database, sql, -1, &statement, nullptr) == SQLITE_OK;
        const bool row = prepared && sqlite3_step(statement) == SQLITE_ROW
            && sqlite3_column_type(statement, 0) == SQLITE_TEXT;
        const auto* text = row ? sqlite3_column_text(statement, 0) : nullptr;
        const bool matched = text != nullptr
            && std::strcmp(reinterpret_cast<const char*>(text), expected) == 0;
        const bool finished = statement == nullptr
            || sqlite3_finalize(statement) == SQLITE_OK;
        return matched && finished;
    }

    [[maybe_unused]] bool insertContractRow(sqlite3* database, int id)
    {
        constexpr char sql[]
            = "INSERT INTO navmesh(id, tile, height, worldspace, payload) "
              "VALUES(?1, ?2, ?3, ?4, ?5);";
        constexpr sqlite3_int64 tile = INT64_C(81985529216486895);
        constexpr std::array<unsigned char, 5> payload{{0x00, 0x01, 0x7f, 0x80,
            0xff}};
        sqlite3_stmt* statement = nullptr;
        bool passed = sqlite3_prepare_v2(database, sql, -1, &statement, nullptr)
            == SQLITE_OK;
        passed = passed && sqlite3_bind_int(statement, 1, id) == SQLITE_OK;
        passed = passed && sqlite3_bind_int64(statement, 2, tile) == SQLITE_OK;
        passed = passed && sqlite3_bind_double(statement, 3, 42.25) == SQLITE_OK;
        passed = passed
            && sqlite3_bind_text(statement, 4, "Balmora", 7, SQLITE_STATIC)
                == SQLITE_OK;
        passed = passed
            && sqlite3_bind_blob(statement, 5, payload.data(), payload.size(),
                   SQLITE_STATIC)
                == SQLITE_OK;
        passed = passed && sqlite3_step(statement) == SQLITE_DONE;
        passed = (statement == nullptr || sqlite3_finalize(statement) == SQLITE_OK)
            && passed;
        return passed;
    }

    [[maybe_unused]] bool checkContractRow(
        sqlite3* database, std::uint32_t& rows)
    {
        constexpr char sql[]
            = "SELECT id, tile, height, worldspace, payload FROM navmesh "
              "ORDER BY id;";
        constexpr sqlite3_int64 tile = INT64_C(81985529216486895);
        constexpr std::array<unsigned char, 5> payload{{0x00, 0x01, 0x7f, 0x80,
            0xff}};
        sqlite3_stmt* statement = nullptr;
        bool passed = sqlite3_prepare_v2(database, sql, -1, &statement, nullptr)
            == SQLITE_OK;
        rows = 0;
        if (passed && sqlite3_step(statement) == SQLITE_ROW)
        {
            ++rows;
            const void* blob = sqlite3_column_blob(statement, 4);
            passed = sqlite3_column_int(statement, 0) == 1
                && sqlite3_column_int64(statement, 1) == tile
                && sqlite3_column_double(statement, 2) == 42.25
                && std::strcmp(reinterpret_cast<const char*>(
                                   sqlite3_column_text(statement, 3)),
                       "Balmora")
                    == 0
                && sqlite3_column_bytes(statement, 4)
                    == static_cast<int>(payload.size())
                && blob != nullptr
                && std::memcmp(blob, payload.data(), payload.size()) == 0;
        }
        else
            passed = false;
        passed = passed && sqlite3_step(statement) == SQLITE_DONE;
        passed = (statement == nullptr || sqlite3_finalize(statement) == SQLITE_OK)
            && passed;
        return passed && rows == 1;
    }

    [[maybe_unused]] bool checkRawHeader(sqlite3_vfs* vfs)
    {
        std::array<unsigned char, 1024> storage{};
        if (vfs == nullptr || vfs->szOsFile > static_cast<int>(storage.size()))
            return false;
        auto* file = reinterpret_cast<sqlite3_file*>(storage.data());
        int outputFlags = 0;
        if (vfs->xOpen(vfs, sDatabasePath, file,
                SQLITE_OPEN_READONLY | SQLITE_OPEN_MAIN_DB, &outputFlags)
            != SQLITE_OK)
            return false;
        std::array<char, 16> header{};
        const bool passed = file->pMethods != nullptr
            && file->pMethods->xRead(file, header.data(), header.size(), 0)
                == SQLITE_OK
            && std::memcmp(header.data(), "SQLite format 3\0", header.size()) == 0
            && (outputFlags & SQLITE_OPEN_READONLY) != 0;
        const bool closed = file->pMethods != nullptr
            && file->pMethods->xClose(file) == SQLITE_OK;
        return passed && closed;
    }

    void printResult(
        std::FILE* output, const OpenMWPS3SqliteContractResult& result)
    {
        std::fprintf(output,
            "sqlite_result passed=%u static=%u version_ok=%u thread=%u vfs=%u "
            "memory=%u file=%u transaction=%u locking=%u integrity=%u "
            "errors=%u cleanup=%u version=%u page_size=%u rows=%u hash=%016llx\n",
            result.passed, result.staticBuildPassed, result.versionPassed,
            result.threadPassed, result.vfsPassed, result.memoryPassed,
            result.filePassed, result.transactionPassed, result.lockingPassed,
            result.integrityPassed, result.errorPassed, result.cleanupPassed,
            result.version, result.pageSize, result.rows,
            static_cast<unsigned long long>(result.semanticHash));
    }

    void writeResult(const OpenMWPS3SqliteContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(sResultPath, "wb");
        if (file == nullptr)
            return;
        printResult(file, result);
        std::fprintf(file, "OPENMW_PS3_WP455_SQLITE_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        static_cast<void>(result);
#endif
    }
}

OpenMWPS3SqliteContractResult openmwPs3RunSqliteContract()
{
    OpenMWPS3SqliteContractResult result;
#ifdef OPENMW_PS3_SQLITE_STATIC
    result.staticBuildPassed = 1;
#endif
    result.version = SQLITE_VERSION_NUMBER;
    sqlite3* memory = nullptr;
    sqlite3* primary = nullptr;
    sqlite3* secondary = nullptr;
    sqlite3_vfs* vfs = nullptr;

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 1
    printStage("runtime_vfs");
    const bool initialized = sqlite3_initialize() == SQLITE_OK;
    vfs = sqlite3_vfs_find(openmwPs3SqliteVfsName());
    result.versionPassed = initialized && SQLITE_VERSION_NUMBER == 3041001
            && sqlite3_libversion_number() == 3041001
            && std::strcmp(sqlite3_libversion(), "3.41.1") == 0
        ? 1U
        : 0U;
    result.threadPassed = initialized && sqlite3_threadsafe() == 1
            && sqlite3_compileoption_used("THREADSAFE=1") != 0
            && sqlite3_compileoption_used("MUTEX_PTHREADS") != 0
        ? 1U
        : 0U;
    result.vfsPassed = vfs != nullptr && sqlite3_vfs_find(nullptr) == vfs
            && vfs->iVersion == 2 && vfs->szOsFile > 0
            && vfs->mxPathname == 512
            && sqlite3_compileoption_used("OMIT_LOAD_EXTENSION") != 0
            && sqlite3_compileoption_used("OMIT_WAL") != 0
            && sqlite3_compileoption_used("MAX_MMAP_SIZE=0") != 0
            && sqlite3_compileoption_used("TEMP_STORE=2") != 0
        ? 1U
        : 0U;
#else
    result.versionPassed = 1;
    result.threadPassed = 1;
    result.vfsPassed = 1;
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 2
    if (result.vfsPassed != 0
        && sqlite3_open_v2(":memory:", &memory,
               SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE,
               openmwPs3SqliteVfsName())
            == SQLITE_OK)
    {
        printStage("memory_sql");
        result.memoryPassed = execute(memory,
            "CREATE TABLE values_table(value INTEGER NOT NULL);"
            "INSERT INTO values_table VALUES(0x123456789abcdef);")
                && queryText(memory,
                    "SELECT CASE WHEN value = 81985529216486895 "
                    "THEN 'ok' ELSE 'bad' END FROM values_table;",
                    "ok")
            ? 1U
            : 0U;
    }
#else
    result.memoryPassed = 1;
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 3
    if (result.vfsPassed != 0)
    {
        printStage("file_transaction");
        vfs->xDelete(vfs, sDatabasePath, 0);
        const bool opened = sqlite3_open_v2(sDatabasePath, &primary,
                                SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE,
                                openmwPs3SqliteVfsName())
            == SQLITE_OK;
        sqlite3_int64 pageSize = 0;
        bool filePassed = opened
            && execute(primary,
                "PRAGMA journal_mode=DELETE;"
                "PRAGMA synchronous=FULL;"
                "CREATE TABLE navmesh("
                "id INTEGER PRIMARY KEY, tile INTEGER NOT NULL, "
                "height REAL NOT NULL, worldspace TEXT NOT NULL, "
                "payload BLOB NOT NULL);")
            && execute(primary, "BEGIN IMMEDIATE;")
            && insertContractRow(primary, 1)
            && execute(primary, "COMMIT;")
            && execute(primary, "BEGIN;") && insertContractRow(primary, 2)
            && execute(primary, "ROLLBACK;")
            && queryInteger(primary, "PRAGMA page_size;", pageSize)
            && pageSize == 4096 && checkContractRow(primary, result.rows)
            && checkRawHeader(vfs);
        result.pageSize = static_cast<std::uint32_t>(pageSize);
        result.filePassed = filePassed ? 1U : 0U;
        result.transactionPassed
            = filePassed && result.rows == 1 ? 1U : 0U;
    }
#else
    result.filePassed = 1;
    result.transactionPassed = 1;
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 4
    if (result.filePassed != 0
        && sqlite3_open_v2(sDatabasePath, &secondary, SQLITE_OPEN_READWRITE,
               openmwPs3SqliteVfsName())
            == SQLITE_OK)
    {
        printStage("locking");
        sqlite3_busy_timeout(primary, 0);
        sqlite3_busy_timeout(secondary, 0);
        const bool firstLocked = execute(primary, "BEGIN IMMEDIATE;");
        const int competing = executeResult(secondary, "BEGIN IMMEDIATE;");
        const bool firstReleased = execute(primary, "ROLLBACK;");
        const bool secondLocked = execute(secondary, "BEGIN IMMEDIATE;");
        const bool secondReleased = execute(secondary, "ROLLBACK;");
        result.lockingPassed = firstLocked
                && (competing == SQLITE_BUSY || competing == SQLITE_LOCKED)
                && firstReleased && secondLocked && secondReleased
            ? 1U
            : 0U;
    }
#else
    result.lockingPassed = 1;
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 5
    if (result.filePassed != 0)
    {
        printStage("integrity");
        result.integrityPassed
            = queryText(primary, "PRAGMA integrity_check;", "ok") ? 1U : 0U;
    }
#else
    result.integrityPassed = 1;
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 6
    printStage("error_cleanup");
    if (primary != nullptr)
    {
        sqlite3_stmt* invalid = nullptr;
        result.errorPassed = sqlite3_prepare_v2(primary,
                "SELECT definitely_missing FROM navmesh;", -1, &invalid,
                nullptr)
                == SQLITE_ERROR
            ? 1U
            : 0U;
        sqlite3_finalize(invalid);
    }
#else
    result.errorPassed = 1;
#endif

    if (secondary != nullptr)
        sqlite3_close_v2(secondary);
    if (primary != nullptr)
        sqlite3_close_v2(primary);
    if (memory != nullptr)
        sqlite3_close_v2(memory);

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 6
    int exists = 1;
    const bool deleted = vfs != nullptr
        && vfs->xDelete(vfs, sDatabasePath, 0) == SQLITE_OK
        && vfs->xAccess(vfs, sDatabasePath, SQLITE_ACCESS_EXISTS, &exists)
            == SQLITE_OK
        && exists == 0;
    const bool shutdown = sqlite3_shutdown() == SQLITE_OK;
    const bool memoryReleased = sqlite3_memory_used() == 0;
    result.cleanupPassed = deleted && shutdown && memoryReleased
        ? 1U
        : 0U;
#else
    result.cleanupPassed = 1;
    if (vfs != nullptr)
        vfs->xDelete(vfs, sDatabasePath, 0);
    sqlite3_shutdown();
#endif

#if OPENMW_PS3_SQLITE_STARTUP_LEVEL >= 6
    result.passed = result.staticBuildPassed != 0 && result.versionPassed != 0
            && result.threadPassed != 0 && result.vfsPassed != 0
            && result.memoryPassed != 0 && result.filePassed != 0
            && result.transactionPassed != 0 && result.lockingPassed != 0
            && result.integrityPassed != 0 && result.errorPassed != 0
            && result.cleanupPassed != 0
        ? 1U
        : 0U;
#else
    result.passed = 0;
#endif

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.staticBuildPassed);
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.threadPassed);
    hashU32(result.semanticHash, result.vfsPassed);
    hashU32(result.semanticHash, result.memoryPassed);
    hashU32(result.semanticHash, result.filePassed);
    hashU32(result.semanticHash, result.transactionPassed);
    hashU32(result.semanticHash, result.lockingPassed);
    hashU32(result.semanticHash, result.integrityPassed);
    hashU32(result.semanticHash, result.errorPassed);
    hashU32(result.semanticHash, result.cleanupPassed);
    hashU32(result.semanticHash, result.version);
    hashU32(result.semanticHash, result.pageSize);
    hashU32(result.semanticHash, result.rows);

    printStage("complete");
    printResult(stdout, result);
    writeResult(result);
    return result;
}

int main()
{
    std::printf("OPENMW_PS3_WP455_SQLITE schema=1\n");
    const OpenMWPS3SqliteContractResult result = openmwPs3RunSqliteContract();
    std::printf("OPENMW_PS3_WP455_SQLITE_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
