"""Keep the bounded 512x512 loading-screen upload workspace reusable."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'artifacts/diagnostics'
OUT = ART/'wp1444-traversal-source-v10'
assert not OUT.exists()
shutil.copytree(ART/'wp1444-traversal-source-v9', OUT)
name = 'platform/ps3/osg/OsgMyGuiBridge.cpp'
p = OUT/name
s = p.read_text()
old = 'constexpr std::size_t RetainedTextureStagingBytes = 256U * 1024U;'
assert s.count(old) == 1
s = s.replace(old, '''// The installed loading artwork is 512x512. Releasing its 1 MiB
        // upload workspace after each frame fragments the arena and can make
        // an ordinary reload fail despite ample aggregate free memory.
        constexpr std::size_t RetainedTextureStagingBytes = 512U * 512U * sizeof(std::uint32_t);''')
# PSL1GHT printf does not implement %zu; preserve useful diagnostics on hardware.
s = s.replace('"OPENMW_PS3_UI_STAGING_OOM kind=texture width=%u height=%u "\n                "requested_bytes=%zu capacity_bytes=%zu',
    '"OPENMW_PS3_UI_STAGING_OOM kind=texture width=%u height=%u "\n                "requested_bytes=%llu capacity_bytes=%llu')
s = s.replace('plan.width, plan.height, plan.nativeBytes,\n                mStagedPixels.capacity() * sizeof(std::uint32_t)',
    'plan.width, plan.height, static_cast<unsigned long long>(plan.nativeBytes),\n                static_cast<unsigned long long>(mStagedPixels.capacity() * sizeof(std::uint32_t))')
p.write_text(s)
m = OUT/'wp1444-source.json'
names = set(json.loads(m.read_text())) | {name}
m.write_text(json.dumps({n:hashlib.sha256((OUT/n).read_bytes()).hexdigest() for n in sorted(names)},indent=2)+'\n')
