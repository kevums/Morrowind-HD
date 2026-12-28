// Size of every script file as function code (all functions, main function alone, how many) and as compiled text.
extern "C" {
#include "lprefix.h"
#include "lua.h"
#include "lauxlib.h"
#include "lobject.h"
#include "lstate.h"
#include "lfunc.h"
}
#include <cstdio>
#include <string>
#include <fstream>
#include <sstream>
#include <iostream>
static size_t own(const Proto* p) {
    return sizeof(Proto) + p->sizecode * sizeof(Instruction) + p->sizek * sizeof(TValue) + p->sizep * sizeof(Proto*)
        + p->sizeupvalues * sizeof(Upvaldesc) + p->sizelineinfo * sizeof(ls_byte) + p->sizeabslineinfo * sizeof(AbsLineInfo)
        + p->sizelocvars * sizeof(LocVar);
}
static size_t whole(const Proto* p, int& n) { size_t s = own(p); ++n; for (int i = 0; i < p->sizep; ++i) s += whole(p->p[i], n); return s; }
static int count(lua_State*, const void*, size_t n, void* u) { *static_cast<size_t*>(u) += n; return 0; }
int main(int argc, char** argv) {
    lua_State* L = luaL_newstate();
    std::string name;
    std::ifstream list(argv[1]);
    while (std::getline(list, name)) {
        std::ifstream f(name, std::ios::binary); std::stringstream s; s << f.rdbuf(); std::string text = s.str();
        if (luaL_loadbufferx(L, text.data(), text.size(), name.c_str(), "t")) { printf("0 0 0 0 %s\n", name.c_str()); lua_settop(L, 0); continue; }
        const Proto* p = static_cast<const LClosure*>(lua_topointer(L, -1))->p; int n = 0; size_t all = whole(p, n), dump = 0;
        lua_dump(L, count, &dump, 0); printf("%zu %zu %d %zu %s\n", all, own(p), n, dump, name.c_str()); lua_settop(L, 0);
    }
}
