"""Preserve a diagnostic of the libpng 1.4 16-bit conversion mismatch."""
import json
from pathlib import Path
import subprocess

from check_map_save_memory_wp1395 import OSG
from prepare_map_save_memory_wp1395 import ROOT, digest


def main():
    out=ROOT/'artifacts/diagnostics/wp1396-png14-conversion-probe-v1'
    assert not out.exists(); out.mkdir()
    original=ROOT/'tests/renderer/map_restore_wp1396.cpp'
    text=original.read_text()
    old='''    for(unsigned y=0;y<9;++y) for(unsigned x=0;x<13;++x) for(unsigned c=0;c<4;++c)
        assert(dest16->data(x,8-y)[c]==sixteen[((y*13+x)*4+c)*2]);'''
    new='''    auto* codec=osgDB::Registry::instance()->getReaderWriterForExtension("png");
    std::istringstream original16(std::string(png16.begin(),png16.end()));
    auto oldImage=codec->readImage(original16);
    assert(oldImage.success());
    unsigned differences=0;
    for(unsigned y=0;y<9;++y) for(unsigned x=0;x<13;++x) for(unsigned c=0;c<4;++c) {
        const unsigned actual=dest16->data(x,8-y)[c];
        const unsigned wanted=sixteen[((y*13+x)*4+c)*2];
        if(actual!=wanted && differences++<12) {
            const auto oldColor=oldImage.getImage()->getColor(x,8-y);
            std::printf("WP1396_PNG14_DIFFERENCE x=%u y=%u component=%u actual=%u original=%u legacy_normalized=%f\\n",
                x,y,c,actual,wanted,double(oldColor[c])*255.0);
        }
    }
    std::printf("WP1396_PNG14_DIAGNOSTIC differences=%u (not a passing compatibility test)\\n",differences);
    return;'''
    assert text.count(old)==1
    source=out/'diagnostic.cpp'; source.write_bytes(text.replace(old,new).encode())
    host=json.loads((ROOT/'artifacts/diagnostics/wp1396-map-restore-host-v2/result.json').read_bytes())
    command=list(host['compiler_runs'][1]['compile_command'])
    command[1:1]=['-I/home/kevums/ps3dev-src/ps3toolchain/build/ps3libraries/build/libpng-1.4.4','-DPNG_SKIP_SETJMP_CHECK=1']
    obj=out/'diagnostic.o'; exe=out/'diagnostic'
    command[command.index('-c')+1]=str(source)
    command[command.index('-o')+1]=str(obj)
    command[command.index('-MF')+1]=str(obj)+'.d'
    subprocess.run(command,check=True)
    plugin=ROOT/'artifacts/diagnostics/wp1396-map-restore-png14-host-v2/ReaderWriterPNG.o'
    library=Path('/home/kevums/.cache/openmw-ps3/wp1396-map-restore-png14-host-v2/.libs/libpng14.a')
    link=['g++','-fsanitize=address,undefined','-no-pie',str(obj),str(plugin),
        *[str(OSG/'build-host/lib'/('lib'+n+'.a')) for n in ('osgDB','osg','OpenThreads')],
        str(library),'-lz','-lGL','-pthread','-ldl','-o',str(exe)]
    subprocess.run(link,check=True)
    run=subprocess.run([str(exe),'candidate',str(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map.png'),
        str(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map-bottom-up.rgba')],text=True,capture_output=True)
    (out/'stdout.txt').write_text(run.stdout); (out/'stderr.txt').write_text(run.stderr)
    (out/'probe.json').write_text(json.dumps(dict(work_package='WP-1396',diagnostic_only=True,
        original_source_sha256=digest(original),diagnostic_source_sha256=digest(source),
        compile_command=command,link_command=link,exit_code=run.returncode,
        compatibility_passed=False,library_sha256=digest(library)),indent=2)+'\n')
    print(run.stdout,run.stderr)
    assert run.returncode==0


if __name__=='__main__': main()
