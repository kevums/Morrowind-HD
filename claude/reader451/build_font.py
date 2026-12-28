"""Build an antialiased print strike and matching layout metrics from OpenMW's book face."""
import shutil
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DATA = HERE / 'stage/USRDIR/userdata/openmw/morrowread/content'
FONTS = HERE.parents[1] / 'openmw-ps3/upstream/openmw/files/data/fonts'
EM = 40


def charset(font):
    """Read the Unicode BMP mappings from the shipped TrueType cmap."""
    buf = font.read_bytes()
    count = struct.unpack_from('>H', buf, 4)[0]
    tables = [struct.unpack_from('>4sIII', buf, 12 + 16*i) for i in range(count)]
    _, _, base, _ = next(t for t in tables if t[0] == b'cmap')
    n = struct.unpack_from('>H', buf, base + 2)[0]
    result = {}
    for i in range(n):
        platform, enc, off = struct.unpack_from('>HHI', buf, base + 4 + i*8)
        p = base + off
        if platform not in (0, 3) or struct.unpack_from('>H', buf, p)[0] != 4:
            continue
        seg = struct.unpack_from('>H', buf, p + 6)[0] // 2
        for j in range(seg):
            end = struct.unpack_from('>H', buf, p + 14 + 2*j)[0]
            start = struct.unpack_from('>H', buf, p + 16 + 2*seg + 2*j)[0]
            delta = struct.unpack_from('>h', buf, p + 16 + 4*seg + 2*j)[0]
            rp = p + 16 + 6*seg + 2*j
            move = struct.unpack_from('>H', buf, rp)[0]
            for cp in range(max(32, start), min(end, 65534) + 1):
                gid = ((cp + delta) & 65535) if move == 0 else struct.unpack_from('>H', buf, rp+move+2*(cp-start))[0]
                if gid:
                    result[cp] = True
    return sorted(result)


def main():
    path = FONTS / 'MysticCards.ttf'
    font = ImageFont.truetype(str(path), EM)
    chars = charset(path)
    records, pixels, widths = [], bytearray(), []
    for ident, cp in enumerate(chars):
        ch = chr(cp)
        x,y,r,d = font.getbbox(ch, anchor='ls')
        w,h = r-x,d-y
        records.append(struct.pack('<bbBBI', x,y,w,h,len(pixels)))
        if w and h:
            glyph = Image.new('L', (w,h))
            ImageDraw.Draw(glyph).text((-x,-y), ch, font=font, anchor='ls', fill=255)
            pixels.extend(glyph.tobytes())
        widths.append(f'[{cp}]={{{ident},{round(font.getlength(ch)*16)}}}')
    art = DATA / 'morrowread/print'
    art.mkdir(parents=True, exist_ok=True)
    (art/'strike.bin').write_bytes(b'MRI1'+struct.pack('<HH',len(chars),EM)+b''.join(records)+pixels)
    shutil.copyfile(FONTS/'MysticCardsFontLicense.txt', art/'Font license.txt')
    metrics = DATA/'scripts/morrowread/printmetrics.lua'
    metrics.write_text('-- Generated from the same strike as the ink renderer. Advance is in 1/16 pixels.\nreturn {\n'
                       + ',\n'.join(','.join(widths[i:i+8]) for i in range(0,len(widths),8))+'\n}\n',encoding='ascii')
    print(f'{len(chars)} printable characters, {len(pixels)} alpha samples')


if __name__ == '__main__':
    main()
