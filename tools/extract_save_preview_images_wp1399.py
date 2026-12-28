"""Extract original JPEGs and losslessly archive the verified closed native frame."""
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'reports/runtime/wp1399-save-preview-roundtrip-0001'


def main():
    output=ROOT/'reports/input/wp1399-save-preview-images-v1.json'
    assert not output.exists()
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); raw=path.read_bytes(); h=hashlib.sha256(raw).hexdigest()
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return raw
    review=json.loads(watch(ROOT/'reports/input/wp1399-save-preview-roundtrip-review-v1.json'))
    closure=json.loads(watch(EVIDENCE/'host-closure.json'))
    assert closure['owned_processes_stopped'] and closure['guest_logs_read_only_after_exit']
    assert review['passed'] and review['runtime_state']=='closed' and review['per_save_preview_review']['passed']
    previews=[]
    for number,pair in enumerate(review['per_save_preview_review']['saves'],1):
        row=next(s for s in review['saves'] if s['path']==pair['save_path'])
        raw=watch(row['path'],row['sha256']); offset=0; jpeg=None
        while offset<len(raw):
            assert offset+16<=len(raw)
            tag,size,_,_=struct.unpack_from('<4sIII',raw,offset); end=offset+16+size
            assert end<=len(raw)
            if tag==b'SAVE':
                cursor=offset+16
                while cursor<end:
                    assert cursor+8<=end
                    name,length=struct.unpack_from('<4sI',raw,cursor)
                    assert cursor+8+length<=end
                    if name==b'SCRN':
                        assert jpeg is None; jpeg=raw[cursor+8:cursor+8+length]
                    cursor+=8+length
            offset=end
        assert jpeg and hashlib.sha256(jpeg).hexdigest()==row['screenshot']['jpeg_sha256']
        with Image.open(io.BytesIO(jpeg)) as image:
            assert image.format=='JPEG' and image.size==(518,266)
            image.load(); assert image.convert('RGB').getextrema()!=((0,0),)*3
        path=EVIDENCE/f'native-save-{number}-preview.jpg'; assert not path.exists(); path.write_bytes(jpeg)
        watch(path,row['screenshot']['jpeg_sha256'])
        previews.append(dict(path=str(path),sha256=hashlib.sha256(jpeg).hexdigest(),
            save=row['path'],description=row['metadata']['description'],original_encoded_bytes=True))
    ppm=EVIDENCE/'openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm'
    data=watch(ppm,review['checked_files_sha256'][str(ppm)])
    with Image.open(io.BytesIO(data)) as image:
        image.load(); assert image.mode=='RGB' and image.size==(1280,720)
        pixels=image.tobytes()
        png=EVIDENCE/'native-final-interior.png'; assert not png.exists(); image.save(png)
    with Image.open(io.BytesIO(watch(png))) as image: assert image.tobytes()==pixels
    watch(__file__)
    report=dict(work_package='WP-1399',passed=True,preview_images=previews,
        native_frame_png=str(png),native_frame_pixels_sha256=hashlib.sha256(pixels).hexdigest(),
        lossless_frame_conversion=True,visual_inspection_required=True,physical_ps3_evidence=False,
        checked_files_sha256=checked)
    output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1399_IMAGES_EXTRACTED original_jpegs=2 lossless_frame=1')


if __name__=='__main__': main()
