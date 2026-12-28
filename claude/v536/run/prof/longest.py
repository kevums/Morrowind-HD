"""The longest frames of a recording and what ran in them.

python -B longest.py REC LINK [N frames] [min%] [--phase a,b] [--thread 0]
A frame is cut where the main thread returns to the top of the engine loop (a sample with OMW::Engine::frame's
first callee order restarting is not visible, so the cut is taken at the swap/flip call).
"""
import sys,bisect,collections,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols
from argparse import ArgumentParser
c=ArgumentParser();c.add_argument('rec');c.add_argument('link');c.add_argument('n',nargs='?',type=int,default=8);c.add_argument('least',nargs='?',type=float,default=6)
c.add_argument('--phase',default='');c.add_argument('--cut',default='GraphicsWindow.*swapBuffers|swapBuffersImplementation|osgViewer::ViewerBase::frame|flip');c.add_argument('--depth',type=int,default=30)
a=c.parse_args()
syms=symbols.load(a.link);st=[s[0] for s in syms]
def fn(x):
    i=bisect.bisect_right(st,x)-1
    return i if i>=0 and x<syms[i][0]+syms[i][1] else -1
from profile_names import clean
rows=[];other=[]
for l in open(a.rec):
    p=l.split()
    if len(p)<4 or '@' not in p[0] or p[1] not in '01':continue
    ph,t=p[0].rstrip('~?').split('@')
    if a.phase and ph not in a.phase.split(','):continue
    (rows if p[1]=='0' else other).append((float(t),ph,[fn(int(x,16)) for x in [p[2]]+p[4:]][::-1]))
cut={i for i,s in enumerate(syms) if re.search(a.cut,s[2])}
# frame cuts: first sample in the swap after a sample outside it
frames=[];cur=[];inside=False
for r in rows:
    now=any(f in cut for f in r[2])
    if now and not inside and cur:frames.append(cur);cur=[]
    inside=now;cur.append(r)
if cur:frames.append(cur)
frames.sort(key=lambda f:f[0][0]-f[-1][0])
for f in frames[:a.n]:
    total=len(f);print('\n=== %s at %.2f s, %.0f ms, %d samples'%(f[0][1],f[0][0],1000*(f[-1][0]-f[0][0]),total))
    kids=collections.defaultdict(collections.Counter)
    for _,_,s in f:
        path=()
        for x in s[:a.depth]:
            kids[path][x]+=1;path+=(x,)
    def show(path,depth):
        for x,v in kids[path].most_common():
            if 100*v/total<a.least:break
            if depth<a.depth:print('%s%5.1f%% %s'%('  '*min(depth,28),100*v/total,clean(syms[x][2]) if x>=0 else '?'))
            show(path+(x,),depth+1)
    show((),0)
