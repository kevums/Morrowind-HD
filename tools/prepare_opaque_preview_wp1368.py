#!/usr/bin/env python3
"""Prepare exact FORCE_OPAQUE admission and a separate native fragment program."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'artifacts/diagnostics/wp1367-preview-nativepack-v2/candidate-identity.json'
BASE_SHA = '690cf6ff02239812a37886ff6c328c64ef83a63881e789ec54f6268a4e713efc'
OPAQUE = 'f600ac390d34c385cb01bfd47a5c442188a26c3905aaad9587b458585ceb7737'


def replace(text, old, new):
    assert text.count(old) == 1, old[:150]
    return text.replace(old, new)


def packet(text):
    return replace(text, '        bool alphaTest = false;',
        '        bool alphaTest = false;\n        bool forceOpaque = false;')


def resolved(text):
    return replace(text, '        bool constantWhiteDiffuse = false;', '''        bool constantWhiteDiffuse = false;
        // Set only after exact finite shader identity validation.
        bool forceOpaque = false;''')


def catalog(text):
    text = replace(text, '    inline constexpr std::array<PermutationAlias, 6> PermutationAliases',
        '    inline constexpr std::string_view OpaqueWorldLitSha256 = "'+OPAQUE+'";\n\n'
        '    inline constexpr std::array<PermutationAlias, 7> PermutationAliases')
    return replace(text, '    inline constexpr std::array<PermutationAlias, 7> PermutationAliases = { {', '''    inline constexpr std::array<PermutationAlias, 7> PermutationAliases = { {
        // WP1367 captured the exact FORCE_OPAQUE=1 fragment define over the
        // shadow-free WorldLit source. WP1368 carries its final alpha override
        // through the finite sink to a separate native fragment program.
        { ProgramId::WorldLit, "world_lit_force_opaque_shadows_off_reverse_z_off",
            OpaqueWorldLitSha256 },''')


def finite(text):
    text = replace(text, '''        if (draw.constantWhiteDiffuse
''', '''        const bool forceOpaque = std::string_view(mLastProgramMapping.openmwPermutationSha256.data())
            == ShaderPack::OpaqueWorldLitSha256;
        if (draw.forceOpaque || draw.constantWhiteDiffuse
''')
    text = replace(text, '        if (untextured)\n', '        if (untextured || forceOpaque)\n')
    return replace(text, '            nativeDraw.constantWhiteDiffuse = true;',
        '            nativeDraw.constantWhiteDiffuse = untextured;\n            nativeDraw.forceOpaque = forceOpaque;')


def resource(text):
    text = replace(text, '        if (draw.constantWhiteDiffuse && (!worldProgram || !hasConstantWhiteDiffuseInputs(draw)))',
        '        if ((draw.forceOpaque && !worldProgram)\n'
        '            || (draw.constantWhiteDiffuse && (!worldProgram || !hasConstantWhiteDiffuseInputs(draw))))')
    return replace(text, '        packet.alphaTest = draw.alphaTest;',
        '        packet.alphaTest = draw.alphaTest;\n        packet.forceOpaque = draw.forceOpaque;')


def key(text):
    text = replace(text, '        bool additiveFog = false;',
        '        bool additiveFog = false;\n        bool forceOpaque = false;')
    return replace(text, 'return { packet.alphaRef, packet.alphaTest, packet.blendMode == NativeBlendMode::Additive };',
        'return { packet.alphaRef, packet.alphaTest, packet.blendMode == NativeBlendMode::Additive, packet.forceOpaque };')


def backend_header(text):
    text = replace(text, '''            Renderer::WorldFragmentKey key {};
            bool prepared = false;''', '''            Renderer::WorldFragmentKey key {};
            bool prepared = false;
            bool forceOpaqueTemplate = false;''')
    return replace(text, '        rsxFragmentProgram* mFragmentProgram = nullptr;', '''        rsxFragmentProgram* mFragmentProgram = nullptr;
        rsxFragmentProgram* mOpaqueWorldFragmentProgram = nullptr;
        void* mWorldFragmentSource = nullptr;
        void* mOpaqueWorldFragmentSource = nullptr;
        std::uint32_t mOpaqueWorldFragmentBytes = 0;''')


def backend(text):
    text = replace(text, '#include "RsxNativeWorldBackend.hpp"',
        '#include "RsxNativeWorldBackend.hpp"\n#include <WorldLitOpaqueFragment.hpp>')
    text = replace(text, '        mWorldFragmentMicrocodeBytes = 0;', '''        mWorldFragmentMicrocodeBytes = 0;
        mWorldFragmentSource = nullptr;
        mOpaqueWorldFragmentSource = nullptr;
        mOpaqueWorldFragmentBytes = 0;''')
    text = replace(text, '''        mFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(world_lit_fpo));''', '''        mFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(world_lit_fpo));
        mOpaqueWorldFragmentProgram = reinterpret_cast<rsxFragmentProgram*>(
            const_cast<unsigned char*>(ShaderPack::WorldLitOpaqueFragment));''')
    text = replace(text, '        mWorldFragmentMicrocodeBytes = fragmentMicrocodeBytes;', '''        mWorldFragmentSource = fragmentSource;
        rsxFragmentProgramGetUCode(mOpaqueWorldFragmentProgram,
            &mOpaqueWorldFragmentSource, &mOpaqueWorldFragmentBytes);
        if (!mOpaqueWorldFragmentSource || !mOpaqueWorldFragmentBytes
            || mOpaqueWorldFragmentProgram->texcoords != mFragmentProgram->texcoords
            || mOpaqueWorldFragmentProgram->texcoord2D != mFragmentProgram->texcoord2D
            || mOpaqueWorldFragmentProgram->texcoord3D != mFragmentProgram->texcoord3D)
            return false;
        for (const char* name : {"diffuseMap", "shadowTexture0", "shadowTexture1", "shadowTexture2"})
        {
            const auto* ordinary = rsxFragmentProgramGetAttrib(mFragmentProgram, name);
            const auto* opaque = rsxFragmentProgramGetAttrib(mOpaqueWorldFragmentProgram, name);
            if (!ordinary || !opaque || ordinary->index != opaque->index || ordinary->type != opaque->type)
                return false;
        }
        const auto fragmentStorageBytes = std::max(fragmentMicrocodeBytes, mOpaqueWorldFragmentBytes);
        mWorldFragmentMicrocodeBytes = fragmentMicrocodeBytes;''')
    text = replace(text, '                    rsxMemalign(64, fragmentMicrocodeBytes));',
        '                    rsxMemalign(64, fragmentStorageBytes));')
    text = replace(text, '''        if (mDepthOverrideActive && packet.program != ShaderPack::ProgramId::WorldLit)
''', '''        if ((mDepthOverrideActive || packet.forceOpaque) && packet.program != ShaderPack::ProgramId::WorldLit)
''')
    start = text.index('    bool RsxNativeWorldBackend::selectWorldFragmentVariant(')
    end = text.index('    bool RsxNativeWorldBackend::submitTerrainBase(', start)
    body = text[start:end]
    body = replace(body, '        const auto key = Renderer::worldFragmentKey(packet);', '''        const auto key = Renderer::worldFragmentKey(packet);
        auto* fragmentProgram = key.forceOpaque ? mOpaqueWorldFragmentProgram : mFragmentProgram;
        const auto fragmentBytes = key.forceOpaque ? mOpaqueWorldFragmentBytes : mWorldFragmentMicrocodeBytes;
        // Reflected constant offsets belong to their own compiled program.
        // Resolve the opaque descriptor by name; ordinary draws keep their
        // already cached descriptors and original fragment instructions.
        const auto parameter = [&](rsxProgramConst* ordinary) -> rsxProgramConst*
        {
            if (!key.forceOpaque || !ordinary) return ordinary;
            const char* name = reinterpret_cast<const char*>(mFragmentProgram) + ordinary->name_off;
            return rsxFragmentProgramGetConst(fragmentProgram, name);
        };''')
    body = replace(body, '''            const auto setFragment = [this, &variant](
                                         rsxProgramConst* parameter, const float* value)
            {
                return patchFragmentConstant(mFragmentProgram, parameter, value,
                    variant.microcode, mWorldFragmentMicrocodeBytes);
            };''', '''            if (variant.forceOpaqueTemplate != key.forceOpaque)
            {
                const void* source = key.forceOpaque ? mOpaqueWorldFragmentSource : mWorldFragmentSource;
                std::memcpy(variant.microcode, source, fragmentBytes);
                variant.forceOpaqueTemplate = key.forceOpaque;
            }
            const auto setFragment = [&](rsxProgramConst* ordinary, const float* value)
            {
                return patchFragmentConstant(fragmentProgram, parameter(ordinary), value,
                    variant.microcode, fragmentBytes);
            };''')
    body = body.replace('mFragmentProgram, mAmbientFloor, ambientFloor,',
        'fragmentProgram, parameter(mAmbientFloor), ambientFloor,')
    body = replace(body, '                        mFragmentProgram, mAmbientFloor->index);',
        '                        fragmentProgram, parameter(mAmbientFloor)->index);')
    body = replace(body, 'fragmentConstantMatches(mFragmentProgram, mFogColor, fog.data(),',
        'fragmentConstantMatches(fragmentProgram, parameter(mFogColor), fog.data(),')
    body = body.replace('variant.microcode, mWorldFragmentMicrocodeBytes);', 'variant.microcode, fragmentBytes);')
    body = replace(body, '                mContext, mFragmentProgram, variant.offset, GCM_LOCATION_RSX);',
        '                mContext, fragmentProgram, variant.offset, GCM_LOCATION_RSX);')
    return text[:start]+body+text[end:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shader-result', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve(); assert not out.exists()
    checked = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); h = hashlib.sha256(path.read_bytes()).hexdigest()
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path
    def read(path, expected=None): return json.loads(watch(path, expected).read_bytes())
    base = read(BASE, BASE_SHA)
    audit = read(ROOT/'reports/renderer/wp1367-preview-native-audit-v2.json')
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    shader = read(args.shader_result)
    assert shader['world_control_reproduced'] and shader['interface_preserved'] and not shader['world_shader_changed']
    for path, h in shader['checked_files_sha256'].items(): watch(path, h)
    manifest = read(base['source_manifest'], base['source_manifest_sha256'])
    controls = dict(base['retained_root_controls'])
    for row in manifest['files']:
        if row['relative'].startswith('platform/'):
            controls[str(ROOT/row['relative'])] = dict(path=row['candidate'], sha256=row['candidate_sha256'])
    out.mkdir(parents=True)
    files = []
    for rel, transform in (
        ('platform/ps3/renderer/NativeWorldBackend.hpp', packet),
        ('platform/ps3/osg/OsgRenderLeafBridge.hpp', resolved),
        ('platform/ps3/shader_pack/ShaderPermutationCatalog.hpp', catalog),
        ('platform/ps3/osg/OsgFiniteShaderSink.cpp', finite),
        ('platform/ps3/osg/OsgNativeResourceSink.cpp', resource),
        ('platform/ps3/renderer/WorldFragmentState.hpp', key),
        ('platform/ps3/rsx/RsxNativeWorldBackend.hpp', backend_header),
        ('platform/ps3/rsx/RsxNativeWorldBackend.cpp', backend),
    ):
        logical = str(ROOT/rel)
        original = controls.get(logical, dict(path=logical, sha256=audit['checked_files_sha256'].get(logical)))
        assert original['sha256'], logical
        source = watch(original['path'], original['sha256'])
        control = out/'control'/rel; candidate = out/'candidate'/rel
        control.parent.mkdir(parents=True,exist_ok=True); candidate.parent.mkdir(parents=True,exist_ok=True)
        control.write_bytes(source.read_bytes()); candidate.write_text(transform(control.read_text()))
        files.append(dict(relative=rel, original=str(source), original_sha256=checked[str(source)],
            control=str(control), control_sha256=hashlib.sha256(control.read_bytes()).hexdigest(),
            candidate=str(candidate), candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest()))
    generated = watch(shader['generated_header'], shader['generated_header_sha256'])
    watch(__file__)
    report = dict(work_package='WP-1368', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=files, shader_result=str(args.shader_result.resolve()), shader_result_sha256=checked[str(args.shader_result.resolve())],
        generated_include_directory=str(generated.parent), generated_header=str(generated),
        generated_header_sha256=shader['generated_header_sha256'],
        preparer=str(Path(__file__).resolve()), preparer_sha256=checked[str(Path(__file__).resolve())],
        watched_input_sha256=checked, separate_fragment=True, native_built=False, runtime_tested=False,
        production_baseline_promoted=False)
    (out/'source-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('WP1368_OPAQUE_PREVIEW_PREPARED files=%d world_fragment_unchanged=1' % len(files))


if __name__ == '__main__': main()
