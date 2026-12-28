#ifndef OPENMW_PS3_TOOLCHAIN_OPENAL_ALC_H
#define OPENMW_PS3_TOOLCHAIN_OPENAL_ALC_H

#if !defined(__PSL1GHT__)
#error "The flat OpenAL include adapter is only for PSL1GHT Cell builds"
#endif

// OpenMW's bundled extension declarations use the historical flat include
// spelling, while OpenAL Soft installs the public header under AL/.
#include <AL/alc.h>

#endif
