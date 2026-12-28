"""Member 233 (mwworld/scene.cpp) for v5.37 with Vivec's cantons in time. WSL:   python3 -B claude/v537/scene/build233b.py NAME

5.36's object (claude-scene-v536-c) must come out first, byte for byte; then build233.py's sampler and the change below.

The scene decides what to load by the distance to an object's origin, less its radius, and the radius is known only once
the object has been loaded. A canton of Vivec is one mesh that reaches 4,700 units from its origin, and the origins of
neighbouring cantons are 6,400 to 7,600 units apart. At the owner's view distance (5,165) the loading range ends at 5,933:
the canton across the canal was no candidate at all, or the last in the order, while its waterfalls and supports, small
objects with origins near the player, came first. Physical PS3, 20261220-234823Z: wall 1,513 units away, there 11 seconds
after the loading screen. Now a plain static that the size table knows (ps3-owned-exterior-bounds.inc) and that reaches
1,024 units or more is registered with that reach. It is then treated from the start as it always was after its first load.
And among scenery beyond the near range, large structures go before the small things around them.

USRDIR/config/large-scenery-original: as before 5.37.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'v536/pose'))
sys.path.insert(1, str(HERE))
import build233 as base   # 5.36's builder (claude/v536/pose)
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location('sampler233', HERE / 'build233.py')
last = module_from_spec(spec)
spec.loader.exec_module(last)

EDITS = [
    # The registry: the reach is known when the object is registered.
    ('''    // Publish the complete registry before creating any live object. A failed
''', '''    // Claude 5.37: see Ps3LargeScenery below.
    float ps3ExteriorLargeReach(const MWWorld::Ptr& ptr);

    // Publish the complete registry before creating any live object. A failed
'''),
    ('''        for (const auto& ptr : initial)
            references.push_back(Reference{ &cell, ptr, false, {} });
        for (const auto& ptr : deferred)
            references.push_back(Reference{ &cell, ptr, false, {} });
''', '''        for (const auto& ptr : initial)
        {
            references.push_back(Reference{ &cell, ptr, false, {} });
            references.back().mBoundsRadius = ps3ExteriorLargeReach(ptr);
        }
        for (const auto& ptr : deferred)
        {
            references.push_back(Reference{ &cell, ptr, false, {} });
            references.back().mBoundsRadius = ps3ExteriorLargeReach(ptr);
        }
'''),
    ('''    // Claude: the radius, around the reference's own position, that encloses its visual. The
''', '''    // Claude 5.37: large structures are ranked by their walls from the start, not by their origins. A canton of Vivec is
    // one mesh that reaches 4,700 units; the origins of neighbouring cantons are 6,400 to 7,600 units apart. Until its
    // first load a canton counted as a point there, out of the loading range or last in the order, and only its
    // waterfalls and supports showed.
    struct Ps3LargeScenery
    {
        static constexpr float Reach = 1024.f;
        static constexpr float Logged = 2048.f;

        static bool original()
        {
            static const bool off = [] {
                std::FILE* const file = std::fopen("/dev_hdd0/game/OMWP00010/USRDIR/config/large-scenery-original", "rb");
                if (file)
                    std::fclose(file);
                std::printf("OPENMW_PS3_CLAUDE_LARGE_SCENERY original=%u\\n", file ? 1U : 0U);
                std::fflush(stdout);
                return file != nullptr;
            }();
            return off;
        }
    };

    // The horizontal reach of a plain static from its own position, when the size table knows it and it is 1,024 units or
    // more; otherwise 0, "not measured yet". Never less than any part of the object: a tilted one gets the reach of its
    // farthest corner in every direction, because the search for ground under an arriving player uses this number too.
    float ps3ExteriorLargeReach(const MWWorld::Ptr& ptr)
    {
        if (ptr.getType() != ESM::REC_STAT || Ps3LargeScenery::original() || ps3ExteriorCollisionSkeleton(ptr))
            return 0.f;
        const float scale = ptr.getCellRef().getScale();
        if (!(scale > 0.f) || !std::isfinite(scale))
            return 0.f;
        const auto* const box = ps3AuthoredExteriorBounds(ptr.get<ESM::Static>()->mBase->mModel);
        if (!box)
            return 0.f;
        const auto& e = box->extents;
        const auto& position = ptr.getRefData().getPosition();
        const bool upright = std::abs(position.rot[0]) <= 0.001f && std::abs(position.rot[1]) <= 0.001f;
        const osg::Vec3f corner(std::max(std::abs(int(e[0])), std::abs(int(e[3]))),
            std::max(std::abs(int(e[1])), std::abs(int(e[4]))),
            upright ? 0 : std::max(std::abs(int(e[2])), std::abs(int(e[5]))));
        const float reach = scale * corner.length();
        return std::isfinite(reach) && reach >= Ps3LargeScenery::Reach ? std::min(reach, 4096.f) : 0.f;
    }

    // Claude: the radius, around the reference's own position, that encloses its visual. The
'''),
    # The order of distant scenery.
    ('''            bool roomEligible = false; // v48
        };
''', '''            bool roomEligible = false; // v48
            bool large = false; // Claude 5.37: distant scenery that reaches 1,024 units or more
        };
'''),
    ('''            if (a.horizon != b.horizon) return a.horizon;
            if (a.band != b.band) return a.band < b.band;
''', '''            if (a.horizon != b.horizon) return a.horizon;
            if (a.large != b.large) return a.large;
            if (a.band != b.band) return a.band < b.band;
'''),
    ('''                candidate.roomEligible = !promotion && (horizon || band == 1 || d <= 1024.f)
''', '''                candidate.large = preparingOnly && !promotion && reference.mBoundsRadius >= Ps3LargeScenery::Reach
                    && !Ps3LargeScenery::original();
                candidate.roomEligible = !promotion && (horizon || band == 1 || d <= 1024.f)
'''),
    # One line per structure of 2,048 units or more: distance to its origin, its rank, milliseconds, how it was loaded.
    ('''            const auto allocationBefore = mallinfo().uordblks;
            if (candidate.projectedBounds)
''', '''            const auto allocationBefore = mallinfo().uordblks;
            const auto insertionBegan = std::chrono::steady_clock::now();
            if (candidate.projectedBounds)
'''),
    ('''                    if (auto* node = reference.mPtr.getRefData().getBaseNode())
                        reference.mBoundsRadius = ps3ExteriorMeasuredRadius(reference.mPtr, node);
                }
                else deferReference(reference);
''', '''                    if (auto* node = reference.mPtr.getRefData().getBaseNode())
                        reference.mBoundsRadius = ps3ExteriorMeasuredRadius(reference.mPtr, node);
                    if (reference.mBoundsRadius >= Ps3LargeScenery::Logged)
                        OpenMWPS3::Diagnostic::SessionLog::sample(
                            candidate.promotion ? "exterior_large_collision" : "exterior_large_resident",
                            ps3ReferenceIdText(reference.mPtr),
                            static_cast<unsigned>(std::sqrt(distanceSquared(reference.mPtr))),
                            static_cast<unsigned>(candidate.rank),
                            static_cast<unsigned>(std::chrono::duration_cast<std::chrono::milliseconds>(
                                std::chrono::steady_clock::now() - insertionBegan).count()),
                            (entering ? 1U : 0U) + (reference.mVisualOnly ? 0U : 2U) + (candidate.projectedBounds ? 4U : 0U));
                }
                else deferReference(reference);
'''),
]


def edit(text):
    text = last.sampler(text)
    for old, new in EDITS:
        assert text.count(old) == 1, (text.count(old), old)
        text = text.replace(old, new)
    return text


if __name__ == '__main__':
    assert __debug__
    name, = sys.argv[1:]
    old = json.loads((last.LAST / 'native-build.json').read_bytes())
    sys.argv[2:] = old['changes']
    first = base.edit
    assert first((base.PARENT / 'scene.cpp').read_bytes().decode()) == (last.LAST / 'scene.cpp').read_bytes().decode()
    base.edit = lambda text: edit(first(text))
    base.main(name)
    receipt = base.DIAG / name / 'native-build.json'
    data = json.loads(receipt.read_bytes())
    data.update(changes=[*old['changes'], 'v537 sampler', 'v537 large scenery'],
                v537_script_sha256=base.digest(HERE / 'build233.py'), v537b_script_sha256=base.digest(Path(__file__)),
                description=data['description'] + '; the slow frame sampler finds every frame (v5.37); large structures are '
                            'loaded by the distance to their walls (v5.37, switch large-scenery-original)')
    receipt.write_text(json.dumps(data, indent=2) + '\n')
