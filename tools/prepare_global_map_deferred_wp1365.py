#!/usr/bin/env python3
"""Prepare deferred explored-map updates over the accepted WP1364 producer."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
BASE = ROOT/'artifacts/diagnostics/wp1364-local-map-nativepack-v3/candidate-identity.json'
BASE_SHA = 'f299a46859c852de82891a935ad82b820486b74a3682e63ce3a1c35aed78957a'


def replace(text, old, new):
    assert text.count(old) == 1, old[:140]
    return text.replace(old, new)


def capture(text):
    text = replace(text, '#include <osg/Camera>', '#include "OsgLocalMapPublicationState.hpp"\n#include <osg/Camera>')
    text = replace(text, ': mTexture(&texture)', ': mTexture(&texture), mPublication(beginLocalMapPublication(texture))')
    text = replace(text, '            if (finished() || drawing()) return;', '''            if (finished() || drawing()) return;
            if (localMapPublicationState(*mTexture) != mPublication.get())
            {
                mPublication->finish(false);
                mFinished.store(true, std::memory_order_release);
                return;
            }''')
    text = replace(text, '{mImage->data(), mImage->getTotalSizeInBytes()}, mComplete);',
        '{mImage->data(), mImage->getTotalSizeInBytes()},\n                    mComplete && localMapPublicationState(*mTexture) == mPublication.get());')
    text = replace(text, '                mFinished.store(true, std::memory_order_release);\n            }\n        }\n\n    private:',
        '''                mPublication->finish(ready);
                mFinished.store(true, std::memory_order_release);
            }
        }

    private:
        ~LocalMapCapture() override
        { if (!finished()) mPublication->finish(false); }''')
    return replace(text, '        osg::ref_ptr<osg::Texture2D> mTexture;',
        '        osg::ref_ptr<osg::Texture2D> mTexture;\n        osg::ref_ptr<LocalMapPublicationState> mPublication;')


def header(text):
    text = replace(text, '    class Camera;', '    class Camera;\n    class NodeCallback;')
    return replace(text, '        osg::ref_ptr<osg::Group> mRoot;', '''        osg::ref_ptr<osg::Group> mRoot;
#if defined(__PSL1GHT__)
        osg::ref_ptr<osg::NodeCallback> mNativePublicationCallback;
#endif''')


CALLBACK = '''#if defined(__PSL1GHT__)
    class Ps3GlobalMapUpdate final : public osg::NodeCallback
    {
    public:
        OpenMWPS3::OSG::GlobalMapDeferred queue;
        Ps3GlobalMapUpdate(osg::Texture2D& texture, osg::Image& image, osg::Image* mask, int cellSize)
            : queue(texture, image, mask, cellSize) {}

        void publishReady()
        {
            const auto result = queue.process();
            if (result.changed() && OpenMWPS3::Renderer::nearbyRenderDiagnostic.enabled.load())
            {
                static unsigned reports = 0;
                if (reports++ < 16)
                    std::printf("OPENMW_PS3_WP1365_GLOBAL_MAP_DEFERRED schema=1 published=%u "
                        "expired=%u stale=%u failed=%u invalid=%u pending=%zu\\n",
                        result.published, result.expired, result.stale, result.failed, result.invalid, queue.pending());
            }
        }
        void operator()(osg::Node* node, osg::NodeVisitor* visitor) override
        {
            // CPU image publication only: no scene graph removal or GPU work.
            publishReady();
            traverse(node, visitor);
        }
    };
#endif

'''


def source(text):
    text = replace(text, '#include <platform/ps3/osg/OsgGlobalMapPublication.hpp>',
        '#include <platform/ps3/osg/OsgGlobalMapDeferred.hpp>\n#include <platform/ps3/osg/OsgGlobalMapImageRevision.hpp>\n#include <osg/NodeCallback>')
    text = replace(text, '        void doWork() override { mImageData = writePng(*mOverlayImage); }', '''#if defined(__PSL1GHT__)
        OpenMWPS3::OSG::GlobalMapImageRevision mSourceRevision;
        WritePng(osg::ref_ptr<const osg::Image> overlayImage, const osg::Image& source)
            : WritePng(std::move(overlayImage))
        { mSourceRevision = OpenMWPS3::OSG::GlobalMapImageRevision(&source); }
#endif
        void doWork() override { mImageData = writePng(*mOverlayImage); }''')
    text = replace(text, '    // Create a screen-aligned quad', CALLBACK+'    // Create a screen-aligned quad')
    remove = '''#if defined(__PSL1GHT__)
        if (mNativePublicationCallback)
        {
            mRoot->removeUpdateCallback(mNativePublicationCallback);
            mNativePublicationCallback = nullptr;
        }
#endif
'''
    for name in ('~GlobalMap()', 'render()'):
        prefix = '    '+('GlobalMap::' if name.startswith('~') else 'void GlobalMap::')+name+'\n    {\n'
        text = replace(text, prefix, prefix+remove)
    old = '''        const auto publication = OpenMWPS3::OSG::publishGlobalMapImage(
            *mOverlayTexture, *mOverlayImage, x, y, width, height, texture,
            mAlphaTexture ? mAlphaTexture->getImage() : nullptr, clear,
            srcLeft, srcTop, srcRight, srcBottom);'''
    new = '''        mOverlayTexture->setUnRefImageDataAfterApply(false);
        if (mOverlayTexture->getImage() != mOverlayImage.get()) mOverlayTexture->setImage(mOverlayImage);
        mOverlayTexture->setTextureSize(mOverlayImage->s(), mOverlayImage->t());
        auto* mask = mAlphaTexture ? mAlphaTexture->getImage() : nullptr;
        auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get());
        if (!update || !update->queue.matches(*mOverlayTexture, *mOverlayImage, mask, Settings::map().mGlobalMapCellSize))
        {
            if (mNativePublicationCallback) mRoot->removeUpdateCallback(mNativePublicationCallback);
            update = new Ps3GlobalMapUpdate(*mOverlayTexture, *mOverlayImage, mask, Settings::map().mGlobalMapCellSize);
            mNativePublicationCallback = update;
            mRoot->addUpdateCallback(mNativePublicationCallback);
        }
        const auto publication = update->queue.request(x, y, width, height, texture, clear,
            srcLeft, srcTop, srcRight, srcBottom);'''
    text = replace(text, old, new)
    text = replace(text, '''        // An image-less local map has no pixels to publish yet. The legacy
        // fallback destroys the valid global overlay's image and dimensions.
        // Native local-map production must publish a completed CPU image.''',
        '''        // The scene update retries pending native cells, including while
        // the map window is hidden. The legacy image-discarding RTT stays off.''')
    old = '    void GlobalMap::read(ESM::GlobalMap& map)\n    {\n        ensureLoaded();'
    text = replace(text, old, old+'''
#if defined(__PSL1GHT__)
        if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->queue.cancel();
#endif''')
    old = '    void GlobalMap::write(ESM::GlobalMap& map)\n    {\n        ensureLoaded();'
    text = replace(text, old, old+'''
#if defined(__PSL1GHT__)
        if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->publishReady();
#endif''')
    text = replace(text, '''            mWritePng->waitTillDone();
            map.mImageData = std::move(mWritePng->mImageData);''', '''            mWritePng->waitTillDone();
#if defined(__PSL1GHT__)
            if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->publishReady();
            if (!mWritePng->mSourceRevision.matches(mOverlayImage))
                map.mImageData = writePng(*mOverlayImage);
            else
#endif
                map.mImageData = std::move(mWritePng->mImageData);''')
    old = '        mWritePng = new WritePng(new osg::Image(*mOverlayImage, osg::CopyOp::DEEP_COPY_ALL));'
    text = replace(text, old, '''#if defined(__PSL1GHT__)
        mWritePng = new WritePng(new osg::Image(*mOverlayImage, osg::CopyOp::DEEP_COPY_ALL), *mOverlayImage);
#else
'''+old+'\n#endif')
    old = '        // Use deep copy to avoid any sychronization'
    return replace(text, old, '''#if defined(__PSL1GHT__)
        if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->publishReady();
#endif
'''+old)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root',type=Path,required=True)
    args=parser.parse_args()
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(BASE)==BASE_SHA
    base=json.loads(BASE.read_bytes())
    global_source=base['engine_applied_copies'][str(ENGINE/'apps/openmw/mwrender/globalmap.cpp')]
    assert sha(Path(global_source['path']))==global_source['sha256']
    out=args.output_root.resolve();assert not out.exists();out.mkdir(parents=True)
    files=[]
    for relative,original,transform in (
        ('platform/ps3/osg/OsgLocalMapCapture.hpp',ROOT/'platform/ps3/osg/OsgLocalMapCapture.hpp',capture),
        ('apps/openmw/mwrender/globalmap.hpp',ENGINE/'apps/openmw/mwrender/globalmap.hpp',header),
        ('apps/openmw/mwrender/globalmap.cpp',Path(global_source['path']),source)):
        control=out/'control'/relative;candidate=out/'candidate'/relative
        for p in (control,candidate):p.parent.mkdir(parents=True,exist_ok=True)
        control.write_bytes(original.read_bytes());candidate.write_text(transform(control.read_text()),encoding='utf8')
        files.append(dict(relative=relative,original=str(original),original_sha256=sha(original),
            control=str(control),control_sha256=sha(control),candidate=str(candidate),candidate_sha256=sha(candidate)))
    helpers={}
    for name in ('OsgLocalMapPublicationState.hpp','OsgGlobalMapDeferred.hpp','OsgGlobalMapImageRevision.hpp'):
        p=ROOT/'platform/ps3/osg'/name;dest=out/'candidate/platform/ps3/osg'/name
        dest.write_bytes(p.read_bytes());helpers[str(p)]=dict(candidate=str(dest),sha256=sha(p))
    (out/'source-manifest.json').write_text(json.dumps(dict(work_package='WP-1365',baseline=str(BASE),baseline_sha256=BASE_SHA,
        files=files,helpers=helpers,native_built=False,runtime_tested=False,production_baseline_promoted=False),indent=2)+'\n')
    print('WP1365_SOURCE_PREPARED files=3')


if __name__=='__main__':main()
