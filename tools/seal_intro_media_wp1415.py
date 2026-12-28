"""Seal the codec prerequisite with explicit engine/playback work remaining."""
import json
from pathlib import Path
import subprocess

from build_intro_media_wp1415 import ROOT,WORK,digest,write
from prepare_intro_contract_wp1415 import OUT


def main():
    target=ROOT/'reports/input/wp1415-completion-v1.json';assert not target.exists()
    checked={}
    def read(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();value=digest(p)
        assert h is None or h==value,str(p);checked[str(p)]=value;return raw
    audit_path=ROOT/'reports/input/wp1415-native-media-audit-v1.json'
    audit=json.loads(read(audit_path));assert audit['audit_passed'] and audit['native_decoding_passed']
    assert audit['library_bss_unchanged'] and audit['probe_bss_bytes']==569168
    assert not audit['engine_relinked'] and not audit['engine_playback_tested']
    for p,h in audit['checked_files_sha256'].items():read(p,h)
    linked=OUT/'probe-linked.elf'
    import_result=subprocess.check_output(['python3',str(ROOT/'tools/verify_ps3_linked_elf_import_table.py'),str(linked)])
    parsed=json.loads(import_result);assert parsed['passed'] and parsed['import_count_total']==119
    imports=OUT/'linked-imports.json';assert not imports.exists();imports.write_bytes(import_result);read(imports)
    failed=OUT.parent/'wp1415-intro-media-contract-v1/rejected-build.json'
    rejection=json.loads(read(failed));assert rejection['exit_code']==1 and not rejection['native_probe_built']
    for p,h in rejection['checked_files_sha256'].items():
        normalized=p.replace('\\','/');assert normalized.startswith('F:/')
        read('/mnt/f/'+normalized[3:],h)
    for directory in ('tools','scripts','tests/renderer','overlays/ffmpeg-6.1.6','docs'):
        for p in (ROOT/directory).glob('*1415*'):
            if p.is_file():read(p)
    source_manifest=WORK/'source-manifest.json'
    result=dict(work_package='WP-1415',codec_libraries_built=True,native_codec_contract_passed=True,
        host_full_intro_decode_passed=True,library_bss_unchanged=True,probe_bss_bytes=569168,
        native_probe_imports=119,source_manifest=str(source_manifest),source_manifest_sha256=digest(source_manifest),
        candidate_ffmpeg_prefix=str(WORK/'prefix-ppu'),all_owned_sessions_closed=True,
        engine_relinked=False,engine_playback_verified=False,audible_output_verified=False,
        skip_path_verified=False,movie_mapping_fixed=False,hardware_package_changed=False,
        latest_hardware_package='WP1414 v2.52',physical_ps3_tested=False,hardware_freeze_resolved=False,
        full_goal_complete=False,files_rehashed=len(checked),checked_files_sha256=checked)
    write(target,result);print('WP1415_SEALED files='+str(len(checked))+' engine_playback=0 hardware_update=0')


if __name__=='__main__':main()
