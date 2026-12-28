local zip=require('scripts.morrowread.zip')
local M={}
local entities={amp='&',lt='<',gt='>',quot='"',apos="'",nbsp=' ',ndash='–',mdash='—',
    lsquo='‘',rsquo='’',ldquo='“',rdquo='”',hellip='…',copy='©',shy=''}
local function decode(s)
    return (s:gsub('&([#%w]+);',function(name)
        if entities[name] then return entities[name] end
        local n=tonumber(name:match('^#[xX](%x+)$') or '',16) or tonumber(name:match('^#(%d+)$'))
        if n and n>0 and n<=0x10ffff and not (n>=0xd800 and n<=0xdfff) then return utf8.char(n) end
        return '&'..name..';'
    end))
end
local function attrs(tag)
    local result={}
    for k,q,value in tag:gmatch('([%w_:%-%.]+)%s*=%s*(["\'])(.-)%2') do result[k]=decode(value) end
    return result
end
-- XML names may have a namespace prefix. Skip comments and processing
-- instructions, and account for '>' inside quoted attributes and CDATA text.
local function scan(xml,tagfn,textfn,tick)
    local pos,steps=1,0
    assert(not xml:find('\0',1,true), 'Only UTF-8 EPUB text is supported')
    while pos<=#xml do
        local a=xml:find('<',pos,true) or #xml+1
        if a>pos and textfn then textfn(xml:sub(pos,a-1),false) end
        if a>#xml then break end
        local stop
        if xml:sub(a,a+3)=='<!--' then
            stop=assert(xml:find('-->',a+4,true),'Unclosed EPUB comment')+2
        elseif xml:sub(a,a+8)=='<![CDATA[' then
            stop=assert(xml:find(']]>',a+9,true),'Unclosed CDATA')
            if textfn then textfn(xml:sub(a+9,stop-1),true) end
            stop=stop+2
        else
            local i=a+1
            while true do
                local k=assert(xml:find('[>"\']',i), 'Unclosed EPUB tag')
                local c=xml:sub(k,k)
                if c=='>' then stop=k; break end
                i=assert(xml:find(c,k+1,true),'Unclosed EPUB attribute')+1
            end
            assert(stop-a<=65536,'Oversized EPUB tag')
            local tag=xml:sub(a+1,stop-1)
            local close,full=tag:match('^%s*(/?)([%w_:%-]+)')
            if full then
                local name=(full:match('[^:]+$')):lower()
                tagfn(name,close=='/',tag)
                if close~='/' and tag:match('/%s*$') then tagfn(name,true,tag) end
            end
        end
        pos=stop+1
        steps=steps+1
        if steps%24==0 then tick() end
    end
end
local function resolve(base,path)
    path=path:gsub('[#?].*$',''):gsub('%%(%x%x)',function(h) return string.char(tonumber(h,16)) end)
    assert(not path:match('^/') and not path:match('^%a[%w+.-]*:'), 'External EPUB path')
    local parts={}
    for p in ((base:match('^(.*/)') or '')..path):gmatch('[^/]+') do
        if p=='..' then assert(#parts>0,'Invalid EPUB path'); table.remove(parts)
        elseif p~='.' then parts[#parts+1]=p end
    end
    return table.concat(parts,'/')
end
function M.open(f,tick)
    local entries=zip.directory(f,tick)
    local opf
    scan(zip.read(f,entries,'META-INF/container.xml',tick), function(name,close,tag)
        if not close and name=='rootfile' and not opf then opf=attrs(tag)['full-path'] end
    end,nil,tick)
    assert(opf,'EPUB has no package document')
    local byId,spine,chapters,title={},{},{},{}
    local inTitle=false
    scan(zip.read(f,entries,resolve('',opf),tick),function(name,close,tag)
        if name=='title' then inTitle=not close
        elseif not close and name=='item' then
            local a=attrs(tag)
            if a.id and a.href and (a['media-type']=='application/xhtml+xml' or a['media-type']=='text/html') then
                byId[a.id]=resolve(opf,a.href)
            end
        elseif not close and name=='itemref' then
            local a=attrs(tag)
            if a.linear~='no' then spine[#spine+1]=a.idref end
        end
    end,function(s) if inTitle then title[#title+1]=decode(s) end end,tick)
    for _,id in ipairs(spine) do if byId[id] then chapters[#chapters+1]=byId[id] end end
    assert(#chapters>0,'EPUB has no readable text spine')
    return {file=f,entries=entries,chapters=chapters,title=table.concat(title):gsub('%s+',' ')}
end
local blocks={p=true,div=true,br=true,h1=true,h2=true,h3=true,h4=true,h5=true,h6=true,
    li=true,blockquote=true,tr=true,section=true,dt=true,dd=true,pre=true}
function M.chapter(book,index,tick)
    local xml=zip.read(book.file,book.entries,book.chapters[index],tick)
    local body,skip=false,0
    local chunks={}
    local ignored={script=true,style=true,svg=true,math=true}
    scan(xml,function(name,close,tag)
        if name=='body' then body=not close end
        if ignored[name] then skip=math.max(0,skip+(close and -1 or 1)) end
        if body and skip==0 and blocks[name] then chunks[#chunks+1]='\n' end
        if body and skip==0 and name=='img' and not close then
            local alt=attrs(tag).alt
            if alt and alt~='' then chunks[#chunks+1]=' ['..alt..'] ' end
        end
    end,function(s,raw)
        if body and skip==0 then
            chunks[#chunks+1]=(raw and s or decode(s)):gsub('%s+',' ')
        end
    end,tick)
    local result=table.concat(chunks):gsub('[ \t]+',' '):gsub(' *\n[ \n]*','\n'):match('^%s*(.-)%s*$')
    return result~='' and result or '[This section has no reflowable text.]'
end

-- Offsets into the chapter's normalized UTF-8 string keep bookmarks valid
-- after reflow. Explicit newlines separate paragraphs and headings.
function M.paginate(text,columns,rows,tick)
    local pages,lines,line,used,start={}, {},{},0,1
    local lineCount=0
    local function nextLine(nextPos)
        lines[#lines+1]=table.concat(line)
        line,used={},0
        lineCount=lineCount+1
        if #lines==rows then
            pages[#pages+1]={offset=start,text=table.concat(lines,'\n')}
            start,lines=nextPos,{}
        end
        if lineCount%18==0 then tick() end
    end
    local function advance(byte)
        if byte<128 then
            local c=string.char(byte)
            if c:find("[ilI.,:;!'|]") then return 1,0.38 end
            if c:find('[MWmw@%%]') then return 1,1.0 end
            if c:find('[A-Z]') then return 1,0.85 end
            return 1,0.64
        end
        -- The custom OpenMW UTF-8 offset binding indexes its entire string.
        -- Walk forward once so long words and CJK paragraphs stay linear.
        if byte>=194 and byte<224 then return 2,0.84 end
        if byte>=224 and byte<240 then return 3,1.05 end
        if byte>=240 and byte<=244 then return 4,1.05 end
        error('Invalid UTF-8 in EPUB chapter')
    end
    local p=1
    while p<=#text do
        local sep=text:sub(p,p)
        if sep=='\n' then nextLine(p+1); p=p+1
        elseif sep==' ' then p=p+1
        else
            local e=(text:find('[ \n]',p) or (#text+1))-1
            while p<=e do
                local startWord,width=p,0
                while p<=e do
                    local n,w=advance(text:byte(p))
                    if width+w>columns then break end
                    width=width+w
                    p=p+n
                end
                local word=text:sub(startWord,p-1)
                assert(utf8.len(word),'Invalid UTF-8 in EPUB chapter')
                if used>0 and used+0.38+width>columns then nextLine(startWord) end
                if used>0 then line[#line+1]=' '; used=used+0.38 end
                line[#line+1]=word; used=used+width
                if p<=e then nextLine(p) end
            end
        end
    end
    if #line>0 then nextLine(#text+1) end
    if #lines>0 or #pages==0 then pages[#pages+1]={offset=start,text=table.concat(lines,'\n')} end
    return pages
end
return M
