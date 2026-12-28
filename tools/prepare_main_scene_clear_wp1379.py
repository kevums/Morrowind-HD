#!/usr/bin/env python3
"""Prepare explicit main-stage stereo clears over the exact v2.45 baseline."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1375-new-game-nativepack-v1/candidate-identity.json'
BASE_SHA = 'f873420f05096ac9e20ad9779c95ff6ef4cd823e1c4376974d0570c8dbdac1a1'

OWNED_CLEAR = '''        const bool ownedMainClear = mainClear.has_value() && mDevice.mStereoActive;
        if (ownedMainClear)
        {
            const auto& request = *mainClear;
            const auto logical = mDevice.frameSurface();
            if (!mDevice.mGameFrameActive || mDevice.mGameShadowCascadeActive
                || mDevice.mLocalMapActive || mDevice.mActivePreview
                || mDevice.mFirstPersonPhase != Renderer::FirstPersonPhase::Idle
                || request.camera == nullptr || request.eye >= 2 || request.mask != mask
                || !Renderer::validColorWriteMask(request.colorMask)
                || request.sourceWidth == 0 || request.sourceHeight == 0
                || request.sourceY != 0 || request.sourceHeight != logical.height
                || static_cast<unsigned>(request.sourceWidth) * 2U != logical.width
                || (request.sourceX != 0 && request.sourceX != request.sourceWidth))
            {
                reject();
                return false;
            }
            const auto& target = mDevice.mEyeTargets[request.eye];
            if (target.width == 0 || target.height == 0)
            {
                reject();
                return false;
            }
            const auto frame = mDevice.mFrameLifecycleStats.framesBegun;
            if (mMainSceneClearedEyes != 0 && mMainSceneClearFrame == frame)
            {
                if (mMainSceneClearCamera != request.camera || mMainSceneClearOsgFrame != request.frameNumber)
                {
                    reject();
                    return false;
                }
                if ((mMainSceneClearedEyes & (1U << request.eye)) != 0)
                    return true;
            }
            else
            {
                mMainSceneClearFrame = frame;
                mMainSceneClearCamera = request.camera;
                mMainSceneClearOsgFrame = request.frameNumber;
                mMainSceneClearedEyes = 0;
            }
            mDevice.setSurface(target);
            mDevice.setDrawState(target.width, target.height);
            rsxSetDepthWriteEnable(mDevice.mContext, GCM_TRUE);
            mDevice.mNativeWorld.invalidateDrawSurfaceBinding();
        }

'''


def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists() and digest(BASE) == BASE_SHA
    control = json.loads(args.control.read_bytes())
    assert control['baseline_sha256'] == BASE_SHA
    assert control['all_controls_reproduced_exactly'] and control['source_restored'] and control['inputs_unchanged']
    relative = 'components/stereo/stereomanager.cpp'
    row = control['control_sources'][str(SOURCE/relative)]
    engine = Path(row['path'])
    assert digest(engine) == row['sha256']
    sources = {
        relative: engine,
        'platform/ps3/rsx/LegacyGlRsxCommandSink.cpp': ROOT/'platform/ps3/rsx/LegacyGlRsxCommandSink.cpp',
        'platform/ps3/rsx/LegacyGlRsxCommandSink.hpp': ROOT/'platform/ps3/rsx/LegacyGlRsxCommandSink.hpp',
    }
    base = json.loads(BASE.read_bytes())
    audit = json.loads((ROOT/'reports/renderer/wp1375-new-game-native-audit-v1.json').read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256'] == BASE_SHA
    files = []
    for name, source in sources.items():
        original = source.read_bytes()
        text = original.decode()
        if name.startswith('platform/'):
            assert digest(source) == audit['checked_files_sha256'][str(source)]
        def replace(old, new):
            nonlocal text
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        if name == relative:
            replace('#include <components/settings/values.hpp>', '#include <components/settings/values.hpp>\n\n'
                '#if defined(__PSL1GHT__)\n#include "platform/ps3/osg/OsgMainSceneClear.hpp"\n#endif')
            for eye in (0,1):
                replace(f'            if (ps3StereoEye)\n                ps3StereoEye->set({eye});',
                    f'            if (ps3StereoEye)\n                ps3StereoEye->set({eye});\n'
                    f'            if (!OpenMWPS3::OsgBridge::installMainSceneClear(*nv, {eye}))\n'
                    '            {\n'
                    '                static bool reported = false;\n'
                    f'                if (!reported) std::fprintf(stderr, "OPENMW_PS3_MAIN_SCENE_CLEAR_INSTALL_FAILED eye={eye}\\n");\n'
                    '                reported = true;\n'
                    '            }')
            replace('#include <string>', '#include <string>\n#include <cstdio>')
        elif name.endswith('.hpp'):
            replace('#include "../renderer/LegacyGlRsxBoundary.hpp"',
                '#include "../renderer/LegacyGlRsxBoundary.hpp"\n#include "../renderer/MainSceneClear.hpp"')
            replace('        LegacyGlRsxSinkStats mStats {};', '        LegacyGlRsxSinkStats mStats {};\n'
                '        const void* mMainSceneClearCamera = nullptr;\n'
                '        std::uint32_t mMainSceneClearFrame = 0, mMainSceneClearOsgFrame = 0;\n'
                '        std::uint8_t mMainSceneClearedEyes = 0;')
        else:
            replace('''        if (!mDevice.mInitialized || mDevice.mContext == nullptr || color == nullptr''',
                '''        const auto mainClear = Renderer::consumeMainSceneClear();
        if (!mDevice.mInitialized || mDevice.mContext == nullptr || color == nullptr''')
            replace('''        const std::uint32_t worldDraws
            = mDevice.mNativeWorld.stats().worldDrawsSubmitted;''', OWNED_CLEAR+'''        const std::uint32_t worldDraws
            = mDevice.mNativeWorld.stats().worldDrawsSubmitted;''')
            replace('''        if (mDevice.mGameFrameActive
            && worldDraws > mDevice.mGameFrameWorldDrawBaseline)''',
                '''        if (!ownedMainClear && mDevice.mGameFrameActive
            && (worldDraws > mDevice.mGameFrameWorldDrawBaseline
                || (mMainSceneClearedEyes != 0
                    && mMainSceneClearFrame == mDevice.mFrameLifecycleStats.framesBegun)))''')
            replace('''            rsxMask |= GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A;''',
                '''            rsxMask |= ownedMainClear
                ? Renderer::colorWriteMaskWord(mainClear->colorMask,
                    GCM_CLEAR_R, GCM_CLEAR_G, GCM_CLEAR_B, GCM_CLEAR_A)
                : GCM_CLEAR_R | GCM_CLEAR_G | GCM_CLEAR_B | GCM_CLEAR_A;''')
            replace('''        if (rsxMask != 0)
            rsxClearSurface(mDevice.mContext, rsxMask);
        return true;''', '''        if (rsxMask != 0)
            rsxClearSurface(mDevice.mContext, rsxMask);
        if (ownedMainClear)
            mMainSceneClearedEyes |= static_cast<std::uint8_t>(1U << mainClear->eye);
        return true;''')
        saved = {}
        for role, data in (('control',original), ('candidate',text.encode())):
            path = args.output/role/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            saved[role] = str(path.resolve()); saved[role+'_sha256'] = digest(path)
        files.append(dict(relative=name,**saved))
    helpers = {}
    for name in ('platform/ps3/renderer/MainSceneClear.hpp','platform/ps3/osg/OsgMainSceneClear.hpp'):
        helpers[name] = dict(path=str(ROOT/name),sha256=digest(ROOT/name))
    result = dict(work_package='WP-1379',baseline=str(BASE),baseline_sha256=BASE_SHA,
        control=str(args.control.resolve()),control_sha256=digest(args.control),files=files,helpers=helpers,
        preparer=str(Path(__file__).resolve()),preparer_sha256=digest(__file__),
        selected_baseline_objects=len(base['units']),hardware_freeze_resolved=False,
        runtime_tested=False,hardware_package_promoted=False)
    (args.output/'source-manifest.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1379_MAIN_SCENE_SOURCE_READY changed_files=3 helpers=2')


if __name__ == '__main__': main()
