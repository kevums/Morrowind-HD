local surface=require('openmw.morrowread')
local vfs=require('openmw.vfs')
local typeface=require('scripts.morrowread.typeset')
local M={geometry=typeface.geometry}
local print,center=typeface.print,typeface.center
local function centeredLines(out,text,y,size,leading,maxLines,accent)
    local lines=typeface.wrap(typeface.short(text,size,288*maxLines),size,288)
    for i=1,math.min(#lines,maxLines) do center(out,lines[i],y+(i-1)*leading,size,accent) end
end
local function page(s,num)
    local p=s.pages[num]
    if not p then return '' end
    local out={}
    local g=M.geometry(s.o)
    center(out,s.book.title,41,15)
    if p.heading then
        for i=1,math.min(3,#p.heading) do center(out,p.heading[i],72+(i-1)*30,28,true) end
    end
    local y=p.top
    for line in (p.text..'\n'):gmatch('(.-)\n') do
        print(out,line,32,y,g.fs,false); y=y+g.lead
    end
    center(out,tostring(num),480,18)
    return table.concat(out)
end
M.page=page
function M.open()
    local file=assert(vfs.open('morrowread/print/strike.bin'))
    local data=file:read('*a'); file:close()
    surface.open(data)
end
function M.close() surface.close() end
function M.syncAttachment() surface.syncAttachment() end
function M.reading(s)
    local left,right
    if s.o.spread==2 then
        left,right=page(s,s.page),page(s,s.page+1)
    else
        left=''
        right=page(s,s.page)
    end
    surface.paint(left,right,s.o.light)
end
function M.turn(face,light) surface.turn(face,light) end
function M.menu(s,entries)
    local library=s.mode=='library'
    local out={}
    local label=library and 'Library' or s.mode=='options' and 'Reading options' or 'MorrowRead'
    center(out,label,77,28,true)
    if s.mode=='loading' then center(out,'Opening section…',226,26)
    elseif s.mode=='error' then centeredLines(out,s.error,160,22,26,8)
    elseif #entries==0 then centeredLines(out,'Copy an EPUB to your books folder and restart the game.',153,22,26,8)
    else
        local first=1+math.floor((s.index-1)/9)*9
        for i=first,math.min(#entries,first+8) do
            local line=entries[i]
            if library then line=line:sub(#'morrowread/books/'+1,-6) end
            local y=123+(i-first)*34
            if i==s.index then print(out,'›',29,y,26,true) end
            print(out,typeface.short(line,22,273),49,y,22,i==s.index)
        end
    end
    if s.o.spread==1 and (s.mode=='options' or library) then
        local guide=s.mode=='options' and s.index==10 and 'Free uses wand, stick or mouse' or 'Cross selects   ·   Circle returns'
        center(out,guide,456,16)
    end
    local guide={}
    center(guide,'MorrowRead',112,32,true)
    centeredLines(guide,s.book and s.book.title or 'A reader’s companion',176,25,29,3)
    if s.mode=='options' and s.index>=10 and s.index<=(s.o.camera==2 and 13 or 10) then
        centeredLines(guide,s.o.camera==2 and 'Aim the Move, use the look stick or move the mouse while reading.' or
            'Locked keeps the book in place. Choose Free to look around it.',273,20,24,5)
        center(guide,'Cross or Left / Right to change',408,16)
        center(guide,'Circle to read',438,18)
    else
        if s.notice then centeredLines(guide,s.notice,292,23,27,3,true) end
        center(guide,'Left / Right to turn pages',358,19)
        center(guide,'Cross to select',390,19)
        center(guide,'Circle to return',419,19)
    end
    surface.paint(table.concat(guide),table.concat(out),s.o.light)
end
return M

