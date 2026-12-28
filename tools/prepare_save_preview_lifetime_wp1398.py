"""Separate capture and encoding admission using the audited WP1396 sources."""
import difflib
import json
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_wp1391 import replace

BASE = ROOT/'artifacts/diagnostics/wp1396-map-restore-nativepack-v1/candidate-identity.json'
BASE_SHA = '0402aa752832f0f97c42c0c5545e45b224d36a30e493a9128f2878d4f9ef335b'
AUDIT = ROOT/'reports/renderer/wp1396-map-restore-native-audit-v1.json'
AUDIT_SHA = '11c94a3d66508b474350ce8544b0636224856b6b07a88a820383661b5cd84489'
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
OUT = ROOT/'artifacts/diagnostics/wp1398-save-preview-lifetime-source-v1'
RELATIVES = ['platform/ps3/rsx/RsxRenderDevice.cpp', 'apps/openmw/mwstate/statemanagerimp.cpp']
TARGETS = ['platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_runtime.dir/RsxRenderDevice.cpp.obj',
           'apps/openmw/CMakeFiles/openmw-lib.dir/mwstate/statemanagerimp.cpp.obj']


def transform(relative, text):
    if relative == RELATIVES[0]:
        return replace(text, '''        // The caller already owns the bounded RGB destination. Preserve the
        // existing reserve plus one mapped tile and space for JPEG encoding.
        if (!Renderer::canAllocateSavePreview("capture",
                (hadReadback ? 0U : IoMappingAlignment) + 2U * 1024U * 1024U))''',
            '''        // The caller already owns the bounded RGB destination. A new tile
        // is released before returning; JPEG encoding checks its own allowance
        // afterward. Each phase preserves the same reserve independently.
        if (!Renderer::canAllocateSavePreview("capture", hadReadback ? 0U : IoMappingAlignment))''')
    assert relative == RELATIVES[1]
    text = replace(text, '#include <ppu-lv2.h>',
        '#include <ppu-lv2.h>\n#include <platform/ps3/renderer/SavePreviewMemory.hpp>')
    return replace(text, '''#if defined(__PSL1GHT__)
    try
    {
#endif
    osgDB::ReaderWriter* readerwriter = osgDB::Registry::instance()->getReaderWriterForExtension("jpg");''',
        '''#if defined(__PSL1GHT__)
    // Native capture has released any tile it allocated. Recheck current free
    // memory for the JPEG image copy, encoder scratch and output buffers.
    if (!OpenMWPS3::Renderer::canAllocateSavePreview("encode", 2U * 1024U * 1024U))
    {
        imageData.clear();
        return;
    }
    try
    {
#endif
    osgDB::ReaderWriter* readerwriter = osgDB::Registry::instance()->getReaderWriterForExtension("jpg");''')


def main():
    assert digest(BASE) == BASE_SHA and digest(AUDIT) == AUDIT_SHA
    base, audit = [json.loads(p.read_bytes()) for p in (BASE, AUDIT)]
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    assert not OUT.exists()
    rows, patches = [], []
    for relative in RELATIVES:
        engine = relative.startswith('apps/')
        row = base['engine_applied_copies' if engine else 'retained_root_controls'][str((SOURCE if engine else ROOT)/relative)]
        original = Path(row['path'])
        assert digest(original) == row['sha256']
        before = original.read_text()
        after = transform(relative, before)
        result = dict(relative=relative, original=str(original), original_sha256=digest(original))
        for role, text in (('control', before), ('candidate', after)):
            path = OUT/role/relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode())
            result[role], result[role+'_sha256'] = str(path), digest(path)
        rows.append(result)
        patch = ROOT/'overlays/openmw-0.51.0'/('wp1398-ps3-save-preview-lifetime'+('' if engine else '-rsx')+'.patch')
        assert not patch.exists()
        patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
            fromfile='a/'+relative, tofile='b/'+relative)).encode())
        patches.append(dict(path=str(patch), sha256=digest(patch)))
    report = dict(work_package='WP-1398', baseline=str(BASE), baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT), baseline_audit_sha256=AUDIT_SHA, files=rows, patches=patches,
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        reserve_bytes=8*1024*1024, new_capture_tile_bytes=1024*1024, encode_allowance_bytes=2*1024*1024,
        reserve_changed=False, readback_retained_for_preview=False, native_game_compiled=False,
        runtime_tested=False, hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1398_SOURCE_PREPARED units=2 reserve_changed=0')


if __name__ == '__main__': main()
