#!/usr/bin/env python3
"""Reset the existing residency timer when a completed stationary check returns idle."""
import argparse
import difflib
import json
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE
from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest
from prepare_stationary_near_wp1348 import SOURCE, NAME, TARGET, SOURCE_SHA, OBJECT_SHA, HEADERS

BASELINE = ROOT / 'artifacts/diagnostics/wp1348-stationary-near-nativepack-v1/candidate-identity.json'
BASELINE_SHA = 'ff2cb003d2d1d73208c91ff3973ecbe3e62ee7753b4e229c48533e0e0281fe03'
STOP = '''                if (!wideSeydaNeenSettling && !stationaryLocalSettling
                    && !cameraViewRebalance && !stationaryNearOnly)
                    return;
'''
IDLE = STOP.replace('                    return;\n', '''                {
                    mPs3ExteriorResidencyElapsed = 0.0F;
                    return;
                }
''')


def source_before():
    assert digest(BASELINE) == BASELINE_SHA
    baseline = json.loads(BASELINE.read_bytes())
    row = baseline['engine_applied_copies'][str(SOURCE / NAME)]
    path = Path(row['path'])
    assert digest(path) == row['sha256']
    return path, path.read_text()


def transform(before):
    assert before.count(STOP) == 1
    after = before.replace(STOP, IDLE, 1)
    assert after.replace(IDLE, STOP, 1) == before
    return after


def host_fragments(before):
    # The host runner compiles the actual time gate, idle return and active
    # reset from both source variants. Scene decisions remain explicit inputs.
    after = transform(before)
    start = before.index('        mPs3ExteriorResidencyElapsed += duration;')
    end = before.index('\n        const Ptr player', start)
    timing = before[start:end]
    assert timing in after
    constant = '    constexpr float ps3ExteriorResidencyUpdateSeconds = 0.25F;\n'
    assert before.count(constant) == after.count(constant) == 1
    active_reset = '        mPs3ExteriorResidencyElapsed = 0.0F;\n'
    assert before[before.index(STOP) + len(STOP):].count(active_reset) >= 1
    return dict(Constants=constant, Timing=timing, LegacyIdle=STOP, CandidateIdle=IDLE, ActiveReset=active_reset)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1349-ps3-idle-residency-cadence.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    assert digest(SOURCE / NAME) == SOURCE_SHA and digest(ENGINE / TARGET) == OBJECT_SHA
    before_path, before = source_before()
    candidate = transform(before)
    host = args.host_root.resolve(strict=True)
    assert 'WP1349_IDLE_CADENCE_HOST_PASS' in (host / 'idle-residency.log').read_text()
    for name, text in host_fragments(before).items(): assert (host / (name + '.inc')).read_text() == text
    support = {p: digest(Path(p)) for p in compiled_dependencies(host / 'idle-residency.o')}
    support[str(before_path)] = digest(before_path)
    for branch, text in [('before', before), ('candidate', candidate)]:
        path = output / branch / NAME; path.parent.mkdir(parents=True); path.write_bytes(text.encode())
    for name in HEADERS:
        path = output / 'candidate' / name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1349', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), source_sha256={name: digest(ROOT / name) for name in HEADERS},
        engine_before_sha256={NAME: digest(output / 'before' / NAME)}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        targets={NAME: TARGET}, patch=str(patch), patch_sha256=digest(patch),
        host_files_sha256={str(p): digest(p) for p in host.iterdir() if p.is_file()}, host_support_sha256=support,
        diagnostic_only=False, production_candidate=True, source_reconstruction_passed=True,
        idle_checks_reset_existing_timer=True, interval_seconds_unchanged=.25,
        near_completion_preserved=True, eligibility_and_loading_guards_unchanged=True,
        bounded_idle_response_seconds=.25, response_quantization='May additionally take the next frame; duration is the existing game-loop delta.')
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1349_SOURCE_PREPARED baseline_wp1348=1 idle_timer_reset=1 interval=0.25')


if __name__ == '__main__':
    main()
