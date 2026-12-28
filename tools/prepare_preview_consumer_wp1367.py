#!/usr/bin/env python3
"""Prepare the real MyGUI consumer for camera-owned native preview textures."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/diagnostics/wp1366-movement-prompts-nativepack-v1/candidate-identity.json'
BASE_SHA = '51818b36177ff374aa0a249534b7e8c7dea226d04e93a3061185e2f8fa51f5a1'


def replace(text, old, new):
    assert text.count(old) == 1, old[:120]
    return text.replace(old, new)


def header(text):
    text = replace(text, '            std::uint32_t vertexCount = 0;',
        '            std::uint32_t vertexCount = 0;\n            bool flipV = false;')
    return replace(text, 'const osg::Array* array, Renderer::NativeResourceHandle& handle);',
        'const osg::Array* array, bool flipV, Renderer::NativeResourceHandle& handle);')


def source(text):
    text = replace(text, '#include "OsgMyGuiBridge.hpp"', '''#include "OsgMyGuiBridge.hpp"
#include "OsgPreviewTexture.hpp"
#include "../renderer/NativeWorldBackendBinding.hpp"''')
    text = replace(text, '        Renderer::NativeResourceHandle& handle)\n    {\n        GeometryEntry* destination',
        '        bool flipV, Renderer::NativeResourceHandle& handle)\n    {\n        GeometryEntry* destination')
    text = replace(text, '                    && entry.vertexCount == vertexCount)',
        '                    && entry.vertexCount == vertexCount && entry.flipV == flipV)')
    text = replace(text, '            vertex.texCoord[1] = source.v;',
        '            vertex.texCoord[1] = flipV ? 1.f - source.v : source.v;')
    text = replace(text, '        destination->vertexCount = static_cast<std::uint32_t>(vertexCount);',
        '        destination->vertexCount = static_cast<std::uint32_t>(vertexCount);\n        destination->flipV = flipV;')
    text = replace(text, '        if (texture == nullptr || texture->getImage() == nullptr)', '''        if (const auto* preview = previewTexture(texture))
        {
            const auto binding = Renderer::nativeWorldBackendBinding();
            auto* targets = dynamic_cast<Renderer::NativePreviewTargets*>(binding.frameGraph);
            if (!previewTextureMatches(*preview, *texture) || binding.backend != mBackend || !targets)
            {
                reject(NativeUiSubmitStatus::TextureLoweringFailed);
                return false;
            }
            handle = targets->resolvePreviewTexture(preview->owner);
            if (handle == Renderer::InvalidNativeResource)
            {
                reject(NativeUiSubmitStatus::TextureLoweringFailed);
                return false;
            }
            // The camera/device owns this GPU texture. Resolve it anew for
            // every frame; never upload a dummy or put it in the CPU-image cache.
            plan = {};
            plan.textureIdentity = preview->owner->textureIdentity;
            plan.width = preview->owner->width;
            plan.height = preview->owner->height;
            plan.wrapS = plan.wrapT = Renderer::NativeWrapMode::ClampToEdge;
            plan.minFilter = plan.magFilter = Renderer::NativeFilterMode::Linear;
            plan.resourceClass = Renderer::NativeResourceClass::FixedUi;
            return true;
        }
        if (texture == nullptr || texture->getImage() == nullptr)''')
    return replace(text, 'if (!ensureGeometry(vertices, vertexCount, array, geometry))',
        'if (!ensureGeometry(vertices, vertexCount, array, previewTexture(texture) != nullptr, geometry))')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    ui = ROOT / 'artifacts/diagnostics/wp1361-ui-clip-source-v1'
    manifest = json.loads((ui / 'source-manifest.json').read_bytes())
    cpp = ui / 'platform/ps3/osg/OsgMyGuiBridge.cpp'
    hpp = ROOT / 'artifacts/diagnostics/wp1359-ui-capacity-source-v1/candidate/platform/ps3/osg/OsgMyGuiBridge.hpp'
    assert sha(cpp) == manifest['candidate_sha256'] and sha(hpp) == manifest['capacity_header_sha256']
    unit = next(u for u in base['units'] if 'OsgMyGuiBridge.cpp.obj' in u['target'])
    assert Path(unit['compile_command'][unit['compile_command'].index('-c') + 1]) == cpp
    out = args.output_root.resolve(); assert not out.exists(); out.mkdir(parents=True)
    files = []
    for original, transform in ((cpp, source), (hpp, header)):
        relative = 'platform/ps3/osg/' + original.name
        control = out / 'control' / relative; candidate = out / 'candidate' / relative
        control.parent.mkdir(parents=True, exist_ok=True); candidate.parent.mkdir(parents=True, exist_ok=True)
        control.write_bytes(original.read_bytes()); candidate.write_text(transform(control.read_text()))
        files.append(dict(relative=relative, original=str(original), original_sha256=sha(original),
            control=str(control), control_sha256=sha(control), candidate=str(candidate), candidate_sha256=sha(candidate)))
    helpers = {}
    for rel in ('platform/ps3/renderer/NativePreviewTargets.hpp', 'platform/ps3/osg/OsgPreviewTexture.hpp'):
        original = ROOT / rel; candidate = out / 'candidate' / rel
        candidate.parent.mkdir(parents=True, exist_ok=True); candidate.write_bytes(original.read_bytes())
        helpers[str(original)] = dict(candidate=str(candidate), sha256=sha(candidate))
    # The source includes the existing observation helper by relative path.
    observation = ui / 'platform/ps3/osg/OsgUiObservation.hpp'
    for role in ('control', 'candidate'):
        (out / role / 'platform/ps3/osg/OsgUiObservation.hpp').write_bytes(observation.read_bytes())
    result = dict(work_package='WP-1367', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=files, helpers=helpers, retained_observation=str(observation), retained_observation_sha256=sha(observation),
        preparer=str(Path(__file__).resolve()), preparer_sha256=sha(Path(__file__)),
        gpu_producer_implemented=False, native_built=False, runtime_tested=False, production_baseline_promoted=False)
    (out / 'source-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    print('WP1367_PREVIEW_CONSUMER_PREPARED files=2 helpers=2 gpu_producer=0')


if __name__ == '__main__':
    main()
