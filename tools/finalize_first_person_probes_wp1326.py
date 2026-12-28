#!/usr/bin/env python3
"""Finalize the isolated, identity-checked first-person probes for RPCS3."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from build_additive_fog_candidate_wp1319 import verify
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
SDK = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('native_root', type=Path)
    args = parser.parse_args()
    native = args.native_root.resolve()
    identity = native / 'candidate-identity.json'
    report = json.loads(identity.read_bytes())
    if not report['passed'] or not report['inputs_unchanged'] or report['changed_inputs']:
        raise RuntimeError('Expected a completed native probe build')
    verify(report['expected_source_and_dependency_sha256'])
    subprocess.run([sys.executable, str(ROOT/'tools/verify_restoration_manifest_wp1316.py'),
                    '--manifest', str(ROOT/'reports/renderer/wp1316-restoration-expected-v2.json'),
                    '--output', str(native/'FULL-RESTORATION-RECHECK.json')], check=True)
    finalized = []
    for probe in report['probes']:
        raw = Path(probe['raw'])
        if digest(raw) != probe['raw_sha256']:
            raise RuntimeError('Raw probe changed')
        directory = raw.parent
        stage = directory / 'stage'
        (stage/'USRDIR').mkdir(parents=True, exist_ok=False)
        with (directory/'inline-savres.txt').open('w') as log:
            subprocess.run([sys.executable, str(ROOT/'tools/verify_ps3_inline_savres.py'),
                            '--objdump', str(SDK/'ppu/bin/ppu-objdump'), str(raw)], stdout=log, check=True)
        linked = directory / 'first-person-linked.elf'
        shutil.copyfile(raw, linked)
        subprocess.run([str(SDK/'ppu/bin/ppu-strip'), str(linked)], check=True)
        subprocess.run([str(SDK/'bin/sprxlinker'), str(linked)], check=True)
        with (directory/'imports.json').open('w') as log:
            subprocess.run([sys.executable, str(ROOT/'tools/verify_ps3_linked_elf_import_table.py'), str(linked)], stdout=log, check=True)
        eboot = stage/'USRDIR/EBOOT.BIN'
        subprocess.run([str(SDK/'bin/make_self'), str(linked), str(eboot)], check=True)
        sfo = stage/'PARAM.SFO'
        subprocess.run([sys.executable, '/home/kevums/.local/ps3dev-host-tools-e965e3d8/sfo.py',
                        '--title', 'OpenMW PS3 WP1326 Depth Profile '+str(probe['profile']), '--appid', 'OMWP01326',
                        '-f', str(ROOT/'config/param-first-person-probe-wp1326.xml'), str(sfo)], check=True)
        finalized.append(dict(profile=probe['profile'], raw_sha256=digest(raw),
                              linked=str(linked), linked_sha256=digest(linked),
                              eboot=str(eboot), eboot_sha256=digest(eboot), eboot_bytes=eboot.stat().st_size,
                              sfo=str(sfo), sfo_sha256=digest(sfo)))
        print('WP1326_PROBE_FINALIZED profile='+str(probe['profile']), flush=True)
    verify(report['expected_source_and_dependency_sha256'])
    output = dict(work_package='WP-1326', native_identity_sha256=digest(identity), probes=finalized,
                  protected_originals_verified=39, passed=True, physical_ps3_evidence=False)
    (native/'finalized-identity.json').write_bytes((json.dumps(output, indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
