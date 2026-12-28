"""Explain WP1397 preview admission and extract original closed-run images."""
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image
from assess_save_preview_runtime_wp1393 import rows

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'reports/runtime/wp1397-map-retention-0001'
OUTPUT = ROOT/'reports/input/wp1397-map-retention-preview-review-v1.json'


def main():
    assert not OUTPUT.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert expected is None or digest == expected
        checked[str(path)] = digest
        return raw

    def read(path):
        return json.loads(watch(path))

    closure = read(EVIDENCE/'host-closure.json')
    assert closure['owned_processes_stopped'] and closure['guest_logs_read_only_after_exit']
    review = read(ROOT/'reports/input/wp1397-map-retention-review-v1.json')
    assert review['passed'] and review['runtime_state'] == 'closed'
    for path, digest in review['checked_files_sha256'].items():
        watch(path, digest)
    visual = read(ROOT/'reports/input/wp1397-map-retention-visual-v1.json')
    for name in visual['observations']:
        record = read(EVIDENCE/Path(name).with_suffix('.json'))
        watch(EVIDENCE/name, record['image_sha256'])
    lines = watch(EVIDENCE/'TTY.log').decode(errors='replace').splitlines()
    capture_memory = [r for r in rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_MEMORY ')
                      if r['fields']['phase'] == 'capture']
    images = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_IMAGE ')
    transfers = rows(lines, 'OPENMW_PS3_SAVE_PREVIEW_CAPTURE ')
    reclaim = rows(lines, 'OPENMW_PS3_WP1388_SCENE_CLEAR_RECLAIM ')
    assert len(capture_memory) == len(images) == 2 and len(transfers) == len(reclaim) == 1
    admission = []
    for memory, image in zip(capture_memory, images):
        values = memory['fields']
        reserve, extra, free = (int(values[k]) for k in ('reserve', 'additional', 'kernel_free'))
        admitted = int(values['query']) == 0 and free >= reserve + extra
        assert admitted == bool(int(values['admitted']))
        assert admitted == bool(int(image['fields']['captured']))
        admission.append(dict(line=memory['line'], kernel_free=free, reserve=reserve,
            additional=extra, required=reserve+extra, margin=free-reserve-extra,
            admitted=admitted, image_captured=bool(int(image['fields']['captured']))))
    assert admission[0]['admitted'] and not admission[1]['admitted']
    assert reclaim[0]['fields']['readback_released'] == '1'
    assert reclaim[0]['fields']['readback_bytes'] == '1048576'
    assert transfers[0]['fields']['existing_readback'] == transfers[0]['fields']['completed'] == '1'
    assert transfers[0]['line'] < reclaim[0]['line'] < capture_memory[1]['line']
    assert int(admission[1]['additional']) - int(admission[0]['additional']) == 1048576
    first, second = review['saves'][1:]
    assert first['screenshot']['present'] and not second['screenshot']['present']
    raw = watch(first['path'], first['sha256'])
    offset, jpeg = 0, None
    while offset < len(raw):
        assert offset+16 <= len(raw)
        tag, size, _, _ = struct.unpack_from('<4sIII', raw, offset)
        end = offset+16+size
        assert end <= len(raw)
        if tag == b'SAVE':
            cursor = offset+16
            while cursor < end:
                assert cursor+8 <= end
                name, length = struct.unpack_from('<4sI', raw, cursor)
                assert cursor+8+length <= end
                if name == b'SCRN':
                    assert jpeg is None
                    jpeg = raw[cursor+8:cursor+8+length]
                cursor += 8+length
        offset = end
    assert jpeg and hashlib.sha256(jpeg).hexdigest() == first['screenshot']['jpeg_sha256']
    jpeg_path = EVIDENCE/'native-six-pm-save-preview.jpg'
    assert not jpeg_path.exists()
    jpeg_path.write_bytes(jpeg)
    watch(jpeg_path)
    ppm = EVIDENCE/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm'
    png = EVIDENCE/'native-final-interior.png'
    assert not png.exists()
    with Image.open(io.BytesIO(watch(ppm))) as image:
        image.load()
        assert image.size == (1280, 720) and image.mode == 'RGB'
        original_pixels = image.tobytes()
        image.save(png)
    with Image.open(io.BytesIO(watch(png))) as image:
        assert image.tobytes() == original_pixels
    watch(ROOT/'platform/ps3/renderer/SavePreviewMemory.hpp')
    watch(ROOT/'overlays/openmw-0.51.0/wp1392-ps3-save-preview-rsx.patch')
    watch(__file__)
    result = dict(work_package='WP-1397', runtime_state='closed',
        map_retention_passed=True, first_preview_encoded_and_decoded=True,
        second_preview_omitted_before_transfer=True, both_previews_present=False,
        admission=admission, readback_reclaim=reclaim[0], first_transfer=transfers[0],
        original_jpeg=str(jpeg_path), lossless_final_frame_png=str(png),
        frame_pixels_sha256=hashlib.sha256(original_pixels).hexdigest(),
        original_runner_aggregate_flags_are_not_per_save_results=True,
        first_capture_reused_existing_readback=True,
        independent_first_capture_without_preexisting_readback_tested=False,
        hardware_freeze_resolved=False, physical_ps3_evidence=False,
        checked_files_sha256=checked)
    OUTPUT.write_bytes((json.dumps(result, indent=2)+'\n').encode())
    print(json.dumps({k:v for k,v in result.items() if k != 'checked_files_sha256'}, indent=2))


if __name__ == '__main__':
    main()
