#ifndef OPENMW_PS3_COMPAT_NEWLIB_CXX_MATH_HPP
#define OPENMW_PS3_COMPAT_NEWLIB_CXX_MATH_HPP

#if !defined(__PSL1GHT__)
#error "The newlib C++ math compatibility header is only for PSL1GHT Cell builds"
#endif

// The pinned Cell newlib exports these C99 functions, but its libstdc++
// configuration does not expose them in namespace std. Boost.Math and OpenMW
// use the standard C++ spellings while compiling navigation components.
#include <cmath>

namespace std
{
    inline float cbrt(float value) noexcept
    {
        return __builtin_cbrtf(value);
    }

    inline double cbrt(double value) noexcept
    {
        return __builtin_cbrt(value);
    }

    inline long double cbrt(long double value) noexcept
    {
        return __builtin_cbrtl(value);
    }

    inline float round(float value) noexcept
    {
        return __builtin_roundf(value);
    }

    inline double round(double value) noexcept
    {
        return __builtin_round(value);
    }

    inline long double round(long double value) noexcept
    {
        return __builtin_roundl(value);
    }

    inline float nextafterf(float from, float to) noexcept
    {
        return ::nextafterf(from, to);
    }
}

#endif
