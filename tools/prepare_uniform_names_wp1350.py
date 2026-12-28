#!/usr/bin/env python3
"""Prepare immutable query names at the actual live-uniform call sites."""
import argparse
import difflib
import json
import re
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1349-idle-residency-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '60f946eb49344c9bf51cd85d8f43a1f26f361672ee43fb1f2ff039fe441f9a71'
NAME = 'platform/ps3/osg/OsgRenderLeafBridge.cpp'
BEFORE_SHA = '22cf38b5a13fcd8c497aab534cd46a76688179c5fcc399894d1c3bdc79b4e0f5'
QUERIES = {
    'pass': ('pass', 2), 'opacity': ('opacity', 2),
    'PointLightIndex': ('pointLightIndex', 1), 'PointLightCount': ('pointLightCount', 1),
    'LightBuffer': ('lightBuffer', 1), 'maximumShadowMapDistance': ('maximumShadowMapDistance', 1),
    'shadowFadeStart': ('shadowFadeStart', 1), 'emissiveMult': ('emissiveMult', 1),
    'specStrength': ('specStrength', 1), 'alphaRef': ('alphaRef', 1),
    'openmwPs3StereoEye': ('stereoEye', 2), 'ps3OpaqueDepthTextureUnit': ('opaqueDepthTextureUnit', 1),
}
DECLARATION = '''        struct UniformQueryNames
        {
''' + ''.join(f'            const std::string {field} {{ "{name}" }};\n' for name, (field, _) in QUERIES.items()) + '''            const std::array<std::string, 3> shadowSamplers {
                "shadowTexture0", "shadowTexture1", "shadowTexture2"
            };
            const std::array<std::string, 3> shadowMatrices {
                "shadowSpaceMatrix0", "shadowSpaceMatrix1", "shadowSpaceMatrix2"
            };
        };

        const UniformQueryNames& uniformQueryNames()
        {
            // Lazy construction keeps query-name allocation out of both
            // process startup and subsequent per-leaf state resolution.
            static const UniformQueryNames names;
            return names;
        }

'''


def transform(before):
    steps = [('#include <new>\n', '#include <new>\n#include <string>\n'),
        ('        const osg::Uniform* resolvedUniform(osg::State& state, const std::string& name)\n',
            DECLARATION + '        const osg::Uniform* resolvedUniform(osg::State& state, const std::string& name)\n'),
        ('bool resolvedFloat(osg::State& state, const char* name, float& value)',
            'bool resolvedFloat(osg::State& state, const std::string& name, float& value)'),
        ('bool resolvedInt(osg::State& state, const char* name, int& value)',
            'bool resolvedInt(osg::State& state, const std::string& name, int& value)')]
    for name, (field, count) in QUERIES.items():
        matches = re.findall(r'resolved(?:Uniform|Int|Float)\((?:state|mState), "' + name + '"', before)
        assert len(matches) == count, (name, matches)
        for old in dict.fromkeys(matches):
            steps.append((old, old.replace('"' + name + '"', 'uniformQueryNames().' + field)))
    for old_name, field, prefix in [('ShadowSamplerNames', 'shadowSamplers', 'shadowTexture'),
                                    ('ShadowMatrixNames', 'shadowMatrices', 'shadowSpaceMatrix')]:
        old = f'''                constexpr std::array<const char*, 3> {old_name} = {{
                    "{prefix}0", "{prefix}1", "{prefix}2"
                }};'''
        steps.append((old, f'                const auto& {old_name} = uniformQueryNames().{field};'))
    after = before
    for old, new in steps:
        assert old in after
        after = after.replace(old, new)
    reconstructed = after
    for old, new in reversed(steps):
        assert new in reconstructed
        reconstructed = reconstructed.replace(new, old)
    assert reconstructed == before
    assert not re.search(r'resolved(?:Uniform|Int|Float)\((?:state|mState), "', after)
    start = before.index('        const osg::Uniform* resolvedUniform(')
    end = before.index('\n        void copyMatrix(', start)
    assert before[start:end] in after  # Live resolver body remains byte-identical.
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1350-ps3-prepared-uniform-names.patch'
    if output.exists() or args.manifest.exists() or patch.exists(): parser.error('Outputs must be new')
    assert digest(BASELINE) == BASELINE_SHA and digest(ROOT / NAME) == BEFORE_SHA
    audit = json.loads(args.baseline_audit.read_bytes())
    assert audit['work_package'] == 'WP-1349' and audit['verification_passed'] and audit['files_rehashed'] == 2661
    before = (ROOT / NAME).read_text(); candidate = transform(before)
    for branch, text in [('before', before), ('candidate', candidate)]:
        p = output / branch / NAME; p.parent.mkdir(parents=True); p.write_bytes(text.encode())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    (ROOT / NAME).write_bytes(candidate.encode())
    manifest = dict(work_package='WP-1350', baseline_sha256=BASELINE_SHA, before_snapshot_root=str(output / 'before'),
        candidate_snapshot_root=str(output / 'candidate'), before_source_sha256={NAME: BEFORE_SHA},
        source_sha256={NAME: digest(ROOT / NAME)}, patch=str(patch), patch_sha256=digest(patch),
        baseline_audit=str(args.baseline_audit.resolve()), baseline_audit_sha256=digest(args.baseline_audit),
        source_reconstruction_passed=True, immutable_names=18, scalar_query_calls=sum(x[1] for x in QUERIES.values()),
        lazy_initialization=True, live_resolver_body_unchanged=True, uniform_value_or_pointer_cache=False,
        host_validation_pending=True, native_validation_pending=True, production_baseline_promoted=False)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1350_SOURCE_PREPARED names=18 live_resolver_unchanged=1 lazy=1')


if __name__ == '__main__':
    main()
