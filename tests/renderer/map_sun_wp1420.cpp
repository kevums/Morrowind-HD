// Actual retained/candidate resolver bodies and OSG state resolution are
// generated from the verified shipped-source identity, not reimplemented here.
#include "ActualMapSun.hpp"
#include <iostream>
#include <stdexcept>
#include <string>

namespace
{
    using namespace Actual;
    void check(bool value, const char* reason)
    {
        if (!value) throw std::runtime_error(reason);
    }

    osg::Matrixf light(float red)
    {
        osg::Matrixf value;
        value(0, 0) = -0.3f; value(0, 1) = -0.3f; value(0, 2) = 0.7f;
        value(1, 0) = value(1, 1) = value(1, 2) = 0.f;
        value(2, 0) = red; value(2, 1) = value(2, 2) = 0.7f;
        value(3, 0) = value(3, 1) = value(3, 2) = 0.f;
        return value;
    }

    osg::ref_ptr<osg::Uniform> buffer(float red, unsigned count = 8)
    {
        osg::ref_ptr<osg::Uniform> value = new osg::Uniform(osg::Uniform::FLOAT_MAT4, "LightBuffer", count);
        for (unsigned index = 0; index < count; ++index) value->setElement(index, light(red + index));
        return value;
    }

    struct Scene
    {
        osg::ref_ptr<osg::State> state = new osg::State;
        osg::ref_ptr<osg::StateSet> camera = new osg::StateSet;
        osg::ref_ptr<osg::StateSet> world = new osg::StateSet;
        Scene()
        {
            osg::ref_ptr<osg::LightModel> ambient = new osg::LightModel;
            ambient->setAmbientIntensity(osg::Vec4(0.3f, 0.3f, 0.3f, 1.f));
            camera->setAttributeAndModes(ambient, osg::StateAttribute::ON | osg::StateAttribute::OVERRIDE);
            camera->addUniform(buffer(0.7f), osg::StateAttribute::ON | osg::StateAttribute::OVERRIDE);
            world->addUniform(buffer(0.05f));
            world->addUniform(new osg::Uniform("PointLightCount", 0));
            state->pushStateSet(camera);
            state->pushStateSet(world);
        }
        ~Scene() { while (state->getStateSetStackSize()) state->popStateSet(); }
        ResolvedWorldState resolve(bool batched)
        {
            LeafUniformBatch batch(*state);
            return resolveWorldState(*state, batched ? &batch : nullptr);
        }
    };

    void run(bool candidate)
    {
        const auto fallback = light(0.05f);
        std::copy(fallback.ptr(), fallback.ptr()+16, gPublishedOpenMwSun.matrix.begin());
        gPublishedOpenMwSun.valid = true;
        unsigned cases = 0;
        for (bool batched : {false, true})
        {
            for (int count : {-4, 0, 1, 3, 99})
            {
                Scene scene;
                scene.world->getUniform("PointLightCount")->set(count);
                const auto result = scene.resolve(batched);
                const int expected = std::clamp(count, 1, 8);
                check(result.lightCount == expected, "sun or point count mismatch");
                const float sun = count <= 0 && !candidate ? 0.05f : 0.7f;
                check(result.lights[0].diffuse[0] == sun, "resolved camera sun was not honored");
                check(result.frame.globalAmbient[0] == 0.3f, "map ambient changed");
                if (count > 1) check(result.lights[1].diffuse[0] == 1.7f, "point-light indexing changed");
                ++cases;
            }
            {
                Scene scene;
                scene.world->removeUniform("PointLightCount");
                check(scene.resolve(batched).lights[0].diffuse[0] == (candidate ? 0.7f : 0.05f),
                    "absent point-count must not discard sun");
                ++cases;
            }
            {
                Scene scene;
                scene.world->addUniform(buffer(0.9f), osg::StateAttribute::PROTECTED);
                check(scene.resolve(batched).lights[0].diffuse[0] == (candidate ? 0.9f : 0.05f),
                    "protected child uniform resolution");
                scene.world->getUniform("LightBuffer")->setElement(0, light(0.8f));
                check(scene.resolve(batched).lights[0].diffuse[0] == (candidate ? 0.8f : 0.05f),
                    "next leaf must see changed sun values");
                ++cases;
            }
            {
                Scene scene;
                scene.camera->removeUniform("LightBuffer");
                scene.world->removeUniform("LightBuffer");
                check(scene.resolve(batched).lights[0].diffuse[0] == 0.05f, "missing uniform fallback");
                scene.camera->addUniform(new osg::Uniform("LightBuffer", 17.f));
                check(scene.resolve(batched).lights[0].diffuse[0] == 0.05f, "wrong-type uniform fallback");
                ++cases;
            }
            {
                Scene scene;
                scene.world->getUniform("PointLightCount")->set(8);
                scene.camera->addUniform(buffer(0.7f, 1), osg::StateAttribute::OVERRIDE);
                check(scene.resolve(batched).lightCount == 1, "short buffer must not fabricate point lights");
                ++cases;
            }
            {
                Scene scene;
                osg::ref_ptr<osg::FloatArray> data = new osg::FloatArray(12);
                for (unsigned slot = 0; slot < 3; ++slot)
                {
                    auto* bytes = reinterpret_cast<unsigned char*>(&(*data)[slot]);
                    bytes[0] = 255; bytes[1] = 128; bytes[2] = 64; bytes[3] = 255;
                }
                const std::int32_t sign = 1;
                std::memcpy(&(*data)[3], &sign, sizeof(sign));
                (*data)[6] = 1.f; (*data)[8] = 1.f;
                osg::ref_ptr<osg::UniformBufferBinding> binding = new osg::UniformBufferBinding(0, data, 0, data->getTotalDataSize());
                scene.camera->setAttributeAndModes(binding, osg::StateAttribute::OVERRIDE);
                gUboEnabled = true;
                check(scene.resolve(batched).lights[0].diffuse[0] == 1.f, "UBO must retain priority");
                gUboEnabled = false;
                ++cases;
            }
        }
        check(cases == 20, "case accounting");
        std::cout << "WP1420_MAP_SUN_PASS variant=" << (candidate ? "candidate" : "control")
                  << " cases=" << cases << " control_exposes_dropped_override=" << !candidate << '\n';
    }
}

int main(int argc, char** argv)
{
    try
    {
        check(argc == 2, "variant required");
        run(std::string(argv[1]) == "candidate");
        return 0;
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
