"""Extract real decoder helpers, compile controls/candidates, and stage a native media probe."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

from build_intro_media_wp1415 import ROOT,WORK,OLD,NATIVE,SDK,LIBS,digest,write

OUT=ROOT/'artifacts/diagnostics/wp1415-intro-media-contract-v2'


def main():
    assert not OUT.exists();OUT.mkdir(parents=True)
    source=ROOT/'platform/ps3/deps/FfmpegContract.cpp'
    body=source.read_text().split('    void writeResult(',1)[0]+'}\n'
    edits=[
        ('        std::uint32_t passed = 0;','        std::uint32_t passed = 0;\n        std::uint32_t demuxEof = 0;'),
        ('        AVCodecID expectedAudioCodec)\n    {',
         '        AVCodecID expectedAudioCodec, std::uint32_t videoLimit, std::uint32_t audioLimit, bool requireEof)\n    {'),
        ('                while (result.apiErrors == 0\n                    && av_read_frame(format, packet) >= 0)',
         '                int readStatus = 0;\n                while (result.apiErrors == 0\n                    && (readStatus = av_read_frame(format, packet)) >= 0)'),
        ('result.videoFrames < sVideoFrameLimit','result.videoFrames < videoLimit'),
        ('result.audioFrames < sAudioFrameLimit','result.audioFrames < audioLimit'),
        ('result.videoFrames >= sVideoFrameLimit','result.videoFrames >= videoLimit'),
        ('result.audioFrames >= sAudioFrameLimit','result.audioFrames >= audioLimit'),
        ('                if (result.apiErrors == 0)\n                {\n                    if (expectVideo',
         '''                result.demuxEof = readStatus == AVERROR_EOF ? 1U : 0U;
                if ((requireEof && !result.demuxEof) || (readStatus < 0 && readStatus != AVERROR_EOF))
                    ++result.apiErrors;
                if (result.demuxEof && result.apiErrors == 0)
                {
                    const int drained = avcodec_send_packet(audioDecoder.context, nullptr);
                    if (drained < 0 || !receiveFrames(audioDecoder, frame, result, false))
                        ++result.apiErrors;
                    if (audioDecoder.resampler && swr_get_delay(audioDecoder.resampler, audioDecoder.context->sample_rate) != 0)
                        ++result.apiErrors;
                }
                if (result.apiErrors == 0)
                {
                    if (expectVideo'''),
        ('        if (io != nullptr)\n            avio_context_free(&io);',
         '        if (io != nullptr)\n        {\n            av_freep(&io->buffer);\n            avio_context_free(&io);\n        }')]
    changes=[]
    for a,b in edits:
        assert body.count(a)==1,a;body=body.replace(a,b);changes.append(dict(old=a,new=b,count=1))
    (OUT/'media-codec-functions.inc').write_bytes(body.encode())
    data=Path('/mnt/f/DEV/OpenMW PS3/Morrowind/Data Files')
    fixtures=dict(intro=data.parent/'Video/mw_intro.bik',dct=data/'Video/bm_werewolf2.bik',
        mp3=data/'Sound/Vo/a/f/Atk_AF001.mp3',wav=data/'Sound/Fx/bm_pipe00.wav')
    expected=dict(intro='e882bd7ee2b3c8b0f5848652f177c94812457c0ac0f2fb4087fa79933cbabd16',
        dct='ec22a3a97fda2ede6411b6b45f0e08673ff8845bc9f2d70dcd8ab3822ac0483b',
        mp3='bbdc5ada7d978b76b460f3c844abf35b8482ec3dceabbce01d16e5936ad31503',
        wav='972ac443d8160b5c1794d1b67372ac70381b32658a8e4b8df60766ad593c42f8')
    for name,p in fixtures.items():assert digest(p)==expected[name],p
    macros=dict(intro='WP1415_INTRO_PATH',dct='OPENMW_PS3_FFMPEG_BINK_PATH',
        mp3='OPENMW_PS3_FFMPEG_MP3_PATH',wav='OPENMW_PS3_FFMPEG_WAV_PATH')
    native_names=dict(intro='wp1415-intro.bik',dct='wp410-video.bik',mp3='wp410-audio.mp3',wav='wp410-audio.wav')
    units=ROOT/'tests/renderer/intro_media_wp1415.cpp';commands=[]
    env=dict(os.environ,PS3DEV=str(SDK),PSL1GHT=str(SDK))
    env['PATH']=str(SDK/'ppu/bin')+':'+str(SDK/'bin')+':'+env['PATH']
    for mode in ('control','guard-control','host','ppu'):
        native=mode=='ppu';prefix=WORK/('prefix-ppu' if native else 'prefix-host')
        if mode=='control':prefix=OLD/'prefix-host'
        libs={n:prefix/f'lib/lib{n}.a' for n in LIBS}
        if mode=='guard-control':libs['avutil']=OLD/'prefix-host/lib/libavutil.a'
        target=OUT/(mode+'.elf' if native else mode)
        args=[str(SDK/'ppu/bin/ppu-g++') if native else 'g++','-std=c++20','-O2',
            '-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Wpedantic','-Werror',
            '-I'+str(OUT),'-I'+str(ROOT/'platform/ps3/deps'),'-isystem',str(prefix/'include')]
        if native:args+=['-D__PSL1GHT__=1','-mcpu=cell','-mhard-float','-mminimal-toc']
        for key,macro in macros.items():
            path='/app_home/'+native_names[key] if native else str(fixtures[key])
            args+=['-D'+macro+'='+json.dumps(path)]
        args += [str(units),'-Wl,--gc-sections','-Wl,--start-group',*[str(libs[n]) for n in LIBS],'-Wl,--end-group','-lm']
        if native:args+=['-lrt','-llv2']
        args+=['-o',str(target)]
        subprocess.run(args,env=env,check=True);commands.append(dict(mode=mode,args=args,sha256=digest(target)))
    stage=OUT/'stage/USRDIR';stage.mkdir(parents=True)
    for name,p in fixtures.items():os.link(p,stage/native_names[name])
    linked=OUT/'probe-linked.elf';shutil.copyfile(OUT/'ppu.elf',linked)
    subprocess.run([str(SDK/'ppu/bin/ppu-strip'),str(linked)],env=env,check=True)
    subprocess.run([str(SDK/'bin/sprxlinker'),str(linked)],env=env,check=True)
    subprocess.run([str(SDK/'bin/make_self_npdrm'),str(linked),str(stage/'EBOOT.BIN'),'UP0001-OMWP00001_00-0000000000000000'],env=env,check=True)
    sizes=subprocess.check_output([str(SDK/'ppu/bin/ppu-size'),str(OUT/'ppu.elf')],env=env,text=True)
    (OUT/'ppu-size.txt').write_text(sizes)
    assert int(sizes.splitlines()[1].split()[2])<1048576
    report=dict(work_package='WP-1415',source=str(source),source_sha256=digest(source),helper_changes=changes,
        helper_sha256=digest(OUT/'media-codec-functions.inc'),unit_sha256=digest(units),commands=commands,
        fixtures={n:dict(path=str(p),sha256=expected[n]) for n,p in fixtures.items()},
        eboot_sha256=digest(stage/'EBOOT.BIN'),linked_sha256=digest(linked),ppu_size=sizes,
        tool_sha256=digest(__file__),hardware_package_created=False,engine_relinked=False)
    write(OUT/'contract-build.json',report)
    print('WP1415_CONTRACTS_READY controls=2 candidates=2 ppu_bss_below_1MiB=1')


if __name__=='__main__':main()
