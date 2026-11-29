"""Read-only fit-scene image/UV bridge to the actual DAE whole-face pass bank.

Opens, evaluates and inspects the actual completed own33 fit, never saves it.
No source corner is replaced. Repeated UV classes are allowed only when their
complete emitted ST/tile sequences are identical after cyclic corner rotation.
"""
import argparse
from collections import defaultdict
import hashlib
import itertools
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados import native_model_study_v1 as S


def material_regions(actor):
    images={h:r for (costume,r),(p,h)in S.original_source_images().items()if costume=='normal'}
    result={};proof={}
    for mat in actor.data.materials:
        S.need(mat.use_nodes and mat.node_tree is not None,'Actual image-based selected source material required')
        outputs=[n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
        S.need(len(outputs)==1,'Exactly one active source material output required')
        todo=[outputs[0]];seen=set();found={}
        while todo:
            node=todo.pop()
            if node in seen:continue
            seen.add(node)
            if node.type=='TEX_IMAGE':
                image=node.image;S.need(image is not None and image.packed_file,'Actual packed selected source image required')
                h=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()
                S.need(h in images,'Unselected image in linked source material graph')
                found[h]=dict(image=image.name,sha256=h,region=images[h])
            for socket in node.inputs:
                todo.extend(link.from_node for link in socket.links)
        S.need(len(found)==1,'Source material must bind exactly one selected normal diffuse PNG')
        binding=next(iter(found.values()));result[mat.name]=binding['region'];proof[mat.name]=binding
    S.need(set(result.values())=={'BodyA1','BodyB1','Eye1','Iris1'},'All four actual original material bindings required')
    return result,proof


def bind_faces(geometry,program,regions,st):
    buckets=defaultdict(set);faces=program['original5598_triangles'];pass_rows=defaultdict(list)
    for row in program['triangle_passes']:pass_rows[row['face']].append(row)
    for f in faces:
        uv=np.asarray(f['original_UV'])
        for c in range(3):buckets[(f['material'],*np.rint(uv[c]*100000).astype(int))].add((f['face'],c))
    used=set();result=[];maximum=0.;repeated=0
    for index,(mat,ids)in enumerate(geometry['tris']):
        uv=np.asarray([geometry['original_Blender_UV'][c]for c in ids]);region=regions[mat];key=np.rint(uv[0]*100000).astype(int)
        choices=set()
        for dx,dy in itertools.product((-1,0,1),repeat=2):choices.update(buckets[(region,int(key[0])+dx,int(key[1])+dy)])
        valid=[]
        for face,start in sorted(choices):
            if face in used:continue
            original=np.asarray(faces[face]['original_UV']);b_to_d=[(start+c)%3 for c in range(3)]
            error=float(np.abs(original[b_to_d]-uv).max())
            if error<=1e-6:valid.append((face,b_to_d,error))
        S.need(valid,'Actual source triangle has no unused same-material cyclic DAE UV face; no mirrored/reordered-corner fallback')
        def signature(item):
            face,b_to_d,_=item;values=[]
            for row in pass_rows[face]:
                coords=np.asarray(__import__('struct').unpack_from('>6h',st,row['ST_bank_offset'])).reshape(3,2)
                values.append((row['material'],row['tile'],tuple(row['whole_triangle_virtual_tile_period']),tuple(map(tuple,coords[b_to_d]))))
            return tuple(values)
        S.need(len({signature(v)for v in valid})==1,'Ambiguous repeated UV faces have different actual ST/pass semantics')
        if len(valid)>1:repeated+=1
        face,b_to_d,error=valid[0];used.add(face);maximum=max(maximum,error);d_to_b=[b_to_d.index(c)for c in range(3)]
        result.append(dict(Blender_face=index,DAE_face=face,region=region,DAE_to_Blender_corners=d_to_b,
            maximum_original_UV_difference=error,identical_ST_signature_repeated_choices=len(valid)))
    S.need(used==set(range(5598)),'All original5598 faces must participate exactly once')
    return result,dict(maximum_UV_difference=maximum,repeated_identical_ST_classes=repeated,
        all5598_face_material_cyclic_UV_bijection=True,no_inverse_winding_or_corner_geometry_substitution=True)


def main():
    S.lease();p=argparse.ArgumentParser(description=__doc__)
    for key in('fit','fit-review','textures','periodic','material-review','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='gyarados-actual-fit-DAE-cyclic-face-binding-v1',pass_source_binding=False,
        original_source_or_scene_modified=False,model_or_native_accepted=False)
    try:
        fit,geometry,inputs=S.fit_inputs(a.fit,a.fit_review)
        texture,program,packet,st,more=S.texture_inputs(a.textures,a.periodic,a.material_review);inputs.update(more)
        import bpy
        bpy.ops.wm.open_mainfile(filepath=fit['candidate'],load_ui=False)
        actor=bpy.data.objects['Gyarados_Rigid33Study'];reference=bpy.data.objects['GyaradosM']
        S.need(len(actor.data.vertices)==len(reference.data.vertices)==2940 and
            len(actor.data.polygons)==len(reference.data.polygons)==5598 and
            len(bpy.data.objects['Armature'].data.bones)==62 and len(bpy.data.objects['Gyarados_Runtime33Study'].data.bones)==33,
            'Actual preserved original62/40 and selected33/full5598 required')
        regions,bindings=material_regions(actor);uv=actor.data.uv_layers.active
        for index,face in enumerate(actor.data.polygons):
            name,ids=geometry['tris'][index]
            S.need(name==actor.data.materials[face.material_index].name and len(ids)==len(face.loop_indices)==3,
                'Fit geometry/source face material or topology differs')
            for li,c in zip(face.loop_indices,ids):
                S.need(list(uv.data[li].uv)==geometry['original_Blender_UV'][c], 'Fit geometry/source corner UV differs')
        faces,stats=bind_faces(geometry,program,regions,st)
        S.need(all(S.sha(q)==h for q,h in inputs.items()),'Actual source/fit/material input changed during read-only binding')
        result.update(pass_source_binding=True,helper_sha256=S.sha(__file__),actual_fit_sha256=S.FIT_POSITIVE,
            actual_fit_root_review_sha256=S.FIT_ROOT_REVIEW,actual_program_sha256=S.PERIODIC_POSITIVE,
            source_geometry_sha256=S.sha(a.fit/'source-geometry.json'),actual_input_RAW_sha256=inputs,
            original_material_image_bindings=bindings,material_regions=regions,faces=faces,statistics=stats,
            source_scene_opened_read_only=True,source_scene_saved=False,native_body_joints=33,
            original_vertices=2940,original_faces=5598,source_62_rig_40_weights_and_all_pixels_preserved=True)
        S.write(out/'source-binding.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();S.write(out/'source-binding.json',result);raise


if __name__=='__main__':main()
