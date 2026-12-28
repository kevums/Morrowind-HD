#!/usr/bin/env python3
"""Keep the PS3 global overlay out of the image-discarding legacy RTT fallback."""
import argparse
import difflib
import json
from pathlib import Path

from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
NAME = 'apps/openmw/mwrender/globalmap.cpp'
SOURCE = ROOT / 'artifacts/diagnostics/wp1355-global-map-image-source-v1/candidate' / NAME


def transform(text):
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    replace('#include <platform/ps3/osg/OsgGlobalMapImage.hpp>',
        '#include <platform/ps3/osg/OsgGlobalMapPublication.hpp>')
    old = '''        // Publish the same pixels that saving serializes. MyGUI observes
        // Image::dirty(), so unchanged menu frames retain their upload.
        const osg::Image* sourceImage = texture ? texture->getImage() : nullptr;
        if ((!texture || sourceImage) && OpenMWPS3::OSG::updateGlobalMapImage(
                *mOverlayImage, x, y, width, height, sourceImage,
                mAlphaTexture ? mAlphaTexture->getImage() : nullptr, clear,
                srcLeft, srcTop, srcRight, srcBottom))
        {
            if (mOverlayTexture->getImage() != mOverlayImage.get())
                mOverlayTexture->setImage(mOverlayImage);
            return;
        }
'''
    new = '''        const auto publication = OpenMWPS3::OSG::publishGlobalMapImage(
            *mOverlayTexture, *mOverlayImage, x, y, width, height, texture,
            mAlphaTexture ? mAlphaTexture->getImage() : nullptr, clear,
            srcLeft, srcTop, srcRight, srcBottom);
        if (OpenMWPS3::Renderer::nearbyRenderDiagnostic.enabled.load())
        {
            static unsigned reports = 0;
            if (reports++ < 8)
                std::printf("OPENMW_PS3_WP1360_GLOBAL_MAP_PUBLICATION schema=1 result=%u "
                    "destination=%dx%d source_image=%u legacy_camera=0\\n",
                    static_cast<unsigned>(publication), mOverlayImage->s(), mOverlayImage->t(),
                    texture && texture->getImage() ? 1U : 0U);
        }
        // An image-less local map has no pixels to publish yet. The legacy
        // fallback destroys the valid global overlay's image and dimensions.
        // Native local-map production must publish a completed CPU image.
        return;
'''
    replace(old, new)
    replace('            mOverlayTexture->setImage(mOverlayImage);\n',
        '            mOverlayTexture->setImage(mOverlayImage);\n'
        '            mBaseTexture->setUnRefImageDataAfterApply(false);\n'
        '            mAlphaTexture->setUnRefImageDataAfterApply(false);\n'
        '            mOverlayTexture->setUnRefImageDataAfterApply(false);\n')
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-result', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve()
    assert not out.exists()
    host = json.loads(args.host_result.read_bytes())
    assert host['work_package'] == 'WP-1360' and host['host_tests_passed'] and host['actual_ui_bridge_compiled']
    for p,h in host['checked_files_sha256'].items(): assert digest(Path(p)) == h, p
    before = SOURCE.read_text()
    after = transform(before)
    destination = out / 'candidate' / NAME
    destination.parent.mkdir(parents=True)
    destination.write_text(after)
    patch = out / 'global-map-publication.patch'
    patch.write_text(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/' + NAME, tofile='b/' + NAME)))
    header = ROOT / 'platform/ps3/osg/OsgGlobalMapPublication.hpp'
    result = dict(work_package='WP-1360', original_source=str(SOURCE), original_sha256=digest(SOURCE),
        candidate_source=str(destination), candidate_sha256=digest(destination),
        publication_header=str(header), publication_header_sha256=digest(header),
        host_result=str(args.host_result.resolve()), host_result_sha256=digest(args.host_result),
        local_map_pixels_produced=False, runtime_map_visibility_accepted=False, production_baseline_promoted=False)
    (out / 'source-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print('WP1360_SOURCE_PASS legacy_overlay_camera_bypassed=1 local_map_producer_added=0')


if __name__ == '__main__':
    main()
