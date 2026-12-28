// Everything a script can see of the vector types, printed; the old and the new file must print the same.
#include <components/lua/utilpackage.hpp>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <sol/sol.hpp>
namespace LuaUtil {
    sol::table makeReadOnly(const sol::table& t, bool) { return t; }   // not under test
}
static const char* script = R"lua(
local util = ...
local out = {}
local function show(ok, v)
    if not ok then return 'error ' .. tostring(v):gsub('0x%x+', 'PTR') end
    local t = math.type(v) or type(v)
    if t == 'float' then return string.format('float %a', v) end
    if t == 'userdata' and not getmetatable(v) then return 'pointer' end
    if t == 'userdata' then
        local n = 0
        local s = 'vector'
        for _, k in ipairs{'x', 'y', 'z', 'w'} do
            local good, c = pcall(function() return v[k] end)
            if good and c ~= nil then s = s .. string.format(' %a', c); n = n + 1 end
        end
        return s .. ' ' .. n .. ' ' .. getmetatable(v).__name
    end
    if t == 'function' or t == 'table' then return t end
    return t .. ' ' .. tostring(v)
end
local vs = { util.vector2(1.25, -7.5), util.vector3(0.1, 2.5e10, -3), util.vector4(-0.0, 1/0, 1e-40, 42) }
local letters = { 'x', 'y', 'z', 'w', '0', '1', 'a', '_', 'X', '\0' }
local count, keys = 0, { '' }
local level = { '' }
for n = 1, 4 do
    local nextlevel = {}
    for _, p in ipairs(level) do for _, l in ipairs(letters) do nextlevel[#nextlevel + 1] = p .. l end end
    for _, k in ipairs(nextlevel) do keys[#keys + 1] = k end
    level = nextlevel
end
for _, k in ipairs{ 'xyxyx', 'zzzzz', '00000', 'dot', 'length', 'length2', 'normalize', 'emul', 'ediv', 'rotate', 'cross', '__index',
    '__newindex', '__add', '__name', '__gc', 'class_cast', 'class_check', 'new', '__type', '__pairs', '__call', '__eq', '__tostring', '__len' } do keys[#keys + 1] = k end
for i, v in ipairs(vs) do
    for _, k in ipairs(keys) do
        out[#out + 1] = i .. ' ' .. k:gsub('%z', '@') .. ' ' .. show(pcall(function() return v[k] end))
        out[#out + 1] = ' = ' .. show(pcall(function() v[k] = 1 end)) .. ' ' .. show(pcall(function() v[k] = v end))
        count = count + 1
    end
    for _, k in ipairs{ 1, 0, 11, 1.5, 10, true, false, 1111 } do
        out[#out + 1] = i .. ' ' .. tostring(k) .. ' ' .. show(pcall(function() return v[k] end))
    end
    local odd = {}
    out[#out + 1] = show(pcall(function() return v[odd] end)) .. show(pcall(function() return v[print] end)) .. show(pcall(function() return v[v] end))
    out[#out + 1] = show(pcall(function() return v[nil] end))
    out[#out + 1] = show(pcall(function() v[1] = 2 end)) .. show(pcall(function() for a, b in pairs(v) do end end)) .. show(pcall(function() return #v end))
    out[#out + 1] = tostring(v) .. show(pcall(function() return -v end)) .. show(pcall(function() return v + v end)) .. show(pcall(function() return v * 2 end))
    -- the lookup function called by hand with something else
    for _, self in ipairs{ 5, 'text', {}, util.transform.identity, util.color.rgb(1, 0, 0) } do
        for _, k in ipairs{ 'xy', 'xyz', 'x', '0000', 'nothing' } do
            out[#out + 1] = show(pcall(getmetatable(v).__index, self, k)) .. show(pcall(getmetatable(v).__newindex, self, k, 1))
        end
    end
end
-- results of swizzles are ordinary vectors again
out[#out + 1] = show(true, vs[3].wzyx.xxyy.zyx.x1y0) .. show(true, vs[2].xy:length()) .. show(true, (vs[1].x0y1 - vs[3]).yz)
return table.concat(out, '\n'), count
)lua";
static size_t used = 0, blocks = 0;
static void* tracked(void*, void* p, size_t o, size_t n) {
    if (p) { used -= o; --blocks; }
    if (!n) { free(p); return nullptr; }
    used += n; ++blocks;
    return realloc(p, n);
}
extern "C" size_t heapUsed();
int main(int argc, char** argv) {
    lua_State* L = lua_newstate(tracked, nullptr);
    luaL_openlibs(L);
    luaL_dostring(L, "function loadInternalLib() return function() return {} end end");   // the engine's own helper files
    lua_gc(L, LUA_GCCOLLECT, 0);
    const size_t before = used, objects = blocks, heap = heapUsed();
    sol::table util = LuaUtil::initUtilPackage(L);
    lua_gc(L, LUA_GCCOLLECT, 0);
    fprintf(stderr, "Lua heap %zu bytes in %zu blocks; whole program heap %zu bytes\n", used - before, blocks - objects, heapUsed() - heap);
    if (luaL_loadstring(L, script)) { puts(lua_tostring(L, -1)); return 1; }
    util.push();
    if (lua_pcall(L, 1, 2, 0)) { puts(lua_tostring(L, -1)); return 1; }
    size_t n; const char* s = lua_tolstring(L, -2, &n); fwrite(s, 1, n, stdout);
    fprintf(stderr, "%lld names per check\n", lua_tointeger(L, -1));
    for (const char* f : { "x", "z", "xy", "xyz", "zyx", "x0z1", "nothing" }) {
        std::string t = "local v = ...\nfor i = 1, 2000000 do local a = v." + std::string(f) + " end";
        luaL_loadstring(L, t.c_str());
        sol::stack::push(L, LuaUtil::Vec3(1, 2, 3));
        auto a = std::chrono::steady_clock::now();
        lua_pcall(L, 1, 0, 0);
        fprintf(stderr, " v.%s %.0f ns", f, std::chrono::duration<double, std::nano>(std::chrono::steady_clock::now() - a).count() / 2e6);
    }
    fprintf(stderr, "\n");
}
