"""Function address table of a linked game, from its linker map (one section per function). Cached as <link>/… next to this file.

symbols.load(<link folder>) -> (sorted start addresses, sizes, names, library names)
"""
import re,sys,json,bisect,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def build(link):
    out=[];pend=None;inmap=False
    with open(Path(link)/'game.map',errors='replace') as f:
        for l in f:
            if not inmap:
                if l.startswith('Linker script and memory map'):inmap=True
                continue
            if pend:
                m=re.match(r'^\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.*)$',l)
                if m and int(m[1],16) and int(m[2],16):out.append((int(m[1],16),int(m[2],16),pend,m[3].strip()))
                pend=None;continue
            if not l.startswith(' .text'):continue
            m=re.match(r'^ (\.text\S*)\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.*)$',l)
            if m:
                if int(m[2],16) and int(m[3],16):out.append((int(m[2],16),int(m[3],16),m[1],m[4].strip()))
            elif re.match(r'^ (\.text\S*)\s*$',l):pend=l.split()[0]
    out.sort()
    rows=[]
    for a,s,n,p in out:
        n=re.sub(r'^\.text\.?(unlikely\.|startup\.|hot\.|exit\.)?','',n) or '(file)'
        m=re.search(r'([^/]+\.a)\(([^)]+)\)',p) or re.search(r'()([^/]+)$',p)
        rows.append((a,s,n,(m[1]+':' if m[1] else '')+m[2]))
    return rows
def load(link):
    link=Path(link);c=HERE/('symbols-%s.json'%link.name)
    if not c.exists():
        rows=build(link);names=sorted({r[2] for r in rows})
        tmp=HERE/'symbols.tmp';tmp.write_text('\n'.join(names),newline='\n')
        # c++filt lives in WSL
        w='/mnt/'+str(tmp)[0].lower()+str(tmp)[2:].replace('\\','/')
        d=subprocess.run(['wsl.exe','-e','bash','-lc',"c++filt < '%s'"%w],capture_output=True).stdout.decode('utf-8','replace').split('\n')
        tmp.unlink();dem=dict(zip(names,d))
        c.write_text(json.dumps([(a,s,dem.get(n,n),p) for a,s,n,p in rows]))
    return json.loads(c.read_text())
if __name__=='__main__':
    r=load(sys.argv[1]);print(len(r),hex(r[0][0]),hex(r[-1][0]));print(r[1000],r[50000])
