local metrics=require('scripts.morrowread.printmetrics')
local M={}
local floor=math.floor
local bodyWidth=296
local function glyph(cp)
    return metrics[cp] or metrics[0xfffd] or metrics[63]
end
local function advance(cp,size)
    return glyph(cp)[2]*size/640
end
local function nextChar(text,i)
    local a,b,c,d=text:byte(i,i+3)
    if a<128 then return a,1 end
    local function cont(v) return v and v>=128 and v<192 end
    if a<194 or not cont(b) then error('Invalid UTF-8 in EPUB chapter') end
    if a<224 then return (a-192)*64+b-128,2 end
    if not cont(c) or (a==224 and b<160) or (a==237 and b>=160) then error('Invalid UTF-8 in EPUB chapter') end
    if a<240 then return (a-224)*4096+(b-128)*64+c-128,3 end
    if a>244 or not cont(d) or (a==240 and b<144) or (a==244 and b>=144) then error('Invalid UTF-8 in EPUB chapter') end
    return (a-240)*262144+(b-128)*4096+(c-128)*64+d-128,4
end
local function width(text,size)
    local n=0
    local i=1
    while i<=#text do
        local cp,bytes=nextChar(text,i)
        n=n+advance(cp,size); i=i+bytes
    end
    return n
end
M.width=width
function M.geometry(o)
    local size=({20,24,28,33,39})[o.font]
    return {fs=size,lead=math.ceil(size*1.12),w=360,h=512,menuRows=9}
end

-- Stable byte anchors point into the decompressed chapter, even if a different
-- type size breaks a word across a page boundary.
function M.paginate(text,g,heading,tick)
    local pages={}
    local lines={}
    local start,at=1,1
    local firstHeading
    if heading and #heading<100 and text:sub(1,#heading+1)==heading..'\n' then
        local candidate=M.wrap(heading,28,bodyWidth)
        local fits=#candidate<=3
        for _,line in ipairs(candidate) do if width(line,28)>bodyWidth then fits=false end end
        if fits then firstHeading=candidate; at=#heading+2 end
    end
    local headingLines=firstHeading
    local firstBody=headingLines and (77+30*math.min(3,#headingLines)+g.fs) or 61+g.fs
    local baseline=firstBody
    local line,lineWidth={},0
    local function finish(nextAt)
        pages[#pages+1]={offset=start,text=table.concat(lines,'\n'),top=#pages==0 and firstBody or 61+g.fs,
            heading=#pages==0 and headingLines or nil}
        start,lines,baseline=nextAt,{},61+g.fs
    end
    local function emit(nextAt)
        lines[#lines+1]=table.concat(line)
        line,lineWidth={},0
        baseline=baseline+g.lead
        if baseline>457 then finish(nextAt) end
        if #lines%12==0 then tick() end
    end
    local para=true
    local blanks=advance(32,g.fs)
    while at<=#text do
        local b=text:byte(at)
        if b==10 then
            if #line>0 then emit(at+1) end
            para=true
            at=at+1
        elseif b==32 then
            at=at+1
        else
            local stop=(text:find('[ \n]',at) or #text+1)-1
            local w,i=0,at
            while i<=stop and w<=bodyWidth do
                local cp,n=nextChar(text,i)
                w=w+advance(cp,g.fs); i=i+n
            end
            if #line>0 and lineWidth+blanks+w>bodyWidth then emit(at) end
            if para and #lines>0 then
                line[1]='  '
                lineWidth=2*blanks
            end
            para=false
            if w>bodyWidth-lineWidth and w>bodyWidth-2*blanks then
                -- Split a long token through UTF-8 codepoint boundaries.
                local pos=at
                while pos<=stop do
                    local cp,n=nextChar(text,pos)
                    local add=advance(cp,g.fs)
                    if lineWidth+add>bodyWidth then emit(pos) end
                    line[#line+1]=text:sub(pos,pos+n-1); lineWidth=lineWidth+add
                    pos=pos+n
                end
            else
                if #line>0 and line[#line]~='  ' then
                    line[#line+1]=' '; lineWidth=lineWidth+blanks
                end
                line[#line+1]=text:sub(at,stop); lineWidth=lineWidth+w
            end
            at=stop+1
        end
    end
    if #line>0 then emit(#text+1) end
    if #lines>0 or #pages==0 then finish(#text+1) end
    return pages
end

function M.wrap(text,size,limit)
    local out,line={},''
    for word in text:gmatch('%S+') do
        if line~='' and width(line..' '..word,size)>limit then
            out[#out+1]=line; line=''
        end
        line=line=='' and word or line..' '..word
    end
    if line~='' then out[#out+1]=line end
    return out
end

-- Metadata or filenames may be much longer than a running head. Bound the
-- visible title by the actual type width without scanning an entire OPF field.
function M.short(text,size,limit)
    local n,i=0,1
    local dots=width('…',size)
    while i<=#text do
        local cp,bytes=nextChar(text,i)
        local advanceWidth=advance(cp,size)
        if n+advanceWidth>limit-dots then
            if i+bytes>#text and n+advanceWidth<=limit then return text end
            return text:sub(1,i-1)..'…'
        end
        n=n+advanceWidth; i=i+bytes
    end
    return text
end

local function u16(n)
    n=math.max(0,floor(n+0.5))
    return string.char(n%256,floor(n/256)%256)
end
-- One packed command per printed glyph. The renderer samples the font strike
-- into a NIF page material once on content change.
function M.print(out,text,x,y,size,accent,limit)
    limit=limit or 331
    for _,cp in utf8.codes(text) do
        local glyph=glyph(cp)
        local add=glyph[2]*size/640
        if x+add>limit then break end
        if cp~=32 then
            out[#out+1]=u16(glyph[1])..u16(x)..u16(y)..string.char(size,accent and 1 or 0)
        end
        x=x+add
    end
end
function M.center(out,text,y,size,accent)
    text=M.short(text,size,296)
    M.print(out,text,math.max(32,(360-width(text,size))/2),y,size,accent)
end
return M
