#!/usr/bin/env python3
"""Snapshot a bounded live-reference census on the accepted WP1346 source."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest

SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASELINE = ROOT / 'artifacts/diagnostics/wp1346-collision-pools-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '9a6de4874a91fc07d833969bcf900e316d876c7e83489e52393cb8086abbdb97'
NAME = 'apps/openmw/mwworld/scene.cpp'
TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/mwworld/scene.cpp.obj'
SOURCE_SHA = 'c8c5fefe9b59bd8e2caabca0a7734848a43d09f8138d2b4495f26a1870380185'
OBJECT_SHA = '17030abf2e3a2566827e414e3d7205e8824f5445813feb57adbb4fcd14fe5aca'
PRODUCTION_SHA = '56eca6d8f0ff2b9460145c29685eecfd4f3db8f2805563ef2cc8861f21f26207'
HEADER = 'platform/ps3/world/NearbyReferenceCensus.hpp'
INCLUDES = '''#include <platform/ps3/renderer/NearbyRenderDiagnostic.hpp>
#include <platform/ps3/world/NearbyReferenceCensus.hpp>
'''
REPORT = '''                // One observation after stationary loading crosses its existing
                // target. Eligibility is supplied by the real policy above.
                static bool nearbyCoverageReported = false;
                if (!nearbyCoverageReported && mPs3StationaryLocalSettlingArmed
                    && residents >= stationaryResidentTarget
                    && OpenMWPS3::Renderer::nearbyRenderDiagnostic.enabled.load())
                {
                    nearbyCoverageReported = true;
                    const auto observedAt = std::chrono::steady_clock::now();
                    const struct mallinfo heapBefore = mallinfo();
                    using Kind = OpenMWPS3::World::NearbyReferenceKind;
                    OpenMWPS3::World::NearbyReferenceCensus<> census(
                        ps3ExteriorReferenceActivationRadius, activationRadius);
                    const auto kindOf = [](const Ptr& ptr) {
                        switch (ptr.getType())
                        {
                            case ESM::REC_NPC_: return Kind::Npc;
                            case ESM::REC_CREA: return Kind::Creature;
                            case ESM::REC_DOOR: return Kind::Door;
                            case ESM::REC_STAT: return Kind::Static;
                            case ESM::REC_ACTI: return Kind::Activator;
                            case ESM::REC_CONT: return Kind::Container;
                            case ESM::REC_LIGH: return Kind::Light;
                            default: return Kind::Other;
                        }
                    };
                    for (std::size_t index = 0; index < mPs3ExteriorReferences.size(); ++index)
                    {
                        const auto& reference = mPs3ExteriorReferences[index];
                        const float distance = distanceSquared(reference.mPtr);
                        census.observe(index, kindOf(reference.mPtr), mActiveCells.contains(reference.mCell),
                            reference.mPtr.mRef->isDeleted(), reference.mPtr.getRefData().isEnabled(),
                            reference.mResident, eligibleActivation(reference, distance), distance);
                    }
                    const auto& total = census.total;
                    std::printf("OPENMW_PS3_WP1347_NEARBY_COVERAGE schema=1 frame=%u registered=%u "
                        "registered_residents=%u inactive=%u deleted=%u disabled=%u invalid_position=%u "
                        "resident=%u dormant=%u eligible_resident=%u eligible_dormant=%u "
                        "near_resident=%u near_dormant=%u radius_resident=%u radius_dormant=%u "
                        "stationary_target=%u near_radius=%.0f activation_radius=%.0f "
                        "player_x=%.3f player_y=%.3f player_z=%.3f nearest_count=%llu policy_changed=0\\n",
                        OpenMWPS3::Renderer::nearbyRenderDiagnostic.frame.load(), census.registered,
                        census.registeredResidents, census.inactive, census.deletedCount, census.disabled,
                        census.invalidPosition, total.resident, total.dormant, total.eligibleResident,
                        total.eligibleDormant, total.nearResident, total.nearDormant, total.radiusResident,
                        total.radiusDormant, stationaryResidentTarget,
                        static_cast<double>(ps3ExteriorReferenceActivationRadius), static_cast<double>(activationRadius),
                        static_cast<double>(position.x()), static_cast<double>(position.y()), static_cast<double>(position.z()),
                        static_cast<unsigned long long>(census.nearestCount));
                    for (unsigned kind = 0; kind < census.byKind.size(); ++kind)
                    {
                        const auto& count = census.byKind[kind];
                        std::printf("OPENMW_PS3_WP1347_REFERENCE_KIND schema=1 kind=%u resident=%u dormant=%u "
                            "eligible_resident=%u eligible_dormant=%u near_resident=%u near_dormant=%u "
                            "radius_resident=%u radius_dormant=%u\\n", kind, count.resident, count.dormant,
                            count.eligibleResident, count.eligibleDormant, count.nearResident, count.nearDormant,
                            count.radiusResident, count.radiusDormant);
                    }
                    for (std::size_t rank = 0; rank < census.nearestCount; ++rank)
                    {
                        const auto& missing = census.nearest[rank];
                        const auto& ptr = mPs3ExteriorReferences[missing.index].mPtr;
                        const auto& refPosition = ptr.getRefData().getPosition();
                        char name[96] {};
                        const int written = std::snprintf(name, sizeof(name), "%s", ps3ReferenceIdText(ptr));
                        for (char& c : name)
                            if (c != '\\0' && (static_cast<unsigned char>(c) <= 32 || c == '=')) c = '_';
                        std::printf("OPENMW_PS3_WP1347_NEAREST_DORMANT schema=1 rank=%llu index=%llu kind=%u "
                            "distance=%.3f x=%.3f y=%.3f z=%.3f id_truncated=%u id=%s\\n",
                            static_cast<unsigned long long>(rank + 1), static_cast<unsigned long long>(missing.index),
                            static_cast<unsigned>(missing.kind), static_cast<double>(std::sqrt(missing.distanceSquared)),
                            static_cast<double>(refPosition.pos[0]), static_cast<double>(refPosition.pos[1]),
                            static_cast<double>(refPosition.pos[2]),
                            written < 0 || static_cast<std::size_t>(written) >= sizeof(name) ? 1U : 0U, name);
                    }
                    const struct mallinfo heapAfter = mallinfo();
                    const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
                        std::chrono::steady_clock::now() - observedAt).count();
                    std::printf("OPENMW_PS3_WP1347_COVERAGE_BOUNDARY schema=1 elapsed_us=%llu "
                        "allocated_before=%d allocated_after=%d observer_delta=%d policy_changed=0\\n",
                        static_cast<unsigned long long>(elapsed), heapBefore.uordblks, heapAfter.uordblks,
                        heapAfter.uordblks - heapBefore.uordblks);
                    std::fflush(stdout);
                }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1347-ps3-nearby-coverage.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    assert digest(BASELINE) == BASELINE_SHA and digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA
    host = args.host_root.resolve(strict=True)
    assert 'WP1347_REFERENCE_CENSUS_HOST_PASS' in (host / 'reference-census.log').read_text()
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'reference-census.o')}
    before_path = ROOT / 'artifacts/diagnostics/wp1330-engine-source-v1/production' / NAME
    assert digest(before_path) == PRODUCTION_SHA
    before = before_path.read_text()
    include = '#include <platform/ps3/osg/OsgNativeWorldBridge.hpp>\n'
    marker = '                if (!wideSeydaNeenSettling && !stationaryLocalSettling\n'
    assert before.count(include) == before.count(marker) == 1
    candidate = before.replace(include, include + INCLUDES, 1).replace(marker, REPORT + marker, 1)
    assert candidate.replace(INCLUDES, '', 1).replace(REPORT, '', 1) == before
    for branch, text in [('before', before), ('candidate', candidate)]:
        path = output / branch / NAME; path.parent.mkdir(parents=True); path.write_bytes(text.encode())
    path = output / 'candidate' / HEADER; path.parent.mkdir(parents=True); path.write_bytes((ROOT / HEADER).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True), fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1347', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={HEADER: digest(ROOT / HEADER)},
        engine_before_sha256={NAME: digest(output / 'before' / NAME)}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        targets={NAME: TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()}, host_support_sha256=support,
        diagnostic_only=True, policy_changed=False, source_reconstruction_passed=True)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1347_SOURCE_PREPARED baseline_wp1346=1 policy_changed=0')


if __name__ == '__main__':
    main()
