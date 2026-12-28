"""What a function spends its time in (main thread): children directly under it and own-time leaves, excluding stacks
that also contain an excluded function.
    python -B callees.py <recording> <link> <phases|-> <function substring> [exclude substring,...]"""
import sys,collections,bisect,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols
rec,link,ph,want=sys.argv[1:5];excl=[e for e in (sys.argv[5].split(',') if len(sys.argv)>5 else []) if e]
syms=symbols.load(link);st=[s[0] for s in syms]
def fn(a):
    i=bisect.bisect_right(st,a)-1
    return i if i>=0 and a<syms[i][0]+syms[i][1] else -1
short=lambda i:'?' if i<0 else re.sub(r'\(anonymous namespace\)::','',syms[i][2])[:130]
phases=None if ph=='-' else set(ph.split(','))
lines=[l.split() for l in open(rec).read().split('\n')[1:] if l]
th=collections.Counter(int(l[1]) for l in lines)
eng={i for i,s in enumerate(syms) if s[2].startswith('OMW::Engine::')}
best=max(th,key=lambda t:sum(1 for l in lines[:200000] if int(l[1])==t and any(fn(int(x,16)) in eng for x in l[4:])))
N=0;child=collections.Counter();leaf=collections.Counter();tot=0
for l in lines:
    if int(l[1])!=best or (phases and l[0].split('@')[0] not in phases):continue
    N+=1
    f=fn(int(l[2],16));lr=fn(int(l[3],16));ch=[fn(int(x,16)) for x in l[4:]]
    stack=[f]
    if lr!=f and lr>=0 and (not ch or ch[0]!=lr):stack.append(lr)
    stack+=ch
    names=[syms[x][2] if x>=0 else '' for x in stack]
    if any(e in n for n in names for e in excl):continue
    idx=[i for i,n in enumerate(names) if want in n]
    if not idx:continue
    i=max(idx);tot+=1
    child[short(stack[i-1]) if i>0 else '(own)']+=1;leaf[short(stack[0])]+=1
print('samples',N,'in',want,tot,'%.2f%%'%(100*tot/max(1,N)))
print('-- direct children');[print('%6.2f%% %s'%(100*n/N,k)) for k,n in child.most_common(25)]
print('-- leaves');[print('%6.2f%% %s'%(100*n/N,k)) for k,n in leaf.most_common(30)]
