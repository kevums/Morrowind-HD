// Compile the production resolver into this test translation unit so the
// allocation checks exercise its actual implementation, not a test copy.
#include "platform/ps3/osg/OsgRenderLeafBridge.cpp"

#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>

namespace AllocationProbe
{
    thread_local bool enabled = false;
    thread_local std::size_t allocations = 0;
}

[[gnu::noinline]] void* operator new(std::size_t size)
{
    void* result = std::malloc(size == 0 ? 1 : size);
    if (result == nullptr) throw std::bad_alloc();
    if (AllocationProbe::enabled) ++AllocationProbe::allocations;
    return result;
}
[[gnu::noinline]] void operator delete(void* pointer) noexcept { std::free(pointer); }
[[gnu::noinline]] void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }
[[gnu::noinline]] void* operator new[](std::size_t size) { return ::operator new(size); }
[[gnu::noinline]] void operator delete[](void* pointer) noexcept { std::free(pointer); }
[[gnu::noinline]] void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

namespace
{
    // Extracted verbatim from the hash-pinned WP1338 snapshot by the host runner.
    #include "LegacyUniformLookup.hpp"

    namespace Bridge = OpenMWPS3::OSG;
    constexpr const char* Name = "maximumShadowMapDistance";
    void check(bool passed, const char* message)
    {
        if (!passed) throw std::runtime_error(message);
    }
    struct Stack
    {
        osg::ref_ptr<osg::State> state = new osg::State;
        std::vector<osg::ref_ptr<osg::StateSet>> sets;
        explicit Stack(unsigned depth)
        {
            for (unsigned i = 0; i < depth; ++i)
            {
                sets.emplace_back(new osg::StateSet);
                state->pushStateSet(sets.back());
            }
        }
        ~Stack()
        {
            while (state->getStateSetStackSize() != 0) state->popStateSet();
        }
    };
    void inheritanceAndLiveValues()
    {
        Stack stack(3);
        std::array<osg::ref_ptr<osg::Uniform>, 3> uniforms {
            new osg::Uniform(Name, 1.f), new osg::Uniform(Name, 2.f), new osg::Uniform(Name, 3.f)
        };
        unsigned cases = 0;
        for (unsigned present = 0; present < 8; ++present)
            for (unsigned packed = 0; packed < 512; ++packed)
            {
                for (unsigned level = 0; level < 3; ++level)
                {
                    stack.sets[level]->removeUniform(Name);
                    if (present & (1U << level))
                        stack.sets[level]->addUniform(uniforms[level], (packed >> (3U * level)) & 7U);
                }
                check(Bridge::resolvedUniform(*stack.state, Name) == legacyResolvedUniform(*stack.state, Name),
                    "presence and ON/OVERRIDE/PROTECTED combinations preserve the original result");
                ++cases;
            }
        for (auto& set : stack.sets) set->removeUniform(Name);
        stack.sets[0]->addUniform(uniforms[0], osg::StateAttribute::OVERRIDE);
        stack.sets[2]->addUniform(uniforms[2], osg::StateAttribute::ON);
        check(Bridge::resolvedUniform(*stack.state, Name) == uniforms[0], "parent override survives ordinary child");
        stack.sets[2]->addUniform(uniforms[2], osg::StateAttribute::PROTECTED);
        check(Bridge::resolvedUniform(*stack.state, Name) == uniforms[2], "protected child beats parent override");
        uniforms[2]->set(42.f);
        float value = 0;
        check(Bridge::resolvedUniform(*stack.state, Name)->get(value) && value == 42.f, "live value edits are immediate");
        osg::ref_ptr<osg::Uniform> replacement = new osg::Uniform(Name, 17);
        stack.sets[2]->addUniform(replacement, osg::StateAttribute::PROTECTED);
        int integer = 0;
        check(Bridge::resolvedUniform(*stack.state, Name) == replacement
            && Bridge::resolvedUniform(*stack.state, Name)->get(integer) && integer == 17,
            "replacement and type changes are immediate");
        stack.sets[2]->removeUniform(Name);
        check(Bridge::resolvedUniform(*stack.state, Name) == uniforms[0], "removal reveals inherited value");
        stack.sets[0]->removeUniform(Name);
        check(Bridge::resolvedUniform(*stack.state, Name) == nullptr, "complete removal returns missing");
        stack.sets[2]->addUniform(new osg::Uniform("alphaRef", 0.25f));
        check(Bridge::resolvedUniform(*stack.state, "alphaRef")->get(value) && value == 0.25f,
            "short query names retain their value");
        check(Bridge::resolvedUniform(*stack.state, "another_missing_long_uniform") == nullptr,
            "missing long query names stay missing");
        Stack empty(0);
        check(Bridge::resolvedUniform(*empty.state, Name) == nullptr, "empty state stack returns missing");
        std::cout << "WP1339_UNIFORM_SEMANTICS_PASS combinations=" << cases
                  << " live_edits=1 replacement=1 type_change=1 removal=1 empty=1\n";
    }

    struct CountedResult { const osg::Uniform* uniform; std::size_t allocations; };
    template <class Function> CountedResult count(Function function)
    {
        AllocationProbe::allocations = 0;
        AllocationProbe::enabled = true;
        try
        {
            const auto* result = function();
            AllocationProbe::enabled = false;
            return { result, AllocationProbe::allocations };
        }
        catch (...)
        {
            AllocationProbe::enabled = false;
            throw;
        }
    }
    void allocationWork()
    {
        for (unsigned depth : { 1U, 8U, 32U })
        {
            Stack stack(depth);
            stack.sets.front()->addUniform(new osg::Uniform(Name, 4096.f));
            for (const char* query : { Name, "a_missing_long_uniform_name" })
            {
                const auto before = count([&] { return legacyResolvedUniform(*stack.state, query); });
                const auto after = count([&] { return Bridge::resolvedUniform(*stack.state, query); });
                const std::string prepared(query);
                const auto reused = count([&] { return Bridge::resolvedUniform(*stack.state, prepared); });
                check(before.uniform == after.uniform && after.uniform == reused.uniform,
                    "allocation reduction preserves found and missing results");
                check(before.allocations == depth && after.allocations == 1 && reused.allocations == 0,
                    "long query construction no longer repeats with inherited stack depth");
                std::cout << "WP1339_UNIFORM_ALLOCATION_PASS depth=" << depth
                          << " found=" << (after.uniform != nullptr) << " before=" << before.allocations
                          << " after=" << after.allocations << " prepared=" << reused.allocations << '\n';
            }
        }
    }
}

int main()
{
    inheritanceAndLiveValues();
    allocationWork();
}
