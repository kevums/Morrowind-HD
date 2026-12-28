#include "SpuLz4Shared.h"
#include "SpuLz4Block.h"

#include <dma/spu_dma.h>
#include <spu_mfcio.h>
#include <sys/spu_event.h>
#include <sys/spu_thread.h>

static uint8_t sInput[OPENMW_PS3_SPU_LZ4_INPUT_CAPACITY]
    __attribute__((aligned(128)));
static uint8_t sOutput[OPENMW_PS3_SPU_LZ4_OUTPUT_CAPACITY]
    __attribute__((aligned(128)));
static OpenMwPs3SpuLz4Job sJob __attribute__((aligned(128)));

static uint32_t roundedDmaBytes(uint32_t bytes)
{
    return (bytes + 15U) & ~15U;
}

static void dmaGetLarge(void* local, uint64_t effectiveAddress,
    uint32_t bytes)
{
    uint8_t* cursor = (uint8_t*)local;
    while (bytes != 0U)
    {
        const uint32_t transfer
            = bytes > MAX_DMA_BLOCK_SIZE ? MAX_DMA_BLOCK_SIZE : bytes;
        spu_dma_get(cursor, effectiveAddress, transfer,
            OPENMW_PS3_SPU_LZ4_DMA_TAG, 0, 0);
        cursor += transfer;
        effectiveAddress += transfer;
        bytes -= transfer;
    }
    spu_dma_wait_tag_status_all(1U << OPENMW_PS3_SPU_LZ4_DMA_TAG);
}

static void dmaPutLarge(const void* local, uint64_t effectiveAddress,
    uint32_t bytes)
{
    const uint8_t* cursor = (const uint8_t*)local;
    while (bytes != 0U)
    {
        const uint32_t transfer
            = bytes > MAX_DMA_BLOCK_SIZE ? MAX_DMA_BLOCK_SIZE : bytes;
        spu_dma_put(cursor, effectiveAddress, transfer,
            OPENMW_PS3_SPU_LZ4_DMA_TAG, 0, 0);
        cursor += transfer;
        effectiveAddress += transfer;
        bytes -= transfer;
    }
    spu_dma_wait_tag_status_all(1U << OPENMW_PS3_SPU_LZ4_DMA_TAG);
}

int main(uint64_t controlEa, uint64_t unused1,
    uint64_t unused2, uint64_t unused3)
{
    (void)unused1;
    (void)unused2;
    (void)unused3;
    if (controlEa == 0U || (controlEa & 127U) != 0U)
    {
        spu_thread_exit(OPENMW_PS3_SPU_LZ4_RESULT_REJECTED);
        return OPENMW_PS3_SPU_LZ4_RESULT_REJECTED;
    }

    for (;;)
    {
        const uint32_t sequence = spu_read_signal1();
        if (sequence == 0U)
            break;

        dmaGetLarge(&sJob, controlEa, sizeof(sJob));
        int32_t result = OPENMW_PS3_SPU_LZ4_RESULT_REJECTED;
        if (sJob.sequence != sequence)
            result = OPENMW_PS3_SPU_LZ4_RESULT_STALE;
        else if (sJob.inputEa != 0U && sJob.outputEa != 0U
            && (sJob.inputEa & 127U) == 0U
            && (sJob.outputEa & 127U) == 0U
            && sJob.inputSize > 0U
            && sJob.inputSize <= OPENMW_PS3_SPU_LZ4_INPUT_CAPACITY
            && sJob.outputCapacity > 0U
            && sJob.outputCapacity <= OPENMW_PS3_SPU_LZ4_OUTPUT_CAPACITY)
        {
            dmaGetLarge(sInput, sJob.inputEa,
                roundedDmaBytes(sJob.inputSize));
            result = openmwPs3DecodeLz4Block(sInput, sJob.inputSize,
                sOutput, sJob.outputCapacity);
            if (result >= 0)
            {
                dmaPutLarge(sOutput, sJob.outputEa,
                    roundedDmaBytes((uint32_t)result));
                sJob.resultBytes = result;
                sJob.resultCode = OPENMW_PS3_SPU_LZ4_RESULT_OK;
            }
            else
            {
                sJob.resultBytes = 0;
                sJob.resultCode = result;
            }
        }
        else
        {
            sJob.resultBytes = 0;
            sJob.resultCode = result;
        }

        sJob.resultSequence = sequence;
        dmaPutLarge(&sJob, controlEa, sizeof(sJob));
        spu_thread_send_event(OPENMW_PS3_SPU_LZ4_EVENT_PORT,
            sequence & 0x00ffffffU, (uint32_t)sJob.resultCode);
    }

    spu_thread_exit(0);
    return 0;
}
