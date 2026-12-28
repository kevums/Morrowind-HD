"""Build isolated Bink RDFT libraries without restoring the large FFT table families."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
WORK=Path('/home/kevums/.cache/openmw-ps3/wp1415-intro-media-v1')
OLD=Path('/home/kevums/.cache/openmw-ps3/wp410-ffmpeg-6.1.6')
NATIVE=Path('/home/kevums/.cache/openmw-ps3/wp550-ffmpeg-minimal-toc')
SDK=Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
LIBS=('avformat','avcodec','swscale','swresample','avutil')


def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(p,d):p.write_bytes((json.dumps(d,indent=2)+'\n').encode())


def configuration(path):
    line=next(x for x in path.read_text().splitlines() if x.startswith('#define FFMPEG_CONFIGURATION '))
    return shlex.split(json.loads(line.split(' ',2)[2]))


def prepare():
    assert os.name=='posix' and not WORK.exists()
    audit_path=ROOT/'reports/renderer/wp1413-startup-ref-cache-native-audit-v1.json'
    audit=json.loads(audit_path.read_bytes());assert audit['verification_passed']
    checked={str(audit_path):digest(audit_path)}
    for lib in LIBS:
        p=NATIVE/f'prefix-ppu/lib/lib{lib}.a'
        assert digest(p)==audit['checked_files_sha256'][str(p)];checked[str(p)]=digest(p)
    for root in (OLD,NATIVE):
        build=root/('build-host' if root==OLD else 'build-ppu')
        for n in ('config.h','config_components.h','ffbuild/config.mak','libavcodec/codec_list.c'):
            p=build/n;checked[str(p)]=digest(p)
        assert '#define CONFIG_BINKAUDIO_RDFT_DECODER 0' in (build/'config_components.h').read_text()
    original=OLD/'source/ffmpeg-6.1.6'
    assert not (original/'config.h').exists()
    # Immutable source files share storage; break the one edited hardlink first.
    before={str(p.relative_to(original)):digest(p) for p in original.rglob('*') if p.is_file()}
    WORK.mkdir()
    source=WORK/'source'
    shutil.copytree(original,source,copy_function=os.link,symlinks=True)
    target=source/'libavutil/tx.c';text=target.read_text()
    old='    if (len > FF_TX_OPENMW_PS3_MAX_LEN)\n        return AVERROR(EINVAL);'
    new='''    /* 44.1 kHz stereo Bink RDFT uses a 4096-point inverse real transform.
     * Its subtransform is a 2048-point FFT: retain the original table cap. */
    if (len > FF_TX_OPENMW_PS3_MAX_LEN
        && !(type == AV_TX_FLOAT_RDFT && inv
             && len == 2 * FF_TX_OPENMW_PS3_MAX_LEN))
        return AVERROR(EINVAL);'''
    assert text.count(old)==1
    assert target.resolve().is_relative_to(WORK.resolve())
    target.unlink();target.write_bytes(text.replace(old,new).encode())
    after={str(p.relative_to(source)):digest(p) for p in source.rglob('*') if p.is_file()}
    assert set(after)==set(before)
    assert [n for n in before if before[n]!=after[n]]==['libavutil/tx.c']
    assert digest(original/'libavutil/tx.c')==before['libavutil/tx.c']
    import difflib
    patch=''.join(difflib.unified_diff((original/'libavutil/tx.c').read_text().splitlines(True),
        target.read_text().splitlines(True),fromfile='a/libavutil/tx.c',tofile='b/libavutil/tx.c'))
    patch_path=ROOT/'overlays/ffmpeg-6.1.6/wp1415-bink-rdft-inverse-bound.patch'
    assert not patch_path.exists();patch_path.write_bytes(patch.encode())
    write(WORK/'source-manifest.json',dict(work_package='WP-1415',original_source=str(original),
        candidate_source=str(source),baseline_files_sha256=before,candidate_files_sha256=after,
        patch=str(patch_path),patch_sha256=digest(patch_path),checked_inputs_sha256=checked,
        prepare_tool_sha256=digest(__file__),fft_table_limit=2048,inverse_float_rdft_exception=4096))
    print(f'WP1415_SOURCE_READY files={len(before)} changed=1 fft_tables=2048 inverse_rdft=4096',flush=True)


def build(kind):
    manifest=json.loads((WORK/'source-manifest.json').read_bytes())
    source=WORK/'source';build_dir=WORK/f'build-{kind}';prefix=WORK/f'prefix-{kind}'
    assert not build_dir.exists() and not prefix.exists()
    original=Path(manifest['original_source'])
    for n,h in manifest['candidate_files_sha256'].items():assert digest(source/n)==h,n
    old_build=(OLD/'build-host') if kind=='host' else NATIVE/'build-ppu'
    args=configuration(old_build/'config.h')
    assert '--enable-decoder=binkaudio_rdft' not in args
    args=[('--prefix='+str(prefix)) if a.startswith('--prefix=') else a for a in args]
    args.append('--enable-decoder=binkaudio_rdft')
    env=dict(os.environ)
    env.update(PS3DEV=str(SDK),PSL1GHT=str(SDK),PATH=str(SDK/'ppu/bin')+':'+str(SDK/'bin')+':'+env['PATH'])
    build_dir.mkdir()
    log=WORK/f'build-{kind}.log'
    print(f'WP1415_BUILD_BEGIN target={kind}',flush=True)
    with log.open('wb') as out:
        for command in ([str(source/'configure'),*args],['make','-j4'],['make','install']):
            subprocess.run(command,cwd=build_dir,env=env,stdout=out,stderr=subprocess.STDOUT,check=True)
    components=(build_dir/'config_components.h').read_text()
    assert '#define CONFIG_BINKAUDIO_RDFT_DECODER 1' in components
    for n,h in manifest['baseline_files_sha256'].items():assert digest(original/n)==h,n
    for p,h in manifest['checked_inputs_sha256'].items():assert digest(p)==h,p
    if kind=='ppu':
        with (WORK/'ppu-toc-audit.txt').open('wb') as out:
            subprocess.run(['python3',str(ROOT/'tools/audit_ppu_archive_toc.py'),'--objdump',str(SDK/'ppu/bin/ppu-objdump'),
                '--max-toc-bytes','8','--require-toc1',*[str(prefix/f'lib/lib{n}.a') for n in LIBS]],
                stdout=out,stderr=subprocess.STDOUT,check=True)
    result=dict(work_package='WP-1415',target=kind,prefix=str(prefix),configure_args=args,
        archives_sha256={str(prefix/f'lib/lib{n}.a'):digest(prefix/f'lib/lib{n}.a') for n in LIBS},
        source_manifest_sha256=digest(WORK/'source-manifest.json'),tool_sha256=digest(__file__),
        baseline_unchanged=True,log_sha256=digest(log),rdfT_enabled=True,engine_relinked=False,runtime_tested=False)
    write(WORK/f'build-{kind}-result.json',result)
    print(f'WP1415_BUILD_PASS target={kind} libraries=5 baseline_unchanged=1',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=('prepare','host','ppu'))
    phase=p.parse_args().phase
    prepare() if phase=='prepare' else build(phase)
