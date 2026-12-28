import json,sys
r=json.load(open(sys.argv[1],'rb'))
files=r['unpacked']['files']
print(r.get('version'), r.get('title_id'), len(files))
pat=sys.argv[2:]
for k in sorted(files):
    kl=k.lower()
    if any(p in kl for p in pat):
        print(k)
