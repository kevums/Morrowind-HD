"""Derive a PS3 map-save peak-memory correction from the linked WP1392 source."""
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/'artifacts/diagnostics/wp1392-save-preview-nativepack-v1/candidate-identity.json'
BASE_SHA = 'f0feb27425e1d3d05ed01bcf1c2ce245e6ad9d0b0c3d93e743d4c18c07e5c5ad'
RELATIVE = 'apps/openmw/mwrender/globalmap.cpp'
OUT = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-source-v1'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def native_path(path):
    return ROOT/path.split('/openmw-ps3/', 1)[1] if path.startswith('/mnt/f/') else Path(path)


def transform(text):
    old = '''#if defined(__PSL1GHT__)
        if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->publishReady();
#endif
        // Use deep copy to avoid any sychronization
#if defined(__PSL1GHT__)
        mWritePng = new WritePng(new osg::Image(*mOverlayImage, osg::CopyOp::DEEP_COPY_ALL), *mOverlayImage);
#else
        mWritePng = new WritePng(new osg::Image(*mOverlayImage, osg::CopyOp::DEEP_COPY_ALL));
#endif
        mWorkQueue->addWorkItem(mWritePng, /*front=*/true);'''
    new = '''#if defined(__PSL1GHT__)
        if (auto* update = dynamic_cast<Ps3GlobalMapUpdate*>(mNativePublicationCallback.get())) update->publishReady();
        // GlobalMap::write runs on the save thread after publishing ready map
        // pixels. Encode there from the authoritative image, so neither a full
        // image clone nor a PNG worker overlaps the optional save screenshot.
        // The existing synchronous write path also sees updates made after
        // this preparation call. No map pixels or image dimensions are dropped.
        std::printf("OPENMW_PS3_MAP_SAVE_STORAGE schema=1 deferred_encode=1 clone_bytes=0 "
            "source_bytes=%u width=%d height=%d\\n", mOverlayImage->getTotalSizeInBytes(),
            mOverlayImage->s(), mOverlayImage->t());
#else
        // Use deep copy to avoid any sychronization
        mWritePng = new WritePng(new osg::Image(*mOverlayImage, osg::CopyOp::DEEP_COPY_ALL));
        mWorkQueue->addWorkItem(mWritePng, /*front=*/true);
#endif'''
    assert text.count(old) == 1
    return text.replace(old, new)


def main():
    assert digest(BASE) == BASE_SHA
    base = json.loads(BASE.read_bytes())
    key = '/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source/'+RELATIVE
    retained = base['engine_applied_copies'][key]
    source = native_path(retained['path'])
    assert digest(source) == retained['sha256']
    before = source.read_text()
    after = transform(before)
    assert not OUT.exists()
    OUT.mkdir(parents=True)
    row = dict(relative=RELATIVE, original=str(source), original_sha256=digest(source))
    for role, text in (('control', before), ('candidate', after)):
        path = OUT/role/RELATIVE
        path.parent.mkdir(parents=True)
        path.write_bytes(text.encode())
        row[role], row[role+'_sha256'] = str(path), digest(path)
    patch = ROOT/'overlays/openmw-0.51.0/wp1395-ps3-map-save-memory.patch'
    assert not patch.exists()
    patch.write_bytes(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
        fromfile='a/'+RELATIVE, tofile='b/'+RELATIVE)).encode())
    report = dict(work_package='WP-1395', baseline=str(BASE), baseline_sha256=BASE_SHA,
        files=[row], patch=str(patch), patch_sha256=digest(patch),
        preparer=str(Path(__file__).resolve()), preparer_sha256=digest(__file__),
        ps3_async_full_image_clone_removed=True, synchronous_existing_png_writer_retained=True,
        reserve_changed=False, image_dimensions_changed=False, native_game_compiled=False,
        runtime_tested=False, low_memory_map_restore_fixed=False, hardware_freeze_resolved=False)
    (OUT/'source-manifest.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print('WP1395_MAP_SAVE_SOURCE_PREPARED units=1 reserve_changed=0')


if __name__ == '__main__':
    main()
