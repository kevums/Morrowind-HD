#!/usr/bin/env python3
"""Prepare the CPU global-overlay path from the exact WP1350 engine snapshot."""
import argparse
import difflib
import json
from pathlib import Path
from control_additive_fog_units_wp1319 import ROOT, ENGINE
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1350-uniform-names-nativepack-v1/candidate-identity.json'
BASELINE_SHA = 'b837ca7845250b6a29ee10ce3f6d7a9526ef64a253b47deb8e39110ea9411735'
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
NAME = 'apps/openmw/mwrender/globalmap.cpp'
TARGETS = {NAME: 'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/globalmap.cpp.obj'}
HEADERS = ('platform/ps3/osg/OsgGlobalMapImage.hpp',)
SOURCE_SHA = {NAME: '11556c0089f2b3983de6c0d021461ef89143800fc30b4c5b1b770c45171d7732'}
OBJECT_SHA = {TARGETS[NAME]: '35371d65dda8b671ed79f52b762a6a05b2066d7e236047f4a52af961b6e88237'}
APPLIED_SHA = '26243dab75677e4f9e25e1cf3a1b8f334844fc162d73a618598e139b9b260de5'


def transform(before):
    steps = [('#include <platform/ps3/osg/OsgRgbaImageCopy.hpp>\n',
        '#include <platform/ps3/osg/OsgRgbaImageCopy.hpp>\n#include <platform/ps3/osg/OsgGlobalMapImage.hpp>\n'),
        ('            mOverlayTexture->setTextureSize(mWidth, mHeight);\n',
         '            mOverlayTexture->setTextureSize(mWidth, mHeight);\n'
         '#if defined(__PSL1GHT__)\n'
         '            mOverlayTexture->setImage(mOverlayImage);\n'
         '#endif\n'),
        ('        osg::ref_ptr<osg::Camera> camera(new osg::Camera);\n',
         '#if defined(__PSL1GHT__)\n'
         '        // Publish the same pixels that saving serializes. MyGUI observes\n'
         '        // Image::dirty(), so unchanged menu frames retain their upload.\n'
         '        const osg::Image* sourceImage = texture ? texture->getImage() : nullptr;\n'
         '        if ((!texture || sourceImage) && OpenMWPS3::OSG::updateGlobalMapImage(\n'
         '                *mOverlayImage, x, y, width, height, sourceImage,\n'
         '                mAlphaTexture ? mAlphaTexture->getImage() : nullptr, clear,\n'
         '                srcLeft, srcTop, srcRight, srcBottom))\n'
         '        {\n'
         '            if (mOverlayTexture->getImage() != mOverlayImage.get())\n'
         '                mOverlayTexture->setImage(mOverlayImage);\n'
         '            return;\n'
         '        }\n'
         '#endif\n'
         '        osg::ref_ptr<osg::Camera> camera(new osg::Camera);\n'),
        ('            mOverlayImage = image;\n',
         '#if !defined(__PSL1GHT__)\n'
         '            mOverlayImage = image;\n'
         '#endif\n'),
        ('            mPendingImageDest.erase(it);\n',
         '#if defined(__PSL1GHT__)\n'
         '            // Also invalidate UI uploads when a deferred native map\n'
         '            // producer supplies pixels through the existing copy path.\n'
         '            mOverlayImage->dirty();\n'
         '#endif\n'
         '            mPendingImageDest.erase(it);\n')]
    after = before
    for old, new in steps:
        assert after.count(old) == 1, old
        after = after.replace(old, new, 1)
    reverse = after
    for old, new in reversed(steps):
        assert reverse.count(new) == 1
        reverse = reverse.replace(new, old, 1)
    assert reverse == before
    return after


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--host-manifest', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    patch = ROOT / 'overlays/openmw-0.51.0/wp1355-ps3-global-map-image.patch'
    assert not output.exists() and not args.manifest.exists() and not patch.exists()
    assert digest(BASELINE) == BASELINE_SHA
    baseline = json.loads(BASELINE.read_bytes())
    audit_path = args.baseline_audit.resolve(strict=True)
    audit = json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['native_evidence'] == str(BASELINE)
    assert len(baseline['units']) == 34 and len(baseline['protected_original_sha256']) == 45
    row = baseline['engine_applied_copies'][str(SOURCE / NAME)]
    assert row['sha256'] == APPLIED_SHA and digest(Path(row['path'])) == APPLIED_SHA
    assert digest(SOURCE / NAME) == SOURCE_SHA[NAME] and digest(ENGINE / TARGETS[NAME]) == OBJECT_SHA[TARGETS[NAME]]
    host_path = args.host_manifest.resolve(strict=True)
    host = json.loads(host_path.read_bytes())
    assert host['work_package'] == 'WP-1355' and host['host_tests_passed'] and host['actual_ui_bridge_compiled']
    for p, h in host['checked_files_sha256'].items(): assert digest(Path(p)) == h, p
    before = Path(row['path']).read_text()
    candidate = transform(before)
    for branch, data in (('before', before), ('candidate', candidate)):
        path = output / branch / NAME
        path.parent.mkdir(parents=True)
        path.write_bytes(data.encode())
    for name in HEADERS:
        path = output / 'candidate' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((ROOT / name).read_bytes())
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(keepends=True), candidate.splitlines(keepends=True),
        fromfile='a/' + NAME, tofile='b/' + NAME)).encode())
    manifest = dict(work_package='WP-1355', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        targets=TARGETS, before_snapshot_root=str(output / 'before'), candidate_snapshot_root=str(output / 'candidate'),
        engine_before_sha256={NAME: APPLIED_SHA}, engine_candidate_sha256={NAME: digest(output / 'candidate' / NAME)},
        source_sha256={name: digest(ROOT / name) for name in HEADERS}, patch=str(patch), patch_sha256=digest(patch),
        host_manifest=str(host_path), host_manifest_sha256=digest(host_path), host_files_sha256=host['checked_files_sha256'],
        baseline_audit=str(audit_path), baseline_audit_sha256=digest(audit_path),
        authoritative_engine_inputs_unchanged=True, local_map_rendering_fixed=False, production_baseline_promoted=False)
    args.manifest.write_bytes((json.dumps(manifest, indent=2) + '\n').encode())
    print('WP1355_SOURCE_PREPARED original_engine_unchanged=1')


if __name__ == '__main__': main()
