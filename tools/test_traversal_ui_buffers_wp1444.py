"""Actual UI buffer methods, real OSG lifetime, and a retained-buffer control."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'artifacts/diagnostics/wp1444-traversal-source-v14'
OUT = ROOT / 'artifacts/diagnostics/wp1444-ui-buffers-host-v1'
NAME = 'components/myguiplatform/myguirendermanager.cpp'


def main():
    OUT.mkdir(exist_ok=False)
    source = (SOURCE / NAME).read_text()
    a = source.index('    class OSGVertexBuffer :')
    b = source.index('    // ---------------------------------------------------------------------------', a)
    methods = source[a:b]
    header = r'''
#include <osg/Array>
#include <osg/BufferObject>
#include <osg/observer_ptr>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <vector>
#include <cassert>
namespace MyGUI {
struct Vertex { float x,y,z; unsigned colour; float u,v; };
struct IVertexBuffer {
 virtual ~IVertexBuffer()=default;
 virtual void setVertexCount(size_t)=0;
 virtual size_t getVertexCount() const=0;
 virtual Vertex* lock()=0;
 virtual void unlock()=0;
};
}
'''
    body = r'''
int main() {
 OSGVertexBuffer buffer;
 assert(buffer.lock()==nullptr);
 for(unsigned trip=0;trip<1024;++trip) {
  buffer.setVertexCount(32768);
  auto* vertex=buffer.lock(); assert(vertex);
  vertex[32767].x=42; buffer.unlock(); buffer.markUsed();
  // A queued frame may own the old data after the window has emptied.
  osg::ref_ptr<osg::Array> queued=buffer.getVertexArray();
  osg::ref_ptr<osg::VertexBufferObject> queuedVbo=buffer.getVertexBuffer();
  osg::observer_ptr<osg::Array> weak=queued;
  buffer.setVertexCount(0);
  assert(buffer.getVertexArray()==nullptr);
  assert(buffer.getVertexBuffer()==nullptr);
  assert(buffer.lock()==nullptr);
  assert(weak.valid());
  assert(reinterpret_cast<const MyGUI::Vertex*>(queued->getDataPointer())[32767].x==42);
  queued=nullptr; queuedVbo=nullptr;
  assert(!weak.valid());
  buffer.setVertexCount(6);
  vertex=buffer.lock(); assert(vertex); vertex[5].x=7; buffer.unlock();
  assert(buffer.getVertexCount()==6);
  assert(buffer.getVertexArray()->getTotalDataSize()==6*sizeof(MyGUI::Vertex));
  // An unchanged nonempty count must preserve cached geometry without lock.
  auto* cached=buffer.getVertexArray(); buffer.setVertexCount(6);
  assert(buffer.getVertexArray()==cached);
  assert(reinterpret_cast<const MyGUI::Vertex*>(cached->getDataPointer())[5].x==7);
 }
 std::puts("PASS empty_UI_buffer_release cycles=1024 queued_frame_preserved=1 cached_vertices_preserved=1");
}
'''
    osg = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    control = methods.replace('if (count == 0)', 'if (false)')
    rows = []
    for name, text in [('candidate', methods), ('retained-control', control)]:
        src = OUT / (name+'.cpp'); src.write_text(header+text+body)
        exe = OUT/name
        cmd = ['g++','-std=c++20','-O1','-g','-D__PSL1GHT__=1',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer',
            '-isystem',str(osg/'build-host/include'),'-isystem',str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(src),str(osg/'build-host/lib/libosg.a'),str(osg/'build-host/lib/libOpenThreads.a'),
            '-lGL','-pthread','-ldl','-o',str(exe)]
        subprocess.run(cmd,check=True)
        run=subprocess.run([str(exe)],capture_output=True,text=True)
        (OUT/(name+'.log')).write_text(run.stdout+run.stderr)
        assert run.returncode==0 if name=='candidate' else 'buffer.getVertexArray()==nullptr' in run.stderr, run.stderr
        rows.append(dict(name=name,command=cmd,returncode=run.returncode))
        print(name,run.returncode,run.stdout,flush=True)
    (OUT/'result.json').write_text(json.dumps(dict(passed=True,asan_ubsan=True,tests=rows,
        source_sha256={NAME:hashlib.sha256((SOURCE/NAME).read_bytes()).hexdigest()}),indent=2)+'\n')


if __name__=='__main__': main()
