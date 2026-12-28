#!/usr/bin/env python3
"""Route the independent preview scene and tolerate its unpublished UI texture."""
import hashlib
import json
from pathlib import Path
import sys

import prepare_preview_consumer_wp1367 as consumer
import prepare_preview_native_wp1367 as native

replace = consumer.replace
original_ui = consumer.source
original_character = native.character_source


def ui_source(text):
    text = original_ui(text)
    text = replace(text, '''            if (handle == Renderer::InvalidNativeResource)
            {
                reject(NativeUiSubmitStatus::TextureLoweringFailed);
                return false;
            }
            // The camera/device owns''', '''            // A valid owner can be pending, out of GPU memory, or have a
            // rejected draw. Skip this batch until a complete target exists;
            // an optional preview must never abort the whole MyGUI frame.
            if (handle == Renderer::InvalidNativeResource)
                return true;
            // The camera/device owns''')
    return replace(text, '''        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        if (!ensureGeometry(vertices, vertexCount, array, previewTexture(texture) != nullptr, geometry))
            return false;
        Renderer::TextureLoweringPlan texturePlan;
        Renderer::NativeResourceHandle nativeTexture = Renderer::InvalidNativeResource;
        if (!ensureTexture(texture, texturePlan, nativeTexture))
            return false;
''', '''        Renderer::TextureLoweringPlan texturePlan;
        Renderer::NativeResourceHandle nativeTexture = Renderer::InvalidNativeResource;
        if (!ensureTexture(texture, texturePlan, nativeTexture))
            return false;
        if (nativeTexture == Renderer::InvalidNativeResource)
        {
            mLastStatus = NativeUiSubmitStatus::Ready;
            return true;
        }
        Renderer::NativeResourceHandle geometry = Renderer::InvalidNativeResource;
        if (!ensureGeometry(vertices, vertexCount, array, previewTexture(texture) != nullptr, geometry))
            return false;
''')


def character_source(text):
    text = original_character(text)
    text = replace(text, '#include <platform/ps3/osg/OsgPreviewCapture.hpp>',
        '#include <platform/ps3/osg/OsgPreviewCapture.hpp>\n#include <platform/ps3/osg/OsgRenderLeafBridge.hpp>')
    return replace(text, '''            if (texture) mNativeCapture = OpenMWPS3::OSG::installPreviewCapture(*getCamera(nullptr), *texture);
''', '''            if (texture) mNativeCapture = OpenMWPS3::OSG::installPreviewCapture(*getCamera(nullptr), *texture);
            // This scene is outside the world's scene root. Route its group,
            // since apply() replaces the camera state set on each redraw.
            OpenMWPS3::OSG::routeToWorldRenderBin(*mGroup->getOrCreateStateSet());
''')


def main():
    consumer_only = '--consumer' in sys.argv
    if consumer_only:
        sys.argv.remove('--consumer')
    output = Path(sys.argv[sys.argv.index('--output-root') + 1]).resolve()
    if consumer_only:
        consumer.source = ui_source
        consumer.main()
    else:
        native.ui_source = ui_source
        native.character_source = character_source
        native.main()
    path = output / 'source-manifest.json'
    manifest = json.loads(path.read_bytes())
    manifest['parent_preparer'] = manifest['preparer']
    manifest['parent_preparer_sha256'] = manifest['preparer_sha256']
    manifest['preparer'] = str(Path(__file__).resolve())
    manifest['preparer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    manifest['unpublished_preview_skipped_without_upload_or_fatal'] = True
    manifest['independent_preview_scene_routed'] = not consumer_only
    path.write_text(json.dumps(manifest, indent=2) + '\n')


if __name__ == '__main__':
    main()
