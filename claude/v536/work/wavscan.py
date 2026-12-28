import os,struct,sys,collections
G=r'H:\OpenMW PS3\openmw-ps3\reports\runtime\wp1711-v391-simulated-move-6411\portable\dev_hdd0\game\OMWP00010\USRDIR'
c=collections.Counter(); size=collections.Counter(); ex=collections.defaultdict(list); tails=collections.Counter()
def look(p):
    n=os.path.getsize(p)
    with open(p,'rb') as f: h=f.read(65536)
    if h[:4]!=b'RIFF' or h[8:12]!=b'WAVE': return 'not RIFF '+repr(h[:3]),0
    i=12; chunks=[]; fmt=None; data=None
    with open(p,'rb') as f:
        while i+8<=n:
            f.seek(i); t=f.read(8); s=struct.unpack('<I',t[4:])[0]; chunks.append((t[:4],s,i+8))
            if t[:4]==b'fmt ': fmt=struct.unpack('<HHIIHH',f.read(16)); fsize=s
            if t[:4]==b'data': data=(i+8,s)
            i+=8+s+(s&1)
    if not fmt or not data: return 'no fmt/data',0
    if fmt[0]!=1: return 'codec 0x%x'%fmt[0],data[1]
    if fmt[5]!=16: return '%d bit'%fmt[5],data[1]
    simple = data[0]==44 and fsize==16 and struct.unpack_from('<I',h,4)[0]==data[1]+36 and n==data[1]+44 and data[1]<=2*1024*1024
    if simple: return 'fast',data[1]
    why=[]
    if data[0]!=44: why.append('before:'+','.join(x[0].decode('latin1') for x in chunks if x[2]<data[0]))
    after=[x[0].decode('latin1') for x in chunks if x[2]>data[0]]
    if after: why.append('after:'+','.join(after))
    if data[1]>2*1024*1024: why.append('big')
    if data[0]+data[1]!=n and not after: why.append('size %d'%(n-data[0]-data[1]))
    return 'pcm16 '+' '.join(why),data[1]
roots=sys.argv[1:] or [G]
for root in roots:
    for d,_,fs in os.walk(root):
        for f in fs:
            if f.lower().endswith('.wav'):
                p=os.path.join(d,f)
                k,s=look(p); 
                rel=os.path.relpath(p,root); area='/'.join(rel.replace('\\','/').split('/')[:4])
                c[k]+=1; size[k]+=s
                if len(ex[k])<4: ex[k].append(rel)
for k,v in c.most_common(): print(v,round(size[k]/1e6,1),'MB',k,ex[k][:3])
