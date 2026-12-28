"""Record the delivered build-checked hardware candidate and pending acceptance."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    audit_path=ROOT/'reports/input/wp1432-hardware-package.json'
    audit=json.loads(audit_path.read_bytes())
    assert audit['raw_package_verified'] and audit['finalized_header_verified']
    assert not audit['runtime_tested'] and audit['owner_requested_hardware_before_emulator']
    package=ROOT/'artifacts/updates/wp1432-v2.62-exterior-heap'
    final=package/'openmw-ps3-wp1432-v2.62-exterior-heap-update.gnpdrm.pkg'
    assert digest(final)==audit['final_package_sha256']
    readme=package/'HARDWARE-TEST.txt'
    assert not readme.exists()
    readme.write_bytes(('WP1432 v2.62 - exterior streaming hardware test\n\n'
        'Install the .gnpdrm.pkg over the existing OMWP00010 installation.\n'
        'The package contains no saves or replacement ESM/BSA game archives.\n'
        'Use 720p 2D for this exterior-loading test. Load your save, enter an\n'
        'unlocked building, leave, and check buildings/trees return. Repeat,\n'
        'then walk onward to check new scenery continues loading.\n\n'
        'If it fails, collect before restarting:\n'
        '/dev_hdd0/tmp/openmw_ps3_w1432_exterior_transition.txt\n'
        '/dev_hdd0/tmp/openmw_ps3_w1402_cell_load_trace.txt\n'
        'openmw-wp1159.log from the same run\n\n'
        'Native build/import/isolation and package checks passed. Host reserve\n'
        'tests passed under ASan/UBSan. This WP1432 executable has not been\n'
        'runtime tested: the owner requested hardware testing before another\n'
        'emulator door test. WP1431 failed its emulator exit test and was not\n'
        'packaged. New Game fixes from WP1429 are retained; no new 3D or FPS\n'
        'acceptance is claimed.\n\nSHA256 '+audit['final_package_sha256']+'\n').encode())
    roots=['tools','scripts','config','overlays','tests','docs','platform']
    files=[p for name in roots for p in (ROOT/name).rglob('*')
        if p.is_file() and ('wp1431' in p.name or 'wp1432' in p.name)
        and '__pycache__' not in p.parts]
    files += [ROOT/'platform/ps3/world/ExteriorHeapReserve.hpp',ROOT/'platform/ps3/world/ExteriorHeapSegments.hpp']
    result=dict(work_package='WP-1432-DELIVERY',version='02.62',
        final_package=str(final),final_package_sha256=digest(final),final_package_bytes=final.stat().st_size,
        package_audit_sha256=digest(audit_path),readme_sha256=digest(readme),
        owner_requested_hardware_before_emulator=True,runtime_tested=False,physical_ps3_tested=False,
        rejected_wp1431_runtime='reports/runtime/wp1431-exterior-heap-0001',
        baseline_reproduction='reports/runtime/wp1431-transition-reproduction-0001',
        current_source_tool_hashes={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))})
    out=ROOT/'reports/input/wp1432-delivery-closure-v1.json'; assert not out.exists()
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ['final_package','final_package_bytes','final_package_sha256','runtime_tested']}))

if __name__=='__main__': main()
