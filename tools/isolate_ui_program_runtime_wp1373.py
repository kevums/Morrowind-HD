#!/usr/bin/env python3
"""Apply the proven fixed-length boot isolation to the audited UI reuse image."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from prepare_ui_program_reuse_wp1373 import ROOT, digest

BASE_BOOT=ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json'
NATIVE=ROOT/'artifacts/diagnostics/wp1373-ui-program-nativepack-v1'
IDENTITY='d366a7a34448ebd2211ae847e8cad5ceb2173ba1274b6a0bda8858804c9f6002'
LINKED='c73c5345526fc95009e7d41a3918575a40e6b310ed8e34691f275bb4c34205e5'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve(); assert not out.exists()
    audit_path=ROOT/'reports/renderer/wp1373-ui-program-native-audit-v1.json'
    audit=json.loads(audit_path.read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256']==IDENTITY
    assert digest(NATIVE/'candidate-identity.json')==IDENTITY
    linked=NATIVE/'openmw-wp1373-v1-linked.elf'; assert digest(linked)==LINKED
    boot=json.loads(BASE_BOOT.read_bytes())
    before=linked.read_bytes(); after=before; code=executable_ranges(before)
    probes=set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)',before))
    assert len(probes)==boot['compiled_absolute_probe_count']==148
    replacements=[]
    for change in boot['replacements']:
        destination=change['new'].replace('1369','1373')
        old,new=change['old'].encode()+b'\0',destination.encode()+b'\0'
        assert len(old)==len(new) and old!=new and new not in after
        offsets=[m.start() for m in re.finditer(re.escape(old),after)]
        assert len(offsets)==len(change['offsets'])
        assert all(not(offset<b and offset+len(old)>a) for offset in offsets for a,b in code)
        after=after.replace(old,new)
        replacements.append(dict(old=change['old'],new=destination,offsets=offsets))
    assert len(replacements)==152 and len(after)==len(before) and len(code)==5
    assert all(before[a:b]==after[a:b] for a,b in code)
    assert b'/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt\0' in after
    out.mkdir(parents=True)
    (out/'openmw-wp1373-runtime-linked.elf').write_bytes(after)
    boot.update(work_package='WP-1373-RUNTIME-ISOLATION',source_sha256=LINKED,
        linked_sha256=hashlib.sha256(after).hexdigest(),bytes=len(after),replacements=replacements,
        native_identity_sha256=IDENTITY,native_audit_sha256=digest(audit_path),
        fresh_profile='OPENMWPS3-W1373',diagnostic_only=True,hardware_freeze_resolved=False,
        hardware_package_promoted=False,isolation_tool_sha256=digest(__file__),
        unchanged_wait_trace='/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt')
    (out/'boot-isolation.json').write_text(json.dumps(boot,indent=2)+'\n')
    print('WP1373_RUNTIME_ISOLATION_PASS strings=152 code_sections_unchanged=5',flush=True)


if __name__=='__main__': main()
