"""The boat's contact and towing sounds without the text tag and the digital silence behind the last sample.

The port reads a plain WAV file (44-byte header, samples, nothing behind) straight into the sound buffer; anything else
goes through FFmpeg, which on 16-bit files also searches up to 128 KB for hidden MP3 or DTS (30-90 ms in the emulator,
on the script worker). These seven files fell out of the plain form only because of a 40-byte LIST chunk. Five of them
carry 1.1 to 2.1 s of zeros at the end, 1.4 MB of heap once all are loaded. Every sample up to the last nonzero one
stays as it is, with KEEP frames of the silence behind it for the resampler.
"""
import array
import os
from pathlib import Path
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOUND = 'USRDIR/userdata/openmw/watercraft/content/sound/'
KEEP = 512
NAMES = ('towing', *(f'wood-{kind}-{n}' for kind in ('hit', 'scrape') for n in (1, 2, 3)))


def split(data):
    """(format fields, samples) of a RIFF file whose data chunk starts at byte 44."""
    assert data[:4] == b'RIFF' and data[8:16] == b'WAVEfmt ' and data[36:40] == b'data'
    size, = struct.unpack_from('<I', data, 40)
    fields = struct.unpack_from('<IHHIIHH', data, 16)
    assert fields[:2] == (16, 1) and fields[6] == 16 and fields[5] == 2 * fields[2]
    return fields, data[44:44 + size]


def plain(data):
    """What readPcm16WaveHeader (platform/ps3/audio/PcmWaveEffect.hpp) accepts."""
    fields, samples = split(data)
    return struct.unpack_from('<I', data, 4)[0] == len(samples) + 36 and len(data) == len(samples) + 44


def trim(data):
    fields, samples = split(data)
    block = fields[5]
    frames = len(samples) // block
    last = len(samples.rstrip(b'\0')) // block          # the frame that holds the last nonzero byte
    keep = min(frames, last + 1 + KEEP)
    head = b'RIFF' + struct.pack('<I', keep * block + 36) + data[8:40] + struct.pack('<I', keep * block)
    result = head + samples[:keep * block]
    assert plain(result) and split(result)[0] == fields
    assert samples[keep * block:].count(0) == len(samples) - keep * block and split(result)[1] == samples[:keep * block]
    return result


if __name__ == '__main__':
    total = [0, 0]
    for name in NAMES:
        path = SOUND + name + '.wav'
        old = (HERE.parent / 'work/stage535' / path).read_bytes()
        assert not plain(old)
        new = trim(old)
        target = Path(os.environ.get('MODS_OUT') or HERE / 'files') / path
        if 'MODS_OUT' in os.environ:
            target.parent.mkdir(parents=True, exist_ok=True)
        elif not target.exists():
            subprocess.run([sys.executable, '-B', str(HERE / 'make.py'), '--take', path], check=True)
        target.write_bytes(new)
        rate = split(new)[0][3]
        print(f'{name}: {len(old)} -> {len(new)} bytes, {len(split(new)[1]) / rate / split(new)[0][5]:.2f} s')
        total[0] += len(old)
        total[1] += len(new)
    print('together', *total)
