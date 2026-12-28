"""Function descriptor table of an OpenMW PS3 link: keep only the entries that a stored address names (5.37, saves about 1.25 MiB).

Taken from Codex's splitscreen/perf/lab/descriptors/compact.py (5.28), which stays as it is. Changed: no pinned 5.28 image, and
numbers that only look like table addresses are listed with the object they stand in.
5.39: a copy of claude/v537/opd/compact.py with one more such object.

Consume the original emitted relocations. Keep 24-byte descriptors intact.
Only data addresses change. Verify the final destination of each direct call,
including linker branch islands and TOC-based long branches. Reject new layouts.
"""
import argparse
import array
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

if not __debug__:
    raise RuntimeError('Descriptor checks require assertions')

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DIAG=ROOT/'openmw-ps3/artifacts/diagnostics'
PREFIX='psreal-balmora-delivery-v513-split520-'
EW='f843dd344aed4fc808e4afc06f7242b627203f27a6c05338a5a005adc517961b'
EH=ROOT/'claude/v504/eh/ehpack.py'
CODE=('.init','.text','.fini','.sceStub.text')
DATA=('.ctors','.data.rel.ro','.toc1','.rodata','.data','.got')
UNWIND=('.eh_frame','.eh_frame_hdr','.gcc_except_table')
CRT=7
STRIDE=24
NUMERIC=('norm2_nfc_data_extraData','ucase_props_exceptions','ucase_props_unfold',
         'propsTrie_index','duAppendBoxP11duDebugDrawffffffPKjE4inds',
         'propsVectorsTrie_index','propsVectors','ubidi_props_trieIndex','ucase_props_trieIndex',
         'aLawDecompressionTableE',   # OpenAL: 256 sound samples of 16 bits
         'ryuL11POW10_SPLITE',        # libstdc++, printing numbers: powers of ten in 64-bit words
         '10SlabDetail7ClassesE')     # 5.39: the allocator's block sizes, their reciprocals and counts per page


def sha(data):
    return sha256(data).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def signed(word, width):
    return (word ^ (1 << (width-1))) - (1 << (width-1))


def page(n):
    return (n+65535)&~65535


class Image:
    def __init__(self, buf):
        self.buf=buf
        h=struct.unpack_from('>16sHHIQQQIHHHHHH',buf)
        require(h[0][:7]==b'\x7fELF\x02\x02\x01' and h[1:4]==(2,21,1) and h[7:12]==(1,64,56,8,64),
                'Expected the PPU ELFv1 build')
        self.entry=h[4]
        self.phoff, self.shoff=h[5:7]
        self.segments=[struct.unpack_from('>IIQQQQQQ',buf,h[5]+i*56) for i in range(h[10])]
        self.sections=[struct.unpack_from('>IIQQQQIIQQ',buf,h[6]+i*64) for i in range(h[12])]
        self.names=[self.string(self.sections[h[13]],s[0]) for s in self.sections]
        self.tab=dict(zip(self.names,self.sections))
        require(len(self.tab)==len(self.names) and self.entry==self.tab['.rodata'][3],'Unexpected sections or CRT')
        self.lo=self.tab['.opd'][3]
        self.size=self.tab['.opd'][5]
        self.hi=self.lo+self.size
        self.base=self.tab['.opd'][4]
        self.toc=struct.unpack_from('>Q',buf,self.tab['.got'][4])[0]
        require(self.tab['.got'][3] <= self.toc < self.tab['.got'][3]+self.tab['.got'][5],
                'Unexpected TOC base')
        self.writable=self.segments[1]
        require(self.writable[:2]==(1,6) and self.writable[5]==self.writable[6]
                and self.writable[7]==65536,'Wrong load segment')
        require(self.size%STRIDE==0 and self.size>STRIDE*CRT and self.lo%8==0,'Unexpected descriptor stride')

    def string(self,s,start):
        p=s[4]+start
        return self.buf[p:self.buf.index(b'\0',p,s[4]+s[5])].decode('ascii')

    def part(self,name):
        s=self.tab[name]
        return self.buf[s[4]:s[4]+s[5]]

    def offset(self,name,va,width):
        s=self.tab[name]
        require(s[2]&2 and s[1]!=8 and s[3]<=va<=s[3]+s[5]-width,'Address outside '+name)
        return s[4]+va-s[3]

    def word(self,va):
        for name in CODE:
            s=self.tab[name]
            if s[3]<=va<=s[3]+s[5]-4:
                return struct.unpack_from('>I',self.buf,va+s[4]-s[3])[0]
        raise ValueError('Missing code at '+hex(va))

    def desc(self,value):
        require(self.lo<=value<self.hi and (value-self.lo)%STRIDE==0,'Invalid pointer into .opd')
        return struct.unpack_from('>QQQ',self.buf,self.base+value-self.lo)

    def destination(self,addr,ins,entry):
        require(ins>>26==18 and not ins&2,'Unexpected PPC relative branch')
        at=addr+signed(ins&0x3fffffc,26)
        if at==entry:
            return 'direct'
        b=self.word(at)
        if b>>26==18 and b&3==0 and at+signed(b&0x3fffffc,26)==entry:
            return 'island'
        if b>>16==0xe982 and not b&3 and self.word(at+4)==0x7d8903a6 and self.word(at+8)==0x4e800420:
            p=self.offset('.branch_lt',self.toc+signed(b&0xffff,16),8)
            if struct.unpack_from('>Q',self.buf,p)[0]==entry:
                return 'long'
        # the same with a table slot more than 32 KB from the TOC pointer: addis r12,r2,HIGH; ld r12,LOW(r12); mtctr r12; bctr
        c=self.word(at+4)
        if b>>16==0x3d82 and c>>16==0xe98c and not c&3 and self.word(at+8)==0x7d8903a6 and self.word(at+12)==0x4e800420:
            p=self.offset('.branch_lt',self.toc+signed(b&0xffff,16)*65536+signed(c&0xffff,16),8)
            if struct.unpack_from('>Q',self.buf,p)[0]==entry:
                return 'far'
        raise ValueError('Unverified branch via '+hex(at))

    def inspect(self):
        sym=self.tab['.symtab']
        require(sym[9]==24 and self.tab['.opd'][1]==1,'Missing symbols or original table')
        idx=self.names.index('.opd')
        refs={}
        control=Counter()
        crt={}
        target=struct.Struct('>Q').unpack_from
        for entry,toc,env in struct.iter_unpack('>QQQ',self.part('.opd')):
            require(entry%4==0 and toc==self.toc and not env,'Unexpected function metadata')
            self.word(entry)
        for s in self.sections:
            if s[1]!=4 or not self.sections[s[7]][2]&2:
                continue
            require(s[9]==24 and s[6]==self.names.index('.symtab'),'Unknown relocation format')
            name=self.names[s[7]]
            src=self.tab[name]
            base=src[4]-src[3]
            for at,i,kind,add in struct.iter_unpack('>QIIq',self.buf[s[4]:s[4]+s[5]]):
                sec,val=struct.unpack_from('>HQ',self.buf,sym[4]+i*24+6)
                if sec!=idx:
                    continue
                v=val+add
                code,_,_=self.desc(v)
                if kind==10 and name in CODE:
                    ins=struct.unpack_from('>I',self.buf,at+base)[0]
                    control[self.destination(at,ins,code)]+=1
                elif kind==38 and name in DATA:
                    off=self.offset(name,at,8)
                    require(at%8==0 and at not in refs and target(self.buf,off)[0]==v,
                            'Unexpected descriptor data relocation at '+hex(at))
                    refs[at]=(name,v)
                elif kind in (39,41,5,4) and name=='.text':
                    require(kind not in crt and v==self.lo+(CRT-1)*STRIDE,'Unexpected CRT relocation')
                    crt[kind]=at
                else:
                    raise ValueError('Unsupported function reference '+repr((name,kind,hex(at))))
        start=self.desc(self.lo+(CRT-1)*STRIDE)[0]
        require([crt[k]-start for k in (39,41,5,4)]==[46,50,58,62],'Unexpected startup reference')
        require(struct.unpack_from('>II',self.buf,self.tab['.rodata'][4])==(start,start),'Unknown entry point')
        require(sum(control.values())>500000 and len(refs)>100000 and
                {v[0] for v in refs.values()}==set(DATA),'Incomplete relocation coverage')
        return refs,dict(control)

    def owner(self,addr):
        """The symbols around an address, for a person to look at."""
        sym=self.tab['.symtab']
        strings=self.sections[sym[6]]
        found=[]
        for n,kind,_,si,va,size in struct.iter_unpack('>IBBHQQ',self.part('.symtab')):
            if va<=addr<va+max(size,1):
                found.append('%s (%d bytes, at +%d)'%(self.string(strings,n)[:90],size,addr-va))
        return ' | '.join(found[:4]) or 'no symbol'

    def coverage(self,refs):
        # Scan aligned words too. Some ICU and debug geometry constants happen
        # to spell an OPD address. Require a named numeric object for each one.
        sym=self.tab['.symtab']
        strings=self.sections[sym[6]]
        rid=self.names.index('.rodata')
        numeric=[]
        for n,kind,_,si,va,size in struct.iter_unpack('>IBBHQQ',self.part('.symtab')):
            if si!=rid or kind&15!=1 or size<4:
                continue
            label=self.string(strings,n)
            if any(label.endswith(x) for x in NUMERIC):
                numeric.append((va,va+size,label))
        constants=Counter()
        known=set()
        unknown=[]
        # The stock GOT includes biased .toc1 bases up to 32 KiB beyond
        # that section. They retain a .toc1 section relocation, and are
        # disjoint from the descriptor table under the trial layout.
        biased={}
        toc1=self.tab['.toc1']
        for at,i,kind,add in struct.iter_unpack('>QIIq',self.part('.rela.got')):
            si,val=struct.unpack_from('>HQ',self.buf,sym[4]+24*i+6)
            if self.names.index('.toc1')==si and kind==38 and val==toc1[3] and 0<=add-toc1[5]<32768:
                biased[at+4]=val+add
        for name,s in self.tab.items():
            if name in CODE+UNWIND+('.opd',) or not s[2]&2 or s[1]==8:
                continue
            words=array.array('I',self.part(name)[:s[5]&~3])
            if sys.byteorder=='little':
                words.byteswap()
            for i,w in enumerate(words):
                if not self.lo<=w<self.hi or (w-self.lo)%STRIDE:
                    continue
                addr=s[3]+4*i
                if refs.get(addr-4)==(name,w):
                    known.add(addr-4)
                    continue
                if name=='.got' and biased.get(addr)==w and self.tab['.got'][3]>=self.hi:
                    constants['toc1_bias']+=1
                    continue
                labels=[label for lo,hi,label in numeric if lo<=addr<=hi-4]
                if not (name=='.rodata' and len(labels)==1 and i and words[i-1]!=0):
                    unknown.append((name,addr,w,words[i-1] if i else 0,self.owner(addr)))
                    continue
                constants[labels[0]]+=1
        require(known==set(refs),'Data relocation does not describe a live slot')
        require(not unknown,'Unclassified descriptor-sized values:\n'+'\n'.join(
            '  %s 0x%x holds 0x%x, word before 0x%x, in %s'%row for row in unknown))
        return dict(constants)


def plan(raw):
    refs,calls=raw.inspect()
    numeric=raw.coverage(refs)
    keep={raw.lo+i*STRIDE for i in range(CRT)}|{v for _,v in refs.values()}
    move={old:raw.lo+i*STRIDE for i,old in enumerate(sorted(keep))}
    length=len(move)*STRIDE
    stats=dict(entries=raw.size//STRIDE, kept=len(move), typed_pointers=len(refs),
               relocated_pointers=sum(move[v]!=v for _,v in refs.values()),
               references=dict(Counter(name for name,_ in refs.values())), resolved_calls=calls,
               numeric_constants=numeric, table_bytes_removed=raw.size-length,
               prefix_bytes=CRT*STRIDE, unchanged_stride=STRIDE)
    return refs,move,stats


def verify_descriptors(raw, linked):
    # PSL1GHT sprxlinker writes the compact 32-bit entry and TOC pair into
    # the reserved third doubleword for calls through the console APIs.
    # The PPU still uses the two original 64-bit values. Verify both forms.
    for addr in range(raw.lo,raw.hi,STRIDE):
        code,toc,env=raw.desc(addr)
        require(not env and code<2**32 and toc<2**32 and
                linked.desc(addr)==(code,toc,(code<<32)|toc),'Unrecognised native OPD pair')


def rewrite(raw, stripped):
    refs,move,counts=plan(raw)
    s=Image(stripped)
    require((s.lo,s.hi,s.entry,s.toc)==(raw.lo,raw.hi,raw.entry,raw.toc),'OPD moved under strip')
    verify_descriptors(raw,s)
    require(all(s.part(name)==raw.part(name) for name in ('.init','.text','.fini','.branch_lt')),
            'Code changed after branch audit')
    p=s.writable
    require(s.hi==p[3]+p[6] and s.base+s.size==p[2]+p[5],'OPD must be last')
    for name,t in s.tab.items():
        if t[2]&2 and t[5] and name!='.opd':
            require(t[3]+t[5]<=s.lo or t[3]>=s.hi,'Overlay section '+name)
    for seg in s.segments:
        if seg!=p and seg[6]:
            require(seg[3]+seg[6]<=s.lo or seg[3]>=s.hi,'Unexpected segment overlap')
    out=bytearray(stripped)
    for addr,(name,v) in refs.items():
        pos=s.offset(name,addr,8)
        require(struct.unpack_from('>Q',out,pos)[0]==v,'Stale live pointer after strip')
        struct.pack_into('>Q',out,pos,move[v])
    new=len(move)*STRIDE
    delta=s.size-new
    limit=p[6]-delta
    for old,dest in move.items():
        at=s.base+dest-s.lo
        prev=s.base+old-s.lo
        out[at:at+STRIDE]=stripped[prev:prev+STRIDE]
    out[s.base+new:s.base+s.size]=bytes(delta)
    struct.pack_into('>QQ',out,s.phoff+56+32,limit,limit)
    struct.pack_into('>Q',out,s.shoff+s.names.index('.opd')*64+32,new)

    # Reverse the changes independently. Re-read each final slot and check
    # its entry, TOC and environment via the original and final ELF mappings.
    final=Image(out)
    require(final.hi==final.writable[3]+limit and final.size==new and
            final.part('.opd')[:CRT*STRIDE]==s.part('.opd')[:CRT*STRIDE],'Bad compact layout')
    verify=bytearray(out)
    destinations={}
    for addr,(name,old) in refs.items():
        pos=final.offset(name,addr,8)
        newptr=struct.unpack_from('>Q',out,pos)[0]
        require(s.desc(old)==final.desc(newptr) and destinations.setdefault(old,newptr)==newptr,
                'Function pointer changed identity')
        struct.pack_into('>Q',verify,pos,old)
    require(len(destinations)==len(set(destinations.values())),'Different function pointers were merged')
    for pos,n in ((s.base,s.size),(s.phoff+56+32,16),(s.shoff+s.names.index('.opd')*64+32,8)):
        verify[pos:pos+n]=stripped[pos:pos+n]
    require(verify==stripped,'Unrelated bytes changed')
    counts.update(segment_before=p[6],segment_after=limit,rounded_segment_saved=page(p[6])-page(limit),
                  paths_checked=len(destinations),dual_format_checks=s.size//STRIDE,raw_sha256=sha(raw.buf),
                  before_sha256=sha(stripped),packed_sha256=sha(out))
    return out,counts

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--audit',action='store_true')
    cli.add_argument('label')
    args=cli.parse_args()
    require(args.audit,'Run the read-only audit')
    folder=DIAG/(PREFIX+args.label)
    buf=(folder/'game.elf').read_bytes()
    require(sha(buf)==json.loads((folder/'result.json').read_bytes())['candidate_raw_sha256'],'Changed image')
    print(json.dumps(plan(Image(buf))[2],indent=2))


if __name__=='__main__':
    main()
