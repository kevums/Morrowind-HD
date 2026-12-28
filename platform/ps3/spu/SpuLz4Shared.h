#ifndef OPENMW_PS3_PLATFORM_PS3_SPU_LZ4_SHARED_H
#define OPENMW_PS3_PLATFORM_PS3_SPU_LZ4_SHARED_H

#include <stdint.h>

#define OPENMW_PS3_SPU_LZ4_INPUT_CAPACITY (48U * 1024U)
#define OPENMW_PS3_SPU_LZ4_OUTPUT_CAPACITY (96U * 1024U)
#define OPENMW_PS3_SPU_LZ4_EVENT_PORT 11U
#define OPENMW_PS3_SPU_LZ4_DMA_TAG 3U

#define OPENMW_PS3_SPU_LZ4_RESULT_OK 0
#define OPENMW_PS3_SPU_LZ4_RESULT_DECODE_FAILED (-1)
#define OPENMW_PS3_SPU_LZ4_RESULT_REJECTED (-2)
#define OPENMW_PS3_SPU_LZ4_RESULT_STALE (-3)

typedef struct __attribute__((aligned(128))) OpenMwPs3SpuLz4Job
{
    uint64_t inputEa;
    uint64_t outputEa;
    uint32_t inputSize;
    uint32_t outputCapacity;
    uint32_t sequence;
    uint32_t resultSequence;
    int32_t resultBytes;
    int32_t resultCode;
    uint8_t reserved[88];
} OpenMwPs3SpuLz4Job;

#if defined(__cplusplus)
static_assert(sizeof(OpenMwPs3SpuLz4Job) == 128);
#else
_Static_assert(sizeof(OpenMwPs3SpuLz4Job) == 128,
    "SPU LZ4 job ABI must occupy one atomic-cache-line-sized block");
#endif

#endif
