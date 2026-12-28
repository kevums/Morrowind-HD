"""Measure native upload churn and the fog values actually reaching each draw route."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'
OUT = ART / 'wp1444-traversal-source-v15'


def main():
    assert not OUT.exists()
    shutil.copytree(ART / 'wp1444-traversal-source-v14', OUT)
    name = 'platform/ps3/osg/OsgNativeResourceSink.cpp'
    path = OUT / name
    source = path.read_text().replace('#include <cmath>', '#include <cmath>\n#include <chrono>')
    marker = '        ++mStats.drawsVisited;'
    assert source.count(marker) == 1
    source = source.replace(marker, marker + r'''
#if defined(__PSL1GHT__)
        // Sample each material route, with a bounded clock query rate. These
        // counters distinguish scene residency from resources actually uploaded
        // and submitted; a full streaming queue alone cannot establish drawing.
        static auto censusNow = std::chrono::steady_clock::now();
        static std::array<std::chrono::steady_clock::time_point, 5> censusNext{};
        if ((mStats.drawsVisited & 255U) == 1U)
            censusNow = std::chrono::steady_clock::now();
        const std::size_t censusRoute = draw.simpleWater ? 4U
            : static_cast<std::size_t>(draw.environmentRoute);
        if (censusRoute < censusNext.size() && censusNow >= censusNext[censusRoute])
        {
            censusNext[censusRoute] = censusNow + std::chrono::seconds(10);
            std::printf("OPENMW_PS3_WP1444_RENDER_CACHE route=%u visited=%u submitted=%u skipped=%u "
                "geometry=%u geometry_uploads=%u geometry_evictions=%u geometry_bytes=%llu "
                "textures=%u texture_uploads=%u texture_evictions=%u texture_bytes=%llu "
                "resource_status=%u backend_reject=%u fog_start=%.3f fog_scale=%.9g "
                "fog_rgb=%.6f,%.6f,%.6f\n",
                unsigned(censusRoute), mStats.drawsVisited, mStats.drawsSubmitted, mStats.drawsSkipped,
                mStats.geometryResidents, mStats.geometryUploads, mStats.geometryCapacityEvictions,
                static_cast<unsigned long long>(mStats.residentGeometryBytes),
                mStats.textureResidents, mStats.textureUploads, mStats.textureCapacityEvictions,
                static_cast<unsigned long long>(mStats.residentTextureBytes),
                unsigned(mLastResourceStatus), unsigned(mBackend.lastRejectReason()),
                double(draw.frameState.fogStart), double(draw.frameState.fogScale),
                double(draw.frameState.fogColor[0]), double(draw.frameState.fogColor[1]),
                double(draw.frameState.fogColor[2]));
        }
#endif''')
    path.write_text(source)
    manifest = OUT / 'wp1444-source.json'
    names = set(json.loads(manifest.read_text())) | {name}
    manifest.write_text(json.dumps({n: hashlib.sha256((OUT/n).read_bytes()).hexdigest()
                                   for n in sorted(names)}, indent=2) + '\n')


if __name__ == '__main__':
    main()
