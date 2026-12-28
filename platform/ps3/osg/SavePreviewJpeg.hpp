#pragma once

#include <csetjmp>
#include <cstdio>
#include <memory>
#include <new>
#include <span>

#include <jpeglib.h>

#include "../renderer/SavePreview.hpp"

namespace OpenMWPS3::OSG
{
    namespace SavePreviewJpegDetail
    {
        constexpr unsigned MaximumDimension = 4096;
        constexpr std::size_t MaximumEncodedBytes = 4 * 1024 * 1024;

        struct Error
        {
            jpeg_error_mgr manager {};
            std::jmp_buf jump;
        };

        struct State
        {
            jpeg_decompress_struct decoder {};
            Error error;
            jpeg_source_mgr source {};
            unsigned char row[MaximumDimension * 3];
        };

        inline void fail(j_common_ptr decoder)
        {
            auto* error = reinterpret_cast<Error*>(decoder->err);
            std::longjmp(error->jump, 1);
        }

        inline void message(j_common_ptr decoder, int level)
        {
            // A truncated/corrupt optional image must not be silently completed.
            if (level < 0)
                fail(decoder);
        }

        inline void nothing(j_decompress_ptr) {}
        inline boolean exhausted(j_decompress_ptr decoder)
        {
            fail(reinterpret_cast<j_common_ptr>(decoder));
            return FALSE;
        }
        inline void skip(j_decompress_ptr decoder, long bytes)
        {
            if (bytes <= 0)
                return;
            if (static_cast<unsigned long>(bytes) > decoder->src->bytes_in_buffer)
                fail(reinterpret_cast<j_common_ptr>(decoder));
            decoder->src->next_input_byte += bytes;
            decoder->src->bytes_in_buffer -= bytes;
        }
    }

    // Baseline interleaved JPEG only. Progressive/multi-scan images require
    // image-sized coefficient storage; leave their optional preview absent.
    // Decode one scaled scanline at a time into a fixed-size bottom-up RGB image.
    // The destination is usable only on true; no partial image is published.
    inline bool decodeSavePreviewJpeg(std::span<const char> encoded,
        std::span<unsigned char> rgb)
    {
        using namespace SavePreviewJpegDetail;
        constexpr auto Width = Renderer::SavePreviewDisplayWidth;
        constexpr auto Height = Renderer::SavePreviewDisplayHeight;
        if (encoded.empty() || encoded.size() > MaximumEncodedBytes
            || rgb.size() != Width * Height * 3)
            return false;
        // Keep longjmp-modified state on the heap, and create all C++ owners
        // before setjmp. No C++ destructor is bypassed by libjpeg errors.
        std::unique_ptr<State> state(new (std::nothrow) State);
        if (!state)
            return false;
        auto* decoder = &state->decoder;
        decoder->err = jpeg_std_error(&state->error.manager);
        state->error.manager.error_exit = fail;
        state->error.manager.emit_message = message;
        if (setjmp(state->error.jump))
        {
            jpeg_destroy_decompress(decoder);
            return false;
        }
        jpeg_create_decompress(decoder);
        decoder->mem->max_memory_to_use = 512 * 1024;
        state->source.init_source = nothing;
        state->source.fill_input_buffer = exhausted;
        state->source.skip_input_data = skip;
        state->source.resync_to_restart = jpeg_resync_to_restart;
        state->source.term_source = nothing;
        state->source.next_input_byte = reinterpret_cast<const JOCTET*>(encoded.data());
        state->source.bytes_in_buffer = encoded.size();
        decoder->src = &state->source;
        if (jpeg_read_header(decoder, TRUE) != JPEG_HEADER_OK
            || !decoder->image_width || !decoder->image_height
            || decoder->image_width > MaximumDimension || decoder->image_height > MaximumDimension
            || decoder->progressive_mode || decoder->arith_code
            || (decoder->num_components != 1 && decoder->num_components != 3)
            || decoder->comps_in_scan != decoder->num_components)
        {
            jpeg_destroy_decompress(decoder);
            return false;
        }
        decoder->out_color_space = JCS_RGB;
        decoder->scale_num = 1;
        decoder->scale_denom = 1;
        while (decoder->scale_denom < 8
            && decoder->image_width / (decoder->scale_denom * 2) >= Width
            && decoder->image_height / (decoder->scale_denom * 2) >= Height)
            decoder->scale_denom *= 2;
        if (!jpeg_start_decompress(decoder) || decoder->output_components != 3
            || !decoder->output_width || !decoder->output_height
            || decoder->output_width > MaximumDimension || decoder->output_height > MaximumDimension)
        {
            jpeg_destroy_decompress(decoder);
            return false;
        }
        const auto crop = Renderer::savePreviewCrop(decoder->output_width,
            decoder->output_height, Width, Height);
        unsigned destinationY = 0;
        while (decoder->output_scanline < decoder->output_height)
        {
            const auto sourceY = decoder->output_scanline;
            JSAMPROW row = state->row;
            if (jpeg_read_scanlines(decoder, &row, 1) != 1)
            {
                jpeg_destroy_decompress(decoder);
                return false;
            }
            while (destinationY < Height
                && crop.y + Renderer::savePreviewSample(destinationY, crop.height, Height) == sourceY)
            {
                for (unsigned x = 0; x < Width; ++x)
                {
                    const auto sx = crop.x + Renderer::savePreviewSample(x, crop.width, Width);
                    const auto destination = ((Height - 1 - destinationY) * Width + x) * 3;
                    for (unsigned channel = 0; channel < 3; ++channel)
                        rgb[destination + channel] = row[sx * 3 + channel];
                }
                ++destinationY;
            }
        }
        const bool complete = destinationY == Height && jpeg_finish_decompress(decoder);
        jpeg_destroy_decompress(decoder);
        return complete;
    }
}
