"""Member 233 (mwworld/scene.cpp) for v5.37 on 5.36's scene. WSL:   python3 -B claude/v537/scene/build233.py NAME

5.36's object (claude-scene-v536-c) must come out first, byte for byte. Then one change: the sampler behind the SLOW_FRAME and
LATE_PHASES lines of openmw-claude-slowframes.txt finds every frame. It looks at the current phase every 2 ms and took the phase
frame_begin for the start of a frame. On the console that phase passes in well under 2 ms, so 98 of 100 frames went by unseen
and a line summed up dozens of them (5.28 session: 1,450 "frames" for 78,590). Drawing always takes longer than 2 ms, so a frame
now starts at the first other phase after it.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'v536/pose'))
import build233 as base

LAST = base.DIAG / 'claude-scene-v536-c'
OLD = '                    if (now != nullptr && std::strcmp(now, "frame_begin") == 0)\n'
NEW = '''                    // Claude 5.37: frame_begin is over within two looks on the console. Drawing is not: a frame starts
                    // with the first other phase after it.
                    const auto drawing = [](const char* phase) {
                        return phase != nullptr
                            && (std::strcmp(phase, "Rendering") == 0 || std::strcmp(phase, "LuaFinish") == 0);
                    };
                    if (drawing(last) && !drawing(now))
'''


def sampler(text):
    assert text.count(OLD) == 1
    return text.replace(OLD, NEW)


if __name__ == '__main__':
    assert __debug__
    name, = sys.argv[1:]
    old = json.loads((LAST / 'native-build.json').read_bytes())
    sys.argv[2:] = old['changes']
    first = base.edit
    assert first((base.PARENT / 'scene.cpp').read_bytes().decode()) == (LAST / 'scene.cpp').read_bytes().decode()
    base.edit = lambda text: sampler(first(text))
    base.main(name)
    receipt = base.DIAG / name / 'native-build.json'
    data = json.loads(receipt.read_bytes())
    data.update(changes=[*old['changes'], 'v537 sampler'], v537_script_sha256=base.digest(Path(__file__)),
                description=data['description'] + '; the slow frame sampler finds every frame (v5.37)')
    receipt.write_text(json.dumps(data, indent=2) + '\n')
