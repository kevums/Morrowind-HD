"""Create a private executable comparison fixture; no owner save is packaged."""
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    base = ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-hardware-v1'
    iso = ROOT/'artifacts/diagnostics/wp1431-exterior-heap-isolated-nativepack-v1'
    out = ROOT/'artifacts/diagnostics/wp1431-exterior-heap-fixture-v1'
    assert not out.exists()
    original = json.loads((base/'result.json').read_bytes())
    boot = json.loads((iso/'boot-isolation.json').read_bytes())
    audit = ROOT/'reports/renderer/wp1431-exterior-heap-link-audit-v1.json'
    isolation = json.loads((ROOT/'reports/renderer/wp1431-exterior-heap-isolation-audit-v1.json').read_bytes())
    assert digest(audit) == boot['native_audit_sha256'] and isolation['passed']
    assert digest(iso/'EBOOT.BIN') == boot['eboot_sha256'] == isolation['eboot_sha256']
    manifest = base/'PAYLOAD-SHA256SUMS'
    assert digest(manifest) == original['payload_manifest_sha256']
    rows = []
    for line in manifest.read_text().splitlines():
        h, name = line.split('  ./', 1)
        src = base/'stage'/name
        assert digest(src) == h
        if name == 'USRDIR/EBOOT.BIN': src = iso/'EBOOT.BIN'
        dst = out/'stage'/name
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.link(src, dst)
        rows.append((digest(dst), name))
    assert len(rows) == 399
    mf = out/'PAYLOAD-SHA256SUMS'
    mf.write_bytes(''.join(h+'  ./'+n+'\n' for h,n in rows).encode())
    identity = dict(original)
    identity.update(work_package='WP-1431-PRIVATE-FIXTURE',
        eboot_sha256=boot['eboot_sha256'], native_identity_sha256=boot['native_identity_sha256'],
        eboot_bytes=(iso/'EBOOT.BIN').stat().st_size, linked_sha256=boot['linked_sha256'],
        native_audit_sha256=boot['native_audit_sha256'], fresh_profile=boot['fresh_profile'],
        payload_manifest_sha256=digest(mf), fixture_only=True, package_created=False,
        delivery_baseline='WP1430', unchanged_delivery_payloads=398,
        host_result_sha256=digest(ROOT/'artifacts/diagnostics/wp1431-exterior-heap-host-v1/result.json'),
        trace_result_sha256=None, checked_inputs_sha256={},
        changes_from_wp1430=['USRDIR/EBOOT.BIN'], hardware_acceptance_pending=True)
    (out/'result.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
    print('WP1431_PRIVATE_FIXTURE_READY files=399 unchanged=398')

if __name__ == '__main__': main()
