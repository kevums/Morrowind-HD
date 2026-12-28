# The test scripts as they are about to be (NAME.new): does Lua read them?
L=~/.cache/openmw-ps3/claude-v536/host-lua-plain/lua
for f in P536Pack.lua P536PackGlobal.lua; do "$L" -e "assert(loadfile('claude/v536/run/probe/$f.new')) print('$f.new reads')"; done
