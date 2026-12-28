"""Bound optional thumbnail decoding while retaining the 8 MiB reserve."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1420-map-sun-nativepack-v2/candidate-identity.json'
BASE_SHA = '4419583519c68216865731d9c8724eed4e848ed3a5044e6eb4548aaa6f54febd'
AUDIT = ROOT/'reports/renderer/wp1420-map-sun-link-audit-v1.json'
AUDIT_SHA = 'e366dfc01a6eda6706b86d8babc6d5de1923f08be1b07bc06fe9c3712468552c'
OUT = ROOT/'artifacts/diagnostics/wp1422-save-preview-budget-source-v3'
HEADER = 'platform/ps3/osg/SavePreviewJpeg.hpp'
HELPER = 'platform/ps3/osg/SavePreviewJpegMemory.hpp'
DIALOG = 'apps/openmw/mwgui/savegamedialog.cpp'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def transform(relative, text):
    if relative == HEADER:
        text = replace(text, '#include <jpeglib.h>', '#include <jpeglib.h>\n#include "SavePreviewJpegMemory.hpp"')
        text = replace(text, '    namespace SavePreviewJpegDetail', '''    struct SavePreviewJpegStats
    {
        std::size_t workspaceBytes = 0;
        std::size_t arenaHighWater = 0;
        bool arenaExhausted = false;
    };

    // RGB pixels plus the larger of decoder scratch and later ARGB UI staging.
    // The 32 KiB margin covers JPEG bootstrap, OSG wrappers and heap overhead.
    // Decoder State dies before the texture wrapper/upload phase begins.
    constexpr std::uint32_t SavePreviewDecodeAdmissionBytes = 320 * 1024;

    namespace SavePreviewJpegDetail''')
        text = replace(text, '            jpeg_source_mgr source {};', '            jpeg_source_mgr source {};\n            Memory memory;')
        text = replace(text, '        inline void fail(j_common_ptr decoder)', '''        constexpr auto RgbBytes = Renderer::SavePreviewDisplayWidth * Renderer::SavePreviewDisplayHeight * 3;
        constexpr auto ArgbBytes = Renderer::SavePreviewDisplayWidth * Renderer::SavePreviewDisplayHeight * 4;
        static_assert(RgbBytes + sizeof(State) + 32 * 1024 <= SavePreviewDecodeAdmissionBytes);
        static_assert(RgbBytes + ArgbBytes + 32 * 1024 <= SavePreviewDecodeAdmissionBytes);

        inline void fail(j_common_ptr decoder)''')
        text = replace(text, '        std::span<unsigned char> rgb)', '''        std::span<unsigned char> rgb, SavePreviewJpegStats* stats = nullptr,
        std::size_t arenaLimit = SavePreviewJpegDetail::Memory::ArenaBytes)''')
        text = replace(text, '        using namespace SavePreviewJpegDetail;', '        using namespace SavePreviewJpegDetail;\n        if (stats)\n            *stats = {};')
        text = replace(text, '        decoder->err = jpeg_std_error(&state->error.manager);', '''        const auto finish = [&](bool result)
        {
            jpeg_destroy_decompress(decoder);
            if (stats)
                *stats = { sizeof(State), state->memory.used, state->memory.exhausted };
            return result;
        };
        decoder->err = jpeg_std_error(&state->error.manager);''')
        text = text.replace('            jpeg_destroy_decompress(decoder);\n            return false;', '            return finish(false);')
        text = text.replace('                jpeg_destroy_decompress(decoder);\n                return false;', '                return finish(false);')
        text = replace(text, '        decoder->mem->max_memory_to_use = 512 * 1024;', '        state->memory.install(decoder, arenaLimit);')
        text = replace(text, '        jpeg_destroy_decompress(decoder);\n        return complete;', '        return finish(complete);')
        return text
    assert relative == DIALOG
    text = replace(text, '''        // JPEG pixels, UI staging and decoder scratch are optional. No large
        // image reaches the native UI bridge, even for saves from older builds.
        if (!OpenMWPS3::Renderer::canAllocateSavePreview("decode", 1024U * 1024U))''', '''        // Bounded decoder scratch and UI staging have separate lifetimes.
        if (!OpenMWPS3::Renderer::canAllocateSavePreview("decode",
                OpenMWPS3::OSG::SavePreviewDecodeAdmissionBytes))''')
    text = replace(text, '''        if (!OpenMWPS3::OSG::decodeSavePreviewJpeg(data,
                { preview->data(), preview->getTotalSizeInBytes() }))''', '''        OpenMWPS3::OSG::SavePreviewJpegStats decodeStats;
        const bool decoded = OpenMWPS3::OSG::decodeSavePreviewJpeg(data,
            { preview->data(), preview->getTotalSizeInBytes() }, &decodeStats);
        std::printf("OPENMW_PS3_SAVE_PREVIEW_BUDGET schema=1 workspace=%llu arena_peak=%llu "
                    "arena_exhausted=%u decoded=%u\\n", static_cast<unsigned long long>(decodeStats.workspaceBytes),
            static_cast<unsigned long long>(decodeStats.arenaHighWater), decodeStats.arenaExhausted ? 1U : 0U, decoded ? 1U : 0U);
        if (!decoded)''')
    return text


def main():
    assert digest(BASE) == BASE_SHA and digest(AUDIT) == AUDIT_SHA
    base, audit = (json.loads(p.read_bytes()) for p in (BASE, AUDIT))
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    assert not OUT.exists()
    files = []
    patches = []
    for relative in (HEADER, DIALOG, HELPER):
        target = (ENGINE if relative.startswith('apps/') else ROOT)/relative
        if relative == HELPER:
            original = ROOT/HELPER
            before, after = '', original.read_text()
            oldhash = None
        else:
            group = base['engine_applied_copies'] if relative.startswith('apps/') else base['retained_root_controls']
            row = group[str(target)]
            original = Path(row['path']); oldhash = row['sha256']
            assert digest(original) == oldhash
            before = original.read_text(); after = transform(relative, before)
        result = dict(relative=relative, destination=str(target), original=str(original), original_sha256=oldhash)
        for role, text in (('control', before), ('candidate', after)):
            path = OUT/role/relative; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode()); result[role] = str(path); result[role+'_sha256'] = digest(path)
        files.append(result)
        patches.extend(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
            fromfile='/dev/null' if relative == HELPER else 'a/'+relative, tofile='b/'+relative))
    patch = OUT/'wp1422-ps3-save-preview-budget.patch'
    assert not patch.exists(); patch.write_bytes(''.join(patches).encode())
    preparer = OUT/'used-preparer.py'; preparer.write_bytes(Path(__file__).read_bytes())
    manifest = dict(work_package='WP-1422', baseline=str(BASE), baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT), baseline_audit_sha256=AUDIT_SHA, files=files,
        preparer=str(preparer), preparer_sha256=digest(preparer),
        patch=str(patch), patch_sha256=digest(patch), reserve_bytes=8388608,
        decode_admission_bytes=327680, jpeg_arena_bytes=163840,
        native_compiled=False, runtime_tested=False, physical_ps3_tested=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest, indent=2)+'\n').encode())
    print('WP1422_SOURCE_PREPARED reserve=8388608 decode_admission=327680 arena=163840')


if __name__ == '__main__': main()
