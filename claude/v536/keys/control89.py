"""Rebuild the shipped reader of NIF key-frame data (component member 89, nif/data.cpp) from the port's own headers. (WSL)
python3 -B claude/v536/keys/control89.py [--size]"""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'build'))
import component

PORT = Path('/home/kevums/.cache/openmw-ps3/v391-game-recovery/v451-weather-provider/input')   # recorded, proven inputs of 5.35


def headers(folder):
    """The port's headers where they differ from upstream; the private tree is ours."""
    n = 0
    for sub in ('components/nif', 'components/files', 'components/misc'):
        for source in (PORT / sub).rglob('*.hpp'):
            target = folder / source.relative_to(PORT)
            if target.exists() and target.read_bytes() == source.read_bytes():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                target.unlink()
            shutil.copyfile(source, target)
            n += 1
    return n


def control(size=False):
    folder, _ = component.view('data', size)
    print(headers(folder), 'headers of the port laid over')
    return component.control('nif/data.cpp', size)


if __name__ == '__main__':
    control('--size' in sys.argv)
