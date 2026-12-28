local surface=require('openmw.morrowread')
local vfs=require('openmw.vfs')
local typeface=require('scripts.morrowread.typeset')
local find=require('scripts.morrowread.find')
local M={geometry=typeface.geometry}
local print,center=typeface.print,typeface.center
-- PS3 (v4.69): the print font has no '·' (U+00B7) or '›' (U+203A); both used to print as '?'.
M.separator='  –  '
local cursor='>'
-- PS3 (5.41)
local TURNING='Right stick turns you – R3 locks'
local function centeredLines(out,text,y,size,leading,maxLines,accent)
    local lines=typeface.wrap(typeface.short(text,size,288*maxLines),size,288)
    for i=1,math.min(#lines,maxLines) do center(out,lines[i],y+(i-1)*leading,size,accent) end
end
-- PS3 (v4.69): search matches print in the accent ink over an underline of '_' glyphs.
local function underline(out,x,w,y,size)
    if w<=0 then return end
    local u=typeface.width('_',size)
    local last=x+math.max(0,w-u)
    local pos=x
    while true do
        print(out,'_',math.min(pos,last),y,size,true)
        if pos>=last then break end
        pos=pos+u*0.8
    end
end
local function printMarked(out,line,at,ranges,y,size)
    local x,pos=32,1
    local function emit(stop,accent)
        if stop<pos then return end
        local piece=line:sub(pos,stop)
        local w=typeface.width(piece,size)
        print(out,piece,x,y,size,accent)
        if accent then underline(out,x,w,y,size) end
        x,pos=x+w,stop+1
    end
    for _,r in ipairs(ranges) do
        -- Page text bytes at .. at+#line-1 are this line; a match may run over the line break.
        local a,b=r[1]-at+1,r[2]-at+1
        if b>=1 and a<=#line then
            emit(math.max(a,1)-1,false)
            emit(math.min(b,#line),true)
        end
    end
    emit(#line,false)
end
-- Matches of the last search, on the pages of the spread that holds its hit.
local function marks(s,num)
    local f=s.find
    local h=f and f.hit
    if not h or h.chapter~=s.chapter or not f.hitQuery then return nil end
    local spread=s.o.spread
    local hitPage=find.pageAt(s.pages,h.offset)
    if find.spreadStart(hitPage,spread)~=find.spreadStart(num,spread) then return nil end
    local ranges=find.ranges(s.pages[num].text,find.pattern(f.hitQuery,true))
    return #ranges>0 and ranges or nil,hitPage==num
end
local function page(s,num,foot)
    local p=s.pages[num]
    if not p then return '' end
    local out={}
    local g=M.geometry(s.o)
    local ranges,hitPage=marks(s,num)
    if hitPage and s.find.banner then
        center(out,s.find.banner..': “'..s.find.hitQuery..'”',41,15,true)
    else center(out,s.book.title,41,15) end
    if p.heading then
        for i=1,math.min(3,#p.heading) do center(out,p.heading[i],72+(i-1)*30,28,true) end
    end
    local y,at=p.top,1
    for line in (p.text..'\n'):gmatch('(.-)\n') do
        if ranges then printMarked(out,line,at,ranges,y,g.fs)
        else print(out,line,32,y,g.fs,false) end
        y,at=y+g.lead,at+#line+1
    end
    if foot then center(out,foot,480,18,true) else center(out,tostring(num),480,18) end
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
        left,right=page(s,s.page),page(s,s.page+1,s.turning and TURNING)
    else
        left=''
        right=page(s,s.page,s.turning and TURNING)
    end
    if s.turning and right=='' then right={}; center(right,TURNING,480,18,true); right=table.concat(right) end
    surface.paint(left,right,s.o.light)
end
function M.turn(face,light) surface.turn(face,light) end
local function header(s)
    local guide={}
    center(guide,'MorrowRead',112,32,true)
    centeredLines(guide,s.book and s.book.title or 'A reader’s companion',176,25,29,3)
    return guide
end
-- Show the end of a long query, where the next letter goes.
local function tail(text,size,limit)
    if typeface.width(text,size)<=limit then return text end
    local i=1
    while i<#text and typeface.width('…'..text:sub(i),size)>limit do i=i+1 end
    return '…'..text:sub(i)
end
-- PS3 (v4.69): Find text. The right-hand page holds the query and the letter grid, the left the controls.
function M.findText(s)
    local f=s.find
    local out={}
    center(out,'Find text',77,28,true)
    center(out,tail(f.query..'_',23,290),130,23,true)
    for r,cells in ipairs(find.grid) do
        local command=r==find.commandRow
        local y=command and 350 or 186+(r-1)*38
        for c,cell in ipairs(cells) do
            local selected=r==f.row and c==f.col
            local size=command and (selected and 20 or 18) or (selected and 29 or 23)
            local w=typeface.width(cell,size)
            local x=find.cellX(r,c)-w/2
            print(out,cell,x,y,size,selected)
            if selected then underline(out,x,w,y,size) end
        end
    end
    if s.notice then centeredLines(out,s.notice,404,20,24,2,true) end
    if s.o.spread==1 then
        center(out,s.move and 'Move button types – Move Circle returns' or 'Cross types – Circle returns',462,16)
    end
    local guide=header(s)
    if s.move then
        center(guide,'Triggers move through the letters',300,18)
        center(guide,'Triangle / Square change the row',330,18)
        center(guide,'Move button types or runs it',360,18)
        center(guide,'Move Circle to return',390,18)
    else
        center(guide,'D-pad to choose, Cross to type',300,18)
        center(guide,'Square deletes a letter',330,18)
        center(guide,'Triangle adds a space',360,18)
        center(guide,'Circle to return',390,18)
        center(guide,'A USB keyboard types too',428,16)
    end
    if s.turning then center(out,TURNING,484,16,true) end
    surface.paint(table.concat(guide),table.concat(out),s.o.light)
end
local function where(s)
    local n=#s.book.chapters
    local pages=s.o.spread==2 and s.page<#s.pages and 'pages '..s.page..'–'..(s.page+1) or 'page '..s.page
    return n>1 and 'Now at section '..s.chapter..', '..pages or 'Now at '..pages
end
function M.menu(s,entries)
    local library=s.mode=='library'
    local row=(s.mode=='options' or s.mode=='findpage') and s.rows and s.rows[s.index]
    local out={}
    local label=library and 'Library' or s.mode=='options' and 'Reading options' or s.mode=='findpage' and 'Find page'
        or s.searching and 'Find text' or 'MorrowRead'
    center(out,label,77,28,true)
    if s.mode=='loading' then
        center(out,s.loadingText or 'Opening section…',226,s.loadingText and 22 or 26)
        if s.searching=='scan' then center(out,s.move and 'Move Circle stops the search' or 'Circle stops the search',262,18) end
    elseif s.mode=='error' then centeredLines(out,s.error,160,22,26,8)
    elseif #entries==0 then centeredLines(out,'Copy an EPUB to your books folder and restart the game.',153,22,26,8)
    else
        local first=1+math.floor((s.index-1)/9)*9
        for i=first,math.min(#entries,first+8) do
            local line=entries[i]
            if library then line=line:sub(#'morrowread/books/'+1,-6) end
            local y=123+(i-first)*34
            if i==s.index then print(out,cursor,29,y,22,true) end
            print(out,typeface.short(line,22,273),49,y,22,i==s.index)
        end
    end
    if s.o.spread==1 and (s.mode=='options' or library or s.mode=='findpage') then
        local guide=s.mode=='options' and row=='camera' and 'Free uses wand, stick or mouse'
            or s.mode=='findpage' and (s.move and 'Triggers change – Move button goes' or 'Left / Right change – Cross goes')
            or s.move and 'Move button selects – Move Circle returns' or 'Cross selects – Circle returns'
        center(out,guide,456,16)
    end
    local guide=header(s)
    if s.mode=='options' and row=='triggers' then
        -- PS3 (v4.53)
        centeredLines(guide,'Turn pages with the triggers: L2 / R2, or the Move triggers.',273,20,24,5)
        center(guide,s.move and 'Move button to change' or 'Cross or Left / Right to change',408,16)
        center(guide,'Circle to read',438,18)
    elseif s.mode=='options' and (row=='camera' or row=='pan' or row=='tilt' or row=='distance') then
        centeredLines(guide,s.o.camera==2 and 'Aim the Move, use the look stick or move the mouse while reading.' or
            'Locked keeps the book in place. Choose Free to look around it.',273,20,24,5)
        center(guide,s.move and 'Move button to change' or 'Cross or Left / Right to change',408,16)
        center(guide,'Circle to read',438,18)
    elseif s.mode=='findpage' then
        -- PS3 (v4.69)
        centeredLines(guide,where(s),262,19,23,2)
        if s.go and s.go.chapter~=s.chapter then centeredLines(guide,'Pages are counted within each section.',300,17,21,2) end
        if s.move then
            center(guide,'Triangle / Square to choose',346,17)
            center(guide,'Triggers to change, hold to hurry',372,17)
            center(guide,'Move button to go',398,17)
            center(guide,'Move Circle to return',424,17)
        else
            center(guide,'Up / Down to choose',346,17)
            center(guide,'Left / Right to change',372,17)
            center(guide,'L1 / R1 by ten, hold to hurry',398,17)
            center(guide,'Cross to go, Circle to return',424,17)
        end
    elseif s.move then
        -- PS3 (v4.57): Move layouts.
        if s.notice then centeredLines(guide,s.notice,292,23,27,3,true) end
        center(guide,'Triggers or Triangle / Square to browse',358,19)
        center(guide,'Move button to select',390,19)
        center(guide,'Move Circle to return',419,19)
    else
        if s.notice then centeredLines(guide,s.notice,292,23,27,3,true) end
        center(guide,'Left / Right to turn pages',358,19)
        center(guide,'Cross / Move to select',390,19)
        center(guide,'Circle to return',419,19)
        -- PS3 (5.41)
        if s.mode=='options' then center(guide,'Standing: R3 to turn, R3 to lock',448,16) end
    end
    if s.turning then center(out,TURNING,484,16,true) end
    surface.paint(table.concat(guide),table.concat(out),s.o.light)
end
return M
