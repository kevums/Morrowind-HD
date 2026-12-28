#!/usr/bin/env python3
"""Prepare bounded CPU-side clear diagnostics on the exact v2.45 renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'artifacts/diagnostics/wp1375-new-game-nativepack-v1/candidate-identity.json'
BASE_SHA='f873420f05096ac9e20ad9779c95ff6ef4cd823e1c4376974d0570c8dbdac1a1'
HEADER='platform/ps3/rsx/StereoClearTrace.hpp'
SINK='platform/ps3/rsx/LegacyGlRsxCommandSink.cpp'
DEVICE='platform/ps3/rsx/RsxRenderDevice.cpp'
BACKEND='platform/ps3/rsx/RsxNativeWorldBackend.cpp'
INCLUDE='#include "StereoClearTrace.hpp"\n'
CAPTURE='''        // WP1378 observes submitted state; the original clear decision follows unchanged.
        {
            Diagnostic::StereoClearTrace::Sample sample;
            sample.frame=mDevice.mFrameLifecycleStats.framesBegun;
            sample.worldDraws=worldDraws;
            sample.baseline=mDevice.mGameFrameWorldDrawBaseline;
            sample.flags=(mDevice.mGameFrameActive ? 1U : 0U)
                | (mDevice.mStereoActive ? 2U : 0U)
                | (mDevice.mGameShadowCascadeActive ? 4U : 0U)
                | (mDevice.mLocalMapActive ? 8U : 0U)
                | (mDevice.mActivePreview ? 16U : 0U)
                | (mStats.scissorEnabled ? 32U : 0U);
            sample.phase=static_cast<unsigned>(mDevice.mFirstPersonPhase);
            sample.displayWidth=mDevice.mWidth; sample.displayHeight=mDevice.mHeight;
            sample.glMask=mask; sample.color=(mask & GL_COLOR_BUFFER_BIT) ? packColor(color) : mStats.clearColor;
            sample.depthStencil=packDepthStencil(depth,stencil);
            sample.suppressed=mDevice.mGameFrameActive
                && worldDraws>mDevice.mGameFrameWorldDrawBaseline;
            sample.leftColor=mDevice.mEyeTargets[0].colorOffset;
            sample.rightColor=mDevice.mEyeTargets[1].colorOffset;
            sample.legacyViewport={mStats.viewportX,mStats.viewportY,
                mStats.viewportWidth,mStats.viewportHeight};
            sample.legacyScissor={mStats.scissorX,mStats.scissorY,
                mStats.scissorWidth,mStats.scissorHeight};
            Diagnostic::StereoClearTrace::capture(mDevice.mContext,sample);
        }
'''


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def candidate(text,relative):
    includes=list(re.finditer(r'^#include[^\n]*\n',text,re.M))
    assert includes
    pos=includes[-1].end()
    changed=text[:pos]+INCLUDE+text[pos:]
    if relative==SINK:
        anchor='            = mDevice.mNativeWorld.stats().worldDrawsSubmitted;\n'
        assert changed.count(anchor)==1
        changed=changed.replace(anchor,anchor+CAPTURE)
    assert changed.replace(INCLUDE,'').replace(CAPTURE,'')==text
    for name in ('rsxSetSurface','rsxSetViewport','rsxSetScissor','rsxClearSurface'):
        assert changed.count(name+'(')==text.count(name+'(')
    return changed


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve()
    assert not out.exists() and digest(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes());assert len(base['units'])==41
    audit_path=ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json'
    audit=json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256']==BASE_SHA
    rows=[]
    for rel in (SINK,DEVICE,BACKEND):
        record=base['retained_root_controls'].get(str(ROOT/rel))
        source=Path(record['path']) if record else ROOT/rel
        expected=record['sha256'] if record else audit['checked_files_sha256'][str(source)]
        assert digest(source)==expected
        before=source.read_bytes();after=candidate(before.decode(),rel).encode()
        paths={}
        for role,data in (('control',before),('candidate',after)):
            p=out/role/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            paths[role]=str(p);paths[role+'_sha256']=digest(p)
        rows.append(dict(relative=rel,**paths))
    original_header=ROOT/'tests/renderer/fixtures/wp1378-stereo-clear-trace.hpp'
    p=out/'candidate'/HEADER;p.write_bytes(original_header.read_bytes())
    manifest=dict(work_package='WP-1378',baseline=str(BASE),baseline_sha256=BASE_SHA,
        native_audit=str(audit_path),native_audit_sha256=digest(audit_path),files=rows,
        new_header=dict(relative=HEADER,candidate=str(p),candidate_sha256=digest(p)),
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        template=str(original_header),template_sha256=digest(original_header),
        original_source_reconstructs=True,rsx_call_sites_preserved=True,
        maximum_records=48,maximum_file_opens=33,no_file_until_world_draws=True,
        diagnostic_only=True,compiled=False,runtime_tested=False,
        physical_ps3_evidence=False,hardware_freeze_resolved=False,
        production_baseline_promoted=False)
    (out/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    print('WP1378_SOURCE_READY instrumented_units=3 records_max=48 renderer_behavior_preserved=1')


if __name__=='__main__': main()
