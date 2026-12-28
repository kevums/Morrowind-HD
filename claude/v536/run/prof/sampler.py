"""Outside sampler for the game running in RPCS3's static interpreter: reads each guest thread's program counter and call
stack from the emulator's memory (read only, the game is never paused) and stores them for profile.py.

    python -B sampler.py <link folder> <output file> [seconds] [--all-threads]

Needs the emulator to be running already. The interpreter spends about the same host time on every guest instruction, so
a profile from here counts executed instructions; it does not show cache misses, which cost extra time on the console.
"""
import ctypes,ctypes.wintypes as W,struct,sys,time,json,os,re,bisect,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import symbols
# opus-work 2026-12-22 copy: phases come from the [P536] step lines, the Lua worker is sampled as often as the main thread (thread 1).
link=Path(sys.argv[1]);out=Path(sys.argv[2]);secs=float(sys.argv[3]) if len(sys.argv)>3 and sys.argv[3][0]!='-' else 600
PORT=Path('H:/OpenMW PS3/openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable')
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.restype=W.HANDLE
k.ReadProcessMemory.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
class MBI(ctypes.Structure):
    _fields_=[('BaseAddress',ctypes.c_uint64),('AllocationBase',ctypes.c_uint64),('AllocationProtect',W.DWORD),('a',W.DWORD),('RegionSize',ctypes.c_uint64),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD),('b',W.DWORD)]
k.VirtualQueryEx.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.POINTER(MBI),ctypes.c_size_t];k.VirtualQueryEx.restype=ctypes.c_size_t
def pid():
    o=subprocess.run(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/FO','CSV','/NH'],capture_output=True,text=True).stdout
    m=re.search(r'"rpcs3.exe","(\d+)"',o);return int(m[1]) if m else 0
P=pid();assert P,'the emulator is not running'
H=k.OpenProcess(0x0410,False,P);assert H,ctypes.get_last_error()
got=ctypes.c_size_t()
def rd(a,n):
    b=ctypes.create_string_buffer(n)
    return b.raw[:got.value] if k.ReadProcessMemory(H,ctypes.c_void_p(a),b,n,ctypes.byref(got)) else b''
BASE=0x300000000
syms=symbols.load(link);starts=[s[0] for s in syms];T0=starts[0];T1=syms[-1][0]+syms[-1][1]
# The table of contents pointers come from the function descriptors (entry, toc) in the image.
sec=subprocess.run(['wsl.exe','-e','bash','-lc',"~/.local/ps3dev-gcc13-wp1064-os/ppu/bin/powerpc64-ps3-elf-readelf -S -W '%s'"%('/mnt/h'+str((link/'game.elf').resolve()).replace('\\','/')[2:])],capture_output=True).stdout.decode('utf-8','replace')
m=re.search(r'\.opd\s+\S+\s+([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)',sec);opd,ops=int(m[1],16),int(m[3],16)
g=rd(BASE+opd,ops);assert len(g)==ops,'guest image not mapped yet'
tocs={}
for i in range(0,ops-23,24):
    e,t=struct.unpack_from('>QQ',g,i)
    if T0<=e<T1:tocs[t]=tocs.get(t,0)+1
tocs=[t for t,n in sorted(tocs.items(),key=lambda x:-x[1])[:8]];print('toc values',[hex(t) for t in tocs],flush=True)
def scan():
    found={};a=0;mb=MBI()
    pats=[struct.pack('<Q',t) for t in tocs]
    while k.VirtualQueryEx(H,ctypes.c_void_p(a),ctypes.byref(mb),ctypes.sizeof(mb)):
        b,n=mb.BaseAddress,mb.RegionSize;a=b+n
        if mb.State!=0x1000 or mb.Protect&0x101 or not mb.Protect&0x44 or BASE<=b<BASE+0x300000000 or n>0x40000000:
            if a>=0x7fffffff0000:break
            continue
        for off in range(0,n,0x1000000):
            d=rd(b+off,min(0x1000000,n-off))
            for pat in pats:
                i=d.find(pat)
                while i>=0:
                    if i%8==0 and i>=16 and i+240<=len(d):
                        r=struct.unpack_from('<32Q',d,i-16)
                        if 0xD0000000<=r[1]<0xE0000000 and r[1]%16==0 and r[13]<1<<32 and r[13]:found[b+off+i-16]=r
                    i=d.find(pat,i+8)
        if a>=0x7fffffff0000:break
    return found
def locate(tries=40):
    for _ in range(tries):
        c=scan();th={}
        for adr in c:
            # gpr 256, fpr 256, vr 512, cr 32, fpscr, then lr, ctr, vrsave, cia
            d=rd(adr,0x480)
            if len(d)<0x480:continue
            for o in range(0x420,0x460,8):
                lr,ctr=struct.unpack_from('<QQ',d,o);vs,cia=struct.unpack_from('<II',d,o+16)
                if (T0<=lr<T1 or lr>>32==0) and T0<=cia<T1+0x1000000 and cia%4==0 and ctr>>32==0 and vs in(0xffffffff,):th[adr]=(o,hex(cia));break
        if th:return th
        time.sleep(1)
    return {}
t=time.time();TH=locate();print('threads',len(TH),'in %.1f s'%(time.time()-t),{hex(a):v for a,v in TH.items()},flush=True)
assert TH,'no guest threads found'
def walk(sp,limit=250):
    """Return addresses up the back chain. A frame whose return address was not saved yet (or never is) is skipped."""
    chain=[];buf=rd(BASE+sp,0x6000);b0=sp
    if len(buf)<24:buf=rd(BASE+sp,0x1000)
    for _ in range(limit):
        if not b0<=sp<=b0+len(buf)-24:
            buf=rd(BASE+sp,0x1000);b0=sp
            if len(buf)<24:break
        nx=struct.unpack_from('>Q',buf,sp-b0)[0]
        if nx<=sp or nx>=0xE0000000 or nx%16 or nx-sp>0x100000:break
        if not b0<=nx<=b0+len(buf)-24:
            buf=rd(BASE+nx,0x1000);b0=nx
            if len(buf)<24:break
        lr=struct.unpack_from('>Q',buf,nx-b0+16)[0]
        if T0<=lr<T1:chain.append(lr)
        sp=nx
    return chain
engs={i for i,x in enumerate(syms) if x[2].startswith('OMW::Engine::')}
def fn(a):
    i=bisect.bisect_right(starts,a)-1
    return i if i>=0 and a<syms[i][0]+syms[i][1] else -1
root={}
def rooted(c):
    for a in reversed(c[-4:]):
        if a not in root:root[a]=fn(a) in engs
        if root[a]:return True
    return False
def rescue(sp):
    """The newest frame was gone before its memory was read: look upward for the first frame that leads to the engine."""
    buf=rd(BASE+sp,0x2000)
    for o in range(0,len(buf)-24,16):
        nx=struct.unpack_from('>Q',buf,o)[0]
        if sp+o<nx<sp+o+0x2000 and nx%16==0:
            c=walk(sp+o)
            if rooted(c):return c
    return None
votes={a:0 for a in TH}
for _ in range(60):
    for a in TH:
        d=rd(a,0x480);votes[a]+=any(fn(c) in engs for c in walk(struct.unpack_from('<Q',d,8)[0]))
    time.sleep(.01)
MAIN=max(votes,key=votes.get);print('main thread',hex(MAIN),'votes',votes[MAIN],flush=True)
k.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,ctypes.c_void_p,W.DWORD,W.DWORD,W.HANDLE];k.CreateFileW.restype=W.HANDLE
import msvcrt
def shared(path):
    h=k.CreateFileW(str(path),0x80000000,7,None,3,0x80,None)
    if h in(None,ctypes.c_void_p(-1).value):raise OSError
    return os.fdopen(msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY),'rb')
tty=PORT/'log/TTY.log';pos=0;phase='?';f=open(out,'w',encoding='ascii');n=0;t0=time.time();nt=0;last=0
lost=dead=0
f.write(json.dumps({'link':str(link),'threads':[hex(a) for a in TH]})+'\n')
wvotes={a:0 for a in TH}
worker={i for i,x in enumerate(syms) if x[2].startswith(('MWLua::Worker::run','MWLua::LuaManager::update()'))}
for _ in range(400):
    for a in TH:
        if a!=MAIN:
            d=rd(a,0x480)
            if len(d)==0x480:wvotes[a]+=any(fn(c) in worker for c in walk(struct.unpack_from('<Q',d,8)[0]))
    time.sleep(.004)
WORK=max(wvotes,key=wvotes.get);print('Lua worker',hex(WORK),'votes',wvotes[WORK],flush=True)
# Script stacks go to a second file: F <id> <first line> <source>, then S <phase@time> <thread> <pc> <id:line> ...
import luastack
lua=luastack.Reader(rd,BASE,link);print('Lua state',hex(lua.L),flush=True)
LF=open(str(out)+'.lua','w',encoding='utf-8') if lua.L else None;shown=0
core={i for i,x in enumerate(syms) if x[2].startswith(('luaV_execute','luaD_','lua_pcall','luaV_finish'))}
inlua={}
def runs_lua(c):
    for a in c:
        if a not in inlua:inlua[a]=fn(a) in core
        if inlua[a]:return True
    return False
order=[MAIN,WORK]+[a for a in TH if a not in(MAIN,WORK)];names={a:i for i,a in enumerate(order)}
while time.time()-t0<secs:
    now=time.time()
    if now>nt:
        nt=now+.25
        try:
            with shared(tty) as l:
                l.seek(0,2);e=l.tell()
                if e<pos:pos=0
                l.seek(pos);new=l.read(e-pos).decode('utf-8','replace');pos=e
            for x in re.findall(r'\[P536\] STEP \d+ (?:drive|board|release|view|pose|report|wait) ?(\w*)',new):phase=x;print('%.1f s phase %s, %d samples'%(now-t0,x,n),flush=True)
        except OSError:pass
    for a in (order if n%25==0 else order[:2]):
        d=rd(a,0x480)
        if len(d)<0x480:f.close();LF and LF.close();print('emulator gone');sys.exit(0)
        o=TH[a][0];sp=struct.unpack_from('<Q',d,8)[0];lr=struct.unpack_from('<Q',d,o)[0];cia=struct.unpack_from('<I',d,o+20)[0]
        c=walk(sp);mark=''
        if a==MAIN and not rooted(c):
            c2=rescue(sp);lost+=1
            if c2 is None:mark='?';dead+=1
            else:c=c2;mark='~'
        f.write('%s@%.2f%s %d %x %x %s\n'%(phase,now-t0,mark,names[a],cia,lr,' '.join('%x'%x for x in c)))
        if LF and names[a]<2 and (runs_lua(c[:40]) or runs_lua([cia,lr])):
            s=lua.stack()
            while shown<len(lua.functions):
                LF.write('F %d %d %s\n'%(shown,lua.functions[shown][1],lua.functions[shown][0].replace('\n',' ')[:200]));shown+=1
            LF.write('S %s@%.2f %d %x %s\n'%(phase,now-t0,names[a],cia,' '.join('%d:%d'%x for x in s)))
    n+=1
    time.sleep(.001)
f.close();print('broken tops',lost,'of which without any root',dead);print('samples',n,'in %.0f s'%(time.time()-t0))
