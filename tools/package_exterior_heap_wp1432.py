"""Package a build-checked exterior candidate for the owner's hardware test."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from package_intro_hardware_wp1418 import digest,entries,check_payload,HOST,SDK,INTRO,INTRO_SHA,INTRO_REL
from prepare_nearby_hardware_wp1353 import EXCLUDED

ROOT=Path(__file__).resolve().parents[1]
LABEL='wp1432-v2.62-exterior-heap'
BASE=ROOT/'artifacts/diagnostics/wp1430-exterior-recovery-hardware-v1'
OUT=ROOT/'artifacts/diagnostics/wp1432-exterior-heap-hardware-v1'
ISO=ROOT/'artifacts/diagnostics/wp1432-exterior-heap-isolated-nativepack-v1'
SENTINEL='USRDIR/openmw/wp1432-exterior-heap.enabled'
BASE_MANIFEST='e5719ac92f6a129addf39b2500fde3a124b1cb32c41897eead12ca55f48f1e39'

def main():
    assert not OUT.exists() and not (ROOT/'artifacts/updates'/LABEL).exists()
    checked={}
    def watch(p,h=None):
        p=Path(p).resolve(strict=True); value=digest(p)
        assert h is None or value==h,str(p)
        checked[str(p)]=value; return p
    def load(p,h=None): return json.loads(watch(p,h).read_bytes())
    boot=load(ISO/'boot-isolation.json')
    audit_path=ROOT/'reports/renderer/wp1432-exterior-heap-link-audit-v1.json'
    audit=load(audit_path,boot['native_audit_sha256'])
    native_path=ROOT/'artifacts/diagnostics/wp1432-exterior-heap-nativepack-v1/candidate-identity.json'
    native=load(native_path,boot['native_identity_sha256'])
    assert audit['verification_passed'] and audit['source_restored'] and native['control_reproduced_exactly']
    assert audit['native_identity_sha256']==boot['native_identity_sha256'] and boot['code_sections_unchanged']==5
    assert boot['imports_passed'] and boot['fresh_profile']=='OPENMWPS3-W1432'
    assert (native['rebuilt_game_objects'],native['retained_game_objects'])==(1,59)
    host_path=ROOT/'artifacts/diagnostics/wp1432-exterior-heap-host-v1/result.json'
    host=load(host_path)
    assert host['host_tests_passed'] and host['asan_ubsan'] and host['scene_recovery_contract_passed']
    assert host['source_manifest_sha256']==native['source_manifest_sha256']
    trace_path=ROOT/'artifacts/diagnostics/wp1432-exterior-trace-host-v1/result.json'
    trace=load(trace_path)
    assert trace['passed'] and trace['asan_ubsan'] and trace['actual_trace_function_extracted']
    watch(ISO/'EBOOT.BIN',boot['eboot_sha256'])
    watch(ISO/'openmw-wp1432-runtime-linked.elf',boot['linked_sha256'])
    from build_main_stack_wp1428 import parameters
    parameters((ISO/'openmw-wp1432-runtime-linked.elf').read_bytes(),None)
    isolation=load(ROOT/'reports/renderer/wp1432-exterior-heap-isolation-audit-v1.json')
    assert isolation['passed'] and isolation['eboot_sha256']==boot['eboot_sha256']
    # The owner explicitly requested the update now for hardware testing,
    # superseding the pending candidate emulator door test. No runtime pass is implied.
    previous=load(ROOT/'reports/input/wp1430-hardware-package.json')
    assert previous['raw_package_verified'] and previous['finalized_header_verified'] and previous['payload_manifest_sha256']==BASE_MANIFEST
    watch(BASE/'PAYLOAD-SHA256SUMS',BASE_MANIFEST); old=load(BASE/'result.json'); original=entries(BASE)
    assert len(original)==399 and original['USRDIR/EBOOT.BIN']==previous['eboot_sha256']
    stage=OUT/'stage'
    for name,h in original.items():
        src=watch(BASE/'stage'/name,h)
        if name in ('USRDIR/EBOOT.BIN','PARAM.SFO',old['passive_sentinel']): continue
        dst=stage/name; dst.parent.mkdir(parents=True,exist_ok=True); os.link(src,dst)
    os.link(ISO/'EBOOT.BIN',stage/'USRDIR/EBOOT.BIN')
    (stage/SENTINEL).write_bytes(b'WP1432 segmented heap reserve for persistent exterior streaming; hardware confirmation pending\n')
    xml=watch(ROOT/'config/param-openmw-wp1432-exterior-heap.xml')
    watch(HOST/'sfo.py'); watch(HOST/'pkg.py')
    subprocess.run([sys.executable,str(HOST/'sfo.py'),'--title','OpenMW PS3 WP1432 Exterior Streaming',
        '--appid','OMWP00010','-f',str(xml),str(stage/'PARAM.SFO')],check=True)
    config=stage/'USRDIR/openmw/openmw.cfg'; text=config.read_text()
    assert re.search(r'^skip-menu=false$',text,re.M) and not re.search(r'^(load-savegame|script-run|start)=|^new-game=true',text,re.M)
    assert 'fallback=Movies_New_Game,mw_intro.bik' in text
    check_payload(stage); watch(INTRO,INTRO_SHA); watch(stage/INTRO_REL,INTRO_SHA)
    rows=[(digest(p),p.relative_to(stage).as_posix()) for p in sorted(stage.rglob('*')) if p.is_file()]
    assert len(rows)==399 and sum(p.is_dir() for p in stage.rglob('*'))==68
    current={n:h for h,n in rows}
    assert sorted(n for n in current.keys()&original.keys() if current[n]!=original[n])==['PARAM.SFO','USRDIR/EBOOT.BIN']
    assert original.keys()-current.keys()=={old['passive_sentinel']} and current.keys()-original.keys()=={SENTINEL}
    mf=OUT/'PAYLOAD-SHA256SUMS'; mf.write_text(''.join(h+'  ./'+n+'\n' for h,n in rows))
    package_script=watch(ROOT/'scripts/package-physical-video-handoff-wp939.sh'); watch(__file__)
    identity=dict(work_package='WP-1432-HARDWARE',version='02.62',title_id='OMWP00010',
        eboot_sha256=boot['eboot_sha256'],eboot_bytes=(stage/'USRDIR/EBOOT.BIN').stat().st_size,
        linked_sha256=boot['linked_sha256'],native_identity_sha256=boot['native_identity_sha256'],
        native_audit_sha256=digest(audit_path),host_result_sha256=digest(host_path),trace_result_sha256=digest(trace_path),runtime_tested=False,owner_requested_hardware_before_emulator=True,
        fresh_profile=boot['fresh_profile'],payload_manifest_sha256=digest(mf),source_manifest_sha256=BASE_MANIFEST,
        stage_files=399,stage_directories=68,sfo_sha256=digest(stage/'PARAM.SFO'),passive_sentinel=SENTINEL,
        config_sha256=digest(config),config_bytes=config.stat().st_size,
        settings_sha256=digest(stage/'USRDIR/config/openmw/settings.cfg'),
        controlled_game_objects=60,rebuilt_game_objects=1,retained_game_objects=59,added_process_parameter_objects=0,
        delivery_baseline='WP1430',unchanged_delivery_payloads=396,diagnostic_only=False,process_parameters_unchanged_from_wp1427=True,epa_heap_scratch_retained=True,exterior_heap_candidate=True,
        emulator_new_game_name_dialog_verified=False,baseline_new_game_hardware_accepted=True,physical_ps3_tested=False,hardware_freeze_resolved=False,
        full_character_creation_tested=False,current_stereo_retested=False,hardware_fps_verified=False,
        owner_content_included=True,private_owner_intro_only=True,owner_intro_path=INTRO_REL,owner_intro_sha256=INTRO_SHA,
        save_fixture_included=False,checked_inputs_sha256=checked)
    (OUT/'result.json').write_text(json.dumps(identity,indent=2)+'\n')
    values=dict(WORK_PACKAGE='WP1432',LABEL=LABEL,TESTED_ROOT=OUT,MANIFEST_SHA256=digest(mf),
        SFO_SHA256=identity['sfo_sha256'],EBOOT_SHA256=identity['eboot_sha256'],CONFIG_SHA256=identity['config_sha256'],
        EBOOT_BYTES=identity['eboot_bytes'],CONFIG_BYTES=identity['config_bytes'],EXPECTED_FILES=399,
        EXPECTED_DIRECTORIES=68,EXPECTED_ITEMS=467,NATIVE_MENU_MODE=1,EXPECTED_CONFIG_LINE='skip-menu=false',
        RUNTIME_ROOT='/dev_hdd0/game/OMWP00010/USRDIR',VARIANT_SENTINEL=SENTINEL,
        FORBID_PATHS=':'.join('USRDIR/openmw/'+n for n in sorted(EXCLUDED)),STAGE_TOOL=Path(__file__).resolve(),PACKAGE_SCRIPT=Path(__file__).resolve())
    env=dict(os.environ,PS3DEV=str(SDK),PS3_HOST_TOOLS=str(HOST))
    env.update({'OPENMW_PS3_PHYSICAL_'+k:str(v) for k,v in values.items()})
    print('WP1432_HARDWARE_STAGE_READY files=399 retained=396 epa_heap_retained=1',flush=True)
    subprocess.run(['bash',str(package_script)],env=env,check=True)
    assert entries(BASE)==original
    for p,h in checked.items(): assert digest(p)==h,p
    print('WP1432_PACKAGE_PASS inputs_unchanged=1',flush=True)

if __name__=='__main__': main()
