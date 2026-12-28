local bad=0
for _,f in ipairs(arg) do local ok,err=loadfile(f);print((ok and "ok " or "BAD ")..f..(err and "  "..err or ""));if not ok then bad=1 end end
os.exit(bad)
