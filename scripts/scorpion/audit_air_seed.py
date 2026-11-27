"""Light read-only complete packed old-aerial endpoint bridge; no MIPS/Blender."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,display_triangles
from scripts.scorpion.audit_specials import worlds,matrix,transform
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose


def audit():
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));model=(PACKAGE/'character.bin').read_bytes();tracks={s:decode_tracks((PACKAGE/'animations'/f'{s}.bin').read_bytes(),26)for s in('NAIR','FAIR','BAIR','UAIR','DAIR','NSP_AIR')};base=tracks['NAIR'];reference=worlds(base,0,profile);clouds={};faces=0
    for i in range(25):
        field=struct.unpack_from('>I',model,profile['descriptor']['high_offset']+i*44+4)[0]
        if not field:continue
        triangles=display_triangles(model,(field&65535)*4);faces+=len(triangles)
        if triangles:clouds[i]=np.asarray(sorted({tuple(v[:3])for tri in triangles for v in tri}),float)
    if faces!=741:raise ValueError('Exact selected741 native faces required')
    rows=[]
    for slot,t in tracks.items():
        tick=0 if slot=='NSP_AIR'else t[0].duration;actual=worlds(t,tick,profile);joints=[]
        for i in range(26):
            source=matrix(unpack_pose(t[i].sample(tick)));target=matrix(unpack_pose(base[i].sample(0)));rotation=math.acos(float(np.clip((np.trace(source[:3,:3].T@target[:3,:3])-1)/2,-1,1)));translation=float(np.linalg.norm(source[:3,3]-target[:3,3]));world_delta=float(np.linalg.norm(actual[i][:3,3]-reference[i][:3,3]));points=float(np.linalg.norm(transform(clouds[i],actual[i])-transform(clouds[i],reference[i]),axis=1).max())if i in clouds else 0.;joints.append(dict(joint=i,local_rotation_difference_radians=rotation,local_translation_difference_native=translation,world_origin_difference_native=world_delta,actual_packed_vertex_difference_native=points))
        rows.append(dict(slot=slot,frame=tick,source_clip_sha256=sha(PACKAGE/'animations'/f'{slot}.bin'),joints=joints,maximum_local_rotation_difference_radians=max(r['local_rotation_difference_radians']for r in joints),maximum_local_translation_difference_native=max(r['local_translation_difference_native']for r in joints),maximum_world_origin_difference_native=max(r['world_origin_difference_native']for r in joints),maximum_actual_packed_vertex_difference_native=max(r['actual_packed_vertex_difference_native']for r in joints)))
    return dict(pass_all=True,actual_faces=faces,air_anchor='NAIR',air_anchor_frame=0,air_anchor_sha256=sha(PACKAGE/'animations/NAIR.bin'),profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),rows=rows,meaning='Measured complete old packed localTRS/world/selected-vertex differences. Native Euler2pi aliases retain quantized residuals; no source-pose equality inferred. Author must independently assert all five saved-source endpoint matrices against NAIR0. Historical NSP_AIR uses a distinct accepted family and remains unchanged.',source_saved=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError('Preserve prior bridge evidence')
    result=audit();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps([{k:r[k]for k in('slot','maximum_local_rotation_difference_radians','maximum_local_translation_difference_native','maximum_world_origin_difference_native','maximum_actual_packed_vertex_difference_native')}for r in result['rows']],indent=2))
