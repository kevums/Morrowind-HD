#pragma once

#if !defined(__PSL1GHT__)
#error "The legacy GL state-token header is only for PSL1GHT Cell builds"
#endif

// OpenMW records these legacy capabilities in osg::StateSet objects. The
// native renderer consumes the state as metadata; no fixed-function GL entry
// points are declared or implemented here.
#ifndef GL_NORMALIZE
#define GL_NORMALIZE 0x0BA1
#endif
#ifndef GL_EXP
#define GL_EXP 0x0800
#endif
#ifndef GL_EXP2
#define GL_EXP2 0x0801
#endif
#ifndef GL_LIGHTING
#define GL_LIGHTING 0x0B50
#endif
#ifndef GL_FOG
#define GL_FOG 0x0B60
#endif
#ifndef GL_ALPHA_TEST
#define GL_ALPHA_TEST 0x0BC0
#endif
#ifndef GL_CLIP_PLANE0
#define GL_CLIP_PLANE0 0x3000
#endif
