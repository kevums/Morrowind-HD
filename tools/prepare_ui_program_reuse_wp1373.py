#!/usr/bin/env python3
"""Reuse immutable UI programs, with explicit invalidation at foreign bindings."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'artifacts/diagnostics/wp1372-rsx-wait-nativepack-v1/candidate-identity.json'
BASE_SHA = 'bdfccf0ddf726ab1e4a68f0e76ebca738258bd284a284a705657a173e007f807'
BACKEND = 'platform/ps3/rsx/RsxNativeWorldBackend.cpp'
HEADER = 'platform/ps3/rsx/RsxNativeWorldBackend.hpp'
DEVICE = 'platform/ps3/rsx/RsxRenderDevice.cpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace(text, before, after):
    assert text.count(before) == 1, before[:100]
    return text.replace(before, after)


def methods(source, cls):
    starts = list(re.finditer(r'^    [^\n]*\b'+cls+r'::(\w+)\(', source, re.M))
    return [(m.group(1), m.start(), source.index('    {\n', m.end()) + 6,
             starts[i+1].start() if i+1 < len(starts) else len(source))
            for i, m in enumerate(starts)]


def foreign_bindings(source, cls, excluded=()):
    return [name for name, start, _, end in methods(source, cls)
            if name not in excluded and re.search(
                r'\brsx(?:LoadVertexProgram|LoadFragmentProgram\w*|SetVertexProgramParameter)\s*\(', source[start:end])]


def invalidate_methods(source, cls, names, statement):
    entries = [row for row in methods(source, cls) if row[0] in names]
    assert {row[0] for row in entries} == set(names), (cls, names)
    for _, _, start, _ in reversed(entries):
        source = source[:start] + '        '+statement+'\n' + source[start:]
    return source


def header(source):
    source = replace(source, '        void invalidateDrawSurfaceBinding();', '''        void invalidateDrawSurfaceBinding();
        // A foreign program or vertex-constant writer ends UI program reuse.
        void invalidateUiProgramBinding() { mUiProgramBinding = UiProgramBinding::Unknown; }''')
    return replace(source, '        bool mHaveConstantState = false;', '''        enum class UiProgramBinding : std::uint8_t { Unknown, Mono, StereoMrt };
        UiProgramBinding mUiProgramBinding = UiProgramBinding::Unknown;
        bool mHaveConstantState = false;''')


def backend(source):
    boundaries = ['initialize', 'shutdown', 'beginWorldFrame', 'endWorldFrame',
        'configureStereoRouting', 'disableFramePackedRouting', 'invalidateDrawSurfaceBinding',
        'observeRsxSurface', 'beginLocalMapSurface', 'endLocalMapSurface',
        'beginDepthSurfaceOverride', 'endDepthSurfaceOverride', 'endShadowCascade']
    names = sorted(set(boundaries + foreign_bindings(source, 'RsxNativeWorldBackend', ('submitUi',))))
    source = invalidate_methods(source, 'RsxNativeWorldBackend', names, 'invalidateUiProgramBinding();')
    start = source.index('    bool RsxNativeWorldBackend::submitUi(')
    end = source.index('    bool RsxNativeWorldBackend::selectWorldFragmentVariant(', start)
    body = source[start:end]
    body = replace(body, '        rsxLoadVertexProgram(mContext, mUiVertexProgram, mUiVertexMicrocode);\n', '')
    body = replace(body, '''        rsxLoadFragmentProgramLocation(mContext, uiFragmentProgram,
            uiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
''', '')
    body = replace(body, '''        rsxSetVertexProgramParameter(mContext, mUiVertexProgram,
            mUiTextureMatrix, Identity.data());''', '''        // Only these immutable shader bindings and their identity constant are
        // reused. Packet viewport, clipping, blending, color masks, textures,
        // vertex arrays, texture invalidation and draw order remain per draw.
        const UiProgramBinding requested = stereoMrt
            ? UiProgramBinding::StereoMrt : UiProgramBinding::Mono;
        if (mUiProgramBinding != requested)
        {
            rsxLoadVertexProgram(mContext, mUiVertexProgram, mUiVertexMicrocode);
            rsxLoadFragmentProgramLocation(mContext, uiFragmentProgram,
                uiFragmentMicrocodeOffset, GCM_LOCATION_RSX);
            rsxSetVertexProgramParameter(mContext, mUiVertexProgram,
                mUiTextureMatrix, Identity.data());
            mUiProgramBinding = requested;
        }''')
    return source[:start]+body+source[end:], names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists() and digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    prior = Path(base['source_manifest'])
    assert digest(prior) == base['source_manifest_sha256']
    controls = dict(base['retained_root_controls'])
    for row in json.loads(prior.read_bytes())['files']:
        controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    files = []
    invalidations = {}
    for rel in (HEADER, BACKEND, DEVICE):
        data = controls[str(ROOT/rel)]
        control = Path(data['path'])
        assert digest(control) == data['sha256']
        source = control.read_text()
        if rel == HEADER:
            result = header(source)
        elif rel == BACKEND:
            result, invalidations[rel] = backend(source)
        else:
            names = foreign_bindings(source, 'RsxRenderDevice')
            result = invalidate_methods(source, 'RsxRenderDevice', names,
                'mNativeWorld.invalidateUiProgramBinding();')
            invalidations[rel] = names
        dest = out/'candidate'/rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(result.encode())
        files.append(dict(relative=rel, control=str(control), control_sha256=digest(control),
            candidate=str(dest), candidate_sha256=digest(dest)))
    manifest = dict(work_package='WP-1373', baseline=str(BASE), baseline_sha256=BASE_SHA,
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        files=files, invalidation_methods=invalidations, prior_manifest=str(prior),
        prior_manifest_sha256=digest(prior), retained_wait_diagnostics=True,
        packet_state_and_draw_order_preserved=True, compiled=False, runtime_tested=False,
        hardware_freeze_resolved=False)
    (out/'source-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('WP1373_SOURCE_READY files=3 hardware_freeze_resolved=0', flush=True)


if __name__ == '__main__':
    main()
