"""Call tree, callers and callees from a sampler.py recording.

    profile_tree.py <recording> <link> tree [min%] [root substring] [depth]
    profile_tree.py <recording> <link> callers <function substring> [levels]
    profile_tree.py <recording> <link> under <function substring>          own time of everything below it
    optional: --phase a,b   --range 0.2,0.8 (part of the recording)
"""
import sys,json,bisect,collections,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols
A=[a for a in sys.argv[1:]];opt={}
for o in('--phase','--range','--thread'):
    if o in A:i=A.index(o);opt[o]=A[i+1];del A[i:i+2]
rec,link,mode=A[:3];rest=A[3:]
syms=symbols.load(link);st=[s[0] for s in syms]
def fn(a):
    i=bisect.bisect_right(st,a)-1
    return i if i>=0 and a<syms[i][0]+syms[i][1] else -1
def clean(n):
    n=re.sub(r'\(anonymous namespace\)::','',n)
    # drop the argument list
    d=0;cut=len(n)
    for i,c in enumerate(n):
        if c=='<':d+=1
        elif c=='>' and n[i-1]!='-':d-=1
        elif c=='(' and d==0 and i>0 and not n[:i].endswith('operator'):cut=i;break
    s=n[:cut];tail=' '+n[n.rindex('{lambda'):][:30] if '{lambda' in n and '{lambda' not in s else ''
    return (s+tail)[:140]
name={-1:'(unknown)'}
def nm(i):
    if i not in name:name[i]=clean(syms[i][2])
    return name[i]
T=opt.get('--thread','0');S=[]
with open(rec) as f:
    next(f)
    for l in f:
        p=l.split()
        if len(p)<4 or p[1]!=T:continue
        if '--phase' in opt and p[0].split('@')[0] not in opt['--phase'].split(','):continue
        S.append(p)
if '--range' in opt:
    a,b=map(float,opt['--range'].split(','));S=S[int(a*len(S)):int(b*len(S))]
def stack(p):
    f=fn(int(p[2],16));lr=fn(int(p[3],16));ch=[fn(int(x,16)) for x in p[4:]];s=[f]
    if lr!=f and lr>=0 and (not ch or ch[0]!=lr):s.append(lr)
    return s+ch
ST=[stack(p) for p in S];N=len(ST);print('samples',N)
def collapse(s):
    o=[]
    for x in s:
        if not o or o[-1]!=x:o.append(x)
    return o
if mode=='tree':
    mn=float(rest[0]) if rest else 1;root=rest[1] if len(rest)>1 else 'OMW::Engine::frame';depth=int(rest[2]) if len(rest)>2 else 60
    tree=lambda:[0,0,collections.defaultdict(tree)]
    R=tree();cnt=0
    for s in ST:
        s=collapse(s)[::-1];k=next((i for i,x in enumerate(s) if root in nm(x)),None)
        if k is None:continue
        cnt+=1;t=R
        for x in s[k:]:
            t=t[2][nm(x)];t[0]+=1
        t[1]+=1
    print('under',root,'%.1f%%'%(100*cnt/N))
    def show(t,d):
        for k,c in sorted(t[2].items(),key=lambda x:-x[1][0]):
            p=100*c[0]/N
            if p<mn or d>depth:continue
            # merge single-child chains
            chain=[k]
            while True:
                big=[(a,b) for a,b in c[2].items() if 100*b[0]/N>=mn]
                if len(big)==1 and big[0][1][0]>=.93*c[0] and len(chain)<12:k,c=big[0];chain.append(k)
                else:break
            print('%s%5.1f%% %s%s'%('  '*d,p,' > '.join(x[:70] for x in (chain if len(chain)<4 else [chain[0],'...',chain[-1]])),'' if 100*c[1]/N<mn/2 else '   (itself %.1f%%)'%(100*c[1]/N)))
            show(c,d+1)
    show(R,0)
elif mode=='callers':
    q=rest[0];lv=int(rest[1]) if len(rest)>1 else 3;C=collections.Counter();tot=0
    for s in ST:
        s=collapse(s)
        if q in nm(s[0]) and (not q.startswith('=') or nm(s[0])==q[1:]):tot+=1;C[' < '.join(nm(x)[:80] for x in s[1:1+lv])]+=1
    print(q,'own time %.2f%%'%(100*tot/N))
    for k,n in C.most_common(30):print('%5.2f%%  %s'%(100*n/N,k))
elif mode=='under':
    q=rest[0];C=collections.Counter();D=collections.Counter();tot=0
    for s in ST:
        s=collapse(s);k=next((i for i in range(len(s)-1,-1,-1) if q in nm(s[i])),None)
        if k is None:continue
        tot+=1;C[nm(s[0])]+=1
        if k>0:D[nm(s[k-1])]+=1
        else:D['(itself)']+=1
    print(q,'including calls %.2f%%'%(100*tot/N));print(' directly called:')
    for k,n in D.most_common(25):print('  %5.2f%%  %s'%(100*n/N,k))
    print(' own time below it:')
    for k,n in C.most_common(30):print('  %5.2f%%  %s'%(100*n/N,k))
