"""Replace black PS3 splash overrides with bounded, privately owned game artwork.

Use the returned USRDIR tree in new hardware staging; do not alter an already
sealed package. Original game data remains untouched. Requires Pillow.
"""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

SIZE = 256


def stage_wallpapers(data_root, output):
    sources = sorted((data_root / 'Splash').glob('*.tga'))
    if not sources:
        raise ValueError('No original Splash/*.tga images found')
    if output.exists():
        raise ValueError('Choose a new output directory')
    rows = []
    for source in sources:
        with Image.open(source) as original:
            if min(original.size) <= 1:
                raise ValueError(f'Refusing placeholder artwork: {source}')
            # Morrowind intentionally stores square textures displayed at 4:3.
            image = original.convert('RGB').resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        destination = output / 'USRDIR/ps3-lowmem/Splash' / source.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        image.save(destination, format='TGA')
        with Image.open(destination) as check:
            check.load()
            if check.size != (SIZE, SIZE) or check.tobytes() != image.tobytes():
                raise ValueError(f'Wallpaper verification failed: {destination}')
        rows.append(dict(source=str(source.resolve()), source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                         path=destination.relative_to(output).as_posix(),
                         sha256=hashlib.sha256(destination.read_bytes()).hexdigest()))
    result = dict(wallpapers=rows, width=SIZE, height=SIZE,
                  rgba_bytes_each=SIZE * SIZE * 4, aspect_ratio='4:3 unless stretch menu background is enabled')
    (output / 'wallpapers.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data_root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(stage_wallpapers(args.data_root, args.output), indent=2))
