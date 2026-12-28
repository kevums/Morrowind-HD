#pragma once
// Claude 2026-12-22 (v5.37): one C function object for all metatables of a type.
//
// sol gives every member of a bound type a C function object of its own in each of the type's four metatables (for the value,
// a reference, a constant reference and a unique pointer). The four differ in nothing: the same C function and the same two
// upvalues, nil and one address. With both mods that makes 26,500 objects or 1.7 MiB of the script heap. They are made one
// right after the other, so it is enough to remember the last one and to hand it out again.
//
// Nothing writes to the upvalues of these functions, scripts have no debug library, and they cannot get at the metatables;
// so nobody can tell the four apart.
#include <cstdint>

namespace ClaudeLua
{
    struct FunctionCount
    {
        std::uint32_t made = 0, shared = 0;
    };
    inline FunctionCount Functions;

    // lua_pushcclosure(L, function, 2) with nil and an address on top of the stack. False: the caller has to make one.
    // Needs one free place on the stack, as every C function has.
    template <class Make>
    void pushFunction(lua_State* L, lua_CFunction function, int upvalues, bool on, Make&& make)
    {
        static const char anchor = 0;   // registry[&anchor]: the function made last
        static const global_State* owner = nullptr;
        static lua_CFunction last = nullptr;
        static const void* address = nullptr;
        if (upvalues != 2 || !on || lua_type(L, -1) != LUA_TLIGHTUSERDATA || lua_type(L, -2) != LUA_TNIL)
            return make(L, function, upvalues);
        const void* const data = lua_touserdata(L, -1);
        if (owner == G(L) && last == function && address == data)
        {
            if (lua_rawgetp(L, LUA_REGISTRYINDEX, &anchor) == LUA_TFUNCTION && lua_tocfunction(L, -1) == function)
            {
                lua_replace(L, -3);   // nil
                lua_pop(L, 1);        // the address
                ++Functions.shared;
                return;
            }
            lua_pop(L, 1);
        }
        make(L, function, 2);
        lua_pushvalue(L, -1);
        lua_rawsetp(L, LUA_REGISTRYINDEX, &anchor);
        owner = G(L);
        last = function;
        address = data;
        ++Functions.made;
    }
}
