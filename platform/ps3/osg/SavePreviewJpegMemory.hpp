#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <jpeglib.h>

namespace OpenMWPS3::OSG::SavePreviewJpegDetail
{
    // Single-image allocator: every allocation after jpeg_create_decompress,
    // including header tables, stays here. No virtual arrays or backing files.
    // The library's small, input-independent bootstrap remains owned by its
    // original memory manager and is released by destroy().
    struct Memory
    {
        static constexpr std::size_t ArenaBytes = 160 * 1024;
        // libjpeg-turbo's AVX2 paths round sample rows and object access to
        // 32 bytes. This also satisfies the scalar PS3 library's alignment.
        static constexpr std::size_t Alignment = 32;
        jpeg_memory_mgr manager {};
        jpeg_memory_mgr* original = nullptr;
        unsigned char arena[ArenaBytes + Alignment - 1];
        std::size_t capacity = ArenaBytes;
        std::size_t used = 0;
        bool exhausted = false;

        static Memory& get(j_common_ptr decoder)
        {
            return *static_cast<Memory*>(decoder->client_data);
        }

        [[noreturn]] static void reject(j_common_ptr decoder)
        {
            // The preview error handler always longjmps to its owning State.
            decoder->err->error_exit(decoder);
            std::abort();
        }

        static void* allocate(j_common_ptr decoder, int, std::size_t bytes)
        {
            auto& memory = get(decoder);
            if (bytes > ArenaBytes)
            {
                memory.exhausted = true;
                reject(decoder);
            }
            const auto paddedBytes = (bytes + Alignment - 1) & ~(Alignment - 1);
            if (paddedBytes > memory.capacity - memory.used)
            {
                memory.exhausted = true;
                reject(decoder);
            }
            const auto base = reinterpret_cast<std::uintptr_t>(memory.arena);
            const auto padding = (Alignment - base % Alignment) % Alignment;
            void* result = memory.arena + padding + memory.used;
            memory.used += paddedBytes;
            return result;
        }

        template<class Sample>
        static Sample** rows(j_common_ptr decoder, int pool, JDIMENSION width, JDIMENSION height)
        {
            // Compare before multiplying, including for malformed dimensions.
            if (!width || !height || width > ArenaBytes / sizeof(Sample)
                || height > ArenaBytes / sizeof(Sample*))
            {
                get(decoder).exhausted = true;
                reject(decoder);
            }
            const auto stride = (std::size_t(width) * sizeof(Sample) + Alignment - 1) & ~(Alignment - 1);
            if (height > ArenaBytes / stride)
            {
                get(decoder).exhausted = true;
                reject(decoder);
            }
            auto** pointers = static_cast<Sample**>(allocate(decoder, pool, height * sizeof(Sample*)));
            auto* pixels = static_cast<unsigned char*>(allocate(decoder, pool, stride * height));
            for (JDIMENSION y = 0; y < height; ++y)
                pointers[y] = reinterpret_cast<Sample*>(pixels + std::size_t(y) * stride);
            return pointers;
        }

        static jvirt_sarray_ptr requestSamples(j_common_ptr decoder, int, boolean,
            JDIMENSION, JDIMENSION, JDIMENSION) { reject(decoder); }
        static jvirt_barray_ptr requestBlocks(j_common_ptr decoder, int, boolean,
            JDIMENSION, JDIMENSION, JDIMENSION) { reject(decoder); }
        static JSAMPARRAY accessSamples(j_common_ptr decoder, jvirt_sarray_ptr,
            JDIMENSION, JDIMENSION, boolean) { reject(decoder); }
        static JBLOCKARRAY accessBlocks(j_common_ptr decoder, jvirt_barray_ptr,
            JDIMENSION, JDIMENSION, boolean) { reject(decoder); }
        static void realize(j_common_ptr) {}
        static void freePool(j_common_ptr, int) {}
        static void destroy(j_common_ptr decoder)
        {
            auto& memory = get(decoder);
            decoder->mem = memory.original;
            memory.original = nullptr;
            decoder->mem->self_destruct(decoder);
        }

        void install(j_decompress_ptr decoder, std::size_t limit = ArenaBytes)
        {
            capacity = std::min(limit, ArenaBytes);
            original = decoder->mem;
            manager.alloc_small = allocate;
            manager.alloc_large = allocate;
            manager.alloc_sarray = rows<JSAMPLE>;
            manager.alloc_barray = rows<JBLOCK>;
            manager.request_virt_sarray = requestSamples;
            manager.request_virt_barray = requestBlocks;
            manager.realize_virt_arrays = realize;
            manager.access_virt_sarray = accessSamples;
            manager.access_virt_barray = accessBlocks;
            manager.free_pool = freePool;
            manager.self_destruct = destroy;
            manager.max_memory_to_use = manager.max_alloc_chunk = ArenaBytes;
            decoder->client_data = this;
            decoder->mem = &manager;
        }
    };
}
