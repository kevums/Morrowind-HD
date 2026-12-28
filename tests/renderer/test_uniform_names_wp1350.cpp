#include "Wp1339Regressions.inc"

namespace
{
    void preparedNames()
    {
        const auto initial = count([]() -> const osg::Uniform* { (void)Bridge::uniformQueryNames(); return nullptr; });
        check(initial.allocations > 0, "long names are allocated on first use");
        const auto warm = count([]() -> const osg::Uniform* { (void)Bridge::uniformQueryNames(); return nullptr; });
        check(warm.allocations == 0, "warm name access is allocation-free");
        const auto& q = Bridge::uniformQueryNames();
        const std::array<const std::string*, 18> names {
            &q.pass, &q.opacity, &q.pointLightIndex, &q.pointLightCount, &q.lightBuffer,
            &q.maximumShadowMapDistance, &q.shadowFadeStart, &q.emissiveMult, &q.specStrength,
            &q.alphaRef, &q.stereoEye, &q.opaqueDepthTextureUnit,
            &q.shadowSamplers[0], &q.shadowSamplers[1], &q.shadowSamplers[2],
            &q.shadowMatrices[0], &q.shadowMatrices[1], &q.shadowMatrices[2]
        };
        unsigned checked = 0, longNames = 0;
        for (const auto* name : names)
        {
            Stack stack(3);
            osg::ref_ptr<osg::Uniform> parent = new osg::Uniform(name->c_str(), 1.f);
            osg::ref_ptr<osg::Uniform> child = new osg::Uniform(name->c_str(), 2.f);
            stack.sets[0]->addUniform(parent, osg::StateAttribute::OVERRIDE);
            stack.sets[2]->addUniform(child, osg::StateAttribute::ON);
            check(Bridge::resolvedUniform(*stack.state, *name) == parent, "prepared name preserves parent override");
            stack.sets[2]->addUniform(child, osg::StateAttribute::PROTECTED);
            child->set(42.f);
            float value = 0;
            const auto prepared = count([&] {
                check(Bridge::resolvedFloat(*stack.state, *name, value) && value == 42.f,
                    "prepared typed lookup observes live values");
                return Bridge::resolvedUniform(*stack.state, *name);
            });
            check(prepared.allocations == 0 && prepared.uniform == child, "prepared call sites allocate no query strings");
            const auto literal = count([&] { return Bridge::resolvedUniform(*stack.state, name->c_str()); });
            check(literal.uniform == prepared.uniform, "prepared and ordinary names resolve identically");
            if (literal.allocations) ++longNames;
            osg::ref_ptr<osg::Uniform> replacement = new osg::Uniform(name->c_str(), 17);
            stack.sets[2]->addUniform(replacement, osg::StateAttribute::PROTECTED);
            int integer = 0;
            check(Bridge::resolvedInt(*stack.state, *name, integer) && integer == 17,
                "replacement and type changes are immediate");
            check(!Bridge::resolvedFloat(*stack.state, *name, value), "wrong uniform type still fails");
            stack.sets[2]->removeUniform(*name);
            check(Bridge::resolvedUniform(*stack.state, *name) == parent, "removal reveals inherited uniform");
            stack.sets[0]->removeUniform(*name);
            const auto missing = count([&] { return Bridge::resolvedUniform(*stack.state, *name); });
            check(missing.uniform == nullptr && missing.allocations == 0, "missing prepared names do not allocate");
            ++checked;
        }
        check(checked == 18 && longNames >= 6, "all production names and the long-name allocation paths are exercised");
        std::cout << "WP1350_PREPARED_NAMES_PASS names=" << checked << " long_names=" << longNames
                  << " initial_allocations=" << initial.allocations << " warm_allocations=" << warm.allocations
                  << " live_edits=1 replacement=1 removal=1 typed_values=1\n";
    }
}

int main()
{
    runWp1339Regressions();
    preparedNames();
}
