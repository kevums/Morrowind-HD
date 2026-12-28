// The preparer extracts both resolver bodies and the candidate table verbatim
// from the retained production source into this generated header.
#include "ActualUniformBatch.hpp"

#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <vector>

namespace Probe { thread_local bool enabled = false; thread_local std::size_t allocations = 0; }
[[gnu::noinline]] void* operator new(std::size_t size)
{
    void* p = std::malloc(size == 0 ? 1 : size);
    if (p == nullptr) throw std::bad_alloc();
    if (Probe::enabled) ++Probe::allocations;
    return p;
}
[[gnu::noinline]] void operator delete(void* p) noexcept { std::free(p); }
[[gnu::noinline]] void operator delete(void* p, std::size_t) noexcept { std::free(p); }
[[gnu::noinline]] void* operator new[](std::size_t size) { return ::operator new(size); }
[[gnu::noinline]] void operator delete[](void* p) noexcept { ::operator delete(p); }
[[gnu::noinline]] void operator delete[](void* p, std::size_t) noexcept { ::operator delete(p); }

namespace
{
    const std::array<std::string, 18> Names { "pass", "opacity", "PointLightIndex", "PointLightCount", "LightBuffer",
        "maximumShadowMapDistance", "shadowFadeStart", "emissiveMult", "specStrength", "alphaRef",
        "openmwPs3StereoEye", "ps3OpaqueDepthTextureUnit", "shadowTexture0", "shadowTexture1", "shadowTexture2",
        "shadowSpaceMatrix0", "shadowSpaceMatrix1", "shadowSpaceMatrix2" };

    void check(bool value, const char* reason) { if (!value) throw std::runtime_error(reason); }

    struct Stack
    {
        osg::ref_ptr<osg::State> state = new osg::State;
        std::vector<osg::ref_ptr<osg::StateSet>> sets;
        explicit Stack(unsigned depth)
        {
            for (unsigned n = 0; n < depth; ++n)
            {
                sets.emplace_back(new osg::StateSet);
                state->pushStateSet(sets.back());
            }
        }
        ~Stack() { while (state->getStateSetStackSize()) state->popStateSet(); }
    };

    const osg::Uniform* lookup(Stack& stack, const std::string& name)
    {
        const ActualBridge::LeafUniformBatch batch(*stack.state);
        return ActualBridge::resolvedUniform(*stack.state, name, &batch);
    }

    void semantics()
    {
        std::size_t cases = 0;
        for (const auto& name : Names)
        {
            Stack stack(3);
            std::array<osg::ref_ptr<osg::Uniform>, 3> uniforms {
                new osg::Uniform(name.c_str(), 1.f), new osg::Uniform(name.c_str(), 2.f), new osg::Uniform(name.c_str(), 3.f) };
            for (unsigned present = 0; present < 8; ++present)
                for (unsigned flags = 0; flags < 512; ++flags)
                {
                    for (unsigned level = 0; level < 3; ++level)
                    {
                        stack.sets[level]->removeUniform(name);
                        if (present & (1U << level))
                            stack.sets[level]->addUniform(uniforms[level], (flags >> (3U * level)) & 7U);
                    }
                    check(lookup(stack, name) == ActualBridge::controlResolvedUniform(*stack.state, name),
                        "presence/ON/OVERRIDE/PROTECTED mismatch");
                    ++cases;
                }
            for (auto& set : stack.sets) set->removeUniform(name);
            stack.sets.front()->addUniform(uniforms.front(), osg::StateAttribute::OVERRIDE);
            stack.sets.back()->addUniform(uniforms.back(), osg::StateAttribute::PROTECTED);
            const ActualBridge::LeafUniformBatch batch(*stack.state);
            uniforms.back()->set(42.f);
            float value = 0;
            check(ActualBridge::resolvedUniform(*stack.state, name, &batch)->get(value) && value == 42.f,
                "table must keep reading live Uniform values");
            osg::ref_ptr<osg::Uniform> replacement = new osg::Uniform(name.c_str(), 17);
            stack.sets.back()->addUniform(replacement, osg::StateAttribute::PROTECTED);
            int integer = 0;
            check(lookup(stack, name) == replacement && lookup(stack, name)->get(integer) && integer == 17,
                "next leaf must observe replacement and type change");
            check(!lookup(stack, name)->get(value), "wrong type must still fail");
            stack.sets.back()->removeUniform(name);
            check(lookup(stack, name) == uniforms.front(), "next leaf must observe removal");
            stack.sets.front()->removeUniform(name);
            check(lookup(stack, name) == nullptr, "next leaf must observe complete removal");
            Stack other(1);
            other.sets[0]->addUniform(new osg::Uniform(name.c_str(), 21));
            check(ActualBridge::resolvedUniform(*other.state, name, &batch)
                == ActualBridge::controlResolvedUniform(*other.state, name), "wrong-state batch must fall back");
        }
        Stack dense(1);
        for (unsigned n = 0; n < 64; ++n)
            dense.sets[0]->addUniform(new osg::Uniform(("unrelated_"+std::to_string(n)).c_str(), int(n)));
        dense.sets[0]->addUniform(new osg::Uniform(Names.front().c_str(), 42));
        const ActualBridge::LeafUniformBatch fallback(*dense.state);
        const osg::Uniform* selected = nullptr;
        check(!fallback.lookup(*dense.state, Names.front(), selected), "dense lists must select original lookup");
        for (const auto& name : Names)
            check(ActualBridge::resolvedUniform(*dense.state, name, &fallback)
                == ActualBridge::controlResolvedUniform(*dense.state, name), "dense fallback semantics");
        std::cout << "WP1408_DENSE_FALLBACK_PASS known_and_missing=18\n";
        Stack empty(0);
        for (const auto& name : Names) check(lookup(empty, name) == nullptr, "empty stack");
        Stack unknown(2);
        const std::string other = "shadowTextureX";
        unknown.sets.back()->addUniform(new osg::Uniform(other.c_str(), 7));
        check(lookup(unknown, other) == ActualBridge::controlResolvedUniform(*unknown.state, other),
            "unknown names must use the original live resolver");
        // StateSets were changed after push; the OSG accumulated map has not
        // picked up the insertion, which is why it cannot replace the live scan.
        check(unknown.state->getUniformMap().find(other) == unknown.state->getUniformMap().end(),
            "stale accumulated-map negative control");
        Stack mixed(8);
        for (unsigned round = 0; round < 64; ++round)
        {
            for (unsigned level = 0; level < mixed.sets.size(); ++level)
                for (unsigned name = 0; name < Names.size(); ++name)
                {
                    mixed.sets[level]->removeUniform(Names[name]);
                    const unsigned selector = round * 13 + level * 7 + name * 3;
                    if (selector % 5)
                        mixed.sets[level]->addUniform(new osg::Uniform(Names[name].c_str(), int(selector)),
                            (selector / 5) & 7U);
                }
            const ActualBridge::LeafUniformBatch batch(*mixed.state);
            for (const auto& name : Names)
                check(ActualBridge::resolvedUniform(*mixed.state, name, &batch)
                    == ActualBridge::controlResolvedUniform(*mixed.state, name), "mixed names must remain independent");
        }
        std::cout << "WP1408_SEMANTICS cases=" << cases
                  << " mixed_cases=1152 names=18 live_values=1 next_leaf_replacement=1 removal=1 wrong_state_fallback=1 unknown_fallback=1 stale_map_control=1\n";
    }

    void allocations()
    {
        Stack stack(8);
        for (const auto& name : Names) stack.sets[0]->addUniform(new osg::Uniform(name.c_str(), 1.f));
        Probe::allocations = 0; Probe::enabled = true;
        std::size_t found = 0;
        for (unsigned round = 0; round < 1000; ++round)
        {
            const ActualBridge::LeafUniformBatch batch(*stack.state);
            for (const auto& name : Names)
                found += ActualBridge::resolvedUniform(*stack.state, name, &batch) != nullptr;
        }
        Probe::enabled = false;
        check(Probe::allocations == 0 && found == 18000, "per-leaf tables must allocate nothing");
        std::cout << "WP1408_ALLOCATION tables=1000 queries=18000 allocations=0 table_bytes="
                  << sizeof(ActualBridge::LeafUniformBatch) << '\n';
    }

    [[gnu::noinline]] std::uintptr_t run(osg::State& state, bool candidate, unsigned rounds)
    {
        std::uintptr_t sum = 0;
        for (unsigned round = 0; round < rounds; ++round)
        {
            asm volatile("" : : "g"(&state) : "memory");
            if (candidate)
            {
                const ActualBridge::LeafUniformBatch batch(state);
                for (const auto& name : Names)
                    sum += reinterpret_cast<std::uintptr_t>(ActualBridge::resolvedUniform(state, name, &batch));
            }
            else for (const auto& name : Names)
                sum += reinterpret_cast<std::uintptr_t>(ActualBridge::controlResolvedUniform(state, name));
        }
        return sum;
    }

    void benchmark()
    {
        for (unsigned depth : { 1U, 8U, 32U }) for (unsigned extras : { 0U, 16U, 64U })
        {
            Stack stack(depth);
            for (unsigned level = 0; level < depth; ++level)
            {
                for (unsigned n = 0; n < Names.size(); ++n)
                    if (level == 0 || n % 4 == level % 4)
                        stack.sets[level]->addUniform(new osg::Uniform(Names[n].c_str(), int(n)));
                for (unsigned n = 0; n < extras; ++n)
                {
                    const auto name = "unrelated_uniform_"+std::to_string(n);
                    stack.sets[level]->addUniform(new osg::Uniform(name.c_str(), int(n)));
                }
            }
            for (unsigned repetition = 0; repetition < 3; ++repetition)
            {
                std::array<long long, 2> ns {};
                std::array<std::uintptr_t, 2> sums {};
                for (unsigned order = 0; order < 2; ++order)
                {
                    const unsigned candidate = (order+repetition) % 2;
                    const auto start = std::chrono::steady_clock::now();
                    sums[candidate] = run(*stack.state, candidate != 0, 2000);
                    ns[candidate] = std::chrono::duration_cast<std::chrono::nanoseconds>(
                        std::chrono::steady_clock::now()-start).count();
                }
                check(sums[0] == sums[1], "benchmark must resolve identical objects");
                std::cout << "WP1408_HOST_TIMING depth=" << depth << " extra_names_per_set=" << extras
                          << " repetition=" << repetition << " leaves=2000 control_ns=" << ns[0]
                          << " candidate_ns=" << ns[1] << '\n';
            }
        }
    }
}

int main(int argc, char**)
{
    semantics(); allocations();
    if (argc > 1) benchmark();
    std::cout << "WP1408_HOST_PASS\n";
}
