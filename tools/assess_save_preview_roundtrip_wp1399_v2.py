"""Compare map pixels and retained gameplay state only after WP1399 closes."""
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image
from check_save_preview_phases_wp1399_v2 import review_previews
from assess_interior_preview_runtime_wp1394 import save_info
from assess_save_preview_runtime_wp1393 import fields, rows

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'reports/runtime/wp1399-save-preview-roundtrip-0001'
RUNTIME=ROOT/'artifacts/diagnostics/wp1399-save-preview-roundtrip-live-0001'
PAYLOAD=ROOT/'artifacts/diagnostics/wp1399-save-preview-roundtrip-payload-v1'


def map_image(raw):
    offset=0; maps=[]
    while offset<len(raw):
        assert offset+16<=len(raw)
        tag,size,_,_=struct.unpack_from('<4sIII',raw,offset)
        end=offset+16+size; assert end<=len(raw)
        if tag==b'GMAP':
            cursor=offset+16; subs=[]
            while cursor<end:
                assert cursor+8<=end
                name,count=struct.unpack_from('<4sI',raw,cursor)
                assert cursor+8+count<=end
                subs.append((name,raw[cursor+8:cursor+8+count])); cursor+=8+count
            maps.append(subs)
        offset=end
    assert len(maps)==1
    subs=maps[0]; values=dict(subs)
    assert sum(k==b'DATA' for k,_ in subs)==sum(k==b'BNDS' for k,_ in subs)==1
    with Image.open(io.BytesIO(values[b'DATA'])) as image:
        image.load()
        assert image.format=='PNG' and image.mode=='RGBA' and image.size==(954,864)
        pixels=image.tobytes()
    return pixels,dict(png_bytes=len(values[b'DATA']),width=954,height=864,decoded_bytes=len(pixels),
        pixel_sha256=hashlib.sha256(pixels).hexdigest(),alpha_nonzero_pixels=sum(bool(v) for v in pixels[3::4]),
        bounds=list(struct.unpack('<iiii',values[b'BNDS'])),markers_hex=[v.hex() for k,v in subs if k==b'MRK_'])


def main():
    output=ROOT/'reports/input/wp1399-save-preview-roundtrip-review-v2.json'
    assert not output.exists()
    checked={}
    def watch(path,sha=None):
        path=Path(path).resolve(strict=True); raw=path.read_bytes(); actual=hashlib.sha256(raw).hexdigest()
        assert sha is None or actual==sha,str(path)
        checked[str(path)]=actual; return raw
    def read(path,sha=None): return json.loads(watch(path,sha))
    closure=read(EVIDENCE/'host-closure.json')
    assert all(closure[k] for k in ('owned_processes_stopped','exclusive_lease_probe_passed',
        'guest_logs_read_only_after_exit','shared_release_notified'))
    assert not closure['lock_deleted']
    frozen=read(ROOT/'reports/input/wp1399-save-preview-roundtrip-inputs-v1.json')
    assert str(ROOT/'tools/check_save_preview_phases_wp1399.py') in frozen
    for p,h in frozen.items(): watch(p,h)
    derivation=read(ROOT/'reports/input/wp1399-save-preview-roundtrip-tool-derivation-v1.json')
    for row in derivation['derivations']:
        text=watch(ROOT/row['source'],row['source_sha256']).decode().replace('\r\n','\n')
        for change in row['changes']:
            assert text.count(change['old'])==change['count']
            text=text.replace(change['old'],change['new'])
        assert text.encode()==watch(ROOT/row['output'],row['output_sha256'])
    for copy,source in (('executed-runner.ps1','scripts/run-save-preview-roundtrip-rpcs3-wp1399.ps1'),
        ('executed-base-runner.ps1','scripts/run-native-session-rpcs3-wp1390.ps1'),
        ('executed-helper.py','scripts/wp1399-vgamepad-ui.py')):
        watch(EVIDENCE/copy,checked[str(ROOT/source)])
    base=read(EVIDENCE/'result.json'); runner=read(EVIDENCE/'wp1399-save-preview-roundtrip-result.json')
    assert base['host_observation_completed'] and not base['live_guest_log_reads']
    identity=read(EVIDENCE/'hardware-stage-identity.json')
    native=read(EVIDENCE/'native-audit.json'); boot=read(EVIDENCE/'boot-isolation.json')
    assert native['verification_passed'] and native['png_error_copy_bound_fixed']
    assert native['native_identity_sha256']==boot['native_identity_sha256']==identity['native_identity_sha256']
    assert base['eboot_sha256']==runner['eboot_sha256']==identity['eboot_sha256']
    post=read(EVIDENCE/'post-run-payload-audit.json')
    assert post['selected_rpcs3_stopped'] and post['passed']
    assert len(post['payloads'])==398 and len(post['owner_files'])==6
    for row in post['payloads']:
        assert row['passed']
        watch(PAYLOAD/'stage'/row['path'],row['package_sha256'])
        watch(RUNTIME/'stage'/row['path'],row['runtime_sha256'])
    for row in post['owner_files']:
        assert row['passed']; watch(ROOT.parent/'Morrowind/Data Files'/row['path'],row['actual_sha256'])
    source=watch(identity['save_fixture'],identity['save_fixture_sha256'])
    expected,expected_map=map_image(source)
    assert expected_map['alpha_nonzero_pixels']==192
    saves=[]
    for path in sorted((RUNTIME/'stage/USRDIR/userdata/openmw/saves/1').glob('*.omwsave')):
        raw=watch(path); pixels,mapping=map_image(raw)
        info=save_info(raw,'Seyda Neen, Census and Excise Office')
        mapping.update(exact_source_pixels=pixels==expected,
            changed_pixel_count=sum(pixels[i:i+4]!=expected[i:i+4] for i in range(0,len(pixels),4)),
            source_explored_pixels_lost=sum(expected[i+3]!=0 and pixels[i+3]==0 for i in range(0,len(pixels),4)),
            bounds_and_markers_preserved=all(mapping[k]==expected_map[k] for k in ('bounds','markers_hex')))
        saves.append(dict(path=str(path),sha256=hashlib.sha256(raw).hexdigest(),map=mapping,**info))
    assert len(saves)==3 and watch(RUNTIME/'stage/USRDIR/userdata/openmw/saves/1'/Path(identity['save_fixture']).name)==source
    tty=watch(EVIDENCE/'TTY.log').decode(errors='replace'); lines=tty.splitlines()
    restores=rows(lines,'OPENMW_PS3_GLOBAL_MAP_RESTORE schema=2 ')
    loads=rows(lines,'Reading save file ')
    completed=rows(lines,' is saved in ')
    preview_logs={name:rows(lines,marker) for name,marker in (
        ('policy','OPENMW_PS3_SAVE_SCREENSHOT_POLICY '),
        ('memory','OPENMW_PS3_SAVE_PREVIEW_MEMORY '),
        ('capture','OPENMW_PS3_SAVE_PREVIEW_CAPTURE '),
        ('image','OPENMW_PS3_SAVE_PREVIEW_IMAGE '),
        ('decode','OPENMW_PS3_SAVE_PREVIEW_DECODE '))}
    for path in sorted((RUNTIME/'commands').glob('*.json')): watch(path)
    commands=sorted(p for p in (RUNTIME/'commands').glob('*.json') if p.stem.isdigit())
    for index,path in enumerate(commands,1):
        command=read(path); receipt=read(path.with_name(path.stem+'.done.json'))
        assert command['sequence']==receipt['sequence']==index
        assert receipt['command_sha256']==hashlib.sha256(watch(path)).hexdigest()
        assert receipt['axes_neutral_after'] and not receipt['guest_log_read']
    observations=[]
    for path in sorted(EVIDENCE.glob('host-*.json')):
        if path.name in ('host-closure.json','host-runtime-pid.json'): continue
        observation=read(path)
        if observation.get('source')=='Computer Use sky.get_window_state':
            assert not observation['guest_log_read'] and not observation['guest_memory_read']
            watch(EVIDENCE/observation['image'],observation['image_sha256'])
            observations.append(observation)
    stem='openmw_ps3_wp1182_post_chargen_visible_ui_'
    marker=fields(watch(EVIDENCE/(stem+'readback.txt')).decode())
    raw=watch(EVIDENCE/(stem+'frame.ppm'))
    with Image.open(io.BytesIO(raw)) as image:
        assert image.format=='PPM' and image.size==(1280,720) and image.mode=='RGB'
        pixels=image.tobytes()
    assert len(raw)==int(marker['image_bytes']) and marker['image_written']==marker['passed']=='1'
    fnv=1469598103934665603
    for byte in pixels: fnv=((fnv^byte)*1099511628211)&0xffffffffffffffff
    assert f'{fnv:016x}'==marker['image_hash']
    route_order=(len(loads)==len(completed)==len(restores)==2 and
        loads[0]['line']<restores[0]['line']<completed[0]['line']<loads[1]['line']
            <restores[1]['line']<completed[1]['line'])
    checks=dict(native_session_passed=bool(base['passed']),runner_passed=bool(runner['passed']),
        two_loads=len(loads)==2,two_saves=len(completed)==2,two_successful_inplace_restores=len(restores)==2
            and all(r['fields']['result']=='0' and r['fields']['complete_decodes']=='2' for r in restores),
        saved_map_pixels_exact=all(s['map']['exact_source_pixels'] for s in saves),
        no_explored_pixels_lost=all(s['map']['source_explored_pixels_lost']==0 for s in saves),
        bounds_and_markers_preserved=all(s['map']['bounds_and_markers_preserved'] for s in saves),
        load_restore_save_reload_restore_save_order=route_order)
    previews=review_previews(lines,saves,identity['save_fixture'])
    checks.update(previews['checks'])
    for path in sorted(EVIDENCE.rglob('*')):
        if path.is_file() and str(path.resolve()) not in checked: watch(path)
    watch(ROOT/'tools/assess_interior_preview_runtime_wp1394.py')
    watch(ROOT/'tools/assess_save_preview_runtime_wp1393.py')
    watch(__file__)
    result=dict(work_package='WP-1399',runtime_state='closed',passed=all(checks.values()),checks=checks,
        original_runner_passed=runner['passed'],original_runner_failed_checks=[k for k,v in runner['checks'].items() if not v],
        saves=saves,map_restores=restores,loads=loads,completed_saves=completed,
        preview_observations=runner['preview_observations'],preview_logs=preview_logs,
        command_receipts=len(commands),host_window_observations=len(observations),
        native_world_readback_verified=True,native_world_readback=marker,
        native_identity_sha256=native['native_identity_sha256'],eboot_sha256=identity['eboot_sha256'],
        physical_ps3_evidence=False,hardware_freeze_resolved=False,hardware_package_promoted=False,
        screenshot_admission_required_for_this_map_test=True,per_save_preview_review=previews,checked_files_sha256=checked)
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(passed=result['passed'],checks=checks,saves=[dict(name=Path(s['path']).name,
        explored=s['map']['alpha_nonzero_pixels'],changed=s['map']['changed_pixel_count']) for s in saves]),indent=2))
    if not result['passed']: raise SystemExit(1)


if __name__=='__main__': main()
