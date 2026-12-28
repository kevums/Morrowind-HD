#include "OsgNativeParticleSystem.hpp"

#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <osg/FrameStamp>

namespace
{
    using namespace OpenMWPS3::OSG;
    void require(bool value, const char* message)
    {
        if (!value) { std::cerr << "FAIL: " << message << '\n'; std::exit(1); }
    }
    bool close(const osg::Vec3& a, const osg::Vec3& b) { return (a - b).length2() < 0.000001f; }
    class System : public NativeParticleSystem
    {
    public:
        System() = default;
        System(const System& other) : NativeParticleSystem(other, osg::CopyOp::SHALLOW_COPY) {}
        bool dirtyDelta() const { return _dirty_dt; }
        void clearDirtyDelta() { _dirty_dt = false; }
    };
    osgParticle::Particle particle(osg::Vec3 position = {})
    {
        osgParticle::Particle p;
        p.setLifeTime(0);
        p.setPosition(position);
        p.setSizeRange({ 1.f, 1.f });
        p.setAlphaRange({ 0.5f, 0.5f });
        p.setColorRange({ osg::Vec4(0.2f, 0.4f, 0.6f, 0.8f), osg::Vec4(0.2f, 0.4f, 0.6f, 0.8f) });
        p.update(0.0, false);
        return p;
    }
    const osg::Vec3Array& positions(const ParticleGeometryResult& r)
    {
        require(r.status == ParticleGeometryStatus::Ready && r.geometry, "ready snapshot required");
        return *dynamic_cast<const osg::Vec3Array*>(r.geometry->getVertexArray());
    }
}

int main()
{
    osg::ref_ptr<System> system = new System;
    system->clearDirtyDelta();
    auto result = system->prepareParticleGeometry(osg::Matrix::identity(), 7);
    require(result.status == ParticleGeometryStatus::Empty && system->getLastFrameNumber() == 7
        && !system->dirtyDelta(), "empty systems preserve OSG draw bookkeeping without generating geometry");
    auto p = particle();
    system->createParticle(&p);
    result = system->prepareParticleGeometry(osg::Matrix::identity(), 8);
    require(system->getLastFrameNumber() == 8 && system->dirtyDelta(), "visible systems refresh culling/delta bookkeeping");
    const auto& vertices = positions(result);
    const osg::Vec3 expected[] = { {-1,-1,0}, {1,-1,0}, {1,1,0}, {1,1,0}, {-1,1,0}, {-1,-1,0} };
    require(vertices.size() == 6, "one quad becomes exactly two triangles");
    for (unsigned i = 0; i < 6; ++i) require(close(vertices[i], expected[i]), "quad winding and corners");
    const auto* uv = dynamic_cast<const osg::Vec2Array*>(result.geometry->getTexCoordArray(0));
    const auto* colors = dynamic_cast<const osg::Vec4Array*>(result.geometry->getColorArray());
    const auto* normals = dynamic_cast<const osg::Vec3Array*>(result.geometry->getNormalArray());
    require((*uv)[0] == osg::Vec2(0,0) && (*uv)[2] == osg::Vec2(1,1), "source UV bounds preserved");
    require(std::fabs((*colors)[0].a() - 0.4f) < 0.000001f && (*colors)[0].r() == 0.2f,
        "particle opacity multiplies color alpha without premultiplying RGB");
    require(normals->getBinding() == osg::Array::BIND_PER_VERTEX && close((*normals)[0], {0.3f,0.3f,0.3f}),
        "NifOsg overall normal expanded to the native vertex layout");
    const auto* geometry = result.geometry;
    const auto* storage = vertices.getDataPointer();
    const auto modified = vertices.getModifiedCount();
    system->getParticle(0)->setPosition({3,4,5});
    auto again = system->prepareParticleGeometry(osg::Matrix::identity(), 9);
    require(again.geometry == geometry && positions(again).getDataPointer() == storage
        && positions(again).getModifiedCount() > modified && close(positions(again)[0], {2,3,5}),
        "successive frames reuse arrays and publish dirty geometry");
    const auto beforeOtherEye = positions(again).getModifiedCount();
    auto otherEye = system->prepareParticleGeometry(osg::Matrix::translate(0.065,0,0), 9);
    require(positions(otherEye).getModifiedCount() == beforeOtherEye,
        "a translated stereo eye with identical geometry must not trigger another upload");
    const auto age = system->getParticle(0)->getAge();
    system->prepareParticleGeometry(osg::Matrix::rotate(osg::PI_2, osg::Vec3(0,0,1)), 9);
    require(system->getParticle(0)->getAge() == age, "another eye must not simulate particles again");

    system->getParticle(0)->setPosition({0,0,0});
    system->setParticleScaleReferenceFrame(osgParticle::ParticleSystem::LOCAL_COORDINATES);
    auto local = system->prepareParticleGeometry(osg::Matrix::scale(2,4,1), 10);
    require(close(positions(local)[0], {-1,-1,0}), "local-reference billboard axis lengths follow OSG");
    system->setParticleScaleReferenceFrame(osgParticle::ParticleSystem::WORLD_COORDINATES);
    auto world = system->prepareParticleGeometry(osg::Matrix::scale(2,4,1), 11);
    require(close(positions(world)[0], {-0.5f,-0.25f,0}), "world-reference billboard scaling compensates model scale");
    system->setParticleAlignment(osgParticle::ParticleSystem::FIXED);
    auto fixed = system->prepareParticleGeometry(osg::Matrix::scale(2,4,1), 12);
    require(close(positions(fixed)[0], {-1,-1,0}), "fixed alignment retains its local basis");
    system->getParticle(0)->setAngle({0,0,static_cast<float>(osg::PI_2)});
    auto rotated = system->prepareParticleGeometry(osg::Matrix::identity(), 13);
    require(close(positions(rotated)[0], {1,-1,0}), "particle rotation applies before billboard alignment");

    auto second = particle({10,0,0});
    second.setTextureTileRange(2,2,1,1);
    second.update(0.0, false);
    system->createParticle(&second);
    auto pair = system->prepareParticleGeometry(osg::Matrix::identity(), 14);
    require(positions(pair).size() == 12 && close(positions(pair)[6], {9,-1,0}),
        "multiple particles retain source sequence and independent orientation");
    uv = dynamic_cast<const osg::Vec2Array*>(pair.geometry->getTexCoordArray(0));
    require((*uv)[6] == osg::Vec2(second.getSTexCoord(),second.getTTexCoord())
        && (*uv)[8] == osg::Vec2(second.getSTexCoord()+second.getSTexTile(),second.getTTexCoord()+second.getTTexTile()),
        "particle texture atlas tiles are retained");
    system->setSortMode(osgParticle::ParticleSystem::SORT_BACK_TO_FRONT);
    system->setVisibilityDistance(5);
    system->getParticle(0)->setDepth(6);
    system->getParticle(1)->setDepth(2);
    auto filtered = system->prepareParticleGeometry(osg::Matrix::identity(), 15);
    require(positions(filtered).size() == 6 && close(positions(filtered)[0], {9,-1,0}), "OSG visibility-distance filter");
    system->getParticle(1)->kill();
    system->getParticle(1)->update(0.0, false);
    require(system->prepareParticleGeometry(osg::Matrix::identity(), 16).status == ParticleGeometryStatus::Empty,
        "dead and out-of-range particles do not submit stale geometry");
    osg::ref_ptr<System> clone = new System(*system);
    clone->createParticle(&p);
    const auto cloned = clone->prepareParticleGeometry(osg::Matrix::identity(), 17);
    require(cloned.status == ParticleGeometryStatus::Ready && cloned.geometry != geometry,
        "clones never share their mutable rendering snapshot");
    system->setVisibilityDistance(0);
    system->getParticle(0)->setShape(osgParticle::Particle::LINE);
    require(system->prepareParticleGeometry(osg::Matrix::identity(), 18).status == ParticleGeometryStatus::Unsupported,
        "unsupported shape rejects the system rather than dropping one particle");
    system->getParticle(0)->setShape(osgParticle::Particle::QUAD);
    system->setDoublePassRendering(true);
    require(system->prepareParticleGeometry(osg::Matrix::identity(), 19).status == ParticleGeometryStatus::Unsupported,
        "double-pass semantics cannot become a silent single pass");
    system->setDoublePassRendering(false);
    system->setUseVertexArray(true);
    require(system->prepareParticleGeometry(osg::Matrix::identity(), 20).status == ParticleGeometryStatus::Unsupported,
        "shader-expanded point particles require their own contract");
    system->setUseVertexArray(false);
    system->setParticleAlignment(osgParticle::ParticleSystem::BILLBOARD);
    require(system->prepareParticleGeometry(osg::Matrix::scale(0,1,1), 21).status == ParticleGeometryStatus::Unsupported,
        "singular billboard basis is rejected");
    system->getParticle(0)->setPosition({std::numeric_limits<float>::quiet_NaN(),0,0});
    require(system->prepareParticleGeometry(osg::Matrix::identity(), 22).status == ParticleGeometryStatus::Unsupported,
        "nonfinite particle state is rejected before submission");

    osg::ref_ptr<System> recovery = new System;
    recovery->createParticle(&p);
    osg::ref_ptr<const osg::Geometry> oldSnapshot = recovery->prepareParticleGeometry(osg::Matrix::identity(), 1).geometry;
    auto overflow = particle({std::numeric_limits<float>::max(),0,0});
    overflow.setSizeRange({std::numeric_limits<float>::max(),std::numeric_limits<float>::max()});
    overflow.update(0.0, false);
    recovery->createParticle(&overflow);
    require(recovery->prepareParticleGeometry(osg::Matrix::identity(), 2).status == ParticleGeometryStatus::Unsupported,
        "finite inputs whose generated corners overflow reject the whole snapshot");
    *recovery->getParticle(1) = p;
    const auto recovered = recovery->prepareParticleGeometry(osg::Matrix::identity(), 3);
    require(positions(recovered).size() == 12 && recovered.geometry != oldSnapshot.get()
        && recovered.geometry->getPrimitiveSet(0)->getNumIndices() == 12,
        "recovery after partial generation rebuilds geometry and primitive counts");
    std::cout << "WP1316_NATIVE_PARTICLE_SNAPSHOT_PASS\n";
}
