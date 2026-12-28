"""The new WAV reader against FFmpeg (Windows Python; compiles in WSL): every WAV of the emulator's game folder and of the
two mods, and made-up files with chunks in odd places. python -B claude/v536/sound/test.py"""
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
GAME = WORK / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/dev_hdd0/game/OMWP00010/USRDIR'
MODS = [WORK / 'claude/v536/work/stage535', WORK / 'claude/v536/mods/files']


def wsl(path):
    p = str(Path(path).resolve()).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def fnv(data):
    h = 14695981039346656037
    for c in data:
        h = ((h ^ c) * 1099511628211) & 0xffffffffffffffff
    return '%016x' % h


def ffmpeg(path):
    """What the decoder makes of a file: rate, channels, sample format, samples."""
    probe = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)], capture_output=True)
    try:
        stream = json.loads(probe.stdout)['streams'][0]
    except (KeyError, IndexError, ValueError):
        return None
    out = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 's16le', '-c:a', 'pcm_s16le', '-'], capture_output=True)
    return stream['codec_name'], int(stream['sample_rate']), stream['channels'], out.stdout


def made(folder, count):
    r = random.Random(11)
    files = []
    for n in range(count):
        channels = r.choice([1, 2, 2, 1, 3])
        bits = r.choice([16] * 6 + [8, 24])
        block = channels * bits // 8
        rate = r.choice([8000, 11025, 22050, 44100, 48000, 7000])
        frames = r.choice([0, 1, 5, 300, 9000, 40000])
        samples = bytes(r.getrandbits(8) for _ in range(min(frames * block, 3000)))
        samples = (samples * (frames * block // max(1, len(samples)) + 1))[:frames * block]
        fmt = struct.pack('<HHIIHH', r.choice([1] * 9 + [0xfffe]), channels, rate, rate * block, block, bits)
        if r.random() < .3:
            fmt += struct.pack('<H', 0)
        extra = [(r.choice([b'LIST', b'acid', b'fact', b'JUNK', b'smpl', b'cue ']), bytes(r.getrandbits(7) for _ in range(r.choice([0, 1, 4, 24, 33]))))
                 for _ in range(r.randrange(4))]
        body = [(b'fmt ', fmt), (b'data', samples)]
        if r.random() < .05:
            body.reverse()
        if r.random() < .05:
            body.append((b'data', samples[:block * 7]))
        for item in extra:
            body.insert(r.randrange(len(body) + 1), item)
        raw = b''.join(i + struct.pack('<I', len(d)) + d + b'\0' * (len(d) & 1) for i, d in body)
        if r.random() < .1:
            raw = raw[:len(raw) - r.randrange(1, 40)]
        elif r.random() < .1:
            raw += b'\0' * r.randrange(1, 9)
        path = folder / ('m%04d.wav' % n)
        path.write_bytes(b'RIFF' + struct.pack('<I', len(raw) + 4 + r.choice([0, 0, 0, 1])) + b'WAVE' + raw)
        files.append(path)
    return files


def main():
    with tempfile.TemporaryDirectory(dir=HERE.parent / 'tmp') as temp:
        temp = Path(temp)
        files = [p for root in (GAME, *MODS) for p in sorted(root.rglob('*')) if p.suffix.lower() == '.wav']
        extra = made(temp, 500)
        (temp / 'list').write_text('\n'.join(wsl(p) for p in files + extra), newline='\n')
        script = f"""set -e
cd '{wsl(HERE)}'
g++ -std=c++20 -O2 -Wall -Wextra -fsanitize=address,undefined '-DOLD_OR_NEW="PcmWaveEffect.hpp"' -o /tmp/wave536new test.cpp
g++ -std=c++20 -O2 '-DOLD_OR_NEW="{wsl(WORK)}/openmw-ps3/platform/ps3/audio/PcmWaveEffect.hpp"' -o /tmp/wave536old test.cpp
xargs -d '\\n' /tmp/wave536new < '{wsl(temp)}/list' > '{wsl(temp)}/new'
xargs -d '\\n' /tmp/wave536old < '{wsl(temp)}/list' > '{wsl(temp)}/old'
"""
        (temp / 'run.sh').write_text(script, newline='\n')
        subprocess.run(['wsl', '-d', 'Ubuntu-24.04', 'bash', wsl(temp / 'run.sh')], check=True, stderr=subprocess.DEVNULL if '-q' in sys.argv else None)
        new, old = [(temp / n).read_text().splitlines() for n in ('new', 'old')]
        assert len(new) == len(old) == len(files) + len(extra), (len(new), len(old))
        taken = [i for i in range(len(new)) if new[i] != '-' and (new[i] != old[i] or i >= len(files))]
        with ThreadPoolExecutor(8) as pool:
            reference = dict(zip(taken, pool.map(lambda i: ffmpeg((files + extra)[i]), taken)))
        wrong = 0
        for i in range(len(new)):
            assert old[i] in ('-', new[i]), ((files + extra)[i], old[i], new[i])     # nothing 5.35 took is refused or changed
            if i in reference:
                size, rate, channels, hashed = new[i].split()
                name, r, c, pcm = reference[i] or ('nothing', 0, 0, b'')
                if (name, r, c, len(pcm)) != ('pcm_s16le', int(rate), int(channels), int(size)) or fnv(pcm) != hashed:
                    wrong += 1
                    print('DIFFERENT', (files + extra)[i], new[i], name, r, c, len(pcm))
        real = [i for i in reference if i < len(files)]
        print(f'{len(files)} real files: {sum(o != "-" for o in old[:len(files)])} taken before, {sum(n != "-" for n in new[:len(files)])} now; '
              f'{len(real)} new ones compared with FFmpeg; {len(reference) - len(real)} of {len(extra)} made-up files taken and compared; wrong {wrong}')
        assert not wrong and len(real) > 80
        left = [(p.relative_to(GAME).as_posix() if p.is_relative_to(GAME) else p.name) for p, n in zip(files, new) if n == '-']
        print('still through the decoders:', len(left), left[:3])


if __name__ == '__main__':
    main()
