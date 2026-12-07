"""Independent serialized disposable-parent/visible-child audit; no native claim."""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def audit_item_tree(old: bytes, new: bytes) -> dict:
    if len(old)!=24976 or len(new)!=25108 or hashlib.sha256(old).hexdigest()!='2506a9eeb60d29d4fb8807581bb5e76ff214b0a6f1628b60bed453812ce6ab7e':
        raise ValueError('Exact qualified R7 predecessor and132-byte append required')
    def chain(data):
        result={};site=0x40
        while True:
            if site%4 or not 0<=site<=len(data)-4 or site in result:
                raise ValueError('Out-of-bounds or cyclic relocation chain')
            nxt,target=struct.unpack_from('>HH',data,site)
            if target*4>len(data)-4:
                raise ValueError('Relocation target outside resource')
            result[site]=target*4
            if nxt==0xFFFF:return result
            site=nxt*4
    oc,nc=chain(old),chain(new)
    old_desc=oc[0x40];flight=oc[old_desc+4];tail=list(oc)[-1];new_site=24976+44+4
    if flight%8 or list(nc)!=list(oc)+[new_site] or nc[0x40]!=24976 or nc[new_site]!=flight:
        raise ValueError('Unexpected new tree/relocation-site order or flight-DL target')
    if any(nc[site]!=target for site,target in oc.items() if site!=0x40):
        raise ValueError('An original non-attribute pointer target changed')
    prefix=bytearray(old)
    struct.pack_into('>H',prefix,0x42,24976//4)
    struct.pack_into('>H',prefix,tail,new_site//4)
    if new[:24976]!=prefix:
        raise ValueError('Unexpected old-prefix modification')
    identity=(0.,)*6+(1.,)*3
    append=(struct.pack('>II9f',0,0,*identity)+struct.pack('>II9f',1,0xFFFF0000|flight//4,*identity)
            +struct.pack('>I',0x12)+bytes(40))
    if new[24976:]!=append or len(append)!=132:
        raise ValueError('Appended tree differs from exact dummy/visual/END contract')
    aligned=(len(new)+15)&~15
    if aligned-9504>16384:
        raise ValueError('Aligned incremental allowance exceeded')
    changed=[i for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    return dict(schema='bomberman-independent-serialized-Item-tree-v1',passed=True,
        baseline_sha256=hashlib.sha256(old).hexdigest(),candidate_sha256=hashlib.sha256(new).hexdigest(),
        old_bytes=len(old),new_bytes=len(new),old_descriptor=old_desc,new_descriptor=24976,
        flight_DL_target=flight,old_chain_tail=tail,new_relocation_site=new_site,
        relocations_before=len(oc),relocations_after=len(nc),
        prefix_byte_ledger=[dict(offset=i,old=old[i],new=new[i]) for i in changed],
        appended_descriptor_bytes=132,new_vertex_or_texture_bytes=0,
        aligned_resource_bytes=aligned,raw_increment=len(new)-9504,aligned_increment=aligned-9504,
        aligned_allowance_remaining=16384-(aligned-9504),existing_draw_targets_and_geometry_preserved=True,
        native_factory_or_dispatch_or_render_accepted=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','candidate','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh independent audit report required')
    result=audit_item_tree(a.baseline.read_bytes(),a.candidate.read_bytes())
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result),flush=True)
