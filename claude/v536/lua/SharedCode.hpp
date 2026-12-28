// Claude 2026-12-22 (v5.36): one copy of each script file's code for all the sandboxes that run it.
//
// The engine compiles a script file once, keeps the compiled text (LuaState::loadScriptAndCache: load, then dump) and
// loads that text again for every sandbox and every require. Each load builds a private copy of the file's function
// prototypes: instructions, constants, line and variable names. None of it ever changes afterwards, so a hundred
// people in town carry a hundred copies of the same code.
//
// Here the dump of a freshly loaded file writes a 16-byte ticket instead of the text and keeps one closure over the
// file's prototype in the registry. Loading a ticket makes a new closure over that prototype, by the very steps
// lua_load takes once it has read a chunk (ldo.c f_parser, lapi.c lua_load): fresh upvalues of its own, the first one
// holding the globals. A sandbox then sets its environment in that upvalue exactly as before, so nothing a script can
// reach is shared.
//
// Needs Lua's internal headers of the very library that is linked (5.4.8). Included by the engine unit and by the host test.
#pragma once
#include <cstdint>
#include <cstring>

namespace ClaudeLua
{
    struct Ticket
    {
        char mark[12];
        std::uint32_t number;
    };
    static_assert(sizeof(Ticket) == 16);
    // No chunk begins like this: text never holds an escape character first, a compiled chunk begins "\x1bLua".
    inline constexpr char Mark[13] = "\x1bPS3-shared\n";
    inline char Registry;   // its address is the registry key of the table: number -> closure, source -> number
    inline std::uint32_t Numbers = 0;
    struct Counts
    {
        std::uint32_t files = 0, copies = 0;
    };
    inline Counts Seen;

    // A new closure over prototype p on top of the stack, as lua_load leaves it. p must be reachable meanwhile.
    inline void pushClosure(lua_State* L, Proto* p)
    {
        lua_pushnil(L);
        LClosure* const f = luaF_newLclosure(L, p->sizeupvalues);
        setclLvalue2s(L, L->top.p - 1, f);
        f->p = p;
        luaC_objbarrier(L, f, p);
        luaF_initupvals(L, f);
        if (f->nupvalues >= 1)
        {
            const TValue* const globals = &hvalue(&G(L)->l_registry)->array[LUA_RIDX_GLOBALS - 1];
            setobj(L, f->upvals[0]->v.p, globals);
            luaC_barrier(L, f->upvals[0], globals);
        }
    }

    // The function on top of the stack, when it is the main function of a file: functions a script defines begin at
    // line 1 or later, and a script cannot get hold of a main function.
    inline Proto* mainFunction(lua_State* L)
    {
        if (lua_gettop(L) < 1)
            return nullptr;
        const TValue* const o = s2v(L->top.p - 1);
        if (!ttisLclosure(o))
            return nullptr;
        Proto* const p = clLvalue(o)->p;
        return p->linedefined == 0 && p->sizeupvalues == 1 && p->source != nullptr ? p : nullptr;
    }

    // In place of lua_dump. False: not a file's main function (or no room), dump it as ever.
    inline bool dump(lua_State* L, lua_Writer writer, void* data, int strip, int& status)
    {
        Proto* const p = strip ? nullptr : mainFunction(L);
        if (p == nullptr || !lua_checkstack(L, 8))
            return false;
        if (lua_rawgetp(L, LUA_REGISTRYINDEX, &Registry) != LUA_TTABLE)
        {
            lua_pop(L, 1);
            lua_newtable(L);
            lua_pushvalue(L, -1);
            lua_rawsetp(L, LUA_REGISTRYINDEX, &Registry);
        }
        Ticket ticket;
        std::memcpy(ticket.mark, Mark, sizeof(ticket.mark));
        ticket.number = ++Numbers;
        // The same file loaded anew (after the scripts were reloaded): its older code goes.
        lua_pushlstring(L, getstr(p->source), tsslen(p->source));
        lua_pushvalue(L, -1);
        if (lua_rawget(L, -3) == LUA_TNUMBER)
        {
            lua_pushnil(L);
            lua_rawseti(L, -4, lua_tointeger(L, -2));
            --Seen.files;
        }
        lua_pop(L, 1);
        lua_pushinteger(L, ticket.number);
        lua_rawset(L, -3);
        pushClosure(L, p);
        lua_rawseti(L, -2, ticket.number);
        lua_pop(L, 1);
        ++Seen.files;
        status = writer(L, &ticket, sizeof(ticket), data);
        return true;
    }

    // In place of luaL_loadbufferx. False: not a ticket, load it as ever.
    inline bool load(lua_State* L, const char* buffer, std::size_t size, int& status)
    {
        Ticket ticket;
        if (size != sizeof(ticket) || std::memcmp(buffer, Mark, sizeof(ticket.mark)) != 0)
            return false;
        std::memcpy(&ticket, buffer, sizeof(ticket));
        luaL_checkstack(L, 4, "script code");
        if (lua_rawgetp(L, LUA_REGISTRYINDEX, &Registry) == LUA_TTABLE)
            lua_rawgeti(L, -1, ticket.number);
        else
            lua_pushnil(L);
        if (Proto* const p = mainFunction(L))
        {
            pushClosure(L, p);
            ++Seen.copies;
            status = LUA_OK;
        }
        else
        {
            lua_pushliteral(L, "the shared code of this script is gone");
            status = LUA_ERRSYNTAX;
        }
        lua_insert(L, -3);
        lua_pop(L, 2);
        return true;
    }
}
