// Host test: the mod's own oar scripts of 5.35 and 5.36 in one Lua 5.4.8, the native rig behind the same calls the
// engine offers. test.lua compares every contact bit for bit.
#include "OarRig.hpp"
#include <osg/Quat>
#include <osg/Vec3f>
#include <cstdio>
#include <memory>
#include <string>
extern "C" {
#include "lauxlib.h"
#include "lua.h"
#include "lualib.h"
}
using osg::Vec3f;
static std::vector<std::pair<std::string, std::unique_ptr<ClaudeOar::Rig>>> rigs;
static Vec3f& vec(lua_State* L, int i) { return *static_cast<Vec3f*>(luaL_checkudata(L, i, "Vec3")); }
static osg::Quat& quat(lua_State* L, int i) { return *static_cast<osg::Quat*>(luaL_checkudata(L, i, "Quat")); }
static int push(lua_State* L, const Vec3f& v) { *static_cast<Vec3f*>(lua_newuserdatauv(L, sizeof(Vec3f), 0)) = v; luaL_setmetatable(L, "Vec3"); return 1; }
static int vector3(lua_State* L) { return push(L, Vec3f(float(luaL_checknumber(L, 1)), float(luaL_checknumber(L, 2)), float(luaL_checknumber(L, 3)))); }
static int add(lua_State* L) { return push(L, vec(L, 1) + vec(L, 2)); }
static int turn(lua_State* L) { return push(L, quat(L, 1) * vec(L, 2)); }
static int field(lua_State* L) { const char* k = luaL_checkstring(L, 2); const Vec3f& v = vec(L, 1); lua_pushnumber(L, v[*k - 'x']); return 1; }
static int rotation(lua_State* L) // angles about x, y, z
{
    const auto about = [&](int i, double x, double y, double z) { const double a = luaL_checknumber(L, i) / 2, s = std::sin(a); return osg::Quat(x * s, y * s, z * s, std::cos(a)); };
    const osg::Quat q = about(1, -1, 0, 0) * about(2, 0, -1, 0) * about(3, 0, 0, -1);
    *static_cast<osg::Quat*>(lua_newuserdatauv(L, sizeof(osg::Quat), 0)) = q; luaL_setmetatable(L, "Quat"); return 1;
}
static double at(lua_State* L, int t, int i) { lua_rawgeti(L, t, i); const double v = luaL_checknumber(L, -1); lua_pop(L, 1); return v; }
static std::string_view text(lua_State* L, int t, int i) { lua_rawgeti(L, t, i); size_t n; const char* s = luaL_checklstring(L, -1, &n); lua_pop(L, 1); return { s, n }; }
static std::vector<ClaudeOar::Spot> corners(lua_State* L, int t, int i)
{
    std::vector<ClaudeOar::Spot> r; lua_rawgeti(L, t, i); const int b = lua_gettop(L);
    for (int k = 1; k <= int(lua_rawlen(L, b)); ++k) { lua_rawgeti(L, b, k); const int p = lua_gettop(L); r.push_back({ at(L, p, 1), at(L, p, 2), at(L, p, 3) }); lua_pop(L, 1); }
    lua_pop(L, 1); return r;
}
static int rig(lua_State* L)
{
    const std::string name = luaL_checkstring(L, 1);
    for (size_t i = 0; i < rigs.size(); ++i) if (rigs[i].first == name) { lua_pushinteger(L, lua_Integer(i) + 1); return 1; }
    if (lua_isnoneornil(L, 2)) return 0;
    std::vector<ClaudeOar::Rig::Source> bones;
    for (int i = 1; i <= int(lua_rawlen(L, 2)); ++i) { lua_rawgeti(L, 2, i); const int r = lua_gettop(L); bones.push_back({ text(L, r, 1), text(L, r, 2), int(at(L, r, 3)), int(at(L, r, 4)) }); lua_pop(L, 1); }
    try { rigs.emplace_back(name, std::make_unique<ClaudeOar::Rig>(bones, int(luaL_checkinteger(L, 3)), int(at(L, 4, 1)), int(at(L, 4, 2)), corners(L, 5, 1), corners(L, 5, 2))); }
    catch (const std::exception& e) { lua_pushstring(L, e.what()); return lua_error(L); }
    std::printf("rig %s: %zu bytes of keys\n", name.c_str(), rigs.back().second->bytes());
    lua_pushinteger(L, lua_Integer(rigs.size())); return 1;
}
static int step(lua_State* L)
{
    auto& motion = *static_cast<ClaudeOar::Motion*>(lua_touserdata(L, lua_upvalueindex(1)));
    const ClaudeOar::Rig& r = *rigs.at(size_t(luaL_checkinteger(L, 1)) - 1).second;
    double weight = 0; const bool blended = !lua_isnoneornil(L, 4); if (blended) weight = luaL_checknumber(L, 4);
    const ClaudeOar::Pose& pose = motion.step(r, luaL_checknumber(L, 2), lua_toboolean(L, 3), blended ? &weight : nullptr);
    if (lua_isnoneornil(L, 5)) return 0;
    const Vec3f position = vec(L, 6); const osg::Quat q = quat(L, 7); const double w = luaL_checknumber(L, 8), h = luaL_checknumber(L, 9);
    bool wet[2] {}; double x[2], y[2];
    r.contacts(pose, luaL_checknumber(L, 5), [&](const ClaudeOar::Spot& p) -> ClaudeOar::Spot { const Vec3f t = q * Vec3f(float(p.x * w), float(p.y * w), float(p.z * h)); const Vec3f v = position + t; return { v.x(), v.y(), v.z() }; },
        [&](int s, double a, double b) { wet[s] = true; x[s] = a; y[s] = b; });
    for (int s = 0; s < 2; ++s) if (wet[s]) { lua_pushnumber(L, x[s]); lua_pushnumber(L, y[s]); } else { lua_pushnil(L); lua_pushnil(L); }
    return 4;
}
static int motion(lua_State* L) { new (lua_newuserdatauv(L, sizeof(ClaudeOar::Motion), 0)) ClaudeOar::Motion; lua_pushcclosure(L, step, 1); return 1; }
int main(int argc, char** argv)
{
    lua_State* L = luaL_newstate(); luaL_openlibs(L);
    luaL_newmetatable(L, "Vec3"); lua_pushcfunction(L, add); lua_setfield(L, -2, "__add"); lua_pushcfunction(L, field); lua_setfield(L, -2, "__index"); lua_pop(L, 1);
    luaL_newmetatable(L, "Quat"); lua_pushcfunction(L, turn); lua_setfield(L, -2, "__mul"); lua_pop(L, 1);
    lua_register(L, "vector3", vector3); lua_register(L, "rotation", rotation); lua_register(L, "ps3OarRig", rig); lua_register(L, "ps3OarMotion", motion);
    lua_newtable(L); for (int i = 2; i < argc; ++i) { lua_pushstring(L, argv[i]); lua_rawseti(L, -2, i - 1); } lua_setglobal(L, "arg");
    if (luaL_dofile(L, argv[1])) { std::fprintf(stderr, "%s\n", lua_tostring(L, -1)); return 1; }
    lua_close(L); return 0;
}
