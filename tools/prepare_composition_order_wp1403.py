"""Move composition's common LOD write before its fragment-program bind."""
import difflib
import json
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest
from prepare_save_preview_lifetime_wp1398 import SOURCE
from prepare_save_preview_wp1391 import replace

BASE = ROOT/'artifacts/diagnostics/wp1402-cell-load-trace-nativepack-v1/candidate-identity.json'
BASE_SHA = '74f7f0aefd4ef57dcefc50ea658c4a776aca1763ba526b999b3790dd192b3936'
AUDIT = ROOT/'reports/renderer/wp1402-cell-load-trace-native-audit-v1.json'
AUDIT_SHA = 'f143e5b99a25076492ac1e79d00231260dc1eb4f01d813a43ee37229e0fbd9b1'
OUT = ROOT/'artifacts/diagnostics/wp1403-composition-order-source-v1'
RELATIVES = ['platform/ps3/rsx/RsxRenderDevice.cpp']
TARGETS = ['platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_runtime.dir/RsxRenderDevice.cpp.obj']


def transform(relative, text):
    assert relative == RELATIVES[0]
    update = '''        const float lod[4] = { 0.0F, 0.0F, 0.0F, 0.0F };
        rsxSetFragmentProgramParameter(mContext, mTexturedFragmentProgram, mTextureLodConstant,
            lod, mTexturedFragmentMicrocodeOffset, GCM_LOCATION_RSX);
'''
    begin = text.index('    void RsxRenderDevice::bindTexture(const RenderTarget&')
    end = text.index('    void RsxRenderDevice::drawTriangle()', begin)
    text = text[:begin] + replace(text[begin:end], update, '') + text[end:]
    anchor = '''    void RsxRenderDevice::bindCompositionPipeline()
    {
        rsxLoadVertexProgram(mContext, mTexturedVertexProgram, mTexturedVertexMicrocode);
'''
    return replace(text, anchor, anchor + '''        // Every composition target has one mip level. Queue its common LOD
        // before binding fragment microcode; texture selection must not rewrite
        // a bound program between the two eye draws.
''' + update)


def main():
    assert digest(BASE) == BASE_SHA and digest(AUDIT) == AUDIT_SHA
    base, audit = [json.loads(p.read_bytes()) for p in (BASE, AUDIT)]
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    assert not OUT.exists()
    relative = RELATIVES[0]
    row = base['retained_root_controls'][str(ROOT/relative)]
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
    patch = ROOT/'overlays/openmw-0.51.0/wp1403-ps3-composition-order-rsx.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+relative, tofile='b/'+relative)).encode())
    report = dict(work_package='WP-1403', baseline=str(BASE), baseline_sha256=BASE_SHA,
        baseline_audit=str(AUDIT), baseline_audit_sha256=AUDIT_SHA, files=[result],
        patches=[dict(path=str(patch), sha256=digest(patch))],
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        runtime_tested=False, hardware_freeze_resolved=False, native_game_compiled=False,
        class_layout_unchanged=True, new_allocations=0, production_waits_added=0)
    (OUT/'source-manifest.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1403_SOURCE_PREPARED units=1')


if __name__ == '__main__': main()
