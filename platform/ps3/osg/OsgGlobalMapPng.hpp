#pragma once

#include "OsgGlobalMapImage.hpp"

#include <csetjmp>
#include <cstddef>
#include <memory>
#include <new>
#include <span>
#include <png.h>

namespace OpenMWPS3::OSG
{
    enum class GlobalMapPngResult { Restored, DifferentSize, InvalidInput, OutOfMemory, InvalidDestination };

    struct GlobalMapPngStats
    {
        std::size_t workspaceBytes = 0;
        std::size_t arenaHighWater = 0;
        unsigned completedDecodes = 0;
        unsigned interlacePasses = 0;
    };

    namespace GlobalMapPngDetail
    {
        // Includes libpng and zlib allocations plus the validation scanline.
        // No allocation scales with image height and no second image is made.
        constexpr std::size_t ArenaBytes = 256 * 1024;
        struct State
        {
            alignas(std::max_align_t) unsigned char arena[ArenaBytes];
            std::jmp_buf jump;
            png_structp decoder = nullptr;
            png_infop info = nullptr;
            std::span<const char> encoded;
            std::size_t offset = 0;
            std::size_t used = 0;
            std::size_t highWater = 0;
            std::size_t capacity = ArenaBytes;
            bool exhausted = false;
            unsigned char* destination = nullptr;
            std::size_t stride = 0;
            unsigned width = 0;
            unsigned height = 0;
            unsigned passes = 0;
            unsigned completed = 0;
            void* rows = nullptr;
            bool (*transfer)(void*, unsigned, void*, bool) = nullptr;
        };

        inline void fail(png_structp png, png_const_charp)
        {
            auto* state = static_cast<State*>(png_get_error_ptr(png));
            std::longjmp(state->jump, 1);
        }

        inline void warning(png_structp, png_const_charp) {}

        inline png_voidp allocate(png_structp png, png_size_t bytes)
        {
            auto* state = static_cast<State*>(png_get_mem_ptr(png));
            constexpr std::size_t alignment = alignof(std::max_align_t);
            const auto padding = (alignment - state->used % alignment) % alignment;
            if (padding > state->capacity - state->used
                || bytes > state->capacity - state->used - padding)
            {
                state->exhausted = true;
                return nullptr;
            }
            auto* result = state->arena + state->used + padding;
            state->used += padding + bytes;
            state->highWater = std::max(state->highWater, state->used);
            return result;
        }

        inline void release(png_structp, png_voidp) {}

        inline void reduce16(png_structp, png_row_infop row, png_bytep pixels)
        {
            // Preserve libpng's full-precision gamma conversion, then normalize
            // to the overlay's byte format. libpng 1.4's strip_16 gamma tables
            // round some identity RGB values upward; alpha follows a different
            // path. A row transform avoids that version-dependent discrepancy.
            if (row->bit_depth != 16 || row->channels != 4)
                return;
            for (std::size_t i = 0; i < std::size_t(row->width) * 4; ++i)
            {
                const unsigned sample = (unsigned(pixels[i * 2]) << 8) | pixels[i * 2 + 1];
                pixels[i] = static_cast<unsigned char>((sample + 128) / 257);
            }
            row->bit_depth = 8;
            row->pixel_depth = 32;
            row->rowbytes = std::size_t(row->width) * 4;
        }

        inline void read(png_structp png, png_bytep bytes, png_size_t count)
        {
            auto* state = static_cast<State*>(png_get_io_ptr(png));
            if (count > state->encoded.size() - state->offset)
                png_error(png, "Truncated saved map PNG");
            std::memcpy(bytes, state->encoded.data() + state->offset, count);
            state->offset += count;
        }

        inline GlobalMapPngResult decode(State& state, bool publish)
        {
            // All longjmp-modified state is heap-owned by the caller. There are
            // no C++ owners between this setjmp and any libpng callback.
            state.offset = state.used = 0;
            state.exhausted = false;
            if (setjmp(state.jump))
            {
                png_destroy_read_struct(&state.decoder, &state.info, nullptr);
                return state.exhausted ? GlobalMapPngResult::OutOfMemory : GlobalMapPngResult::InvalidInput;
            }
            state.decoder = png_create_read_struct_2(PNG_LIBPNG_VER_STRING, &state,
                fail, warning, &state, allocate, release);
            if (!state.decoder)
                return GlobalMapPngResult::OutOfMemory;
            state.info = png_create_info_struct(state.decoder);
            if (!state.info)
                png_error(state.decoder, "Saved map PNG info allocation failed");
            png_set_read_fn(state.decoder, &state, read);
            png_set_crc_action(state.decoder, PNG_CRC_ERROR_QUIT, PNG_CRC_ERROR_QUIT);
            png_read_info(state.decoder, state.info);
            if (png_get_image_width(state.decoder, state.info) != state.width
                || png_get_image_height(state.decoder, state.info) != state.height)
            {
                png_destroy_read_struct(&state.decoder, &state.info, nullptr);
                return GlobalMapPngResult::DifferentSize;
            }
            const int color = png_get_color_type(state.decoder, state.info);
            const int depth = png_get_bit_depth(state.decoder, state.info);
            const bool transparency = png_get_valid(state.decoder, state.info, PNG_INFO_tRNS) != 0;
            if (color == PNG_COLOR_TYPE_PALETTE)
                png_set_palette_to_rgb(state.decoder);
            if (color == PNG_COLOR_TYPE_GRAY && depth < 8)
                png_set_expand_gray_1_2_4_to_8(state.decoder);
            if (transparency)
                png_set_tRNS_to_alpha(state.decoder);
            if (color == PNG_COLOR_TYPE_GRAY || color == PNG_COLOR_TYPE_GRAY_ALPHA)
                png_set_gray_to_rgb(state.decoder);
            if (!(color & PNG_COLOR_MASK_ALPHA) && !transparency)
                png_set_filler(state.decoder, depth == 16 ? 65535 : 255, PNG_FILLER_AFTER);
            if (depth == 16)
            {
                png_set_read_user_transform_fn(state.decoder, reduce16);
                png_set_user_transform_info(state.decoder, nullptr, 8, 4);
            }
            double gamma = 1.0 / 2.2;
            png_get_gAMA(state.decoder, state.info, &gamma);
            png_set_gamma(state.decoder, 2.2, gamma);
            state.passes = png_set_interlace_handling(state.decoder);
            png_read_update_info(state.decoder, state.info);
            // Older libpng retains the pre-user-transform depth in png_info;
            // the row callback and declared user depth govern copied pixels.
            const unsigned reportedDepth = png_get_bit_depth(state.decoder, state.info);
            if ((reportedDepth != 8 && !(depth == 16 && reportedDepth == 16))
                || png_get_channels(state.decoder, state.info) != 4
                || png_get_rowbytes(state.decoder, state.info) != std::size_t(state.width) * 4 * (reportedDepth / 8))
                png_error(state.decoder, "Unsupported transformed saved map row");
            auto* scratch = publish && !state.rows ? nullptr : static_cast<unsigned char*>(
                png_malloc(state.decoder, std::size_t(state.width) * 4));
            if (scratch)
                std::memset(scratch, 0, std::size_t(state.width) * 4);
            for (unsigned pass = 0; pass < state.passes; ++pass)
                for (unsigned row = 0; row < state.height; ++row)
                {
                    const unsigned y = state.height - 1 - row;
                    if (publish && state.rows && state.passes > 1)
                        state.transfer(state.rows, y, scratch, false);
                    png_read_row(state.decoder, publish && !state.rows ? state.destination + y * state.stride : scratch, nullptr);
                    if (publish && state.rows && !state.transfer(state.rows, y, scratch, true))
                    {
                        state.exhausted = true;
                        png_error(state.decoder, "Saved map row allocation failed");
                    }
                }
            png_read_end(state.decoder, nullptr);
            png_destroy_read_struct(&state.decoder, &state.info, nullptr);
            ++state.completed;
            return GlobalMapPngResult::Restored;
        }
    }

    // Matching dimensions only; the caller retains its existing resampling path
    // for changed content bounds or map resolution. The first complete decode
    // validates all image rows and CRCs without modifying the destination. The
    // second consumes the same immutable input, using the already allocated
    // workspace, and writes into the existing bottom-up overlay (Adam7 too).
    // Callers must abort loading on error; no partial result is published.
    inline GlobalMapPngResult restoreGlobalMapPngInPlace(std::span<const char> encoded,
        osg::Image& destination, GlobalMapPngStats* stats = nullptr,
        std::size_t arenaLimit = GlobalMapPngDetail::ArenaBytes)
    {
        if (stats)
            *stats = {};
        Detail::RgbaCopyLayout layout {};
        if (destination.getPixelFormat() != GL_RGBA || destination.getOrigin() != osg::Image::BOTTOM_LEFT
            || !Detail::mapByteLayout(destination, 4, layout))
            return GlobalMapPngResult::InvalidDestination;
        if (encoded.empty() || !encoded.data())
            return GlobalMapPngResult::InvalidInput;
        const auto input = reinterpret_cast<std::uintptr_t>(encoded.data());
        const auto output = reinterpret_cast<std::uintptr_t>(destination.data());
        if (encoded.size() > std::numeric_limits<std::uintptr_t>::max() - input
            || (input < output + layout.span && output < input + encoded.size()))
            return GlobalMapPngResult::InvalidInput;
        std::unique_ptr<GlobalMapPngDetail::State> state(new (std::nothrow) GlobalMapPngDetail::State);
        if (!state)
            return GlobalMapPngResult::OutOfMemory;
        state->encoded = encoded;
        state->capacity = std::min(arenaLimit, GlobalMapPngDetail::ArenaBytes);
        state->destination = destination.data();
        state->stride = layout.stride;
        state->width = destination.s();
        state->height = destination.t();
        auto result = GlobalMapPngDetail::decode(*state, false);
        if (result == GlobalMapPngResult::Restored)
            result = GlobalMapPngDetail::decode(*state, true);
        if (result == GlobalMapPngResult::Restored)
            destination.dirty();
        if (stats)
            *stats = { sizeof(*state), state->highWater, state->completed, state->passes };
        return result;
    }
}
