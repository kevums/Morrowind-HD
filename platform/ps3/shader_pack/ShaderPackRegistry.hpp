#pragma once

#include <cstddef>
#include <cstdint>
#include <string_view>

#include "ShaderPermutationCatalog.hpp"

namespace OpenMWPS3::ShaderPack
{
    struct Program
    {
        const char* name;
        const char* openmwPermutationSha256;
        const std::uint8_t* vertexProgram;
        std::size_t vertexProgramBytes;
        const std::uint8_t* fragmentProgram;
        std::size_t fragmentProgramBytes;
    };

    struct ValidationResult
    {
        bool passed = false;
        std::uint32_t programs = 0;
        std::uint32_t artifacts = 0;
        std::uint32_t embeddedBytes = 0;
        std::uint32_t vertexUCodeBytes = 0;
        std::uint32_t fragmentUCodeBytes = 0;
        std::uint32_t vertexConstants = 0;
        std::uint32_t fragmentConstants = 0;
        std::uint32_t vertexAttributes = 0;
        std::uint32_t fragmentSamplers = 0;
        bool unknownPermutationRejected = false;
        std::uint64_t fnv1a64 = 0;
    };

    [[nodiscard]] const Program* findProgram(std::string_view openmwPermutationSha256);
    [[nodiscard]] bool validateEmbeddedPack(ValidationResult& result);
}
