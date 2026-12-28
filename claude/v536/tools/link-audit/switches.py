import re, os
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
def elfset(link):
    data = open(os.path.join(DIAG, link, 'game.elf'), 'rb').read()
    return {m.group(1).decode() for m in re.finditer(rb'USRDIR/config/([A-Za-z0-9_.\-]+)', data)}
a = elfset('psreal-balmora-delivery-v513-split520-tide535a')
b = elfset('psreal-balmora-delivery-v513-r527b')
print('ELF config path strings: 5.35', len(a), '5.27', len(b))
print('only in 5.35:', sorted(a - b))
print('only in 5.27:', sorted(b - a))
pat = re.compile(r'claudeConfigFile\(\s*"([^"]+)"\s*\)')
def srcset(p):
    t = open(p, 'r', encoding='utf-8', errors='replace').read()
    return set(pat.findall(t)) | set(re.findall(r'USRDIR/config/([A-Za-z0-9_.\-]+)', t))
pairs = (
 ('backend', DIAG + r'\splitscreen-backend-526-bridge535a\backend.cpp', r'H:\OpenMW PS3\claude\v526\backend\backend-frozen.cpp'),
 ('device', DIAG + r'\splitscreen-device-526-shift1\device.cpp', r'H:\OpenMW PS3\claude\v520\device\new.cpp'),
 ('sink', DIAG + r'\splitscreen-sink-526-pack-a\OsgNativeResourceSink.cpp', DIAG + r'\claude-timer-sample-sink-v526-a\OsgNativeResourceSink.cpp'),
 ('scene', DIAG + r'\splitscreen-stall-scene-528-a\scene.cpp', DIAG + r'\claude-untextured-scene-v527-i\scene.cpp'),
)
for label, x, y in pairs:
    sx, sy = srcset(x), srcset(y)
    print(label, 'added:', sorted(sx - sy), 'removed:', sorted(sy - sx))
for p in (r'H:\OpenMW PS3\openmw-ps3\platform\ps3\splitscreen\video\Adaptive810.hpp', r'H:\OpenMW PS3\openmw-ps3\platform\ps3\rsx\SpatialBudget.hpp',
          r'H:\OpenMW PS3\openmw-ps3\platform\ps3\rsx\SpatialResolve.hpp', DIAG + r'\splitscreen-ui-bridge-535-a\OsgMyGuiBridge.cpp',
          DIAG + r'\splitscreen-range-526-a\renderingmanager.cpp', DIAG + r'\splitscreen-animation-strand534-a\animation.cpp'):
    print(os.path.basename(p), sorted(srcset(p)) if os.path.exists(p) else 'MISSING')
