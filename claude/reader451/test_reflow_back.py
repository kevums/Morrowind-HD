"""Run immediate and mid-layout Circle presses in the production reader's private desktop OpenMW fixture."""
import hashlib
import json

import test_layout_in_game as fixture

CASES = """
    local inv=Actor.inventory(self)
    untilTrue(function() return inv:find('morrowread') end,'inventory copy')
    core.sendGlobalEvent('UseItem',{object=inv:find('morrowread'),actor=self})
    untilTrue(function() return state and state.mode=='library' and state.settle==0 end,'library')
    local open=epub.open
    epub.open=function(file,tick)
        for delay=1,30 do tick() end
        return open(file,tick)
    end
    h.onControllerButtonPress(b.A)
    coroutine.yield()
    expect(state.job and state.file and not state.book,'file open, EPUB still loading')
    h.onControllerButtonPress(b.B)
    expect(state.mode=='library' and not state.file and not state.book and not state.job,'cancel an opening EPUB')
    epub.open=open
    press(b.A)
    untilTrue(function() return state.mode=='read' end,'sample EPUB')

    local opened,file,path=state.book,state.file,state.path
    state.text=string.rep('A sentence on the page. ',180)
    local original=typeset.paginate
    typeset.paginate=function(text,geometry,heading,tick)
        for delay=1,30 do tick() end
        return original(text,geometry,heading,tick)
    end
    local function optionsAt(row)
        h.onControllerButtonPress(b.A)
        for j=2,row do h.onControllerButtonPress(b.DPadDown) end
        expect(state.mode=='options' and state.index==row,'selected options row')
    end
    for row=5,8 do
        optionsAt(row)
        h.onControllerButtonPress(b.DPadRight)
        if row%2==0 then for i=1,4 do coroutine.yield() end end
        expect(state.mode=='loading' and state.job,'option layout has yielded')
        h.onControllerButtonPress(b.B)
        expect(state.job and state.file==file and state.book==opened,'Circle preserves running layout '..row)
        untilTrue(function() return not state.job end,'option layout completion')
        expect(state.mode=='read' and state.path==path and state.book==opened,'resume the same EPUB '..row)
        local page=state.page
        press(b.DPadRight)
        untilTrue(function() return not state.turn end,'page turn')
        expect(state.page>page,'D-pad Right turns the current book '..row)
        print('MorrowRead TEST option row '..row..' retained book and turned page')
    end
    optionsAt(8)
    press(b.DPadRight)
    untilTrue(function() return not state.job end,'layout without Circle')
    expect(state.mode=='options','keep menu open by default')
    h.onControllerButtonPress(b.B)
    expect(state.mode=='read','normal options back')
    print('MorrowRead TEST PASS')
end
"""

if __name__ == '__main__':
    first=fixture.script.index('    local inv=Actor.inventory(self)')
    end=fixture.script.index('local test=coroutine.create(run)',first)
    fixture.script=fixture.script[:first]+CASES+fixture.script[end:]
    fixture.DIAG=fixture.DIAG.parent/'v451-reader-reflow-back'
    fixture.main()
    receipt=fixture.DIAG/'result.json'
    result=json.loads(receipt.read_bytes())
    result.update(player_sha256=hashlib.sha256((fixture.DATA/'scripts/morrowread/player.lua').read_bytes()).hexdigest(),
                  options=['Pages','View','Hold','Font'],partial_file_open_cancelled=True,
                  layout_without_back_returned_to_options=True)
    receipt.write_text(json.dumps(result,indent=2)+'\n')
