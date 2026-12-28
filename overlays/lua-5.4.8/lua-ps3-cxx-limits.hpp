#ifndef OPENMW_PS3_LUA_CXX_LIMITS_HPP
#define OPENMW_PS3_LUA_CXX_LIMITS_HPP

#if !defined(__PSL1GHT__)
#error "The Lua limits compatibility header is only for PSL1GHT Cell builds"
#endif

// The pinned newlib limits.h exposes long-long limit macros in C mode but
// omits the C99 spellings in C++ mode. Lua uses LLONG_MAX as its feature test
// before declaring the 64-bit C API types. Restore only those standard macros.
#include <limits.h>

#if !defined(LLONG_MAX)
#define LLONG_MAX __LONG_LONG_MAX__
#endif

#if !defined(LLONG_MIN)
#define LLONG_MIN (-LLONG_MAX - 1LL)
#endif

#if !defined(ULLONG_MAX)
#define ULLONG_MAX (LLONG_MAX * 2ULL + 1ULL)
#endif

#endif
