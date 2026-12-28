"""Generate the v4.51 EPUB adapter from v4.50. The staged player, global and view Lua are maintained directly."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'morrowread/stage/USRDIR/userdata/openmw/morrowread/content/scripts/morrowread'
DEST=HERE/'stage/USRDIR/userdata/openmw/morrowread/content/scripts/morrowread'
script=(BASE/'epub.lua').read_text(encoding='utf-8')
script=script.replace('    local chunks={}\n    local ignored=', '    local chunks={}\n    local firstHeading,headingTag,headingParts=nil,nil,{}\n    local ignored=')
script=script.replace("        if name=='body' then body=not close end", """        if name=='body' then body=not close end
        if body and not firstHeading and name:match('^h[1-6]$') then
            if not close then headingTag=name
            elseif name==headingTag then firstHeading=table.concat(headingParts):gsub('%s+',' '):match('^%s*(.-)%s*$'); headingTag=nil end
        end""")
script=script.replace('            chunks[#chunks+1]=(raw and s or decode(s))', '            if headingTag then headingParts[#headingParts+1]=raw and s or decode(s) end\n            chunks[#chunks+1]=(raw and s or decode(s))')
script=script.replace("return result~='' and result or '[This section has no reflowable text.]'", "return result~='' and result or '[This section has no reflowable text.]',firstHeading")
script=script.split('-- Offsets into the chapter')[0]+'return M\n'
(DEST/'epub.lua').write_text(script,encoding='utf-8')
