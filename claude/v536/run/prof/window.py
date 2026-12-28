"""What both script threads did between two moments of a recording.

python -B window.py REC LINK FROM TO [least%] [--thread 0|1] [--skip N levels] [--depth N]
Finds the longest frames too: python -B window.py REC LINK frames [n] [--phase a,b]
"""
import sys,bisect,collections,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols
from profile_names import clean
from argparse import ArgumentParser
c=ArgumentParser();c.add_argument('rec');c.add_argument('link');c.add_argument('a');c.add_argument('b',nargs='?');c.add_argument('least',nargs='?',type=float,default=4)
c.add_argument('--thread',default='0');c.add_argument('--depth',type=int,default=34);c.add_argument('--phase',default='');c.add_argument('--root',default='')
a=c.parse_args()
syms=symbols.load(a.link);st=[s[0] for s in syms]
def fn(x):
    i=bisect.bisect_right(st,x)-1
    return i if i>=0 and x<syms[i][0]+syms[i][1] else -1
def load(thread):
    out=[]
    for l in open(a.rec):
        p=l.split()
        if len(p)<4 or '@' not in p[0] or p[1]!=thread:continue
        ph,t=p[0].rstrip('~?').split('@')
        out.append((float(t),ph,p))
    return out
if a.a=='frames':
    swap={i for i,s in enumerate(syms) if re.search('MWLua::Worker::allowUpdate',s[2])}
    rows=load('0');frames=[];start=None;inside=False
    for t,ph,p in rows:
        now=any(fn(int(x,16)) in swap for x in p[4:])
        if now and not inside:
            if start is not None:frames.append((t-start[0],start[0],t,start[1]))
            start=(t,ph)
        inside=now
    want=a.phase.split(',') if a.phase else None
    frames=[f for f in frames if not want or f[3] in want]
    for d,x,y,ph in sorted(frames,reverse=True)[:int(a.b or 20)]:print('%7.0f ms  %.2f %.2f  %s'%(1000*d,x,y,ph))
    raise SystemExit
lo,hi=float(a.a),float(a.b)
f=[[fn(int(x,16)) for x in [p[2]]+p[4:]][::-1] for t,ph,p in load(a.thread) if lo<=t<=hi]
if a.root:
    g=[]
    for s in f:
        k=next((i for i,x in enumerate(s) if x>=0 and a.root in syms[x][2]),None)
        if k is not None:g.append(s[k:])
    print('%.1f%% of the window is under %s'%(100*len(g)/max(len(f),1),a.root));base=len(f);f=g
else:base=len(f)
kids=collections.defaultdict(collections.Counter)
for s in f:
    path=()
    for x in s[:a.depth]:kids[path][x]+=1;path+=(x,)
def show(path,depth):
    for x,v in kids[path].most_common():
        if 100*v/base<a.least:break
        only=len(kids[path+(x,)])==1 and kids[path+(x,)].most_common(1)[0][1]>=.97*v
        if not only:print('%s%5.1f%% %s'%('  '*depth,100*v/base,clean(syms[x][2]) if x>=0 else '?'))
        show(path+(x,),depth+(not only))
print('%d samples'%base);show((),0)
