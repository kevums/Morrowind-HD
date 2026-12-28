"""Derive in-place map restoration after both retained consumers reproduce."""
import difflib
import json
from pathlib import Path

from prepare_map_save_memory_wp1395 import ROOT, digest, native_path

OUT = ROOT/'artifacts/diagnostics/wp1396-map-restore-source-v3'
CONTROL = ROOT/'artifacts/diagnostics/wp1396-map-restore-control-v1/control-result.json'


def transform(files):
    window = files['apps/openmw/mwgui/mapwindow.cpp']
    render = files['apps/openmw/mwrender/globalmap.cpp']
    def replace(text, old, new):
        assert text.count(old) == 1, old
        return text.replace(old, new)
    start = window.index('#if defined(__PSL1GHT__)\n    struct Ps3GlobalMapMemoryInfo')
    end = window.index('#endif', start)+len('#endif')
    policy = window[start:end]
    window = window[:start]+window[end:]
    window = replace(window, '''#if defined(__PSL1GHT__)
#include <cstdint>
#include <cstdio>

#include <ppu-lv2.h>
#endif

''', '')
    window = replace(window, '''#if defined(__PSL1GHT__)
            if (!shouldSkipPs3GlobalMapImageRestore(map))
                mGlobalMapRender->read(map);
#else
            mGlobalMapRender->read(map);
#endif''', '''            // A failed restore must abort the load, not silently erase the
            // explored pixels when this game is next saved.
            mGlobalMapRender->read(map);''')
    policy = policy.replace('shouldSkipPs3GlobalMapImageRestore', 'shouldRejectPs3GlobalMapDecode')
    policy = policy.replace('OPENMW_PS3_GLOBAL_MAP_RESTORE_POLICY schema=1',
                            'OPENMW_PS3_GLOBAL_MAP_RESTORE_POLICY schema=2')
    policy = policy.replace('skip_image=%u', 'reject_full_decode=%u')
    render = replace(render, '#include <platform/ps3/osg/OsgGlobalMapImageRevision.hpp>',
        '#include <platform/ps3/osg/OsgGlobalMapImageRevision.hpp>\n'
        '#include <platform/ps3/osg/OsgGlobalMapPng.hpp>\n#include <ppu-lv2.h>')
    render = replace(render, 'namespace\n{\n\n#if defined(__PSL1GHT__)',
                     'namespace\n{\n'+policy+'\n\n#if defined(__PSL1GHT__)')
    old = '''        if (bounds.mMaxX - bounds.mMinX < 0)
            return;
        if (bounds.mMaxY - bounds.mMinY < 0)
            return;

        if (bounds.mMinX > bounds.mMaxX || bounds.mMinY > bounds.mMaxY)
            throw std::runtime_error("invalid map bounds");'''
    render = replace(render, old, '''#if defined(__PSL1GHT__)
        const auto cellsX = std::int64_t(bounds.mMaxX) - bounds.mMinX + 1;
        const auto cellsY = std::int64_t(bounds.mMaxY) - bounds.mMinY + 1;
        if (cellsX <= 0 || cellsY <= 0 || cellsX > std::numeric_limits<int>::max()
            || cellsY > std::numeric_limits<int>::max())
            throw std::runtime_error("invalid map bounds");
#else
'''+old+'\n#endif')
    anchor = '''        Files::IMemStream istream(map.mImageData.data(), map.mImageData.size());'''
    render = replace(render, anchor, '''#if defined(__PSL1GHT__)
        using OpenMWPS3::OSG::GlobalMapPngResult;
        if (bounds.mMinX == mMinX && bounds.mMaxX == mMaxX
            && bounds.mMinY == mMinY && bounds.mMaxY == mMaxY)
        {
            if (!mOverlayImage || !mOverlayTexture)
                throw std::runtime_error("Saved map has no destination overlay");
            OpenMWPS3::OSG::GlobalMapPngStats stats;
            const auto decoded = OpenMWPS3::OSG::restoreGlobalMapPngInPlace(map.mImageData, *mOverlayImage, &stats);
            std::printf("OPENMW_PS3_GLOBAL_MAP_RESTORE schema=2 mode=inplace result=%u "
                "workspace_bytes=%llu arena_peak=%llu complete_decodes=%u interlace_passes=%u "
                "width=%d height=%d compressed_bytes=%llu\\n", static_cast<unsigned>(decoded),
                static_cast<unsigned long long>(stats.workspaceBytes),
                static_cast<unsigned long long>(stats.arenaHighWater), stats.completedDecodes, stats.interlacePasses,
                mOverlayImage->s(), mOverlayImage->t(), static_cast<unsigned long long>(map.mImageData.size()));
            if (decoded == GlobalMapPngResult::Restored)
            {
                mOverlayTexture->setUnRefImageDataAfterApply(false);
                if (mOverlayTexture->getImage() != mOverlayImage.get())
                    mOverlayTexture->setImage(mOverlayImage);
                mOverlayTexture->setTextureSize(mOverlayImage->s(), mOverlayImage->t());
                return;
            }
            if (decoded != GlobalMapPngResult::DifferentSize)
                throw std::runtime_error("Could not restore saved map image");
        }
        // Changed content bounds/resolution retains the existing resampling
        // path. Refuse the load if its full decoded image cannot be admitted;
        // returning successfully here would replace explored pixels with blank.
        if (shouldRejectPs3GlobalMapDecode(map))
            throw std::runtime_error("Not enough memory to restore changed map bounds or resolution");
#endif

'''+anchor)
    render = replace(render, '''            Log(Debug::Error) << "Error: Can't read map overlay: no png readerwriter found";
            return;''', '''#if defined(__PSL1GHT__)
            throw std::runtime_error("Can't read map overlay: no png readerwriter found");
#else
            Log(Debug::Error) << "Error: Can't read map overlay: no png readerwriter found";
            return;
#endif''')
    render = replace(render, '''            Log(Debug::Error) << "Error: Can't read map overlay: " << result.message() << " code " << result.status();
            return;''', '''#if defined(__PSL1GHT__)
            throw std::runtime_error("Can't read map overlay: " + result.message());
#else
            Log(Debug::Error) << "Error: Can't read map overlay: " << result.message() << " code " << result.status();
            return;
#endif''')
    return {'apps/openmw/mwgui/mapwindow.cpp':window, 'apps/openmw/mwrender/globalmap.cpp':render}


def main():
    control = json.loads(CONTROL.read_bytes())
    assert all(control[k] for k in ('all_controls_reproduced', 'inputs_unchanged', 'source_restored'))
    before = {}
    for relative,row in control['retained_source_copies'].items():
        p = native_path(row['path'])
        assert digest(p) == row['sha256']
        before[relative] = p.read_text()
    after = transform(before)
    assert not OUT.exists()
    OUT.mkdir(parents=True)
    rows, patches = [], []
    for relative,text in before.items():
        row = dict(relative=relative)
        for role,data in (('control',text), ('candidate',after[relative])):
            p = OUT/role/relative
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data.encode())
            row[role],row[role+'_sha256'] = str(p),digest(p)
        rows.append(row)
        patches.extend(difflib.unified_diff(text.splitlines(True), after[relative].splitlines(True),
            fromfile='a/'+relative, tofile='b/'+relative))
    helper = ROOT/'platform/ps3/osg/OsgGlobalMapPng.hpp'
    copy = OUT/'candidate/platform/ps3/osg/OsgGlobalMapPng.hpp'
    copy.parent.mkdir(parents=True)
    copy.write_bytes(helper.read_bytes())
    patch = ROOT/'overlays/openmw-0.51.0/wp1396-ps3-map-restore.patch'
    if patch.exists(): assert patch.read_bytes()==''.join(patches).encode()
    else: patch.write_bytes(''.join(patches).encode())
    manifest = dict(work_package='WP-1396', baseline=control['baseline'], baseline_sha256=control['baseline_sha256'],
        control_result=str(CONTROL), control_result_sha256=digest(CONTROL), files=rows,
        helper=str(copy), helper_sha256=digest(copy), root_helper=str(helper),
        patch=str(patch), patch_sha256=digest(patch), preparer=str(Path(__file__).resolve()),
        preparer_sha256=digest(__file__), reserve_bytes=8388608, native_candidate_compiled=False,
        runtime_tested=False, hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(manifest, indent=2)+'\n').encode())
    print('WP1396_RESTORE_SOURCE_PREPARED consumers=2 reserve_bytes=8388608')


if __name__ == '__main__':
    main()
