"""Audit actual loaded body prefix/rest/owned-track scales for cleaver matching."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import shieldpose as SP
from scripts.blitz_humanoid.animation import decode_tracks


def audit(stage,profile):
    p=json.loads(profile.read_text());manifest=json.loads((stage/'source-manifest.json').read_text())
    if hashlib.sha256(profile.read_bytes()).hexdigest()!=manifest['profile_sha256']:raise ValueError('Visual chain profile differs')
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=p['donor']['main']['table_head'],
        main_ext_head=p['donor']['main']['resource_head'],char_int_head=p['donor']['character']['table_head'])
    attrs=p['engine']['attribute_offset'];size=struct.unpack_from('>f',f.main,attrs)[0]
    if size!=manifest['projectile_source']['default_fighter_size']:raise ValueError('WP factor differs from actual attributes size')
    parents={c:parent for parent,children in SP.guard_tree(f,1).items() for c in children};prefix=[];parent=parents[4]
    while parent!=0:prefix.insert(0,parent);parent=parents[parent]
    if prefix:raise ValueError('Owned flags1 unexpectedly loads an additional hidden body prefix; audit its actual scripts')
    loaded=SP.guard_tree(f,0x10000000);attachment_parents={c:parent for parent,children in loaded.items() for c in children}
    if attachment_parents.get(17)!=16 or attachment_parents.get(29)!=4:
        raise ValueError('Actual native item attachments no longer use original hand/root parent contracts')
    for index in (13,25):
        joint=f.details['hi']['joints'][index];expected=p['joints'][index]['bind_local']
        if max(abs(float(x)-float(y)) for x,y in zip((*joint.t,*joint.r,*joint.s),
            (*expected['translation'],*expected['rotation_radians'],*expected['scale'])))>2e-5:
            raise ValueError('Actual packed attachment rest differs from the saved native profile')
    rest_error=max(abs(float(v)-1) for j in f.details['hi']['joints'] for v in j.s)
    clips={};maximum=0
    for name in ('IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'):
        path=stage/'animations'/f'{name}.bin';tracks=decode_tracks(path.read_bytes(),26)
        if len(tracks)!=26:raise ValueError('Owned source clip lacks native body track')
        error=max(abs(value/4096-1) for t in tracks.values() for frame in range(t.duration+1)
                  for value in t.sample(frame)[6:])
        maximum=max(maximum,error);clips[name]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),maximum_body_scale_error=error)
    if max(rest_error,maximum)>1e-6:raise ValueError('Additional source/native body scale invalidates single-size prop proof')
    return dict(schema='drmundo-native-visual-chain-v1',profile_sha256=manifest['profile_sha256'],
        main_sha256=hashlib.sha256(f.main).hexdigest(),character_sha256=hashlib.sha256(f.char).hexdigest(),
        ftdata_attributes_pointer_field='FTData+0x60; attribute file offset from profile, not file length',
        attribute_offset=attrs,default_topn_scale=size,owned_motion_flags=1,loaded_hidden_prefix=prefix,
        maximum_packed_rest_scale_error=rest_error,maximum_owned_track_scale_error=maximum,owned_clips=clips,
        actual_native_attachment_parents={'item_light17':16,'item_heavy29':4},
        actual_native_heavy_attachment_residency_flag='0x10000000',
        packed_attachment_local_rest_matches_profile=True,
        native_constructor='wpManagerMakeWeapon -> lbCommonInitDObj3Transforms -> dGCScaleDefault(1,1,1)',
        default_wp_dobj_scale=[1,1,1],existing_global_size_mode_not_reimplemented=True,
        full_cloud_proof_must_use_topn_scale_once=True,live_gameplay_verified=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('stage','profile','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();result=audit(a.stage,a.profile);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
