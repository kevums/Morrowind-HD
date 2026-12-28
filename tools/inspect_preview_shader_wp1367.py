#!/usr/bin/env python3
"""Prove the observed preview differs by FORCE_OPAQUE, without admitting an alias."""
import argparse
import json
from pathlib import Path

from inspect_particle_shaders_wp1318 import final_source, sha

ROOT = Path(__file__).resolve().parents[1]
WORLD = '99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2'
PREVIEW = 'f600ac390d34c385cb01bfd47a5c442188a26c3905aaad9587b458585ceb7737'
STAGES = {35633: 'GL_VERTEX_SHADER', 35632: 'GL_FRAGMENT_SHADER'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}
    def read(path, expected=None):
        path = Path(path).resolve(strict=True)
        data = path.read_bytes()
        actual = sha(data)
        assert expected is None or actual == expected, str(path)
        checked[str(path)] = actual
        return data
    capture = json.loads(read(args.capture))
    assert capture['closed_and_audited'] and capture['source_records'] == 4
    assessment = json.loads(read(capture['assessment'], capture['assessment_sha256']))
    assert assessment['restored_and_audited'] and assessment['process_survived']
    for path, expected in assessment['checked_files_sha256'].items():
        read(path, expected)
    reference = json.loads(read(ROOT / 'reports/renderer/wp1318-particle-shader-source-comparison.json'))
    assert reference['capture_integrity_passed']
    old = reference['captures']['smoke']
    assert old['program_identity_reproduced'] and old['program_sha256'] == WORLD
    evidence = Path(reference['evidence_directory'])
    if not evidence.is_absolute(): evidence = ROOT / evidence
    read(evidence / 'wp1310-runner-result.json', reference['runner_sha256'])
    read(evidence / 'TTY.log', reference['tty_sha256'])
    read(evidence / 'openmw_ps3_wp1318_particle_smoke.shaderbin', old['capture_sha256'])
    raw = []
    for i, (row, prior) in enumerate(zip(capture['shaders'], old['shaders'], strict=True)):
        data = read(row['path'], row['source_sha256'])
        assert row['index'] == prior['index'] == i and row['complete']
        assert row['permutation_sha256'] == PREVIEW and row['bytes'] == len(data)
        assert STAGES[row['stage']] == prior['stage']
        assert sha(prior['raw_source'].encode()) == prior['source_sha256']
        assert sha(prior['define_string'].encode()) == prior['define_sha256']
        assert not prior['define_string'] and data == prior['raw_source'].encode()
        raw.append(data)
    def program(sources):
        return sha(json.dumps([dict(sha256=sha(source), stage=STAGES[row['stage']])
            for source, row in zip(sources, capture['shaders'], strict=True)],
            separators=(',', ':')).encode())
    assert program(raw) == WORLD
    final = list(raw)
    final[1] = final_source(raw[1], b'#define FORCE_OPAQUE 1\n')
    assert program(final) == PREVIEW
    # Inspect every use, including the declaration. Both conditional features
    # are already disabled in the reference. The surviving alpha assignment
    # is an actual semantic difference, so an ordinary WorldLit alias is wrong.
    assert raw[1].count(b'FORCE_OPAQUE') == 5
    assert raw[1].count(b'#if !defined(FORCE_OPAQUE) && 0\n') == 1
    assert raw[1].count(b'#if !defined(FORCE_OPAQUE) && !1\n') == 1
    opaque = b'#if defined(FORCE_OPAQUE) && FORCE_OPAQUE\n    // having testing & blending isn\'t enough - we need to write an opaque pixel to be opaque\n    gl_FragData[0].a = 1.0;\n#endif'
    assert raw[1].count(opaque) == 1
    assert all(b'FORCE_OPAQUE' not in raw[i] for i in (0, 2, 3))
    assert raw[1].index(b'gl_FragData[0].a = alphaTest(') < raw[1].index(opaque)
    read(__file__)
    result = dict(work_package='WP-1367', closed_and_audited=True,
        captured_preview_program_sha256=PREVIEW, reference_world_program_sha256=WORLD,
        all_four_raw_stages_identical=True, exact_final_program_reconstructed=True,
        only_added_define=dict(stage_index=1, text='FORCE_OPAQUE 1'),
        rgb_path_unchanged=True, alpha_test_before_override_retained=True,
        final_surviving_fragment_alpha=1.0,
        soft_particle_and_normal_mrt_branches_disabled_in_both=True,
        ordinary_world_lit_alias_sufficient=False, native_admission_changed=False,
        required_native_change='Represent forced output alpha after the alpha test, including fragment cache identity; preserve ordinary world alpha.',
        gpu_rendered=False, preview_rendering_accepted=False,
        hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print('WP1367_PREVIEW_SHADER_PROOF_PASS stages=4 define_only=1 forced_alpha_required=1 admission_changed=0')


if __name__ == '__main__':
    main()
