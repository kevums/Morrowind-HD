// Host side of the wrap: every lua_pushcclosure of the test program comes here. ORIGINAL=1 in the environment: as before.
#include <cstdio>
#include <cstdlib>
extern "C" {
#include "lstate.h"
#include "lua.h"
}
#include "SharedFunctions.hpp"
extern "C" void __real_lua_pushcclosure(lua_State* L, lua_CFunction function, int upvalues);
static const bool on = std::getenv("ORIGINAL") == nullptr;
extern "C" void __wrap_lua_pushcclosure(lua_State* L, lua_CFunction function, int upvalues)
{
    ClaudeLua::pushFunction(L, function, upvalues, on, __real_lua_pushcclosure);
}
static struct Report
{
    ~Report() { std::fprintf(stderr, "made %u, shared %u\n", ClaudeLua::Functions.made, ClaudeLua::Functions.shared); }
} report;
