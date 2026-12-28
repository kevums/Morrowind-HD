"""Desktop OpenMW 0.51: MorrowRead opened standing at several headings; R3 turns and locks. Copy of claude/v469/test_seat.py's set-up."""
from pathlib import Path
import os, subprocess, sys, tempfile
W = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(W / 'claude/v469'))
import test_seat as S
B = 'USRDIR/userdata/openmw/morrowread/content'
NEW = W / 'claude/v541/reader/stage' / B
DRIVER = r"""
local function expect(ok,message) assert(ok,'STAND TEST: '..message) end
local function say(t) print('STAND TEST '..t) end
local stick=0
local realAxis=input.getAxisValue
local function off(a,b) return (b-a+math.pi)%(2*math.pi)-math.pi end
local function run()
    local function untilTrue(f,why) for _=1,1500 do if f() then return end coroutine.yield() end error('Timeout '..why) end
    local function frames(n) for _=1,n do coroutine.yield() end end
    local function yaw() return self.rotation:getYaw() end
    local r3=function() return production.engineHandlers.onControllerButtonPress(input.CONTROLLER_BUTTON.RightStick) end
    untilTrue(function() return self.cell~=nil end,'game'); frames(30)
    local inv=Actor.inventory(self)
    untilTrue(function() return inv:find('morrowread') end,'book')
    expect(r3()==nil,'R3 is left alone while the book is shut')
    for _,mode in ipairs({camera.MODE.FirstPerson,camera.MODE.ThirdPerson}) do
        camera.setMode(mode); frames(20)
        for _,want in ipairs({0.0,1.2,2.6,-1.7}) do
            local n=0
            while math.abs(off(yaw(),want))>0.01 and n<200 do self.controls.yawChange=off(yaw(),want); n=n+1; coroutine.yield() end
            frames(5); local body,cam=yaw(),camera.getYaw()
            core.sendGlobalEvent('UseItem',{object=inv:find('morrowread'),actor=self})
            untilTrue(function() return state and state.settle==0 end,'open'); frames(30)
            say(string.format('mode=%s want=%.2f before body=%.3f camera=%.3f open body=%.3f camera=%.3f',tostring(mode),want,body,cam,yaw(),camera.getYaw()))
            expect(math.abs(off(body,yaw()))<0.02,'opening must not turn the player')
            expect(math.abs(off(body,camera.getYaw()))<0.02,'opening must not turn the view')
            expect(Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking),'looking stays on')
            if want==2.6 then
                stick=1; frames(20); expect(math.abs(off(body,yaw()))<0.01,'stick before R3 does nothing')
                local paints=0; local realDraw=view.menu; view.menu=function(s,e) paints=paints+1; return realDraw(s,e) end; expect(r3()==false,'R3 is taken'); expect(paints==1,'the page says so'); view.menu=realDraw; frames(30); local a=yaw()
                expect(off(body,a)>0.3,'turns right '..off(body,a)); expect(math.abs(off(a,camera.getYaw()))<0.05,'the view goes with it')
                stick=-1; frames(15); expect(off(a,yaw())<-0.1,'turns left'); stick=0.15; frames(3); local d=yaw(); frames(15); expect(math.abs(off(d,yaw()))<0.001,'dead zone')
                r3(); stick=1; frames(2); local c=yaw(); frames(20); expect(math.abs(off(c,yaw()))<0.001,'locked')
                for _,cam2 in ipairs({2}) do
                    state.o.camera=cam2; state.mode='read'; state.book={title='Test',chapters={{}}}; state.chapter=1; state.pages={{text='One page.',top=70}}; state.page=1; stick=0; frames(3); r3(); stick=1; frames(20)
                    expect(not state.lookActive,'free look waits while turning'); r3(); stick=0; frames(3)
                    expect(state.lookActive,'free look is back'); state.o.camera=1; state.mode='library'; state.book,state.pages=nil,nil
                end
                say('R3 ok')
            end
            close('select'); untilTrue(function() return closing==0 end,'closed'); frames(20)
        end
    end
    say('PASS')
end
input=setmetatable({getAxisValue=function(a) if a==input.CONTROLLER_AXIS.RightX then return stick end return realAxis(a) end},{__index=input})
local test=coroutine.create(run)
local before=production.engineHandlers.onFrame
production.engineHandlers.onFrame=function(dt)
    before(dt)
    local ok,err=coroutine.resume(test)
    if not ok then print('STAND TEST FAIL '..tostring(err)); core.quit() elseif coroutine.status(test)=='dead' then core.quit() end
end
return production
"""
work = Path(tempfile.mkdtemp(prefix='MorrowRead-541-'))
over = work / 'override'; reader = over / 'scripts/morrowread'; reader.mkdir(parents=True)
lua = (NEW / 'scripts/morrowread/player.lua').read_text(encoding='utf-8')
first = "local input=require('openmw.input')\n"
assert lua.count("return {\n    interfaceName='MorrowRead'") == 1 and lua.count(first) == 1
(reader / 'player.lua').write_text(lua.replace("return {\n    interfaceName='MorrowRead'", "local production={\n    interfaceName='MorrowRead'") + DRIVER, encoding='utf-8')
(reader / 'find.lua').write_bytes((S.READER_NEW / 'scripts/morrowread/find.lua').read_bytes())
(reader / 'view.lua').write_text((NEW / 'scripts/morrowread/view.lua').read_text(encoding='utf-8').replace("require('openmw.morrowread')", "require('scripts.morrowread.trace')"), encoding='utf-8')
(reader / 'trace.lua').write_text(S.STUB); (work / 'user').mkdir()
(work / 'openmw.cfg').write_text(f'data="{S.OWNED}"\ndata="{S.READER}"\ndata-local="{over}"\nuser-data="{work / "user"}"\ncontent=Morrowind.esm\ncontent=MorrowRead.esp\n'
    "content=morrowread.omwscripts\nfallback-archive=Morrowind.bsa\nskip-menu=1\nstart=Seyda Neen, Arrille's Tradehouse\nno-grab=1\n", encoding='utf-8')
(work / 'settings.cfg').write_text('[Video]\nwindow mode = 2\nresolution x = 640\nresolution y = 480\nframerate limit = 60\n')
exe = W / '.cache/wp110/runtime-win/OpenMW-0.51.0-Windows-x64/openmw.exe'
si = subprocess.STARTUPINFO(); si.dwFlags |= subprocess.STARTF_USESHOWWINDOW; si.wShowWindow = 0
with (work / 'process.log').open('wb') as log:
    p = subprocess.Popen([exe, '--replace=config', '--config', work, '--no-grab'], cwd=exe.parent, stdout=log, stderr=subprocess.STDOUT, startupinfo=si,
                         env={**os.environ, 'OPENMW_DECOMPRESS_TEXTURES': '1', 'OPENMW_LOG_LEVEL': 'INFO'})
    try: p.wait(280)
    except subprocess.TimeoutExpired: print('time limit')
    finally:
        if p.poll() is None: p.terminate(); p.wait(10)
text = (work / 'openmw.log').read_text(errors='replace') if (work / 'openmw.log').exists() else (work / 'process.log').read_text(errors='replace')
lines = [l for l in text.splitlines() if 'STAND TEST' in l or 'Lua error' in l or 'Fatal' in l]
print('\n'.join(lines[-24:]) or text[-1500:]); print('exit', p.returncode, work)
raise SystemExit(0 if 'STAND TEST PASS' in text else 1)
