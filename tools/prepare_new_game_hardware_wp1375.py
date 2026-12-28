#!/usr/bin/env python3
"""Isolate New Game diagnostics and retain the delivered v2.44 payload/configuration."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from control_new_game_units_wp1375 import ROOT, digest
from stage_physical_video_handoff_wp939 import manifest_for

BASE = ROOT/'artifacts/diagnostics/wp1374-first-frame-hardware-v1'
BASE_MANIFEST = 'f8f22c828ea175b5675f59087618e721123df42f02003398cf9ff939a6176e2c'
OLD_BOOT = ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json'


def write_json(path, value):
    path.write_bytes((json.dumps(value,indent=2)+'\n').encode())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('isolate','stage'))
    parser.add_argument('--native-root',type=Path,required=True)
    parser.add_argument('--native-audit',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--isolated-native',type=Path)
    parser.add_argument('--host-tools',type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    native=args.native_root.resolve(strict=True)
    assert not out.exists() and digest(BASE/'PAYLOAD-SHA256SUMS')==BASE_MANIFEST
    audit=json.loads(args.native_audit.read_bytes())
    identity=json.loads((native/'candidate-identity.json').read_bytes())
    assert audit['work_package']==identity['work_package']=='WP-1375'
    assert audit['verification_passed'] and audit['diagnostic_only']
    assert audit['native_identity_sha256']==digest(native/'candidate-identity.json')
    assert identity['link_passed'] and identity['source_restored'] and identity['inputs_unchanged']
    assert len(identity['units'])==41 and identity['rebuilt_game_objects']==4 and identity['retained_game_objects']==37
    if args.action=='isolate':
        linked=native/'openmw-wp1375-v1-linked.elf'
        seals=dict(line.split('  ',1)[::-1] for line in (native/'SHA256SUMS').read_text().splitlines())
        assert digest(linked)==seals[str(linked)]
        boot=json.loads(OLD_BOOT.read_bytes())
        before=linked.read_bytes(); after=before
        code=executable_ranges(before)
        probes=set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)',before))
        assert len(probes)==boot['compiled_absolute_probe_count']==148
        replacements=[]
        for change in boot['replacements']:
            destination=change['new'].replace('1369','1375')
            old,new=change['old'].encode()+b'\0',destination.encode()+b'\0'
            assert len(old)==len(new) and old!=new and new not in after
            offsets=[m.start() for m in re.finditer(re.escape(old),after)]
            assert len(offsets)==len(change['offsets'])
            assert all(not (offset<b and offset+len(old)>a) for offset in offsets for a,b in code)
            after=after.replace(old,new)
            replacements.append(dict(old=change['old'],new=destination,offsets=offsets))
        assert len(after)==len(before) and len(code)==5 and all(before[a:b]==after[a:b] for a,b in code)
        assert len(replacements)==152
        assert b'/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt\0' in after
        assert b'/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt\0' in after
        assert b'/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt\0' in after
        out.mkdir(parents=True)
        (out/'openmw-wp1375-hardware-linked.elf').write_bytes(after)
        boot.update(work_package='WP-1375-HARDWARE-ISOLATION',source_sha256=digest(linked),
            linked_sha256=hashlib.sha256(after).hexdigest(),bytes=len(after),replacements=replacements,
            native_identity_sha256=digest(native/'candidate-identity.json'),fresh_profile='OPENMWPS3-W1375',
            native_audit_sha256=digest(args.native_audit),diagnostic_only=True,
            hardware_freeze_resolved=False,hardware_package_promoted=False)
        write_json(out/'boot-isolation.json',boot)
        print('WP1375_ISOLATION_PASS strings=152 code_sections_unchanged=5')
        return
    assert args.isolated_native and args.host_tools
    isolated=args.isolated_native.resolve(strict=True)
    boot=json.loads((isolated/'boot-isolation.json').read_bytes())
    assert boot['native_identity_sha256']==audit['native_identity_sha256']
    assert digest(isolated/'openmw-wp1375-hardware-linked.elf')==boot['linked_sha256']
    seals=dict(line.split('  ',1)[::-1] for line in (isolated/'SHA256SUMS').read_text().splitlines())
    assert digest(isolated/'EBOOT.BIN')==seals[str(isolated/'EBOOT.BIN')]
    old_info=json.loads((BASE/'result.json').read_bytes())
    old_sentinel=old_info['passive_sentinel']
    for line in (BASE/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        expected,relative=line.split('  ./',1)
        path=Path(relative)
        assert not path.is_absolute() and '..' not in path.parts and digest(BASE/'stage'/path)==expected
        if relative==old_sentinel: continue
        destination=out/'stage'/path
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(BASE/'stage'/path,destination)
    stage=out/'stage'
    shutil.copyfile(isolated/'EBOOT.BIN',stage/'USRDIR/EBOOT.BIN')
    sentinel='USRDIR/openmw/wp1375-new-game-progress.enabled'
    (stage/sentinel).write_bytes(b'WP1375 New Game progress observations; hardware freezes remain unresolved\n')
    subprocess.run([sys.executable,str(args.host_tools/'sfo.py'),'--title','OpenMW PS3 WP1375 New Game Diagnostic',
        '--appid','OMWP00010','-f',str(ROOT/'config/param-openmw-wp1375-new-game.xml'),str(stage/'PARAM.SFO')],check=True)
    config=stage/'USRDIR/openmw/openmw.cfg'
    assert digest(config)==old_info['config_sha256']
    for path in stage.rglob('*'):
        assert not path.is_symlink() and not (hasattr(path,'is_junction') and path.is_junction())
        assert path.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1369of','.w1372of','.w1374of','.w1375of'}
    rows=manifest_for(stage); assert len(rows)==398
    manifest=out/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{p.as_posix()}\n' for h,p in rows).encode())
    info=dict(old_info)
    info.update(work_package='WP-1375-NEW-GAME-HARDWARE',version='02.45',
        eboot_sha256=digest(isolated/'EBOOT.BIN'),linked_sha256=boot['linked_sha256'],
        eboot_bytes=(isolated/'EBOOT.BIN').stat().st_size,payload_manifest_sha256=digest(manifest),
        source_manifest_sha256=BASE_MANIFEST,native_identity_sha256=audit['native_identity_sha256'],
        fresh_profile='OPENMWPS3-W1375',stage_files=398,
        stage_directories=sum(p.is_dir() for p in stage.rglob('*')),sfo_sha256=digest(stage/'PARAM.SFO'),
        passive_sentinel=sentinel,diagnostic_only=True,hardware_freeze_resolved=False,
        runtime_tested=False,hardware_package_promoted=False,production_baseline_promoted=False)
    write_json(out/'result.json',info)
    print('WP1375_STAGE_PASS payloads=398 owner_content=0 configuration_preserved=1')


if __name__=='__main__': main()
