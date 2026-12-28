#ifndef OPENMW_TEST_RSX_TRANSFER_STUBS_H
#define OPENMW_TEST_RSX_TRANSFER_STUBS_H
#include <stdint.h>
typedef uint32_t u32;
typedef struct gcmContextData { int unused; } gcmContextData;
enum { GCM_TRANSFER_LOCAL_TO_MAIN = 2 };
void rsxSetTransferDataMode(gcmContextData *, unsigned char);
void rsxSetTransferDataFormat(gcmContextData *, int32_t, int32_t, u32, u32, unsigned char, unsigned char);
void rsxSetTransferDataOffset(gcmContextData *, u32, u32);
#endif
