"""FX-only saved jagged fire tongues; all fighter and six motion bytes exact."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.append(str(ROOT/'.venv/Lib/site-packages'))
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint,assert_preserved
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.scorpion.flame_data import build


def triangulate(points):
    """Concave simple source contour, preserved rather than a fan over dents."""
    def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    indices=list(range(len(points)));area=sum(points[i][0]*points[(i+1)%len(points)][1]-points[(i+1)%len(points)][0]*points[i][1] for i in indices)
    if area<0:indices.reverse()
    out=[]
    while len(indices)>3:
        for i,b in enumerate(indices):
            a=indices[i-1];c=indices[(i+1)%len(indices)]
            if cross(points[a],points[b],points[c])<=0:continue
            if any(all(cross(points[u],points[v],points[p])>=0 for u,v in ((a,b),(b,c),(c,a))) for p in indices if p not in (a,b,c)):continue
            out.append((a,b,c));indices.remove(b);break
        else:raise ValueError('Flame contour is not a simple triangulable source polygon')
    out.append(tuple(indices));return out


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--source-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();reference=a.source_dir.resolve();prior=json.loads((reference/'authoring.json').read_text());source=Path(prior['candidate']);target=folder/'scorpion-specials.blend'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    if target.exists() or sha(source)!=prior['candidate_sha256']:raise ValueError('Preserve source/version identity')
    # Refresh the complete original material contract directly from the pinned
    # canonical file, including formerly nodeless RGBA/viewport/node properties.
    if sha(PACKAGE/'scorpion.blend')!=prior['baseline_scene_sha256']:raise ValueError('Original source snapshot changed')
    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'scorpion.blend'),load_ui=False);baseline=scene_fingerprint()
    if any(baseline[k]!=prior['preserved_assets'][k] for k in prior['preserved_assets']):raise ValueError('Original legacy source identity changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json');assert_preserved(baseline)
    before=scene_fingerprint();actions={v.name:action_fingerprint(v) for v in bpy.data.actions};flames=bpy.data.scenes['ScorpionFlameSource'];names={o['scorpion_flame_role']:o.name for o in flames.objects}
    if set(names)!={'outer','core'}:raise ValueError('Only actual editable outer/core FX allowed')
    size=prior['default_actor_size'];inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    contours={'outer':[(-35,0),(-5,-26),(30,-36),(23,-15),(70,-30),(56,-3),(115,8),(60,13),(78,43),(28,27),(0,24)],
              'core':[(-21,0),(7,-13),(29,-17),(20,-5),(63,-9),(88,7),(44,10),(50,22),(16,14)]}
    geometry={}
    for role,name in names.items():
        obj=bpy.data.objects[name];contour=contours[role];faces=triangulate(contour);native=[];triangles=[]
        for z in ((0,) if role=='outer' else (-4,4)):
            offset=len(native);native.extend(tuple(round(c*size) for c in (x,y,z)) for x,y in contour);triangles.extend(tuple(offset+i for i in t) for t in faces)
        materials=list(obj.data.materials);obj.data.clear_geometry();obj.data.from_pydata([tuple(inverse@Vector(v)) for v in native],[],triangles);obj.data.update()
        if list(obj.data.materials)!=materials:raise ValueError('FX shape edit changed palette source')
        geometry[role]=dict(vertices=native,faces=triangles,color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    after=scene_fingerprint();allowed=set(names.values())
    if any(after['meshes'][n]!=v for n,v in before['meshes'].items() if n not in allowed):raise ValueError('FX refinement changed a fighter/spear mesh')
    if any(after[k]!=before[k] for k in ('materials','material_properties','bones','rig_transform','rotation_modes','packed_images')):raise ValueError('FX refinement changed original shader/rig/image data')
    if any(action_fingerprint(bpy.data.actions[n])!=v for n,v in actions.items()):raise ValueError('FX refinement changed a saved Action')
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,entry in prior['animation_reports'].items():
        data,report=export_action(profile,rig,bpy.data.actions['SCORPION_'+slot],loop=entry['loop'])
        if data!=(reference/'animations'/f'{slot}.bin').read_bytes():raise ValueError('FX refinement changed native clip: '+slot)
        (folder/'animations'/f'{slot}.bin').write_bytes(data)
    bpy.ops.wm.save_as_mainfile(filepath=str(target));bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False)
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();decoded={}
    for obj in bpy.data.scenes['ScorpionFlameSource'].objects:
        role=obj['scorpion_flame_role'];points=[conversion@obj.matrix_world@v.co for v in obj.data.vertices]
        if max(abs(c-round(c)) for v in points for c in v)>.001:raise ValueError('Saved flame not at native integer positions')
        decoded[role]=dict(vertices=[tuple(round(c) for c in v) for v in points],faces=[tuple(p.vertices) for p in obj.data.polygons],color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    if decoded!=geometry:raise ValueError('Actual saved flame vertices/faces/palettes differ from native source')
    native,contract=build(decoded);(folder/'flame-study.asm').write_bytes(native);(folder/'flame-study-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
    result=dict(prior,candidate=str(target),candidate_sha256=sha(target),flame_geometry=decoded,preserved_assets=baseline,
        flame_refinement=dict(source_candidate_sha256=prior['candidate_sha256'],only_changed_meshes=sorted(allowed),all_original_materials_rig_images_actions_exact=True,
            all_six_packed_clips_exact=True,shape='Original jagged double-sided flat VFX tongues; smaller visible core on both depth sides, no enclosed opaque shells',
            native_palette_from_actual_saved_materials=True,body_or_game_animation_imported=False))
    if any(sha(PACKAGE/n)!=v for n,v in prior['canonical_package_sha256'].items()):raise ValueError('Canonical package changed during FX-only study')
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),flame_contract=contract,all_six_clips_exact=True)))


if __name__=='__main__':main()
