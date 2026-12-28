// lua_pushcclosure called at random in two script engines that come and go: what lies on the stack afterwards must be the function
// that was asked for, with its own upvalues, whatever was made before.
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
extern "C" {
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"
}
#define CHECK(x) do { if (!(x)) { std::printf("WRONG line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)
static int f0(lua_State* L) { lua_pushinteger(L, 0); return 1; }
static int f1(lua_State* L) { lua_pushvalue(L, lua_upvalueindex(2)); return 1; }
static int f2(lua_State* L) { lua_pushvalue(L, lua_upvalueindex(1)); return 1; }
static lua_CFunction functions[] = { f0, f1, f2 };
static int places[4];
int main(int argc, char** argv)
{
    const unsigned seeds = argc > 1 ? std::atoi(argv[1]) : 20;
    unsigned long done = 0, same = 0;
    for (unsigned seed = 0; seed < seeds; ++seed)
    {
        std::mt19937 rng(seed);
        auto pick = [&](unsigned n) { return rng() % n; };
        lua_State* states[2] = { luaL_newstate(), luaL_newstate() };
        for (int step = 0; step < 60000; ++step)
        {
            lua_State*& home = states[pick(8) == 0];
            if (pick(5000) == 0)
            {
                lua_close(home);
                home = luaL_newstate();
            }
            if (pick(400) == 0) lua_gc(home, LUA_GCCOLLECT, 0);
            lua_State* L = home;
            if (pick(6) == 0) L = lua_newthread(home);   // coroutines share the engine's registry
            const int base = lua_gettop(L);
            const int repeat = 1 + pick(6);
            lua_CFunction f = functions[pick(3)];
            void* p = &places[pick(4)];
            const int kind = pick(8);
            const void* first = nullptr;
            for (int r = 0; r < repeat; ++r)
            {
                int upvalues = 2;
                switch (kind)
                {
                    case 0: upvalues = 0; break;
                    case 1: upvalues = 1; lua_pushlightuserdata(L, p); break;
                    case 2: lua_pushinteger(L, 7); lua_pushlightuserdata(L, p); break;   // no nil
                    case 3: lua_pushnil(L); lua_newuserdatauv(L, 4, 0); break;           // its own data
                    case 4: upvalues = 3; lua_pushnil(L); lua_pushnil(L); lua_pushlightuserdata(L, p); break;
                    default: lua_pushnil(L); lua_pushlightuserdata(L, p); break;
                }
                lua_pushcclosure(L, f, upvalues);
                CHECK(lua_gettop(L) == base + 1 && lua_type(L, -1) == LUA_TFUNCTION && lua_tocfunction(L, -1) == f);
                for (int u = 1; u <= upvalues; ++u)
                {
                    CHECK(lua_getupvalue(L, -1, u) != nullptr);
                    if (kind == 2 && u == 1) CHECK(lua_tointeger(L, -1) == 7);
                    else if (kind == 3 && u == 2) CHECK(lua_type(L, -1) == LUA_TUSERDATA);
                    else if (kind == 1 || u == upvalues) CHECK(lua_touserdata(L, -1) == p);
                    else CHECK(lua_isnil(L, -1));
                    lua_pop(L, 1);
                }
                CHECK(lua_getupvalue(L, -1, upvalues + 1) == nullptr);
                const void* now = lua_topointer(L, -1);
                if (r && kind > 4 && now == first) ++same;
                if (r && kind > 0 && kind < 5) CHECK(now != first || pick(1) == 0);
                first = now;
                if (pick(3) == 0) lua_gc(L, LUA_GCSTEP, 1);
                lua_pushvalue(L, -1);
                lua_call(L, 0, 1);
                lua_settop(L, base);
                ++done;
            }
            lua_settop(home, 0);
        }
        lua_close(states[0]);
        lua_close(states[1]);
    }
    std::printf("%lu functions right, %lu of them handed out again\n", done, same);
}
