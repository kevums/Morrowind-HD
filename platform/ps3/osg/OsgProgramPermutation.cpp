#include "OsgProgramPermutation.hpp"
#include "ShaderSourceHash.hpp"

#include <algorithm>
#include <cstdint>
#include <string_view>

#include <osg/Program>
#include <osg/Shader>
#include <osg/State>

namespace OpenMWPS3::OSG
{
    namespace
    {
        const char* stageName(osg::Shader::Type type)
        {
            switch (type)
            {
                case osg::Shader::VERTEX:
                    return "GL_VERTEX_SHADER";
                case osg::Shader::TESSCONTROL:
                    return "GL_TESS_CONTROL_SHADER";
                case osg::Shader::TESSEVALUATION:
                    return "GL_TESS_EVALUATION_SHADER";
                case osg::Shader::GEOMETRY:
                    return "GL_GEOMETRY_SHADER";
                case osg::Shader::FRAGMENT:
                    return "GL_FRAGMENT_SHADER";
                case osg::Shader::COMPUTE:
                    return "GL_COMPUTE_SHADER";
                case osg::Shader::UNDEFINED:
                    break;
            }
            return nullptr;
        }

        Hash::Sha256Hex finalShaderHash(const osg::Shader& shader, osg::State& state,
            const std::string& defines, ShaderSourceMode mode)
        {
            const auto& source = shader.getShaderSource();
            if (mode == ShaderSourceMode::CapturedCompatibility)
                return ShaderSourceHash::withDefines(source, defines);
            // The OSG-generated mode mutates its input while replacing compatibility
            // built-ins. Keep the attached shader immutable in that mode.
            std::string converted(source);
            state.convertVertexShaderSourceToOsgBuiltIns(converted);
            return ShaderSourceHash::withDefines(converted, defines);
        }

        ProgramMapping reject(ProgramMapStatus status, std::uint32_t shaderCount = 0)
        {
            ProgramMapping result;
            result.status = status;
            result.attachedShaders = shaderCount;
            return result;
        }

    }

    bool ProgramPermutationCache::sameSignature(
        Entry& entry, const osg::Program& program, osg::State& state) const
    {
        const std::uint32_t shaderCount = program.getNumShaders();
        if (entry.shaderCount != shaderCount
            || (mSourceMode == ShaderSourceMode::OsgGenerated
                && (entry.vertexAttributeAliasing != state.getUseVertexAttributeAliasing()
                    || entry.modelViewProjectionUniforms
                        != state.getUseModelViewAndProjectionUniforms())))
            return false;
        for (std::uint32_t index = 0; index < shaderCount; ++index)
        {
            const osg::Shader* shader = program.getShader(index);
            if (shader == nullptr || entry.shaders[index] != shader)
                return false;
            const std::string& source = shader->getShaderSource();
            if (entry.sourceData[index] != source.data() || entry.sourceBytes[index] != source.size())
                return false;
            if (!shader->getShaderDefines().empty()
                && entry.defineStrings[index] != state.getDefineString(shader->getShaderDefines()))
                return false;
        }
        return true;
    }

    ProgramMapping ProgramPermutationCache::resolve(const osg::Program* program, osg::State& state)
    {
        ++mStats.lookups;
        if (program == nullptr)
        {
            ++mStats.rejected;
            return reject(ProgramMapStatus::NullProgram);
        }
        const std::uint32_t shaderCount = program->getNumShaders();
        if (shaderCount == 0)
        {
            ++mStats.rejected;
            return reject(ProgramMapStatus::NoShaders);
        }
        if (shaderCount > MaxAttachedShaders)
        {
            ++mStats.rejected;
            return reject(ProgramMapStatus::TooManyShaders, shaderCount);
        }

        const auto pointerHash = [](const void* const pointer)
        {
            std::uintptr_t value = reinterpret_cast<std::uintptr_t>(pointer);
            value >>= 4U;
            value ^= value >> 17U;
            value *= static_cast<std::uintptr_t>(0xed5ad4bbU);
            value ^= value >> 11U;
            return static_cast<std::size_t>(value);
        };
        const std::size_t frontSlot
            = pointerHash(program) & (FrontSlots - 1U);
        ++mStats.frontLookups;
        const std::uint16_t frontReference = mFront[frontSlot];
        std::size_t frontIndex = MaxEntries;
        Entry* destination = nullptr;
        if (frontReference != 0)
        {
            frontIndex = static_cast<std::size_t>(frontReference - 1U);
            if (frontIndex < mEntries.size())
            {
                Entry& entry = mEntries[frontIndex];
                ++mStats.lookupSlots;
                if (entry.occupied && entry.program.get() == program)
                {
                    destination = &entry;
                    if (sameSignature(entry, *program, state))
                    {
                        ++mStats.hits;
                        ++mStats.frontHits;
                        ProgramMapping cached = entry.mapping;
                        cached.cacheHit = true;
                        if (cached.status != ProgramMapStatus::Mapped)
                            ++mStats.rejected;
                        return cached;
                    }
                }
            }
        }

        std::uint32_t lookupSpan = 0;
        if (destination == nullptr)
        {
            for (std::size_t index = 0; index < mEntries.size(); ++index)
            {
                if (index == frontIndex)
                    continue;
                Entry& entry = mEntries[index];
                ++lookupSpan;
                ++mStats.lookupSlots;
                if (entry.occupied && entry.program.get() == program)
                {
                    destination = &entry;
                    if (sameSignature(entry, *program, state))
                    {
                        mFront[frontSlot]
                            = static_cast<std::uint16_t>(index + 1U);
                        mStats.lookupMaximumSpan
                            = std::max(mStats.lookupMaximumSpan, lookupSpan);
                        ++mStats.hits;
                        ProgramMapping cached = entry.mapping;
                        cached.cacheHit = true;
                        if (cached.status != ProgramMapStatus::Mapped)
                            ++mStats.rejected;
                        return cached;
                    }
                    break;
                }
                if (!entry.occupied)
                {
                    destination = &entry;
                    break;
                }
            }
        }
        mStats.lookupMaximumSpan
            = std::max(mStats.lookupMaximumSpan, lookupSpan);
        ++mStats.misses;
        if (destination == nullptr)
        {
            ++mStats.rejected;
            return reject(ProgramMapStatus::CacheFull, shaderCount);
        }

        Hash::Sha256Stream programDescription;
        programDescription.update("[");
        std::array<std::string, MaxAttachedShaders> defineStrings {};
        for (std::uint32_t index = 0; index < shaderCount; ++index)
        {
            const osg::Shader* shader = program->getShader(index);
            if (shader == nullptr)
            {
                ++mStats.rejected;
                return reject(ProgramMapStatus::NullShader, shaderCount);
            }
            const std::string& rawSource = shader->getShaderSource();
            if (rawSource.empty())
            {
                ++mStats.rejected;
                return reject(ProgramMapStatus::EmptySource, shaderCount);
            }
            // OSG substitutes $DISPLAY_SETTING tokens during compilation. No
            // such token exists in the pinned OpenMW corpus; rejecting it keeps
            // cache validity independent of mutable display settings.
            if (rawSource.find('$') != std::string::npos)
            {
                ++mStats.rejected;
                return reject(ProgramMapStatus::DynamicDisplayVariable, shaderCount);
            }
            const char* stage = stageName(shader->getType());
            if (stage == nullptr)
            {
                ++mStats.rejected;
                return reject(ProgramMapStatus::UnsupportedStage, shaderCount);
            }
            if (!shader->getShaderDefines().empty())
                defineStrings[index] = state.getDefineString(shader->getShaderDefines());
            const auto hash = finalShaderHash(*shader, state, defineStrings[index], mSourceMode);
            if (index != 0)
                programDescription.update(",");
            programDescription.update("{\"sha256\":\"");
            programDescription.update(std::string_view(hash.data(), 64));
            programDescription.update("\",\"stage\":\"");
            programDescription.update(stage);
            programDescription.update("\"}");
        }
        programDescription.update("]");
        ProgramMapping mapping;
        mapping.openmwPermutationSha256 = Hash::toLowerHex(programDescription.digest());
        mapping.attachedShaders = shaderCount;
        mapping.permutation = ShaderPack::findPermutation(
            std::string_view(mapping.openmwPermutationSha256.data(), 64));
        mapping.status = mapping.permutation == nullptr
            ? ProgramMapStatus::UnknownPermutation
            : ProgramMapStatus::Mapped;
        if (mapping.status != ProgramMapStatus::Mapped)
            ++mStats.rejected;

        const std::size_t destinationIndex
            = static_cast<std::size_t>(destination - mEntries.data());
        *destination = {};
        destination->occupied = true;
        destination->program = program;
        destination->vertexAttributeAliasing = state.getUseVertexAttributeAliasing();
        destination->modelViewProjectionUniforms = state.getUseModelViewAndProjectionUniforms();
        destination->shaderCount = shaderCount;
        destination->mapping = mapping;
        for (std::uint32_t index = 0; index < shaderCount; ++index)
        {
            const osg::Shader* shader = program->getShader(index);
            destination->shaders[index] = shader;
            destination->sourceData[index] = shader->getShaderSource().data();
            destination->sourceBytes[index] = shader->getShaderSource().size();
            destination->defineStrings[index] = std::move(defineStrings[index]);
        }
        mFront[frontSlot]
            = static_cast<std::uint16_t>(destinationIndex + 1U);
        std::uint32_t occupied = 0;
        for (const Entry& entry : mEntries)
            occupied += entry.occupied ? 1U : 0U;
        mStats.entries = occupied;
        return mapping;
    }

    void ProgramPermutationCache::clear()
    {
        for (Entry& entry : mEntries)
            entry = {};
        mFront.fill(0);
        mStats.entries = 0;
    }
}
