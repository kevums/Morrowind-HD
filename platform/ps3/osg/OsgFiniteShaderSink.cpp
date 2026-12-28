#include "OsgFiniteShaderSink.hpp"
#include "../renderer/RenderWorkTiming.hpp"
#include "OsgConstantDiffuse.hpp"

#include <cstdio>
#include <osg/State>
#include <osg/StateSet>

namespace OpenMWPS3::OSG
{
    namespace
    {
        bool usesMaterialColors(osg::State& state)
        {
            // Resolve from the current stack, as the leaf extractor does.
            // OSG's cached uniform map can lag a StateSet changed after cull.
            const osg::Uniform* uniform = nullptr;
            osg::StateAttribute::OverrideValue mode = 0;
            for (const osg::StateSet* stateSet : state.getStateSetStack())
            {
                if (stateSet == nullptr)
                    continue;
                const auto* pair = stateSet->getUniformPair("colorMode");
                if (pair == nullptr || (uniform != nullptr && (mode & osg::StateAttribute::OVERRIDE) != 0
                        && (pair->second & osg::StateAttribute::PROTECTED) == 0))
                    continue;
                uniform = pair->first;
                mode = pair->second;
            }
            int colorMode = -1;
            return uniform != nullptr && uniform->getType() == osg::Uniform::INT
                && uniform->get(colorMode) && colorMode == 0;
        }
    }

    bool FiniteShaderDrawSink::emit(const ResolvedDraw& draw)
    {
        Renderer::RenderWorkScope wp1336Scope(Renderer::RenderWorkKind::ShaderDispatch);
        ++mStats.drawsVisited;
        mLastProgramMapping = mProgramCache.resolve(draw.program, mState);
        if (mLastProgramMapping.status != ProgramMapStatus::Mapped
            || mLastProgramMapping.permutation == nullptr)
        {
#if defined(__PSL1GHT__)
            if (draw.simpleWater)
            {
                static bool reported = false;
                if (!reported)
                {
                    std::printf(
                        "OPENMW_PS3_WP1113_SIMPLE_WATER_PROGRAM schema=1 "
                        "status=%u sha=%.64s mapped_program=unknown downstream=0\n",
                        static_cast<unsigned int>(mLastProgramMapping.status),
                        mLastProgramMapping.openmwPermutationSha256.data());
                    std::fflush(stdout);
                    reported = true;
                }
            }
#endif
            ++mStats.drawsSkipped;
            mDownstream.rejectProgram(draw, mLastProgramMapping);
            return true;
        }

        const bool untextured = std::string_view(mLastProgramMapping.openmwPermutationSha256.data())
            == ShaderPack::UntexturedWorldLitSha256;
        if (draw.constantWhiteDiffuse
            || (untextured && (!hasConstantWhiteDiffuseInputs(draw) || !usesMaterialColors(mState)))
            || (!untextured && draw.texCoords == nullptr
                && draw.environmentRoute != EnvironmentRouteCategory::Sky))
        {
            // An ordinary textured program must not acquire synthetic UVs.
            // The trusted marker cannot be supplied by an upstream caller.
            mLastProgramMapping.status = ProgramMapStatus::IncompatibleDraw;
            ++mStats.drawsSkipped;
            mDownstream.rejectProgram(draw, mLastProgramMapping);
            return true;
        }
        ++mStats.drawsMapped;
        bool downstreamAccepted;
        if (untextured)
        {
            ResolvedDraw nativeDraw = draw;
            nativeDraw.constantWhiteDiffuse = true;
            downstreamAccepted = mDownstream.emit(nativeDraw, *mLastProgramMapping.permutation);
        }
        else
            downstreamAccepted = mDownstream.emit(draw, *mLastProgramMapping.permutation);
#if defined(__PSL1GHT__)
        if (draw.simpleWater)
        {
            static bool reported = false;
            if (!reported)
            {
                std::printf(
                    "OPENMW_PS3_WP1113_SIMPLE_WATER_PROGRAM schema=1 "
                    "status=%u sha=%.64s mapped_program=%.*s downstream=%u\n",
                    static_cast<unsigned int>(mLastProgramMapping.status),
                    mLastProgramMapping.openmwPermutationSha256.data(),
                    static_cast<int>(mLastProgramMapping.permutation->name.size()),
                    mLastProgramMapping.permutation->name.data(),
                    downstreamAccepted ? 1U : 0U);
                std::fflush(stdout);
                reported = true;
            }
        }
#endif
        if (!downstreamAccepted)
        {
            ++mStats.downstreamRejected;
            return false;
        }
        return true;
    }

    void FiniteShaderDrawSink::reject(const Rejection& rejection)
    {
        mDownstream.reject(rejection);
    }
}
