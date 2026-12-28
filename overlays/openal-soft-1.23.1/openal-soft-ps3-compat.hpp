#ifndef OPENMW_PS3_OPENAL_SOFT_COMPAT_HPP
#define OPENMW_PS3_OPENAL_SOFT_COMPAT_HPP

#if !defined(__PSL1GHT__)
#error "The OpenAL Soft compatibility header is only for PSL1GHT Cell builds"
#endif

// The pinned Cell newlib exports these C99 functions, but its libstdc++
// configuration does not expose the C math overloads in namespace std.
// OpenAL Soft 1.23.1 uses the standard C++ spellings. Keep the workaround
// local to this dependency instead of changing the upstream source.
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

    inline float copysign(float value, float sign) noexcept
    {
        return __builtin_copysignf(value, sign);
    }

    inline double copysign(double value, double sign) noexcept
    {
        return __builtin_copysign(value, sign);
    }

    inline long double copysign(long double value, long double sign) noexcept
    {
        return __builtin_copysignl(value, sign);
    }

    inline float log2(float value) noexcept
    {
        return __builtin_log2f(value);
    }

    inline double log2(double value) noexcept
    {
        return __builtin_log2(value);
    }

    inline long double log2(long double value) noexcept
    {
        return __builtin_log2l(value);
    }

    inline float rint(float value) noexcept
    {
        return __builtin_rintf(value);
    }

    inline double rint(double value) noexcept
    {
        return __builtin_rint(value);
    }

    inline long double rint(long double value) noexcept
    {
        return __builtin_rintl(value);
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
}

#endif
