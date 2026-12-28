"""Derive bounded save previews from the audited WP1388 image; never edit ROOT."""
import difflib
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')


def replace(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


CAPTURE = '''    bool RsxRenderDevice::captureSavePreview(std::span<unsigned char> rgb,
        std::uint32_t width, std::uint32_t height)
    {
        if (!Renderer::validSavePreview(rgb, width, height) || !mInitialized
            || !mGameFrameActive || mGameShadowCascadeActive || mContext == nullptr)
            return false;
        const bool hadReadback = mReadbackBuffer != nullptr;
        // The caller already owns the bounded RGB destination. Preserve the
        // existing reserve plus one mapped tile and space for JPEG encoding.
        if (!Renderer::canAllocateSavePreview("capture",
                (hadReadback ? 0U : IoMappingAlignment) + 2U * 1024U * 1024U))
            return false;
        if (!initializeReadback(true))
        {
            if (!hadReadback)
                releaseReadback();
            return false;
        }
        const auto sourceOffset = mStereoActive ? mEyeTargets[0].colorOffset
                                               : mFrameBuffers[mRenderIndex].offset;
        const auto sourcePitch = mStereoActive ? mEyeTargets[0].colorPitch : mColorPitch;
        const auto sourceWidth = mStereoActive ? mEyeTargets[0].width : mWidth;
        const auto sourceHeight = mStereoActive ? mEyeTargets[0].height : mHeight;
        const auto rowsPerTile = mReadbackPitch == 0 ? 0U
            : static_cast<std::uint32_t>(mReadbackBytes / mReadbackPitch);
        bool complete = sourceWidth != 0 && sourceHeight != 0 && rowsPerTile != 0
            && mReadbackPitch / sizeof(std::uint32_t) >= sourceWidth
            && sourcePitch / sizeof(std::uint32_t) >= sourceWidth;
        for (std::uint32_t y = 0; complete && y < sourceHeight;)
        {
            const auto rows = std::min(rowsPerTile, sourceHeight - y);
            transferSurfaceToReadback(sourceOffset, sourcePitch, sourceWidth, rows, y);
            // Do not read, reuse or unmap a tile before the GPU fence completes.
            waitForIdle();
            flushReadbackCache();
            complete = Renderer::copySavePreviewBand(
                { mReadbackBuffer, mReadbackBytes / sizeof(std::uint32_t) },
                mReadbackPitch / sizeof(std::uint32_t), sourceWidth, sourceHeight,
                y, rows, rgb, width, height);
            y += rows;
        }
        if (!hadReadback)
            complete = releaseReadback() && complete;
        std::printf("OPENMW_PS3_SAVE_PREVIEW_CAPTURE schema=1 source=%ux%u output=%ux%u "
            "left_eye=%u completed=%u existing_readback=%u\\n", sourceWidth, sourceHeight,
            width, height, mStereoActive ? 1U : 0U, complete ? 1U : 0U, hadReadback ? 1U : 0U);
        return complete;
    }

'''

CALLBACK = '''#if defined(__PSL1GHT__)
            bool captured = false;
            try
            {
                if (mWidth > 0 && mHeight > 0
                    && mWidth <= static_cast<int>(OpenMWPS3::Renderer::SavePreviewWidth)
                    && mHeight <= static_cast<int>(OpenMWPS3::Renderer::SavePreviewHeight))
                {
                    mImage->allocateImage(mWidth, mHeight, 1, GL_RGB, GL_UNSIGNED_BYTE, 1);
                    captured = OpenMWPS3::Renderer::captureNativeSavePreview(
                        { mImage->data(), mImage->getTotalSizeInBytes() }, mWidth, mHeight);
                }
            }
            catch (const std::bad_alloc&)
            {
                captured = false;
            }
            if (!captured)
                mImage->setImage(0, 0, 0, GL_RGB, GL_RGB, GL_UNSIGNED_BYTE,
                    nullptr, osg::Image::NO_DELETE, 1);
            std::printf("OPENMW_PS3_SAVE_PREVIEW_IMAGE schema=1 width=%d height=%d captured=%u\\n",
                mImage->s(), mImage->t(), captured ? 1U : 0U);
#else
'''

DECODE = '''#if defined(__PSL1GHT__)
        // JPEG pixels, UI staging and decoder scratch are optional. No large
        // image reaches the native UI bridge, even for saves from older builds.
        if (!OpenMWPS3::Renderer::canAllocateSavePreview("decode", 1024U * 1024U))
            return;
        osg::ref_ptr<osg::Image> preview(new osg::Image);
        preview->allocateImage(OpenMWPS3::Renderer::SavePreviewDisplayWidth,
            OpenMWPS3::Renderer::SavePreviewDisplayHeight, 1, GL_RGB, GL_UNSIGNED_BYTE, 1);
        if (!OpenMWPS3::OSG::decodeSavePreviewJpeg(data,
                { preview->data(), preview->getTotalSizeInBytes() }))
        {
            std::printf("OPENMW_PS3_SAVE_PREVIEW_DECODE schema=1 decoded=0 bytes=%llu\\n",
                static_cast<unsigned long long>(data.size()));
            return;
        }
        std::printf("OPENMW_PS3_SAVE_PREVIEW_DECODE schema=1 decoded=1 width=%d height=%d bytes=%llu\\n",
            preview->s(), preview->t(), static_cast<unsigned long long>(data.size()));
        osg::ref_ptr<osg::Texture2D> texture(new osg::Texture2D);
        texture->setImage(preview);
#else
'''


def transform(relative, text):
    if relative.endswith('RsxRenderDevice.hpp'):
        text = replace(text, '#include <cstdint>', '#include <cstdint>\n#include <span>')
        return replace(text, '        bool initializeReadback();',
            '        bool captureSavePreview(std::span<unsigned char> rgb, std::uint32_t width, std::uint32_t height);\n'
            '        bool initializeReadback(bool bounded = false);')
    if relative.endswith('RsxRenderDevice.cpp'):
        text = replace(text, '#include "RsxReadbackTransfer.h"', '#include "RsxReadbackTransfer.h"\n'
            '#include "../renderer/SavePreview.hpp"\n#include "../renderer/SavePreviewMemory.hpp"')
        text = replace(text, '        Renderer::installNativeFrameLifecycle(this);',
            '''        Renderer::installNativeFrameLifecycle(this);
        Renderer::nativeSavePreviewBinding() = { this,
            [](void* owner, std::span<unsigned char> rgb, std::uint32_t width, std::uint32_t height)
            { return static_cast<RsxRenderDevice*>(owner)->captureSavePreview(rgb, width, height); } };''')
        text = replace(text, '    void RsxRenderDevice::shutdown()\n    {',
            '    void RsxRenderDevice::shutdown()\n    {\n'
            '        if (Renderer::nativeSavePreviewBinding().owner == this)\n'
            '            Renderer::nativeSavePreviewBinding() = {};')
        text = replace(text, '    bool RsxRenderDevice::initializeReadback()\n    {',
            CAPTURE+'    bool RsxRenderDevice::initializeReadback(bool bounded)\n    {')
        return replace(text, '        if (mNativeWorldReadbackRequested)\n        {\n            // The owner',
            '        if (bounded || mNativeWorldReadbackRequested)\n        {\n            // The owner')
    if relative.endswith('screenshotmanager.cpp'):
        text = replace(text, '#include "screenshotmanager.hpp"', '#include "screenshotmanager.hpp"\n'
            '#if defined(__PSL1GHT__)\n#include <cstdio>\n#include <new>\n'
            '#include <platform/ps3/renderer/SavePreview.hpp>\n#endif')
        text = replace(text, '            int screenW = ', CALLBACK+'            int screenW = ')
        return replace(text, '            mImage->scaleImage(mWidth, mHeight, 1);',
            '            mImage->scaleImage(mWidth, mHeight, 1);\n#endif')
    if relative.endswith('statemanagerimp.cpp'):
        signature = 'void MWState::StateManager::writeScreenshot(std::vector<char>& imageData) const\n{'
        start = text.index(signature)
        end = text.index('\n}', start) + 2
        body = text[start:end]
        anchor = '    MWBase::Environment::get().getWorld()->screenshot(screenshot.get(), screenshotW, screenshotH);'
        body = replace(body, anchor, anchor+'''
#if defined(__PSL1GHT__)
        if (!screenshot->data() || screenshot->s() != screenshotW || screenshot->t() != screenshotH)
        {
            imageData.clear();
            return;
        }
#endif''')
        body = replace(body, '    osgDB::ReaderWriter* readerwriter = ',
            '#if defined(__PSL1GHT__)\n    try\n    {\n#endif\n    osgDB::ReaderWriter* readerwriter = ')
        body = body[:-2]+'''
#if defined(__PSL1GHT__)
    }
    catch (const std::exception&)
    {
        imageData.clear();
        std::printf("OPENMW_PS3_SAVE_PREVIEW_ENCODE schema=1 result=omitted_exception\\n");
    }
#endif
}'''
        return text[:start]+body+text[end:]
    if relative.endswith('savegamedialog.cpp'):
        text = ('#if defined(__PSL1GHT__)\n#include <platform/ps3/osg/SavePreviewJpeg.hpp>\n'
            '#include <platform/ps3/renderer/SavePreviewMemory.hpp>\n#endif\n'+text)
        text = replace(text, '        Files::IMemStream instream(data.data(), data.size());',
            DECODE+'        Files::IMemStream instream(data.data(), data.size());')
        text = replace(text, '        texture->setImage(result.getImage());',
            '        texture->setImage(result.getImage());\n#endif')
        text = replace(text, '        // Decode screenshot\n',
            '#if defined(__PSL1GHT__)\n        try\n        {\n#endif\n        // Decode screenshot\n')
        return replace(text, '        mScreenshot->setRenderItemTexture(mScreenshotTexture.get());',
            '''        mScreenshot->setRenderItemTexture(mScreenshotTexture.get());
#if defined(__PSL1GHT__)
        }
        catch (const std::exception&)
        {
            mScreenshot->setRenderItemTexture(nullptr);
            mScreenshotTexture.reset();
            std::printf("OPENMW_PS3_SAVE_PREVIEW_DECODE schema=1 decoded=0 reason=exception\\n");
        }
#endif''')
    raise AssertionError(relative)


def main():
    audit_path = ROOT/'reports/renderer/wp1388-scene-clear-native-audit-v1.json'
    audit = json.loads(audit_path.read_bytes())
    assert audit['verification_passed']
    sources = {
        'platform/ps3/rsx/RsxRenderDevice.cpp': ROOT/'artifacts/diagnostics/wp1374-first-frame-source-v1/candidate/platform/ps3/rsx/RsxRenderDevice.cpp',
        'platform/ps3/rsx/RsxRenderDevice.hpp': ROOT/'platform/ps3/rsx/RsxRenderDevice.hpp',
        'apps/openmw/mwrender/screenshotmanager.cpp': SOURCE/'apps/openmw/mwrender/screenshotmanager.cpp',
        'apps/openmw/mwgui/savegamedialog.cpp': SOURCE/'apps/openmw/mwgui/savegamedialog.cpp',
        'apps/openmw/mwstate/statemanagerimp.cpp': ROOT/'artifacts/diagnostics/wp1375-new-game-source-v2/candidate/apps/openmw/mwstate/statemanagerimp.cpp'}
    output = ROOT/'artifacts/diagnostics/wp1391-save-preview-source-v1'
    refresh = '--refresh' in sys.argv
    if output.exists():
        assert refresh, 'Use --refresh only for the unpublished candidate'
        previous = json.loads((output/'source-manifest.json').read_bytes())
        assert not previous['native_compiled'] and not previous['runtime_tested']
        for row in previous['files']:
            for role in ('control','candidate'):
                assert hashlib.sha256(Path(row[role]).read_bytes()).hexdigest() == row[role+'_sha256']
    files, engine_patch, native_patch = [], [], []
    for relative, source in sources.items():
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        assert digest == audit['checked_files_sha256'][str(source)], str(source)
        source_text = data.decode()
        candidate = transform(relative, source_text)
        row = dict(relative=relative,original=str(source),original_sha256=digest)
        for role, value in [('control',source_text),('candidate',candidate)]:
            path = output/role/relative
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(value.encode())
            row[role] = str(path)
            row[role+'_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append(row)
        patch = ''.join(difflib.unified_diff(source_text.splitlines(True),candidate.splitlines(True),
            fromfile='a/'+relative,tofile='b/'+relative))
        (native_patch if relative.startswith('platform/') else engine_patch).append(patch)
    for name, chunks in [('wp1391-ps3-save-preview.patch',engine_patch),
                         ('wp1391-ps3-save-preview-rsx.patch',native_patch)]:
        path = ROOT/'overlays/openmw-0.51.0'/name
        assert refresh or not path.exists()
        path.write_text(''.join(chunks))
    report = dict(work_package='WP-1391',baseline_audit=str(audit_path),
        baseline_audit_sha256=hashlib.sha256(audit_path.read_bytes()).hexdigest(),files=files,
        native_compiled=False,runtime_tested=False,hardware_freeze_resolved=False)
    (output/'source-manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('WP1391_SOURCE_PREPARED files='+str(len(files)))


if __name__ == '__main__':
    main()
