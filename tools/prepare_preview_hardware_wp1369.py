#!/usr/bin/env python3
"""Isolate the map/movement-prompt candidate and stage an owner-content-free update."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from prepare_osk_runtime_wp1356 import BASE, BASE_MANIFEST, BASE_NATIVE, ROOT
from prepare_nearby_hardware_wp1353 import EXCLUDED, PREFIX
from stage_physical_video_handoff_wp939 import manifest_for
from verify_restoration_manifest_wp1316 import digest

NATIVE = ROOT / 'artifacts/diagnostics/wp1368-opaque-preview-nativepack-v2'


def write_json(path,value):
    path.write_bytes((json.dumps(value,indent=2)+'\n').encode())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['isolate','stage'])
    parser.add_argument('--native-audit',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--isolated-native',type=Path)
    parser.add_argument('--host-tools',type=Path)
    args=parser.parse_args()
    out=args.output.resolve()
    assert not out.exists()
    assert digest(BASE/'PAYLOAD-SHA256SUMS')==BASE_MANIFEST
    identity=json.loads((NATIVE/'candidate-identity.json').read_bytes())
    audit=json.loads(args.native_audit.read_bytes())
    assert identity['work_package']=='WP-1368' and identity['link_passed'] and identity['inputs_unchanged']
    assert audit['verification_passed'] and audit['native_identity_sha256']==digest(NATIVE/'candidate-identity.json')
    assert identity['controller_reconnect_retained'] and len(identity['units'])==39
    visual=json.loads((ROOT/'reports/renderer/wp1368-opaque-preview-visual-review-v2.json').read_bytes())
    assert visual['closed_and_audited'] and visual['native_inventory_preview_rendering_accepted']
    assert visual['inventory_open_close_recovery_accepted'] and visual['eboot_sha256']==audit['eboot_sha256']
    assert audit['work_package']=='WP-1368' and audit['eboot_sha256']==digest(NATIVE/'EBOOT.BIN')
    if args.action=='isolate':
        linked=NATIVE/'openmw-wp1368-v1-linked.elf'
        seals=dict(line.split('  ',1)[::-1] for line in (NATIVE/'SHA256SUMS').read_text().splitlines())
        assert digest(linked)==seals[str(linked)]
        boot=json.loads((BASE_NATIVE/'boot-isolation.json').read_bytes())
        before=linked.read_bytes(); after=before
        code=executable_ranges(before); replacements=[]
        probes=set(re.findall(rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)',before))
        assert len(probes)==boot['compiled_absolute_probe_count']==148
        for change in boot['replacements']:
            destination=change['new'].replace('1353','1369')
            old,new=change['old'].encode()+b'\0',destination.encode()+b'\0'
            assert len(old)==len(new) and old!=new and new not in after
            offsets=[m.start() for m in re.finditer(re.escape(old),after)]
            assert len(offsets)==len(change['offsets'])
            assert all(not (offset<b and offset+len(old)>a) for offset in offsets for a,b in code)
            after=after.replace(old,new)
            replacements.append(dict(old=change['old'],new=destination,offsets=offsets))
        assert len(after)==len(before) and len(code)==5 and all(before[a:b]==after[a:b] for a,b in code)
        assert len(replacements)==152
        out.mkdir(parents=True)
        (out/'openmw-wp1369-hardware-linked.elf').write_bytes(after)
        boot.update(work_package='WP-1369-HARDWARE-ISOLATION',source_sha256=digest(linked),
            linked_sha256=hashlib.sha256(after).hexdigest(),bytes=len(after),replacements=replacements,
            native_identity_sha256=digest(NATIVE/'candidate-identity.json'),fresh_profile='OPENMWPS3-W1369',
            production_baseline='WP-1350',full_chargen_accepted=False,local_maps_fixed=False,
            native_audit_sha256=digest(args.native_audit))
        write_json(out/'boot-isolation.json',boot)
        print('WP1369_ISOLATION_PASS strings=152 code_sections_unchanged=5')
        return
    assert args.isolated_native is not None and args.host_tools is not None
    native=args.isolated_native.resolve(strict=True)
    boot=json.loads((native/'boot-isolation.json').read_bytes())
    assert digest(native/'openmw-wp1369-hardware-linked.elf')==boot['linked_sha256']
    seals=dict(line.split('  ',1)[::-1] for line in (native/'SHA256SUMS').read_text().splitlines())
    assert digest(native/'EBOOT.BIN')==seals[str(native/'EBOOT.BIN')]
    for row in (BASE/'PAYLOAD-SHA256SUMS').read_text().splitlines():
        h,rel=row.split('  ./',1); path=Path(rel)
        assert not path.is_absolute() and '..' not in path.parts and digest(BASE/'stage'/path)==h
        if rel=='USRDIR/openmw/wp1353-nearby-hardware-menu.enabled': continue
        destination=out/'stage'/path
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(BASE/'stage'/path,destination)
    stage=out/'stage'
    shutil.copyfile(native/'EBOOT.BIN',stage/'USRDIR/EBOOT.BIN')
    sentinel='USRDIR/openmw/wp1369-menu-map-hardware.enabled'
    (stage/sentinel).write_bytes(b'WP1369 native-preview and ordinary New Game hardware candidate; interactive menu boot\n')
    subprocess.run([sys.executable,str(args.host_tools/'sfo.py'),'--title','OpenMW PS3 WP1369 Preview and New Game Test',
        '--appid','OMWP00010','-f',str(ROOT/'config/param-openmw-wp1369-preview-new-game.xml'),str(stage/'PARAM.SFO')],check=True)
    config=stage/'USRDIR/openmw/openmw.cfg'; text=config.read_text()
    assert re.search(r'^skip-menu=false$',text,re.M) and re.search(r'^new-game=false$',text,re.M)
    assert not re.search(r'^(load-savegame|script-run|start)=',text,re.M)
    for p in stage.rglob('*'):
        assert not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction())
        assert p.suffix.lower() not in {'.esm','.esp','.bsa','.ba2','.omwaddon','.omwgame','.omwsave','.w1353of','.w1369of'}
    rows=manifest_for(stage); assert len(rows)==398
    manifest=out/'PAYLOAD-SHA256SUMS'
    manifest.write_bytes(''.join(f'{h}  ./{p.as_posix()}\n' for h,p in rows).encode())
    info=json.loads((BASE/'result.json').read_bytes())
    info.update(work_package='WP-1369-MENU-MAP-HARDWARE',version='02.42',eboot_sha256=digest(native/'EBOOT.BIN'),
        linked_sha256=boot['linked_sha256'],eboot_bytes=(native/'EBOOT.BIN').stat().st_size,
        payload_manifest_sha256=digest(manifest),source_manifest_sha256=BASE_MANIFEST,
        native_identity_sha256=digest(NATIVE/'candidate-identity.json'),fresh_profile='OPENMWPS3-W1369',
        controlled_game_objects=len(identity['units']),
        stage_files=len(rows),stage_directories=sum(p.is_dir() for p in stage.rglob('*')),
        sfo_sha256=digest(stage/'PARAM.SFO'),passive_sentinel=sentinel,config_sha256=digest(config),
        config_bytes=config.stat().st_size,ordinary_name_entry_fix=True,global_overlay_preserved=True,native_inventory_preview_verified=True,
        ui_geometry_slots=640,offscreen_ui_clipping=True,diagnostic_ui_observer_compiled=True,
        full_chargen_accepted=False,local_maps_fixed=False,production_baseline_promoted=False,
        hardware_package_promoted=False,hardware_fps_verified=False)
    write_json(out/'result.json',info)
    print('WP1369_STAGE_PASS payloads=398 menu_first=1 owner_content=0')


if __name__=='__main__':
    main()
