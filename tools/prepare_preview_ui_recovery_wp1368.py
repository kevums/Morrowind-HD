#!/usr/bin/env python3
"""Admit a live registered preview texture at the actual RSX UI resource gate."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve(); assert not out.exists()
    checked = {}
    def watch(p, expected=None):
        p = Path(p).resolve(strict=True); h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h; return p
    prior = args.source_root/'source-manifest.json'
    result = json.loads(watch(prior).read_bytes())
    assert result['work_package'] == 'WP-1368'
    result = copy.deepcopy(result)
    changed = []
    for row in result['files']:
        for variant in ('control', 'candidate'):
            source = watch(row[variant], row[variant+'_sha256'])
            dest = out/variant/row['relative']
            dest.parent.mkdir(parents=True, exist_ok=True)
            data = source.read_bytes()
            if variant == 'candidate' and row['relative'].endswith('/RsxNativeWorldBackend.cpp'):
                text = data.decode()
                old = '''        if (geometryResource == nullptr || textureResource == nullptr
            || !textureResource->owned)'''
                new = '''        // Preview storage belongs to the render device. Its borrowed handle
        // must still be registered for this frame; arbitrary borrowed or depth
        // surfaces are not UI textures. Ordinary owned textures retain their path.
        const bool registeredPreview = textureResource && !textureResource->owned
            && !textureResource->depth
            && textureResource->resourceClass == Renderer::NativeResourceClass::FixedUi
            && std::any_of(mFrameTextures.begin(), mFrameTextures.end(), [&](const FrameTextureEntry& entry)
            {
                return entry.valid && entry.handle == packet.texture
                    && entry.request.role == Renderer::NativeFrameTextureRole::Preview;
            });
        if (geometryResource == nullptr || textureResource == nullptr
            || (!textureResource->owned && !registeredPreview))'''
                assert text.count(old) == 1
                data = text.replace(old, new).encode()
                changed.append(row['relative'])
            dest.write_bytes(data)
            row[variant] = str(dest); row[variant+'_sha256'] = hashlib.sha256(data).hexdigest()
    assert changed == ['platform/ps3/rsx/RsxNativeWorldBackend.cpp']
    watch(__file__)
    result.update(preparer=str(Path(__file__).resolve()), preparer_sha256=checked[str(Path(__file__).resolve())],
        prior_manifest=str(prior.resolve()), prior_manifest_sha256=checked[str(prior.resolve())],
        recovery='Explicit live registered preview admission in submitUi; no shader or ownership change',
        watched_input_sha256=checked, recovery_changed_files=changed)
    (out/'source-manifest.json').write_text(json.dumps(result, indent=2)+'\n')
    print('WP1368_UI_RECOVERY_PREPARED changed_files=1 ownership_retained=1')


if __name__ == '__main__': main()
