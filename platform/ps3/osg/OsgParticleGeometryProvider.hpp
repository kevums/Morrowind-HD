#pragma once

#include <cstdint>
#include <osg/Matrix>

namespace osg { class Geometry; }

namespace OpenMWPS3::OSG
{
    enum class ParticleGeometryStatus { Ready, Empty, Unsupported };

    struct ParticleGeometryResult
    {
        ParticleGeometryStatus status = ParticleGeometryStatus::Unsupported;
        const osg::Geometry* geometry = nullptr;
    };

    // A synchronous snapshot for the serial native draw traversal. The provider
    // owns its arrays until the next call; no particle simulation runs here.
    class ParticleGeometryProvider
    {
    public:
        virtual ParticleGeometryResult prepareParticleGeometry(
            const osg::Matrix& modelView, std::uint32_t frame) const = 0;

    protected:
        virtual ~ParticleGeometryProvider() = default;
    };
}
