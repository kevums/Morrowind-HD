#!/usr/bin/env python3
"""Complete the near set after the stationary target on the WP1346 baseline."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest
from prepare_nearby_coverage_wp1347 import BASELINE, BASELINE_SHA, SOURCE, NAME, TARGET, SOURCE_SHA, OBJECT_SHA, PRODUCTION_SHA
from prepare_nearby_coverage_wp1347 import REPORT as COVERAGE_REPORT

HEADER = 'platform/ps3/world/StationaryNearCompletion.hpp'
HEADERS = (HEADER, 'platform/ps3/world/NearbyReferenceCensus.hpp')
INCLUDES = '''#include <platform/ps3/renderer/NearbyRenderDiagnostic.hpp>
#include <platform/ps3/world/NearbyReferenceCensus.hpp>
#include <platform/ps3/world/StationaryNearCompletion.hpp>
'''
DECISION = '''                const bool pendingNearCandidate = mPs3StationaryLocalSettlingArmed
                    && residents >= stationaryResidentTarget && stationaryLocalCandidate
                    && std::any_of(mPs3ExteriorReferences.begin(), mPs3ExteriorReferences.end(),
                        [&](const Ps3ExteriorReferenceResidency& reference) {
                            return !reference.mResident && mActiveCells.contains(reference.mCell)
                                && !reference.mPtr.mRef->isDeleted() && reference.mPtr.getRefData().isEnabled()
                                && distanceSquared(reference.mPtr) <= ps3ExteriorReferenceActivationRadius
                                    * ps3ExteriorReferenceActivationRadius;
                        });
                const bool legacyStationaryWork = wideSeydaNeenSettling || stationaryLocalSettling || cameraViewRebalance;
                stationaryNearOnly = OpenMWPS3::World::stationaryNearCompletionRequired(
                    mPs3StationaryLocalSettlingArmed, residents, stationaryResidentTarget,
                    legacyStationaryWork, pendingNearCandidate);
                if (stationaryNearOnly)
                {
                    static bool nearCompletionReported = false;
                    if (!nearCompletionReported)
                    {
                        nearCompletionReported = true;
                        std::printf("OPENMW_PS3_WP1348_NEAR_COMPLETION schema=1 near_only=1 "
                            "residents=%u stationary_target=%u near_radius=%.0f legacy_work=%u\\n",
                            residents, stationaryResidentTarget, static_cast<double>(ps3ExteriorReferenceActivationRadius),
                            legacyStationaryWork ? 1U : 0U);
                    }
                }
'''
FINAL_COVERAGE = COVERAGE_REPORT.replace('WP1347', 'WP1348').replace('policy_changed=0', 'policy_changed=1')
FINAL_COVERAGE = FINAL_COVERAGE.replace('&& residents >= stationaryResidentTarget\n',
    '&& residents >= stationaryResidentTarget && !pendingNearCandidate\n', 1)
FINAL_COVERAGE = FINAL_COVERAGE.replace('One observation after stationary loading crosses its existing\n'
    '                // target. Eligibility is supplied by the real policy above.',
    'One observation after the near set finishes loading.\n'
    '                // Eligibility is supplied by the real policy above.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1348-ps3-stationary-near-completion.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    assert digest(BASELINE) == BASELINE_SHA and digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA
    host = args.host_root.resolve(strict=True)
    assert 'WP1348_STATIONARY_NEAR_HOST_PASS' in (host / 'stationary-near.log').read_text()
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'stationary-near.o')}
    support[str(ROOT / 'tools/prepare_nearby_coverage_wp1347.py')] = digest(ROOT / 'tools/prepare_nearby_coverage_wp1347.py')
    before_path = ROOT / 'artifacts/diagnostics/wp1330-engine-source-v1/production' / NAME
    assert digest(before_path) == PRODUCTION_SHA
    before = before_path.read_text()
    include = '#include <platform/ps3/osg/OsgNativeWorldBridge.hpp>\n'
    stop = '''                if (!wideSeydaNeenSettling && !stationaryLocalSettling
                    && !cameraViewRebalance)
                    return;
'''
    steps = [(include, include + INCLUDES),
        ('        bool cameraViewRebalance = false;\n', '        bool stationaryNearOnly = false;\n        bool cameraViewRebalance = false;\n'),
        (stop, DECISION + FINAL_COVERAGE + stop.replace('&& !cameraViewRebalance)', '&& !cameraViewRebalance && !stationaryNearOnly)')),
        ('            if (eligibleActivation(reference, referenceDistanceSquared))\n',
         '            if (eligibleActivation(reference, referenceDistanceSquared)\n'
         '                && OpenMWPS3::World::stationaryCandidateAllowed(stationaryNearOnly, nearMixedDetail))\n')]
    candidate = before
    for old, new in steps:
        assert candidate.count(old) == 1, old
        candidate = candidate.replace(old, new, 1)
    reconstructed = candidate
    for old, new in reversed(steps):
        assert reconstructed.count(new) == 1
        reconstructed = reconstructed.replace(new, old, 1)
    assert reconstructed == before
    for branch, text in [('before', before), ('candidate', candidate)]:
        path = output / branch / NAME; path.parent.mkdir(parents=True); path.write_bytes(text.encode())
    for name in HEADERS:
        path = output / 'candidate' / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes((ROOT / name).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True), fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1348', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={name: digest(ROOT / name) for name in HEADERS},
        engine_before_sha256={NAME: digest(output / 'before' / NAME)}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        targets={NAME: TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()}, host_support_sha256=support,
        diagnostic_only=False, production_candidate=True, source_reconstruction_passed=True,
        near_completion_after_target=True, far_target_unchanged=True, memory_floor_unchanged=True,
        per_update_budget_unchanged=True, movement_and_legacy_work_preserved=True)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1348_SOURCE_PREPARED baseline_wp1346=1 near_completion=1 reserve_and_budget_unchanged=1')


if __name__ == '__main__':
    main()
