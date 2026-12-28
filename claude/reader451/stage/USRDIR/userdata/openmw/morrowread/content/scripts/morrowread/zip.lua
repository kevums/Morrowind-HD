-- Random access to ordinary EPUB ZIP members. Only the active text member is
-- inflated. Work yields to the caller between bounded batches on the PS3.
local M = {}
local function u16(s, p)
    local a,b = s:byte(p,p+1)
    assert(b, 'Incomplete ZIP header')
    return a + b*256
end
local function u32(s, p)
    return u16(s,p) + u16(s,p+2)*65536.0
end
local function exact(f,n)
    if n == 0 then return '' end
    local s = f:read(n)
    assert(s and #s == n, 'Incomplete ZIP member')
    return s
end
function M.directory(f, tick)
    local size = assert(f:seek('end',0))
    local tailSize = math.min(65557,size)
    assert(f:seek('set',size-tailSize))
    local tail = exact(f,tailSize)
    local p = #tail-21
    while p > 0 do
        if tail:sub(p,p+3) == 'PK\5\6' and p+21+u16(tail,p+20) == #tail then break end
        p = p-1
        if p%512 == 0 then tick() end
    end
    assert(p > 0 and u32(tail,p+4)==0, 'Unsupported or damaged ZIP archive')
    local count, start, length = u16(tail,p+10), u32(tail,p+16), u32(tail,p+12)
    assert(count <= 12000 and start+length <= size-tailSize+p-1, 'Invalid ZIP directory')
    assert(f:seek('set',start))
    local entries = {}
    for i=1,count do
        local h = exact(f,46)
        assert(h:sub(1,4)=='PK\1\2', 'Invalid ZIP directory entry')
        local n = u16(h,29)
        assert(n <= 2048, 'EPUB filename too long')
        local name = exact(f,n)
        entries[name] = {offset=u32(h,43), compressed=u32(h,21), size=u32(h,25),
            method=u16(h,11), encrypted=u16(h,9)%2==1, crc=u32(h,17)}
        assert(f:seek('cur',u16(h,31)+u16(h,33)))
        if i%12==0 then tick() end
    end
    return entries
end

-- Canonical Huffman codes are transmitted most significant bit first within
-- the little endian bit stream (RFC 1951, section 3.1.1).
local function tree(lengths)
    local count,nextCode,map = {},{},{}
    for _,n in ipairs(lengths) do
        if n>0 then count[n]=(count[n] or 0)+1 end
    end
    local code=0
    for n=1,15 do
        code=(code+(count[n-1] or 0))*2
        assert(code+(count[n] or 0) <= 2^n, 'Invalid Huffman tree')
        nextCode[n]=code
    end
    for i,n in ipairs(lengths) do
        if n>0 then
            map[2^n+nextCode[n]]=i-1
            nextCode[n]=nextCode[n]+1
        end
    end
    return map
end
local fixedLit,fixedDist
local lengthBase={3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258}
local distanceBase={1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577}
local function inflate(data, expected, tick)
    local pos,buf,bits=1,0,0
    local function take(n)
        while bits<n do
            local b=data:byte(pos)
            assert(b, 'Truncated DEFLATE stream')
            pos=pos+1
            buf=buf+b*2^bits
            bits=bits+8
        end
        local v=buf%2^n
        buf=math.floor(buf/2^n)
        bits=bits-n
        return v
    end
    local function symbol(t)
        local key=1
        for _=1,15 do
            key=key*2+take(1)
            if t[key] ~= nil then return t[key] end
        end
        error('Invalid DEFLATE code')
    end
    local ring,chunk,parts,total={},{},{},0
    local function emit(c)
        assert(total<expected, 'Incorrect EPUB member size')
        ring[total%32768]=c
        total=total+1
        chunk[#chunk+1]=string.char(c)
        if #chunk==384 then
            parts[#parts+1]=table.concat(chunk)
            chunk={}
            tick()
        end
    end
    local done
    repeat
        done=take(1)==1
        local kind=take(2)
        if kind==0 then
            take(bits%8)
            local n=take(16)
            assert(take(16)==65535-n, 'Invalid stored block')
            for _=1,n do emit(take(8)) end
        else
            local lit,dist
            if kind==1 then
                if not fixedLit then
                    local lens,ds={},{}
                    for i=0,287 do lens[i+1]=i<144 and 8 or i<256 and 9 or i<280 and 7 or 8 end
                    for i=1,32 do ds[i]=5 end
                    fixedLit,fixedDist=tree(lens),tree(ds)
                end
                lit,dist=fixedLit,fixedDist
            elseif kind==2 then
                local nl,nd,nc=take(5)+257,take(5)+1,take(4)+4
                assert(nl<=286, 'Invalid DEFLATE alphabet')
                local order={16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15}
                local lens={}
                for i=1,19 do lens[i]=0 end
                for i=1,nc do lens[order[i]+1]=take(3) end
                local codes=tree(lens)
                lens={}
                while #lens<nl+nd do
                    local c=symbol(codes)
                    if c<16 then lens[#lens+1]=c
                    else
                        local value=0
                        if c==16 then value=assert(lens[#lens], 'Missing previous code') end
                        local rep=c==16 and take(2)+3 or c==17 and take(3)+3 or take(7)+11
                        assert(#lens+rep<=nl+nd,'Invalid code run')
                        for _=1,rep do lens[#lens+1]=value end
                    end
                end
                local ds={}
                for i=1,nd do ds[i]=lens[nl+i]; lens[nl+i]=nil end
                assert(lens[257]>0, 'Missing end of block')
                lit,dist=tree(lens),tree(ds)
            else error('Reserved DEFLATE block') end
            while true do
                local c=symbol(lit)
                if c<256 then emit(c)
                elseif c==256 then break
                else
                    local k=c-256
                    local run=assert(lengthBase[k], 'Invalid match length') + take(k==29 and 0 or math.max(0,math.floor((k-5)/4)))
                    local d=symbol(dist)
                    local back=assert(distanceBase[d+1], 'Invalid match distance')+take(math.max(0,math.floor(d/2)-1))
                    assert(back<=total,'Invalid backward reference')
                    for _=1,run do emit(ring[(total-back)%32768]) end
                end
            end
        end
        tick()
    until done
    assert(total==expected, 'Incorrect EPUB member size')
    parts[#parts+1]=table.concat(chunk)
    return table.concat(parts)
end
local crcTable={}
local bxor=require('openmw.util').bitXor
for i=0,255 do
    local c=i
    for _=1,8 do c=bxor(math.floor(c/2),c%2==0 and 0 or 0xedb88320)%4294967296.0 end
    crcTable[i]=c
end
function M.read(f,entries,name,tick)
    local e=assert(entries[name], 'Missing EPUB member: '..name)
    assert(not e.encrypted, 'Encrypted EPUB text is unsupported')
    assert(e.size<=2*1024*1024 and e.compressed<=3*1024*1024, 'EPUB chapter exceeds 2 MiB')
    assert(f:seek('set',e.offset))
    local h=exact(f,30)
    assert(h:sub(1,4)=='PK\3\4', 'Invalid ZIP member')
    assert(f:seek('cur',u16(h,27)+u16(h,29)))
    local bytes=exact(f,e.compressed)
    if e.method==8 then bytes=inflate(bytes,e.size,tick)
    else assert(e.method==0 and #bytes==e.size,'Unsupported ZIP compression') end
    local crc=0xffffffff
    for i=1,#bytes do
        crc=bxor(math.floor(crc/256),crcTable[bxor(crc%256,bytes:byte(i))])%4294967296.0
        if i%2048==0 then tick() end
    end
    assert(4294967295.0-crc==e.crc, 'EPUB member checksum failed')
    return bytes
end
return M
