#pragma once

#include <cstdint>

#include "OsgProgramPermutation.hpp"
#include "OsgRenderLeafBridge.hpp"

namespace OpenMWPS3::OSG
{
    struct FiniteShaderSinkStats
    {
        std::uint32_t drawsVisited = 0;
        std::uint32_t drawsMapped = 0;
        std::uint32_t drawsSkipped = 0;
        std::uint32_t downstreamRejected = 0;
    };

    class FiniteShaderDownstream
    {
    public:
        virtual ~FiniteShaderDownstream() = default;
        virtual bool emit(const ResolvedDraw& draw, const ShaderPack::Permutation& permutation) = 0;
        virtual void reject(const Rejection& rejection) = 0;
        virtual void rejectProgram(const ResolvedDraw& draw, const ProgramMapping& mapping) = 0;
    };

    // Adapts resolved OSG leaves to the finite offline shader pack. Unknown
    // programs are reported and skipped; they never reach the RSX-facing sink.
    class FiniteShaderDrawSink final : public ResolvedDrawSink
    {
    public:
        FiniteShaderDrawSink(
            osg::State& state, ProgramPermutationCache& programCache, FiniteShaderDownstream& downstream)
            : mState(state)
            , mProgramCache(programCache)
            , mDownstream(downstream)
        {
        }

        bool emit(const ResolvedDraw& draw) override;
        void reject(const Rejection& rejection) override;

        [[nodiscard]] const FiniteShaderSinkStats& stats() const { return mStats; }
        [[nodiscard]] const ProgramMapping& lastProgramMapping() const { return mLastProgramMapping; }

    private:
        osg::State& mState;
        ProgramPermutationCache& mProgramCache;
        FiniteShaderDownstream& mDownstream;
        FiniteShaderSinkStats mStats {};
        ProgramMapping mLastProgramMapping {};
    };
}
