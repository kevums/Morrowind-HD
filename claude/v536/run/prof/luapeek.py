"""Look inside a luaheap census: python -B luapeek.py FILE.heap tables      the big tables, their keys and who holds them
                                      python -B luapeek.py FILE.heap closures    C closures that are exact copies of each other"""
import sys,struct,collections
from luaheap import *
sys.stdout.reconfigure(encoding='utf-8')
h=Heap(sys.argv[1]);o=h.objects
def pairs(p):
    array,node,meta=o[p][2]
    for i in range(0,len(array)-15,16):
        if array[i+8]&15:yield ('[%d]'%(i//16+1),array[i+8],array[i:i+8])
    for i in range(0,len(node)-23,24):
        if node[i+8]&15:
            k=struct.unpack_from('>Q',node,i+16)[0];kt=node[i+9]
            name=h.text(k) if kt&15==4 else '<%s>'%(kt&63)
            yield (name,node[i+8],node[i:i+8])
holders=collections.defaultdict(list)
for p in h.live:
    for t in h.edges[p]:holders[t].append(p)
def name(p):
    r=o[p]
    if r[0]==TAB:
        ks=[k for k,_,_ in pairs(p)]
        return 'table %x (%d keys: %s)'%(p,len(ks),', '.join(sorted(ks)[:6]))
    return '%s %x'%(NAMES[r[0]],p)
if sys.argv[2]=='tables':
    big=sorted((p for p in h.live if o[p][0]==TAB),key=lambda p:-o[p][1])[:int(sys.argv[3]) if len(sys.argv)>3 else 30]
    for p in big:
        ks=list(pairs(p));kinds=collections.Counter(NAMES.get(t&63,{1:'false',17:'true',3:'integer',19:'float',2:'pointer'}.get(t&63,t&63)) for _,t,_ in ks)
        print('%7.1f KiB  %4d of %d slots, array %d  %s\n     keys %s\n     held by %s'%(o[p][1]/1024,len(ks),o[p][3][1],o[p][3][0],dict(kinds),', '.join(k[:28] for k,_,_ in ks[:9]),'; '.join(name(q)[:110] for q in holders[p][:4])))
else:
    same=collections.defaultdict(list)
    for p in h.live:
        if o[p][0]==CCL:
            ups=tuple((o[p][2][i+8]&63,o[p][2][i:i+8]) for i in range(0,len(o[p][2]),16))
            same[(o[p][3],ups)].append(p)
    n=sum(map(len,same.values()));print('C closures',n,'different',len(same),'bytes',sum(o[p][1] for v in same.values() for p in v),'bytes once',sum(o[v[0]][1] for v in same.values()))
    print(collections.Counter(len(v) for v in same.values()).most_common(12))
    c=collections.Counter()
    for (f,ups),v in same.items():c[tuple(NAMES.get(t,{2:'pointer',0:'nil',3:'integer',19:'float',1:'false',17:'true',22:'C function'}.get(t,t)) for t,_ in ups)]+=len(v)
    print(c.most_common(12))
    # sizes of tables with equal content
    eq=collections.defaultdict(list)
    canon={p:i for i,v in enumerate(same.values()) for p in v}
    for p in h.live:
        if o[p][0]==TAB and o[p][1]>1000:
            key=frozenset((k,t&63,canon.get(struct.unpack('>Q',v)[0],v) if t&63==CCL else v) for k,t,v in pairs(p))
            eq[key].append(p)
    dup=[v for v in eq.values() if len(v)>1]
    print('tables over 1000 bytes with equal content: %d groups, %d tables, %d bytes, once %d'%(len(dup),sum(map(len,dup)),sum(o[p][1] for v in dup for p in v),sum(o[v[0]][1] for v in dup)))
