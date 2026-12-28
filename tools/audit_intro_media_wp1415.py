"""Audit the codec change and closed PPU results without claiming engine playback."""
import json
from pathlib import Path
import re
import subprocess

from build_intro_media_wp1415 import ROOT,WORK,OLD,NATIVE,SDK,LIBS,digest,write
from prepare_intro_contract_wp1415 import OUT
from check_intro_host_wp1415 import records


def main():
    destination=ROOT/'reports/input/wp1415-native-media-audit-v1.json';assert not destination.exists()
    checked={}
    def local(p):
        p=str(p).replace('\\','/')
        return Path('/mnt/f/'+p[3:]) if p.startswith('F:/') else Path(p)
    def read(p,h=None):
        p=local(p).resolve(strict=True);raw=p.read_bytes();actual=digest(p)
        assert h is None or actual==h,str(p);checked[str(p)]=actual;return raw
    def load(p):return json.loads(read(p))
    source=load(WORK/'source-manifest.json')
    read(source['patch'],source['patch_sha256'])
    for name,h in source['baseline_files_sha256'].items():read(Path(source['original_source'])/name,h)
    for name,h in source['candidate_files_sha256'].items():read(Path(source['candidate_source'])/name,h)
    for p,h in source['checked_inputs_sha256'].items():read(p,h)
    assert source['fft_table_limit']==2048 and source['inverse_float_rdft_exception']==4096
    for mode in ('host','ppu'):
        result=load(WORK/f'build-{mode}-result.json')
        assert result['baseline_unchanged'] and result['rdfT_enabled']
        assert result['source_manifest_sha256']==checked[str(WORK/'source-manifest.json')]
        read(ROOT/'tools/build_intro_media_wp1415.py',result['tool_sha256'])
        read(WORK/f'build-{mode}.log',result['log_sha256'])
        for p,h in result['archives_sha256'].items():read(p,h)
    read(WORK/'ppu-toc-audit.txt')
    before=read(NATIVE/'build-ppu/config_components.h').decode()
    after=read(WORK/'build-ppu/config_components.h').decode()
    enabled=lambda s:set(re.findall(r'^#define (CONFIG_\w+_DECODER) 1$',s,re.M))
    assert enabled(after)==enabled(before)|{'CONFIG_BINKAUDIO_RDFT_DECODER'}
    nm=subprocess.check_output([str(SDK/'ppu/bin/ppu-nm'),'-S',str(WORK/'prefix-ppu/lib/libavutil.a')],text=True)
    tables=sorted(set(int(n) for n in re.findall(r'\bff_tx_tab_(\d+)_(?:float|double|int32)\b',nm)))
    assert tables and max(tables)==2048,tables
    bss={}
    for label,prefix in (('baseline',NATIVE/'prefix-ppu'),('candidate',WORK/'prefix-ppu')):
        bss[label]={}
        for lib in LIBS:
            output=subprocess.check_output([str(SDK/'ppu/bin/ppu-size'),str(prefix/f'lib/lib{lib}.a')],text=True)
            rows=[line.split() for line in output.splitlines()[1:] if line.strip()]
            bss[label][lib]=sum(int(row[2]) for row in rows)
    assert bss['baseline']==bss['candidate'],bss
    build=load(OUT/'contract-build.json')
    read(ROOT/'tests/renderer/intro_media_wp1415.cpp',build['unit_sha256'])
    read(ROOT/'tools/prepare_intro_contract_wp1415.py',build['tool_sha256'])
    body=read(build['source'],build['source_sha256']).decode().split('    void writeResult(',1)[0]+'}\n'
    for change in build['helper_changes']:
        assert body.count(change['old'])==change['count'];body=body.replace(change['old'],change['new'])
    assert body.encode()==read(OUT/'media-codec-functions.inc',build['helper_sha256'])
    for row in build['commands']:read(OUT/(row['mode']+'.elf' if row['mode']=='ppu' else row['mode']),row['sha256'])
    read(OUT/'probe-linked.elf',build['linked_sha256']);read(OUT/'stage/USRDIR/EBOOT.BIN',build['eboot_sha256'])
    sizes=read(OUT/'ppu-size.txt').decode();assert sizes==build['ppu_size']
    assert int(sizes.splitlines()[1].split()[2])==569168
    for row in build['fixtures'].values():read(row['path'],row['sha256'])
    host=load(ROOT/'reports/input/wp1415-host-media-v1.json')
    assert host['controls_reproduce_two_gaps'] and host['candidate_host_passed']
    assert host['full_host_intro_video_frames']==1678 and host['full_host_intro_audio_verified']
    for p,h in host['checked_files_sha256'].items():read(p,h)
    evidence=ROOT/'reports/runtime/wp1415-intro-codec-0001'
    closure=load(evidence/'host-closure.json')
    assert closure['exec_exit_code']==0 and closure['all_owned_processes_stopped'] and not closure['rpcs3_running']
    assert closure['exclusive_lease_probe_passed'] and closure['lock_retained'] and closure['guest_outputs_inspected_only_after_exit']
    runtime=load(evidence/'host-result.json')
    assert runtime['process_stopped'] and runtime['process_exit_code']==0 and not runtime['timed_out']
    assert not runtime['live_guest_reads'] and runtime['config_restored'] and runtime['prior_logs_restored']
    assert runtime['owner_files_preserved'] and runtime['stage_preserved'] and runtime['eboot_sha256']==build['eboot_sha256']
    for name in ('owner_files_sha256','stage_files_sha256'):
        for p,h in runtime[name].items():read(p,h)
    assert read(evidence/'executed-runner.ps1')==read(ROOT/'scripts/run-intro-codec-rpcs3-wp1415.ps1')
    loop=read(evidence/'executed-runner.ps1').decode().split('while (-not $process.HasExited',1)[1].split('$elapsed=',1)[0]
    assert not re.search(r'Get-Content|ReadAll|Copy-Item|OpenRead',loop)
    assert read(evidence/'contract-build.json')==read(OUT/'contract-build.json')
    log=read(evidence/'RPCS3.log').decode('utf-8-sig')
    assert 'PPU Decoder: Interpreter (static)' in log and '_sys_process_exit(status=0,' in log
    native=read(evidence/'openmw_ps3_wp1415_media_probe.txt').decode()
    tty=read(evidence/'TTY.log').decode('utf-8-sig')
    select=lambda s:[line for line in s.splitlines() if line.startswith(('WP1415_','OPENMW_PS3_WP1415_'))]
    assert select(native)==select(tty) and native.count('OPENMW_PS3_WP1415_MEDIA_END failures=0')==1
    transforms=records(native,'WP1415_TRANSFORM')
    assert transforms==host['results']['candidate']['transforms'] and all(r['valid']=='1' for r in transforms)
    native_media={r['name']:r for r in records(native,'WP1415_MEDIA')};comparisons={}
    for name,candidate in host['results']['candidate']['media'].items():
        actual=native_media[name]
        for field in ('passed','frames','width','height','audio_frames','audio_samples','errors','bytes','eof','video_hash'):
            assert actual[field]==candidate[field],(name,field)
        if name in ('mp3','wav'):assert actual==candidate,name
        difference=abs(int(actual['abs_sum'])-int(candidate['abs_sum']))
        nonzero=abs(int(actual['nonzero'])-int(candidate['nonzero']))
        # Aggregate floating-point consistency, not bit-exact PCM/waveform proof.
        assert difference<=max(1,int(candidate['abs_sum'])//1000000)
        assert nonzero<=max(1,int(candidate['audio_samples'])//100000)
        comparisons[name]=dict(audio_hash_equal=actual['audio_hash']==candidate['audio_hash'],
            abs_sum_difference=difference,nonzero_count_difference=nonzero,counts_and_video_hash_equal=True)
    for p in (ROOT/'tools/audit_intro_media_wp1415.py',ROOT/'reports/input/wp1415-native-media-session-v1.out'):
        read(p)
    result=dict(work_package='WP-1415',audit_passed=True,source_changed_files=['libavutil/tx.c'],
        decoder_added='binkaudio_rdft',fft_table_lengths=tables,library_bss=bss,library_bss_unchanged=True,
        probe_bss_bytes=569168,host_full_intro_frames=1678,native_intro_frames_sampled=30,
        native_intro_audio_frames=int(native_media['intro']['audio_frames']),
        native_intro_audio_samples=int(native_media['intro']['audio_samples']),native_intro_demux_eof=True,
        native_decoding_passed=True,aggregate_audio_comparisons=comparisons,native_media=native_media,
        native_runtime_seconds=runtime['elapsed_seconds'],engine_relinked=False,engine_playback_tested=False,
        audible_output_verified=False,pcm_waveform_comparison_performed=False,skip_path_verified=False,
        movie_mapping_changed=False,hardware_package_changed=False,physical_ps3_tested=False,
        checked_files_sha256=checked)
    write(destination,result)
    print(json.dumps({k:v for k,v in result.items() if k!='checked_files_sha256'},indent=2))


if __name__=='__main__':main()
