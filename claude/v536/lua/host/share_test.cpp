// Host test of SharedCode.hpp with the linked library's own source (Lua 5.4.8, internal assertions on).
// Every script file of a mod folder runs in several sandboxes, once with private copies of its code and once with
// shared code; the two runs must print the same, and the garbage collector's own checks must stay quiet.
extern "C" {
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"
#include "lstate.h"
#include "lfunc.h"
#include "lgc.h"
#include "lstring.h"
#include "lundump.h"
}
#include "../SharedCode.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <map>
#include <random>
#include <string>
#include <vector>

static bool share = false;
extern "C" int __real_luaL_loadbufferx(lua_State*, const char*, size_t, const char*, const char*);
extern "C" int __real_lua_dump(lua_State*, lua_Writer, void*, int);
extern "C" int __wrap_luaL_loadbufferx(lua_State* L, const char* b, size_t n, const char* name, const char* mode)
{
    int status = LUA_OK;
    return ClaudeLua::load(L, b, n, status) ? status : __real_luaL_loadbufferx(L, b, n, name, mode);
}
extern "C" int __wrap_lua_dump(lua_State* L, lua_Writer w, void* d, int strip)
{
    int status = 0;
    return share && ClaudeLua::dump(L, w, d, strip, status) ? status : __real_lua_dump(L, w, d, strip);
}

static int append(lua_State*, const void* p, size_t n, void* out)
{
    static_cast<std::string*>(out)->append(static_cast<const char*>(p), n);
    return 0;
}

#define CHECK(x) ((x) ? void() : (std::printf("FAILED %s:%d %s\n", __FILE__, __LINE__, #x), std::exit(1)))

struct Engine
{
    lua_State* L = luaL_newstate();
    std::map<std::string, std::string> files;     // path -> text
    std::map<std::string, std::string> compiled;  // as mCompiledScripts
    std::string log;
    std::size_t loads = 0;

    // LuaState::loadScriptAndCache
    bool script(const std::string& path)
    {
        ++loads;
        if (auto i = compiled.find(path); i != compiled.end())
            return luaL_loadbufferx(L, i->second.data(), i->second.size(), path.c_str(), "b") == LUA_OK;
        const std::string& text = files.at(path);
        if (luaL_loadbufferx(L, text.data(), text.size(), path.c_str(), "t") != LUA_OK)
            return false;
        std::string bytes;
        CHECK(lua_dump(L, append, &bytes, 0) == 0);
        compiled[path] = bytes;
        return true;
    }
};

static Engine& engine(lua_State* L)
{
    return **static_cast<Engine**>(lua_getextraspace(L));
}

// print and tostring without addresses, so that two runs can be compared
static int say(lua_State* L)
{
    std::string& log = engine(L).log;
    for (int i = 1; i <= lua_gettop(L); ++i)
    {
        const int t = lua_type(L, i);
        if (t == LUA_TSTRING || t == LUA_TNUMBER)
            log += luaL_tolstring(L, i, nullptr), lua_pop(L, 1);
        else
            log += lua_typename(L, t);
        log += '\t';
    }
    log += '\n';
    return 0;
}

static void setEnvironment(lua_State* L, int function, int env)
{
    function = lua_absindex(L, function);
    lua_pushvalue(L, env);
    CHECK(std::string(lua_getupvalue(L, function, 1)) == "_ENV");
    lua_pop(L, 1);
    CHECK(lua_setupvalue(L, function, 1));
}

static int require(lua_State* L)   // upvalues: env, loaded
{
    const std::string name = luaL_checkstring(L, 1);
    lua_getfield(L, lua_upvalueindex(2), name.c_str());
    if (!lua_isnil(L, -1))
        return 1;
    lua_pop(L, 1);
    std::string path = name;
    for (char& c : path)
        c = c == '.' ? '/' : static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    path += ".lua";
    Engine& e = engine(L);
    if (!e.files.count(path))
    {   // a stand-in for the engine's own packages: any field is a callable stand-in again
        lua_getglobal(L, "standin");
        lua_pushvalue(L, -1);
        lua_setfield(L, lua_upvalueindex(2), name.c_str());
        return 1;
    }
    if (!e.script(path))
        return lua_error(L);
    setEnvironment(L, -1, lua_upvalueindex(1));
    lua_pushstring(L, name.c_str());
    lua_call(L, 1, 1);
    lua_pushvalue(L, -1);
    lua_setfield(L, lua_upvalueindex(2), name.c_str());
    return 1;
}

// Scripts written for real objects may loop forever on the stand-ins: stop each call after the same number of steps.
static int steps = 0;
static void stepHook(lua_State* L, lua_Debug*)
{
    if (++steps > 400)
        luaL_error(L, "too long");
}

static const char* const Setup = R"(
local function make() end
local depth = 0
local mt = {}
mt.__index = function(t, k) local v = setmetatable({}, mt); rawset(t, k, v); return v end
mt.__call = function(t, ...) depth = depth + 1; if depth > 1500 then error('too many calls') end
    for i = 1, select('#', ...) do local a = select(i, ...); if type(a) == 'function' and depth < 150 then pcall(a, 1) end end
    return setmetatable({}, mt) end
mt.__len = function() return 0 end
mt.__add = function() return 1 end; mt.__sub = mt.__add; mt.__mul = mt.__add; mt.__div = mt.__add; mt.__unm = mt.__add
mt.__mod = mt.__add; mt.__idiv = mt.__add; mt.__pow = mt.__add
mt.__concat = function() return 's' end
mt.__lt = function() return false end; mt.__le = mt.__lt
standin = setmetatable({}, mt)
function reset() depth = 0 end
)";

// Run every file in `copies` sandboxes, with collector work of random size in between.
static std::vector<std::string> run(const std::map<std::string, std::string>& files, bool shared, unsigned seed, int copies, bool generational,
    std::size_t& bytes, std::size_t& codes, int padding = 0)
{
    share = shared;
    Engine e;
    std::vector<std::string> entries;
    e.files = files;
    lua_State* const L = e.L;
    *static_cast<Engine**>(lua_getextraspace(L)) = &e;
    luaL_openlibs(L);
    lua_gc(L, generational ? LUA_GCGEN : LUA_GCINC, 0, 0, 0);
    lua_register(L, "print", say);
    lua_sethook(L, stepHook, LUA_MASKCOUNT, 1000);
    CHECK(luaL_dostring(L, Setup) == LUA_OK);
    std::mt19937 r(seed);
    lua_newtable(L);   // everything the sandboxes return stays alive, or not
    const int keep = lua_gettop(L);
    std::vector<std::string> names;
    for (const auto& f : files)
        names.push_back(f.first);
    int round = 0;
    std::mt19937 layout(9999 + padding);
    for (int c = 0; c < copies; ++c)
    {
        std::shuffle(names.begin(), names.end(), std::mt19937(seed + c));
        for (const std::string& path : names)
        {
            steps = 0;
            CHECK(luaL_dostring(L, "reset()") == LUA_OK);
            if (!e.script(path))
            {
                e.log += "load: " + std::string(lua_tostring(L, -1)) + "\n";
                lua_pop(L, 1);
                entries.push_back(std::move(e.log));
                e.log.clear();
                continue;
            }
            lua_newtable(L);   // the sandbox
            const int env = lua_gettop(L);
            for (const char* g : { "string", "table", "math", "coroutine", "utf8", "pairs", "ipairs", "next", "select", "type", "tostring",
                     "tonumber", "error", "assert", "pcall", "xpcall", "setmetatable", "rawget", "rawset", "unpack", "print" })
            {
                lua_getglobal(L, g);
                lua_setfield(L, env, g);
            }
            lua_pushvalue(L, env);
            lua_setfield(L, env, "_G");
            lua_pushfstring(L, "%s#%d", path.c_str(), c);
            lua_setfield(L, env, "who");
            lua_pushvalue(L, env);
            lua_newtable(L);
            lua_pushcclosure(L, require, 2);
            lua_setfield(L, env, "require");
            setEnvironment(L, env - 1, env);
            lua_pushvalue(L, env - 1);
            const int status = lua_pcall(L, 0, 1, 0);
            e.log += path + " -> " + std::to_string(status) + " " + (lua_isstring(L, -1) ? lua_tostring(L, -1) : luaL_typename(L, -1)) + "\n";
            // handlers of the interface table, as the engine would call them
            if (lua_istable(L, -1))
                for (const char* part : { "engineHandlers", "eventHandlers" })
                {
                    lua_getfield(L, -1, part);
                    if (lua_istable(L, -1))
                    {
                        std::map<std::string, int> found;
                        for (lua_pushnil(L); lua_next(L, -2); lua_pop(L, 1))
                            if (lua_type(L, -2) == LUA_TSTRING && lua_isfunction(L, -1))
                                found[lua_tostring(L, -2)] = 1;
                        for (const auto& f : found)
                        {
                            steps = 0;
            CHECK(luaL_dostring(L, "reset()") == LUA_OK);
                            lua_getfield(L, -1, f.first.c_str());
                            lua_getglobal(L, "standin");
                            const int s = lua_pcall(L, 1, 0, 0);
                            e.log += "  " + f.first + " " + std::to_string(s);
                            if (s)
                                e.log += std::string(" ") + (lua_isstring(L, -1) ? lua_tostring(L, -1) : "?"), lua_pop(L, 1);
                            e.log += "\n";
                        }
                    }
                    lua_pop(L, 1);
                }
            if (r() % 4)
                lua_rawseti(L, keep, 1 + r() % 200);
            else
                lua_pop(L, 1);
            lua_settop(L, keep);
            switch (r() % 24)
            {
                case 0: lua_gc(L, LUA_GCCOLLECT); break;
                case 1: lua_gc(L, LUA_GCSTEP, static_cast<int>(r() % 64)); break;
                default: break;
            }
            entries.push_back(std::move(e.log));
            e.log.clear();
            if (padding)   // other addresses for whatever comes next
                for (unsigned n = layout() % 40; n; --n)
                    lua_newtable(L), lua_rawseti(L, keep, 300 + layout() % 900);
            if (++round == static_cast<int>(names.size()) * copies / 2)
                e.compiled.clear();   // the scripts are reloaded: LuaState::dropScriptCache
        }
    }
    lua_settop(L, keep);
    lua_gc(L, LUA_GCCOLLECT);
    lua_gc(L, LUA_GCCOLLECT);
    bytes = lua_gc(L, LUA_GCCOUNT) * 1024ull + lua_gc(L, LUA_GCCOUNTB);
    codes = 0;
    for (const auto& f : e.compiled)
        codes += f.second.size();
    lua_close(L);
    return entries;
}

int main(int argc, char** argv)
{
    std::setvbuf(stdout, nullptr, _IOLBF, 0);
    std::map<std::string, std::string> files;
    for (int i = 3; i < argc; ++i)
        for (const auto& f : std::filesystem::recursive_directory_iterator(argv[i]))
            if (f.path().extension() == ".lua")
            {
                std::ifstream in(f.path(), std::ios::binary);
                std::string path = std::filesystem::relative(f.path(), argv[i]).generic_string();
                for (char& c : path)
                    c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
                files[path] = std::string(std::istreambuf_iterator<char>(in), {});
            }
    std::printf("%zu script files\n", files.size());
    CHECK(files.size() > 50);

    {   // the pieces one by one
        lua_State* L = luaL_newstate();
        luaL_openlibs(L);
        share = true;
        const char text[] = "local n = 0; local t = ... ; function up() n = n + 1; return n, who end return up, function() error('here') end";
        std::string ticket, plain;
        CHECK(luaL_loadbufferx(L, text, sizeof(text) - 1, "a file", "t") == LUA_OK);
        CHECK(lua_dump(L, append, &ticket, 0) == 0 && ticket.size() == 16 && lua_gettop(L) == 1);
        CHECK(lua_dump(L, append, &plain, 1) == 0 && plain.size() > 100);   // stripping is a real dump
        lua_settop(L, 0);
        const void* code = nullptr;
        for (int k = 0; k < 3; ++k)
        {
            CHECK(luaL_loadbufferx(L, ticket.data(), ticket.size(), "a file", "b") == LUA_OK && lua_gettop(L) == 1);
            const LClosure* const f = clLvalue(s2v(L->top.p - 1));
            CHECK(code == nullptr || code == f->p);   // one prototype
            code = f->p;
            CHECK(f->nupvalues == 1 && ttistable(f->upvals[0]->v.p));
            lua_pushglobaltable(L);
            CHECK(lua_topointer(L, -1) == hvalue(f->upvals[0]->v.p));   // the globals, as lua_load leaves it
            lua_pop(L, 1);
            lua_newtable(L);
            lua_pushfstring(L, "box%d", k);
            lua_setfield(L, -2, "who");
            lua_getglobal(L, "error");
            lua_setfield(L, -2, "error");
            lua_pushvalue(L, -1);
            lua_setfield(L, LUA_REGISTRYINDEX, k == 0 ? "e0" : k == 1 ? "e1" : "e2");
            lua_setupvalue(L, -2, 1);
            CHECK(lua_pcall(L, 0, 2, 0) == LUA_OK);
            CHECK(lua_pcall(L, 0, 0, 0) == LUA_ERRRUN);
            CHECK(std::string(lua_tostring(L, -1)) == "a file:1: here" || std::string(lua_tostring(L, -1)) == "[string \"a file\"]:1: here");
            lua_settop(L, 0);
        }
        for (int k = 0; k < 6; ++k)   // counters and environments are apart
        {
            lua_getfield(L, LUA_REGISTRYINDEX, k % 3 == 0 ? "e0" : k % 3 == 1 ? "e1" : "e2");
            lua_getfield(L, -1, "up");
            CHECK(lua_pcall(L, 0, 2, 0) == LUA_OK);
            CHECK(lua_tointeger(L, -2) == k / 3 + 1 && std::string(lua_tostring(L, -1)) == "box" + std::to_string(k % 3));
            lua_settop(L, 0);
        }
        // a script's own string.dump gives real code
        CHECK(luaL_dostring(L, "local f = load(string.dump(function(a) return a + 1 end)); assert(f(2) == 3); "
                               "assert(string.dump(function() end):sub(1, 4) == '\\27Lua')") == LUA_OK);
        std::string gone(ticket);
        gone[15] = 77;
        CHECK(luaL_loadbufferx(L, gone.data(), gone.size(), "a file", "b") == LUA_ERRSYNTAX && lua_gettop(L) == 1);
        lua_close(L);
        std::printf("pieces: ok\n");
    }

    const unsigned first = static_cast<unsigned>(std::atoi(argv[1])), seeds = static_cast<unsigned>(std::atoi(argv[2]));
    for (unsigned seed = first; seed < first + seeds; ++seed)
    {
        std::size_t bytes[2], codes[2];
        const bool generational = seed % 3 == 2;
        std::vector<std::vector<std::string>> a;
        for (int layout = 3; layout >= 0; --layout)
            a.push_back(run(files, false, seed, 3, generational, bytes[0], codes[0], layout));
        const std::vector<std::string> b = run(files, true, seed, 3, generational, bytes[1], codes[1]);
        CHECK(a[0].size() == b.size());
        std::size_t unstable = 0, size = 0;
        for (std::size_t i = 0; i < b.size(); ++i)
        {
            bool same = false, stable = true;
            for (const auto& x : a)
                same |= x[i] == b[i], stable &= x[i] == a[0][i];
            unstable += !stable;
            size += b[i].size();
            if (!same)
            {
                std::printf("FAILED seed %u, sandbox %zu:\n--- %s\n+++ %s\n", seed, i, a.back()[i].c_str(), b[i].c_str());
                return 1;
            }
        }
        std::printf("seed %u%s: %zu sandboxes, %zu bytes of output equal (%zu depend on memory layout even without sharing); "
                    "script heap %zu KiB private, %zu KiB shared; compiled text %zu KiB, %zu bytes\n",
            seed, generational ? " (generational)" : "", b.size(), size, unstable, bytes[0] / 1024, bytes[1] / 1024, codes[0] / 1024, codes[1]);
    }
    std::printf("PASS\n");
}
