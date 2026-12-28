#pragma once

#include "OsgParticleGeometryProvider.hpp"

#include <cmath>
#include <limits>
#include <osg/Geometry>
#include <osgParticle/ParticleSystem>

namespace OpenMWPS3::OSG
{
    // NifOsg keeps ownership of simulation, emitters and controllers. This base
    // replaces only osgParticle's draw-side array generation and bookkeeping.
    class NativeParticleSystem : public osgParticle::ParticleSystem, public ParticleGeometryProvider
    {
    public:
        NativeParticleSystem() = default;
        NativeParticleSystem(const NativeParticleSystem& other, const osg::CopyOp& copy)
            : osgParticle::ParticleSystem(other, copy)
        {
            // Every cloned emitter gets independent mutable rendering arrays.
        }

        ParticleGeometryResult prepareParticleGeometry(
            const osg::Matrix& modelView, std::uint32_t frame) const override
        {
            ScopedReadLock lock(_readWriteMutex);
            if (_useVertexArray || _useShaders || _doublepass || _detail <= 0
                || (_alignment != BILLBOARD && _alignment != FIXED))
                return {};
            for (int i = 0; i < 16; ++i)
                if (!std::isfinite(modelView.ptr()[i]))
                    return {};

            // The updater and emitter use these fields to detect culled systems.
            // As in OSG, even a system with no particles records the draw frame.
            _last_frame = frame;
            if (_particles.empty())
                return { ParticleGeometryStatus::Empty, nullptr };
            _dirty_dt = true;

            const auto visible = [this](const osgParticle::Particle& particle) {
                return particle.isAlive() && (_sortMode == NO_SORT || _visibilityDistance <= 0.0
                    || (particle.getDepth() >= 0.0 && particle.getDepth() <= _visibilityDistance));
            };
            std::size_t count = 0;
            for (std::size_t i = 0; i < _particles.size(); i += static_cast<std::size_t>(_detail))
            {
                const auto& p = _particles[i];
                if (!visible(p))
                    continue;
                switch (p.getShape())
                {
                    case osgParticle::Particle::QUAD:
                    case osgParticle::Particle::QUAD_TRIANGLESTRIP:
                    case osgParticle::Particle::HEXAGON:
                    case osgParticle::Particle::USER: break; // OSG renders these as quads too.
                    default: return {};
                }
                if (!finite(p.getPosition()) || !finite(p.getAngle()) || !finite(p.getCurrentColor())
                    || !std::isfinite(p.getCurrentSize()) || !std::isfinite(p.getCurrentAlpha())
                    || !std::isfinite(p.getSTexCoord()) || !std::isfinite(p.getTTexCoord())
                    || !std::isfinite(p.getSTexTile()) || !std::isfinite(p.getTTexTile()))
                    return {};
                ++count;
            }
            if (count == 0)
                return { ParticleGeometryStatus::Empty, nullptr };
            if (count > static_cast<std::size_t>(std::numeric_limits<GLsizei>::max()) / 6)
                return {};

            osg::Vec3 baseX = _align_X_axis, baseY = _align_Y_axis;
            if (_alignment == BILLBOARD)
            {
                const float x2 = osg::Matrix::transform3x3(modelView, baseX).length2();
                const float y2 = osg::Matrix::transform3x3(modelView, baseY).length2();
                if (!(x2 > 0.f) || !(y2 > 0.f) || !std::isfinite(x2) || !std::isfinite(y2))
                    return {};
                baseX *= _particleScaleReferenceFrame == LOCAL_COORDINATES ? 1.f / std::sqrt(x2) : 1.f / x2;
                baseY *= _particleScaleReferenceFrame == LOCAL_COORDINATES ? 1.f / std::sqrt(y2) : 1.f / y2;
            }
            if (!finite(baseX) || !finite(baseY))
                return {};

            if (!mGeometry)
            {
                mGeometry = new osg::Geometry;
                mGeometry->setName("OpenMWPS3ParticleSnapshot");
                mGeometry->setDataVariance(osg::Object::DYNAMIC);
                mGeometry->setUseDisplayList(false);
                mPositions = new osg::Vec3Array;
                mNormals = new osg::Vec3Array;
                mTexCoords = new osg::Vec2Array;
                mColors = new osg::Vec4Array;
                mGeometry->setVertexArray(mPositions);
                mGeometry->setNormalArray(mNormals, osg::Array::BIND_PER_VERTEX);
                mGeometry->setTexCoordArray(0, mTexCoords, osg::Array::BIND_PER_VERTEX);
                mGeometry->setColorArray(mColors, osg::Array::BIND_PER_VERTEX);
                mTriangles = new osg::DrawArrays(GL_TRIANGLES, 0, 0);
                mGeometry->addPrimitiveSet(mTriangles);
            }
            const std::size_t vertices = count * 6;
            // Resize reuses capacity. Storage follows the live particle peak,
            // rather than allocating a new geometry or retaining prior frames.
            const bool sizeChanged = mPositions->size() != vertices;
            bool positionsChanged = sizeChanged, uvChanged = sizeChanged, colorsChanged = sizeChanged;
            if (sizeChanged)
            {
                mPositions->resize(vertices);
                mNormals->resize(vertices, osg::Vec3(0.3f, 0.3f, 0.3f));
                mTexCoords->resize(vertices);
                mColors->resize(vertices);
            }
            std::size_t output = 0;
            const float detailScale = std::sqrt(static_cast<float>(_detail));
            for (std::size_t i = 0; i < _particles.size(); i += static_cast<std::size_t>(_detail))
            {
                const auto& p = _particles[i];
                if (!visible(p))
                    continue;
                osg::Vec3 x = baseX, y = baseY;
                const auto& angle = p.getAngle();
                if (angle != osg::Vec3())
                {
                    const osg::Matrix rotation = osg::Matrix::rotate(angle.x(), osg::Vec3(1, 0, 0),
                        angle.y(), osg::Vec3(0, 1, 0), angle.z(), osg::Vec3(0, 0, 1));
                    x = osg::Matrix::transform3x3(x, rotation);
                    y = osg::Matrix::transform3x3(y, rotation);
                }
                if (_alignment == BILLBOARD)
                {
                    x = osg::Matrix::transform3x3(modelView, x);
                    y = osg::Matrix::transform3x3(modelView, y);
                }
                x *= p.getCurrentSize() * detailScale;
                y *= p.getCurrentSize() * detailScale;
                const auto& position = p.getPosition();
                const osg::Vec3 corners[] = { position - x - y, position + x - y,
                    position + x + y, position - x + y };
                const float s = p.getSTexCoord(), t = p.getTTexCoord();
                const osg::Vec2 uv[] = { { s, t }, { s + p.getSTexTile(), t },
                    { s + p.getSTexTile(), t + p.getTTexTile() }, { s, t + p.getTTexTile() } };
                osg::Vec4 color = p.getCurrentColor();
                color.a() *= p.getCurrentAlpha();
                if (!finite(color))
                    return discardSnapshot();
                for (unsigned int corner = 0; corner < 4; ++corner)
                    if (!finite(corners[corner]) || !finite(uv[corner]))
                        return discardSnapshot();
                for (const unsigned int corner : { 0U, 1U, 2U, 2U, 3U, 0U })
                {
                    positionsChanged = positionsChanged || (*mPositions)[output] != corners[corner];
                    uvChanged = uvChanged || (*mTexCoords)[output] != uv[corner];
                    colorsChanged = colorsChanged || (*mColors)[output] != color;
                    (*mPositions)[output] = corners[corner];
                    (*mTexCoords)[output] = uv[corner];
                    (*mColors)[output] = color;
                    ++output;
                }
            }
            if (sizeChanged)
            {
                mTriangles->setCount(static_cast<GLsizei>(vertices));
                mTriangles->dirty();
                mNormals->dirty();
            }
            // A second eye with the same billboard basis can reuse the native
            // upload. Compare generated values, not just the frame number, so
            // changes made during a frame are still published.
            if (positionsChanged) { mPositions->dirty(); mGeometry->dirtyBound(); }
            if (uvChanged) mTexCoords->dirty();
            if (colorsChanged) mColors->dirty();
            return { ParticleGeometryStatus::Ready, mGeometry.get() };
        }

    protected:
        ~NativeParticleSystem() override = default;

    private:
        ParticleGeometryResult discardSnapshot() const
        {
            // Generation may have resized or partially overwritten the arrays.
            // Rebuild them next time so their counts and upload dirty stamps
            // cannot survive an interrupted snapshot.
            mGeometry = nullptr;
            mPositions = nullptr;
            mNormals = nullptr;
            mTexCoords = nullptr;
            mColors = nullptr;
            mTriangles = nullptr;
            return {};
        }

        template<class Vector> static bool finite(const Vector& vector)
        {
            for (int i = 0; i < Vector::num_components; ++i)
                if (!std::isfinite(vector[i]))
                    return false;
            return true;
        }

        mutable osg::ref_ptr<osg::Geometry> mGeometry;
        mutable osg::ref_ptr<osg::Vec3Array> mPositions, mNormals;
        mutable osg::ref_ptr<osg::Vec2Array> mTexCoords;
        mutable osg::ref_ptr<osg::Vec4Array> mColors;
        mutable osg::ref_ptr<osg::DrawArrays> mTriangles;
    };
}
