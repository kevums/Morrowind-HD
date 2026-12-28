#include "LuaContract.hpp"

extern "C"
{
#include <lauxlib.h>
#include <lua.h>
#include <lualib.h>
}

#include <algorithm>
#include <array>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace
{
    constexpr std::uint64_t sFnvOffset = UINT64_C(14695981039346656037);
    constexpr std::uint64_t sFnvPrime = UINT64_C(1099511628211);

#ifdef __PSL1GHT__
    constexpr char sResultPath[] = "/dev_hdd0/tmp/openmw_ps3_wp450_lua.txt";
#endif

    struct AllocatorState
    {
        std::size_t currentBytes = 0;
        std::size_t peakBytes = 0;
        std::uint32_t allocations = 0;
        std::uint32_t reallocations = 0;
        std::uint32_t frees = 0;
        bool invalidAccounting = false;
    };

    struct BytecodeBuffer
    {
        std::array<std::uint8_t, 16384> bytes{};
        std::size_t size = 0;
        bool overflowed = false;
    };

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
        std::printf("OPENMW_PS3_WP450_LUA_STAGE %s\n", stage);
        std::fflush(stdout);
    }

    [[maybe_unused]] void* trackedAllocate(
        void* userData, void* pointer, std::size_t oldSize,
        std::size_t newSize) noexcept
    {
        auto& state = *static_cast<AllocatorState*>(userData);
        if (newSize == 0)
        {
            if (pointer != nullptr)
            {
                if (oldSize > state.currentBytes)
                {
                    state.invalidAccounting = true;
                    state.currentBytes = 0;
                }
                else
                    state.currentBytes -= oldSize;
                ++state.frees;
            }
            std::free(pointer);
            return nullptr;
        }

        const bool wasNull = pointer == nullptr;
        void* const replacement = std::realloc(pointer, newSize);
        if (replacement == nullptr)
            return nullptr;
        if (wasNull)
        {
            state.currentBytes += newSize;
            ++state.allocations;
        }
        else
        {
            if (oldSize > state.currentBytes)
            {
                state.invalidAccounting = true;
                state.currentBytes = newSize;
            }
            else
                state.currentBytes = state.currentBytes - oldSize + newSize;
            ++state.reallocations;
        }
        state.peakBytes = std::max(state.peakBytes, state.currentBytes);
        return replacement;
    }

    [[maybe_unused]] int writeBytecode(lua_State*, const void* data, std::size_t size,
        void* userData)
    {
        auto& buffer = *static_cast<BytecodeBuffer*>(userData);
        if (size > buffer.bytes.size() - buffer.size)
        {
            buffer.overflowed = true;
            return 1;
        }
        std::memcpy(buffer.bytes.data() + buffer.size, data, size);
        buffer.size += size;
        return 0;
    }

    [[maybe_unused]] bool loadAndRun(
        lua_State* state, const char* source, int resultCount)
    {
        const std::size_t size = std::strlen(source);
        return luaL_loadbufferx(state, source, size, "@wp450-contract", "t")
                == LUA_OK
            && lua_pcall(state, 0, resultCount, 0) == LUA_OK;
    }

    [[maybe_unused]] void openLibrary(
        lua_State* state, const char* name, lua_CFunction function)
    {
        luaL_requiref(state, name, function, 1);
        lua_pop(state, 1);
    }

    [[maybe_unused]] bool openRequiredLibraries(lua_State* state)
    {
        openLibrary(state, LUA_GNAME, luaopen_base);
        openLibrary(state, LUA_COLIBNAME, luaopen_coroutine);
        openLibrary(state, LUA_MATHLIBNAME, luaopen_math);
        openLibrary(state, LUA_STRLIBNAME, luaopen_string);
        openLibrary(state, LUA_TABLIBNAME, luaopen_table);
        openLibrary(state, LUA_OSLIBNAME, luaopen_os);
        openLibrary(state, LUA_DBLIBNAME, luaopen_debug);

        constexpr std::array<const char*, 7> names{{
            LUA_GNAME,
            LUA_COLIBNAME,
            LUA_MATHLIBNAME,
            LUA_STRLIBNAME,
            LUA_TABLIBNAME,
            LUA_OSLIBNAME,
            LUA_DBLIBNAME,
        }};
        for (const char* name : names)
        {
            lua_getglobal(state, name);
            const bool table = lua_istable(state, -1) != 0;
            lua_pop(state, 1);
            if (!table)
                return false;
        }
        return lua_gettop(state) == 0;
    }

    [[maybe_unused]] bool checkLanguage(lua_State* state)
    {
        constexpr char source[] = R"lua(
            local values = {1, 2, 3, 4}
            local total = 0
            for index, value in ipairs(values) do
                total = total + ((value << index) ~ (value * 3))
            end
            return total, math.floor(math.sqrt(144)), string.reverse('Cell'),
                0x123456789abcdef, type(os.time()) == 'number',
                type(debug.getinfo(1, 'S')) == 'table'
        )lua";
        if (!loadAndRun(state, source, 6))
            return false;
        const bool passed = lua_isinteger(state, -6) != 0
            && lua_tointeger(state, -6) == 108
            && lua_isinteger(state, -5) != 0
            && lua_tointeger(state, -5) == 12
            && std::strcmp(lua_tostring(state, -4), "lleC") == 0
            && lua_isinteger(state, -3) != 0
            && lua_tointeger(state, -3)
                == static_cast<lua_Integer>(UINT64_C(81985529216486895))
            && lua_toboolean(state, -2) != 0 && lua_toboolean(state, -1) != 0;
        lua_settop(state, 0);
        return passed;
    }

    [[maybe_unused]] bool checkCoroutine(lua_State* state)
    {
        constexpr char source[] = R"lua(
            local thread = coroutine.create(function(value)
                coroutine.yield(value + 2)
                return value * 3
            end)
            local firstOk, first = coroutine.resume(thread, 40)
            local secondOk, second = coroutine.resume(thread)
            return firstOk and secondOk and coroutine.status(thread) == 'dead',
                first, second
        )lua";
        if (!loadAndRun(state, source, 3))
            return false;
        const bool passed = lua_toboolean(state, -3) != 0
            && lua_tointeger(state, -2) == 42
            && lua_tointeger(state, -1) == 120;
        lua_settop(state, 0);
        return passed;
    }

    [[maybe_unused]] bool checkBytecode(
        lua_State* state, std::uint32_t& bytecodeBytes)
    {
        constexpr char source[] = R"lua(
            local packed = string.pack('>I4', 0x89abcdef)
            local unpacked = string.unpack('>I4', packed)
            return ((0x123456789abcdef ~ 0x111111111111111)
                == 0x032547698badcfe) and unpacked == 0x89abcdef
        )lua";
        BytecodeBuffer bytecode;
        if (luaL_loadbufferx(state, source, sizeof(source) - 1,
                "@wp450-bytecode", "t")
                != LUA_OK
            || lua_dump(state, &writeBytecode, &bytecode, 0) != 0
            || bytecode.overflowed || bytecode.size == 0)
        {
            lua_settop(state, 0);
            return false;
        }
        lua_settop(state, 0);
        if (luaL_loadbufferx(state,
                reinterpret_cast<const char*>(bytecode.bytes.data()), bytecode.size,
                "@wp450-bytecode", "b")
                != LUA_OK
            || lua_pcall(state, 0, 1, 0) != LUA_OK)
        {
            lua_settop(state, 0);
            return false;
        }
        const bool passed = lua_toboolean(state, -1) != 0;
        bytecodeBytes = static_cast<std::uint32_t>(bytecode.size);
        lua_settop(state, 0);
        return passed;
    }

    [[maybe_unused]] bool checkErrors(lua_State* state)
    {
        constexpr char syntaxError[] = "return function(";
        const bool syntaxCaught = luaL_loadbufferx(state, syntaxError,
                                      sizeof(syntaxError) - 1, "@wp450-syntax", "t")
                == LUA_ERRSYNTAX
            && lua_isstring(state, -1) != 0;
        lua_settop(state, 0);

        constexpr char runtimeError[] = "local value = nil; return value + 1";
        const bool loaded = luaL_loadbufferx(state, runtimeError,
                                sizeof(runtimeError) - 1, "@wp450-runtime", "t")
            == LUA_OK;
        const bool runtimeCaught = loaded && lua_pcall(state, 0, 0, 0) == LUA_ERRRUN
            && lua_isstring(state, -1) != 0
            && std::strstr(lua_tostring(state, -1), "nil") != nullptr;
        lua_settop(state, 0);
        return syntaxCaught && runtimeCaught;
    }

    void printResult(std::FILE* output, const OpenMWPS3LuaContractResult& result)
    {
        std::fprintf(output,
            "lua_result passed=%u static=%u version_ok=%u abi=%u allocator=%u "
            "libraries=%u language=%u coroutine=%u bytecode=%u errors=%u "
            "released=%u version=%u integer_bits=%u number_bits=%u "
            "bytecode_bytes=%u peak_bytes=%u hash=%016llx\n",
            result.passed, result.staticBuildPassed, result.versionPassed,
            result.abiPassed, result.allocatorPassed, result.librariesPassed,
            result.languagePassed, result.coroutinePassed, result.bytecodePassed,
            result.errorsPassed, result.allocatorReleasedPassed, result.version,
            result.integerBits, result.numberBits, result.bytecodeBytes,
            result.peakBytes,
            static_cast<unsigned long long>(result.semanticHash));
    }

    void writeResult(const OpenMWPS3LuaContractResult& result)
    {
#ifdef __PSL1GHT__
        std::FILE* file = std::fopen(sResultPath, "wb");
        if (file == nullptr)
            return;
        printResult(file, result);
        std::fprintf(file, "OPENMW_PS3_WP450_LUA_END failures=%u\n",
            result.passed != 0 ? 0U : 1U);
        std::fclose(file);
#else
        static_cast<void>(result);
#endif
    }
}

OpenMWPS3LuaContractResult openmwPs3RunLuaContract()
{
    OpenMWPS3LuaContractResult result;
#ifdef OPENMW_PS3_LUA_STATIC
    result.staticBuildPassed = 1;
#endif
    result.version = LUA_VERSION_NUM;
    result.integerBits = sizeof(lua_Integer) * CHAR_BIT;
    result.numberBits = sizeof(lua_Number) * CHAR_BIT;

    AllocatorState allocator;
    lua_State* state = nullptr;

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 1
    printStage("state");
    state = lua_newstate(&trackedAllocate, &allocator);
    if (state != nullptr)
    {
        result.versionPassed = LUA_VERSION_NUM == 504
                && static_cast<int>(lua_version(state)) == 504
                && std::strcmp(LUA_RELEASE, "Lua 5.4.8") == 0
            ? 1U
            : 0U;
        result.abiPassed = result.integerBits == 64 && result.numberBits == 64
            ? 1U
            : 0U;
        result.allocatorPassed = allocator.allocations > 0
                && allocator.currentBytes > 0 && !allocator.invalidAccounting
            ? 1U
            : 0U;
    }
#else
    result.versionPassed = 1;
    result.abiPassed = 1;
    result.allocatorPassed = 1;
#endif

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 2
    if (state != nullptr)
    {
        printStage("libraries");
        result.librariesPassed = openRequiredLibraries(state) ? 1U : 0U;
    }
#else
    result.librariesPassed = 1;
#endif

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 3
    if (state != nullptr && result.librariesPassed != 0)
    {
        printStage("language");
        result.languagePassed = checkLanguage(state) ? 1U : 0U;
    }
#else
    result.languagePassed = 1;
#endif

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 4
    if (state != nullptr && result.librariesPassed != 0)
    {
        printStage("coroutine");
        result.coroutinePassed = checkCoroutine(state) ? 1U : 0U;
    }
#else
    result.coroutinePassed = 1;
#endif

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 5
    if (state != nullptr && result.librariesPassed != 0)
    {
        printStage("bytecode");
        result.bytecodePassed = checkBytecode(state, result.bytecodeBytes) ? 1U : 0U;
    }
#else
    result.bytecodePassed = 1;
#endif

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 6
    if (state != nullptr)
    {
        printStage("error_allocator");
        result.errorsPassed = checkErrors(state) ? 1U : 0U;
        lua_gc(state, LUA_GCCOLLECT);
        result.allocatorPassed = result.allocatorPassed != 0
                && allocator.reallocations > 0 && allocator.frees > 0
                && allocator.peakBytes < 2U * 1024U * 1024U
                && !allocator.invalidAccounting
            ? 1U
            : 0U;
    }
#else
    result.errorsPassed = 1;
#endif

    result.peakBytes = static_cast<std::uint32_t>(allocator.peakBytes);
    if (state != nullptr)
        lua_close(state);
    result.allocatorReleasedPassed
        = allocator.currentBytes == 0 && !allocator.invalidAccounting ? 1U : 0U;

#if OPENMW_PS3_LUA_STARTUP_LEVEL >= 6
    result.passed = result.staticBuildPassed != 0 && result.versionPassed != 0
            && result.abiPassed != 0 && result.allocatorPassed != 0
            && result.librariesPassed != 0 && result.languagePassed != 0
            && result.coroutinePassed != 0 && result.bytecodePassed != 0
            && result.errorsPassed != 0 && result.allocatorReleasedPassed != 0
        ? 1U
        : 0U;
#else
    result.passed = 0;
#endif

    result.semanticHash = sFnvOffset;
    hashU32(result.semanticHash, result.passed);
    hashU32(result.semanticHash, result.staticBuildPassed);
    hashU32(result.semanticHash, result.versionPassed);
    hashU32(result.semanticHash, result.abiPassed);
    hashU32(result.semanticHash, result.allocatorPassed);
    hashU32(result.semanticHash, result.librariesPassed);
    hashU32(result.semanticHash, result.languagePassed);
    hashU32(result.semanticHash, result.coroutinePassed);
    hashU32(result.semanticHash, result.bytecodePassed);
    hashU32(result.semanticHash, result.errorsPassed);
    hashU32(result.semanticHash, result.allocatorReleasedPassed);
    hashU32(result.semanticHash, result.version);
    hashU32(result.semanticHash, result.integerBits);
    hashU32(result.semanticHash, result.numberBits);

    printStage("complete");
    printResult(stdout, result);
    writeResult(result);
    return result;
}

int main()
{
    std::printf("OPENMW_PS3_WP450_LUA schema=1\n");
    const OpenMWPS3LuaContractResult result = openmwPs3RunLuaContract();
    std::printf("OPENMW_PS3_WP450_LUA_END failures=%u\n",
        result.passed != 0 ? 0U : 1U);
    return result.passed != 0 ? 0 : 1;
}
