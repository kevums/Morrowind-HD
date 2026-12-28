"""Inspect GMAP pixels in the closed WP1394 saves without modifying them."""
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1'


def main():
    review_path = ROOT/'reports/input/wp1394-interior-preview-review-v1.json'
    assert hashlib.sha256(review_path.read_bytes()).hexdigest() == '095eed2de995815065ddaa5e9341808dff91ff9aa7df61618f9cf7bd8b78ce4e'
    review = json.loads(review_path.read_bytes())
    assert review['runtime_state'] == 'closed'
    assert not OUT.exists()
    OUT.mkdir(parents=True)
    checked = {str(review_path): hashlib.sha256(review_path.read_bytes()).hexdigest()}
    results = []
    for saved in review['saves']:
        path = Path(saved['path'])
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert digest == saved['sha256']
        checked[str(path)] = digest
        offset, maps = 0, []
        while offset < len(raw):
            assert offset+16 <= len(raw)
            tag, size, _, _ = struct.unpack_from('<4sIII', raw, offset)
            end = offset+16+size
            assert end <= len(raw)
            if tag == b'GMAP':
                cursor, subs = offset+16, []
                while cursor < end:
                    assert cursor+8 <= end
                    name, count = struct.unpack_from('<4sI', raw, cursor)
                    assert cursor+8+count <= end
                    subs.append((name, raw[cursor+8:cursor+8+count]))
                    cursor += 8+count
                maps.append(subs)
            offset = end
        assert len(maps) == 1
        subs = maps[0]
        assert [key for key, _ in subs] == [b'BNDS', b'DATA', b'MRK_']
        png = dict(subs)[b'DATA']
        with Image.open(io.BytesIO(png)) as image:
            image.load()
            assert image.format == 'PNG' and image.mode == 'RGBA' and image.size == (954,864)
            pixels = image.tobytes()
            alpha_nonzero = sum(bool(value) for value in pixels[3::4])
            info = dict(save=str(path), save_sha256=digest, png_bytes=len(png),
                width=image.width, height=image.height, decoded_bytes=len(pixels),
                alpha_nonzero_pixels=alpha_nonzero, all_channels_zero=not any(pixels),
                pixel_sha256=hashlib.sha256(pixels).hexdigest(),
                bounds=struct.unpack('<iiii', dict(subs)[b'BNDS']),
                markers_hex=[value.hex() for name,value in subs if name == b'MRK_'])
            if len(results) == 1:
                (OUT/'interior-map.png').write_bytes(png)
                (OUT/'interior-map-bottom-up.rgba').write_bytes(image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())
            results.append(info)
    assert results[0]['alpha_nonzero_pixels'] > 0 and results[1]['alpha_nonzero_pixels'] > 0
    assert results[2]['alpha_nonzero_pixels'] == 0 and results[2]['all_channels_zero']
    assert len({tuple(row['bounds']) for row in results}) == 1
    assert all(row['markers_hex'] == results[0]['markers_hex'] for row in results)
    for path in OUT.iterdir():
        checked[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
    checked[str(Path(__file__).resolve())] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report = dict(work_package='WP-1395', previous_runtime='WP1394 closed',
        explored_map_pixels_lost_on_low_memory_reload=True, marker_and_bounds_preserved=True,
        source_saves_modified=False, native_fix_tested=False, saves=results, checked_files_sha256=checked)
    output = ROOT/'reports/input/wp1395-map-loss-review-v1.json'
    assert not output.exists()
    output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(results,indent=2))


if __name__ == '__main__':
    main()
