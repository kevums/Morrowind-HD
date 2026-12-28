"""Exercise actual compact VFS file methods, including unchanged path semantics."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/diagnostics/wp1444-traversal-source-v11'
OUT=ROOT/'artifacts/diagnostics/wp1444-path-storage-host-v1'

def main():
    OUT.mkdir(exist_ok=False)
    header=(SOURCE/'components/vfs/filesystemarchive.hpp').read_text()
    cpp=(SOURCE/'components/vfs/filesystemarchive.cpp').read_text()
    cls=header[header.index('    class FileSystemArchiveFile'):header.index('    class FileSystemArchive :')]
    methods=cpp[cpp.index('    FileSystemArchiveFile::FileSystemArchiveFile'):cpp.rindex('\n}')]
    fixture=r'''
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <string>
#include <vector>
#include <malloc.h>
namespace Files {
using IStreamPtr=std::unique_ptr<std::istream>;
IStreamPtr openConstrainedFileStream(const std::filesystem::path& p) {
 auto f=std::make_unique<std::ifstream>(p, std::ios::binary);
 if(!*f) throw std::runtime_error("open failed");
 return f;
}
std::string pathToUnicodeString(const std::filesystem::path& p) { return p.string(); }
}
struct File {
 virtual ~File()=default;
 virtual Files::IStreamPtr open()=0;
 virtual std::filesystem::file_time_type getLastModified() const=0;
 virtual std::string getStem() const=0;
};
namespace VFS {
'''+cls+methods+r'''
}
int main(int argc,char** argv) {
 assert(argc==2);
 const std::filesystem::path root=argv[1];
 std::filesystem::create_directories(root/"textures"/"mixed Case");
 for(const auto* name:{"water.dds","NiX hound.v2.NIF","café.dds",".hidden","name."}) {
  auto p=root/"textures"/"mixed Case"/name;
  { std::ofstream f(p,std::ios::binary); f<<"fixture\0payload"; }
  VFS::FileSystemArchiveFile f(p);
  assert(f.getStem()==Files::pathToUnicodeString(p.stem()));
  assert(f.getLastModified()==std::filesystem::last_write_time(p));
  std::string text; *f.open()>>text; assert(text=="fixture");
  auto copy=f; assert(copy.getStem()==f.getStem());
  std::filesystem::remove(p);
  bool failed=false; try { f.open(); } catch(...) { failed=true; } assert(failed);
 }
 std::vector<VFS::FileSystemArchiveFile> files; files.reserve(20000);
 auto before=mallinfo2().uordblks;
 for(unsigned i=0;i<20000;++i)
  files.emplace_back("/dev_hdd0/game/OMWP00010/USRDIR/openmw/data/Textures/atlas/fixture_"+std::to_string(i)+".dds");
 auto delta=mallinfo2().uordblks-before;
 std::cout<<"retained_bytes="<<delta<<" files="<<files.size()<<"\n";
}
'''
    results=[]
    for name,defs in [('compact',['-D__PSL1GHT__=1']),('control',[])]:
        src=OUT/(name+'.cpp'); src.write_text(fixture)
        exe=OUT/name
        cmd=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror',*defs,str(src),'-o',str(exe)]
        subprocess.run(cmd,check=True)
        run=subprocess.run([str(exe),str(OUT/(name+'-files'))],capture_output=True,text=True,check=True)
        size=int(run.stdout.split('retained_bytes=')[1].split()[0])
        results.append(dict(test=name,bytes=size,stdout=run.stdout,command=cmd))
        print(name,run.stdout,flush=True)
        san=OUT/(name+'-asan')
        subprocess.run(cmd[:-1]+[str(san),'-fsanitize=address,undefined','-fno-omit-frame-pointer'],check=True)
        subprocess.run([str(san),str(OUT/(name+'-files'))],check=True)
    assert results[0]['bytes'] < results[1]['bytes']/2,results
    report=dict(passed=True,asan_ubsan=True,host_memory_is_not_ps3_measurement=True,
        tests=results,source_sha256={n:hashlib.sha256((SOURCE/n).read_bytes()).hexdigest()
        for n in ['components/vfs/filesystemarchive.cpp','components/vfs/filesystemarchive.hpp']})
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': main()
