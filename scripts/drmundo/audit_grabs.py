"""Read saved classic grab source, exact held cleaver and all native contact/hurt/sole clouds."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.native_recovery import geometry as recovery_geometry
from scripts.drmundo.native_grabs import geometry,source_parity
from scripts.drmundo.grab_data import GRABS


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    p=argparse.ArgumentParser();p.add_argument('--blend',type=Path,required=True);p.add_argument('--evidence-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=a.blend.resolve();folder=a.evidence_dir.resolve();author=json.loads((folder/'authoring.json').read_text());package=ROOT/'extra_characters/DrMundo'
    if (folder/'packed-grab-evidence.json').exists():raise FileExistsError('Preserve earlier audit evidence')
    if sha(source)!=author['candidate_sha256']:raise ValueError('Saved candidate identity changed')
    if any(artifact_digest(n,(package/n).read_bytes())!=h for n,h in author['baseline223_files'].items()):raise ValueError('Original223file package changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(package/'profile.json')
    contract=json.loads(scene['mundo_grabs_original_source_contract'])
    if compare(contract,snapshot())or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=author['original_source_contract_sha256']:raise ValueError('All32old Actions/source art/rig must remain exact')
    for name,expected in author['original_pose_markers'].items():
        if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Original markers changed')
    animations={slot:(package/'animations'/(slot+'.bin')).read_bytes()for slot in author['original_native_clips']}
    clips={}
    for slot in GRABS:
        data,detail=export_action(profile,rig,bpy.data.actions['DRMUNDO_'+slot])
        if hashlib.sha256(data).hexdigest()!=author['actions'][slot]['sha256']or data!=(folder/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved new source/native differs')
        animations[slot]=data;clips[slot]=dict(report=detail)
    # Exact source104 UV-held triangles identify which right-hand geometry is
    # excluded from anatomical hurt coverage; the actual86face WP stays pinned.
    obj=bpy.data.objects['DrMundo_Riot_import'];attribute=obj.data.attributes['ClassicSourceWeapon']
    conversion=runtime_world_matrices(profile)[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()
    weapon=[[tuple(round(v)for v in conversion@obj.data.vertices[i].co)for i in poly.vertices]for poly in obj.data.polygons if attribute.data[poly.index].value]
    main=(package/'main.bin').read_bytes();model=(package/'character.bin').read_bytes();old_proof={'source_weapon_triangles':weapon};proof={}
    try:
        recovery_geometry(profile,main,model,animations,weapon,old_proof,86)
        result=geometry(profile,main,animations,old_proof,proof)
        source_parity(profile,rig,animations,clips,old_proof,proof)
        proof.update(pass_all=True,source_sha256=sha(source),profile_sha256=sha(package/'profile.json'),model_sha256=sha(package/'character.bin'),
                     original32actions_and31clips_and223files_preserved=True,actual_native_faces=5295,old_recovery_geometry_reverified=True,
                     held_weapon_faces=104,original_thrown_weapon_faces=86,source_saved=False,native_victim_world_and_facing_turn_not_shown=True)
    except BaseException:
        (folder/'packed-grab-evidence-failed.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8');raise
    if sha(source)!=author['candidate_sha256']or any(artifact_digest(n,(package/n).read_bytes())!=h for n,h in author['baseline223_files'].items()):raise ValueError('Read-only audit changed source/package')
    (folder/'packed-grab-evidence.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pass_all=True,geometry=result,source_sha256=sha(source))))


if __name__=='__main__':main()
