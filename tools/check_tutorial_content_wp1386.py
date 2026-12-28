"""Check the owned master contains the observed local tutorial script branches."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]
EXPECTED_MASTER='5c3c8c2cbd20e25901b59b3ece33d36b7ef0e3d60ad8d11828bcc61a5ead1647'
TUTORIALS={
    'chargenwalknpc':'^ActionForward and ^ActionBack move forward and back. ^ActionSlideLeft and ^ActionSlideRight move side to side, and the mouse looks around.',
    'chargenclassnpc':'Right Clicking allows you to use your menus. When you are done with them, right click again to close them.',
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--master',type=Path,required=True)
    args=parser.parse_args()
    output=ROOT/'reports/input/wp1386-owned-tutorial-content.json'
    assert not output.exists()
    data=args.master.read_bytes(); master_hash=hashlib.sha256(data).hexdigest()
    assert master_hash==EXPECTED_MASTER
    off=0; scripts={}; actors={name:[] for name in TUTORIALS}
    while off<len(data):
        assert off+16<=len(data)
        tag,size,_,_=struct.unpack_from('<4sIII',data,off)
        end=off+16+size; assert end<=len(data)
        if tag in (b'SCPT',b'NPC_'):
            sub=off+16; fields={}
            while sub<end:
                assert sub+8<=end
                kind,length=struct.unpack_from('<4sI',data,sub)
                value=data[sub+8:sub+8+length]; sub+=8+length; assert sub<=end
                fields[kind]=value
            if tag==b'SCPT':
                name=fields[b'SCHD'][:32].split(b'\0')[0].decode('cp1252').lower()
                if name in TUTORIALS:
                    text=fields[b'SCTX'].decode('cp1252')
                    lines=[line.strip() for line in text.splitlines() if not line.lstrip().startswith(';')]
                    matches=[line for line in lines if line.lower().startswith('messagebox ') and TUTORIALS[name] in line]
                    assert len(matches)==1 and 'Xbox' in text and name not in scripts
                    scripts[name]=dict(text_sha256=hashlib.sha256(fields[b'SCTX']).hexdigest(),
                        original_pc_message_verified=True,xbox_conditional_present=True)
            elif b'SCRI' in fields:
                script=fields[b'SCRI'].split(b'\0')[0].decode('cp1252').lower()
                if script in actors:
                    actors[script].append(fields[b'NAME'].split(b'\0')[0].decode('cp1252'))
        off=end
    assert set(scripts)==set(TUTORIALS) and all(actors.values())
    assert hashlib.sha256(args.master.read_bytes()).hexdigest()==master_hash
    result=dict(work_package='WP-1386',passed=True,master=str(args.master.resolve()),master_sha256=master_hash,
        script_records=scripts,local_npc_script_owners=actors,master_unchanged=True,
        proprietary_script_payload_retained=False,runtime_tested=False,
        checker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result,indent=2))


if __name__=='__main__': main()
