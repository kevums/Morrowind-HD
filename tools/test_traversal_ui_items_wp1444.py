"""Exercise actual MyGUI RenderItem and SubSkin visibility with real OSG buffers."""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/diagnostics'
OUT=ART/'wp1444-ui-items-host-v2'
BASE=Path('/home/kevums/.cache/openmw-ps3/wp485-mygui-minimal-toc/source/mygui-MyGUI3.4.3/MyGUIEngine/src')

def method(s,start,end): return s[s.index(start):s.index(end,s.index(start)+1)]
def digest(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=False)
    original=(BASE/'MyGUI_RenderItem.cpp').read_text()
    path=ART/'wp1444-ui-items-native-v2/MyGUI_RenderItem.cpp'
    changed=path.read_text()
    visibility=method((BASE/'MyGUI_SubSkin.cpp').read_text(),
        '\tvoid SubSkin::setVisible(', '\tvoid SubSkin::setAlpha(')
    prefix=(ART/'wp1444-ui-buffers-host-v1/candidate.cpp').read_text().split('int main()')[0]
    fixture=r'''
#define MYGUI_DEBUG_MODE 0
#define MYGUI_DEBUG_ASSERT(x,y) assert(x)
namespace MyGUI {
struct RenderItem;
struct IRenderTarget {
 unsigned calls=0;
 void doRender(IVertexBuffer* b, void*, size_t count) {
  auto* actual=static_cast<OSGVertexBuffer*>(b);
  assert(count==6 && actual->getVertexArray());
  auto* vertices=static_cast<const Vertex*>(actual->getVertexArray()->getDataPointer());
  assert(vertices[5].x==42); ++calls;
 }
};
struct Node { void outOfDate(RenderItem*); };
struct SubSkin {
 bool mVisible=true; Node* mNode=nullptr; RenderItem* mRenderItem=nullptr;
 void setVisible(bool);
 void doRender();
 void doManualRender(IVertexBuffer* b, void* t, size_t n);
};
struct RenderItem {
 OSGVertexBuffer storage;
 IVertexBuffer* mVertexBuffer=&storage;
 void* mTexture=this;
 IRenderTarget* mRenderTarget=nullptr;
 bool mCurrentUpdate=false, mOutOfDate=true, mManualRender=false;
 size_t mCountVertex=0,mLastVertexCount=0,mNeedVertexCount=32768;
 Vertex* mCurrentVertex=nullptr;
 std::vector<std::pair<SubSkin*,size_t>> mDrawItems;
 void renderToTarget(IRenderTarget*,bool);
};
void Node::outOfDate(RenderItem* r) { r->mOutOfDate=true; }
void SubSkin::doRender() {
 if(!mVisible) return;
 mRenderItem->mCurrentVertex[5].x=42;
 mRenderItem->mLastVertexCount=6;
}
void SubSkin::doManualRender(IVertexBuffer* b,void* t,size_t n) { mRenderItem->mRenderTarget->doRender(b,t,n); }
'''
    body=r'''
}
int main() {
 MyGUI::RenderItem item; MyGUI::Node node; MyGUI::IRenderTarget target;
 MyGUI::SubSkin widget; widget.mNode=&node;widget.mRenderItem=&item;
 item.mDrawItems.emplace_back(&widget,item.mNeedVertexCount);
 item.storage.setVertexCount(item.mNeedVertexCount);
 for(unsigned i=0;i<256;++i) {
  widget.setVisible(true); item.renderToTarget(&target,false);
  assert(item.mCountVertex==6 && item.storage.getVertexArray());
  const auto* cached=item.storage.getVertexArray();
  item.renderToTarget(&target,false); assert(item.storage.getVertexArray()==cached);
  const auto calls=target.calls;
  widget.setVisible(false); item.renderToTarget(&target,false);
  assert(item.mCountVertex==0 && !item.storage.getVertexArray());
  const auto released=OSGVertexBuffer::sReleasedBytes;
  for(unsigned hidden=0;hidden<128;++hidden) item.renderToTarget(&target,false);
  assert(target.calls==calls && OSGVertexBuffer::sReleasedBytes==released);
 }
 widget.setVisible(true); item.mManualRender=true;item.renderToTarget(&target,false);
 assert(item.mCountVertex==6 && item.storage.getVertexArray());
 item.renderToTarget(&target,true);
 std::puts("PASS hidden_UI_batch_cycles=256 cached_frames=32768 manual_render=1 forced_rebuild=1");
}
'''
    signature='\tvoid RenderItem::renderToTarget('
    end='\tvoid RenderItem::removeDrawItem('
    osg=Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
    rows=[]
    for name,text in [('candidate',changed),('retained-control',original),
        ('missing-restore-control',changed.replace('mVertexBuffer->setVertexCount(mNeedVertexCount);',''))]:
        src=OUT/(name+'.cpp'); src.write_text(prefix+fixture+visibility+method(text,signature,end)+body)
        cmd=['g++','-std=c++20','-O1','-g','-D__PSL1GHT__=1','-fsanitize=address,undefined','-fno-omit-frame-pointer',
            '-isystem',str(osg/'build-host/include'),'-isystem',str(osg/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            str(src),str(osg/'build-host/lib/libosg.a'),str(osg/'build-host/lib/libOpenThreads.a'),
            '-lGL','-pthread','-ldl','-o',str(OUT/name)]
        subprocess.run(cmd,check=True)
        run=subprocess.run([str(OUT/name)],capture_output=True,text=True)
        (OUT/(name+'.log')).write_text(run.stdout+run.stderr)
        assert run.returncode==0 if name=='candidate' else 'Assertion' in run.stderr,run.stderr
        rows.append(dict(name=name,command=cmd,returncode=run.returncode))
        print(name,run.returncode,run.stdout,flush=True)
    (OUT/'result.json').write_text(json.dumps(dict(passed=True,asan_ubsan=True,tests=rows,
        source_sha256=digest(path),visibility_source_sha256=digest(BASE/'MyGUI_SubSkin.cpp'),
        ui_buffer_source_sha256=digest(ART/'wp1444-traversal-source-v14/components/myguiplatform/myguirendermanager.cpp')),indent=2)+'\n')

if __name__=='__main__': main()
