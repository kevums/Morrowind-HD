import sys, os, hashlib
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
def count(path, names):
    data = open(path, 'rb').read()
    return hashlib.sha256(data).hexdigest()[:12], len(data), {n: data.count(n.encode()) for n in names}
SCENE = ['glass-parts-off', 'untextured-retry-off', 'untextured-parts-on', 'swing-store-off', 'cell-ticks-all', 'split_every=',
         'r1-trace', 'learn-trace', 'unseen-objects-off', 'player-flat-on', 'OPENMW_SWEEP_STALL', 'LATE_PHASES', 'ordinary-census']
BACK = ['left-ticks-all', 'tb_every=', 'OPENMW_PS3_CLAUDE_TIMEBASE', 'frame-cost-probes', 'bridge535-original', 'actor-part-cull-off',
        'actor_tested_x10', 'retained-part-cull-off', 'SSMP_VP_PRELOAD', 'unmatched-dump']
DEV = ['unsigned fix = 3;', 'hud-check', 'no-hud-fix', 'hud_fix', 'adaptive-single-step', 'reduced-zcull', 'adaptive-frame-time', 'Adaptive810']
SINK = ['sink-ticks-all', 'timed=', 'pack-timing-baseline', 'ground-overlap-off']
for label, rel, names in (
    ('535 scene', r'splitscreen-stall-scene-528-a\scene.cpp', SCENE),
    ('527 scene', r'claude-untextured-scene-v527-i\scene.cpp', SCENE),
    ('535 backend', r'splitscreen-backend-526-bridge535a\backend.cpp', BACK),
    ('535 device', r'splitscreen-device-526-shift1\device.cpp', DEV),
    ('535 sink', r'splitscreen-sink-526-pack-a\OsgNativeResourceSink.cpp', SINK),
    ('527 sink', r'claude-timer-sample-sink-v526-a\OsgNativeResourceSink.cpp', SINK),
):
    p = os.path.join(DIAG, rel)
    if not os.path.exists(p):
        print(label, 'MISSING', rel, sorted(os.listdir(os.path.dirname(p)))[:12]); continue
    print(label, rel, *count(p, names))
for label, p, names in (
    ('527 backend frozen', r'H:\OpenMW PS3\claude\v526\backend\backend-frozen.cpp', BACK),
    ('527 device new.cpp', r'H:\OpenMW PS3\claude\v520\device\new.cpp', DEV),
):
    print(label, p, *count(p, names))
