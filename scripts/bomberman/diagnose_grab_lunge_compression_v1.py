"""Observe all162 quarters and split source interpolation/reduction/quantization; no BIN output or packet qualification."""
import argparse
import ast
import base64
import hashlib
import json
import os
import re
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
import numpy as np
from mathutils import Vector
import blend_gamespace as BG
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as INSPECT
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.audit_grab_quarters_v2 import fractional_sampler, source_worlds, packed_worlds
from scripts.bomberman.compatibility import linear_animation
from scripts.bomberman.grab_fractional_decoder_v1 import quarter_values
from scripts.bomberman.prepare import REFERENCE

FLAGS = 0x10000001
EPS = 2e-5
PRIVATE_SHA = '1e3b5ba4ef2c11846a50ed029603e6423fa554efabca232748a54d96503c8a1a'
AUTHOR_PATH = 'scripts/bomberman/study_grab_lunge_ik_v5.py'
AUTHOR_SHA = '212c316d7c76e91f150701423da3b10615ef3b693c68bfed4961ae5c0a37a336'
HELPERS = (
    'scripts/bomberman/diagnose_grab_lunge_compression_v1.py', AUTHOR_PATH,
    'scripts/bomberman/export_grab_lunge_packets_v3.py',
    'scripts/bomberman/export_grab_lunge_packets_v2.py',
    'scripts/bomberman/export_grab_lunge_packets_v1.py',
    'scripts/bomberman/study_grab_lunge_ik_v4.py',
    'scripts/bomberman/author_grabs_v8.py', 'scripts/bomberman/inspect_grab_source_reach_v1.py',
    'scripts/bomberman/hurt_audio_contract_v1.py', 'scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/bomberman/audit_grab_quarters_v2.py', 'scripts/bomberman/grab_fractional_decoder_v1.py',
    'scripts/bomberman/prepare.py', 'scripts/bomberman/compatibility.py',
    'scripts/ssb64_model/blend_gamespace.py', 'scripts/ssb64_model/model_files.py',
    'scripts/ssb64_model/figatree.py', 'scripts/ssb64_model/jointanim.py',
    'scripts/ssb64_model/export_model.py', 'scripts/ssb64_model/motions.py', 'SSB.py',
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def path(value, missing=False):
    value = Path(value)
    return V2.chain(value if value.is_absolute() else Path.cwd()/value, missing=missing)


def matrix_error(aa, bb):
    return max(float(np.max(np.abs(a-b))) for a,b in zip(aa,bb))


def fword(value):
    return struct.pack('>f',float(value)).hex()


def decoded_word_differences(f, left, li, right, ri, channels=JA.EDITABLE):
    rows=[]
    for joint in f.details['hi']['joints']:
        name=f'joint_{joint.index:02d}'
        rest=JA.rest_values(joint)
        for channel in channels:
            a=left.get(name,{}).get(channel)
            b=right.get(name,{}).get(channel)
            va=rest[channel] if a is None else a[li]
            vb=rest[channel] if b is None else b[ri]
            if fword(va)!=fword(vb):
                rows.append(dict(joint=joint.index,channel=channel,left=va,right=vb,
                                 left_decoded_F32=fword(va),right_decoded_F32=fword(vb)))
    return rows


def material_users():
    owners=bpy.data.user_map()
    return A.plain({m.name:dict(users=int(m.users),fake_user=bool(m.use_fake_user),
                    owners=sorted((o.bl_rna.identifier,o.name_full)for o in owners.get(m,set())))
                    for m in sorted(bpy.data.materials,key=lambda m:m.name)})


def byte_only_loader():
    # These exact functions resolve bytes/relocations, never images. Avoid only
    # export_model's unrelated module-level PIL extension import in Blender.
    from types import SimpleNamespace
    import motions as MO
    from SSB import N64, SSBtbl
    from scripts.bomberman import prepare as PREP
    pins = {
        'scripts/ssb64_model/export_model.py':'a001de5825644670afa07b911731342cbab28fe0836a6f9f35b73a18cdb9da64',
        'scripts/bomberman/prepare.py':'b8ec9f23eb44fc7aa93c86b0724a0c5eb75628a3c83514e22f1d8719a4d67139',
        'scripts/ssb64_model/motions.py':'7703908263ae42d127ce9c77e2753b874bbe259f4e82f5e03e49c0464144c2c6',
        'SSB.py':'8c540bc1d4e19571b6a67e6f34780a7ce5ea9ff6d3d6b7b1fb4f72403d4f6ea8',
    }
    raw = {name:path(ROOT/name).read_bytes() for name in pins}
    need(all(sha(raw[name])==expected for name,expected in pins.items()),
         'Exact byte-loader implementation closure differs')
    tree = ast.parse(raw['scripts/ssb64_model/export_model.py'])
    selected = [node for node in tree.body if isinstance(node,ast.FunctionDef)
                and node.name in ('read_config','folder_external_data')]
    need([node.name for node in selected]==['read_config','folder_external_data'],
         'Exact two byte-resolution definitions required')
    pure = dict(os=os,re=re,MF=MF,MO=MO,N64=N64,SSBtbl=SSBtbl)
    exec(compile(ast.Module(body=selected,type_ignores=[]),'<owned-exact-byte-resolution>','exec'),pure)
    tree = ast.parse(raw['scripts/bomberman/prepare.py'])
    selected_loaders = [node for node in tree.body if isinstance(node,ast.FunctionDef)
                        and node.name=='load_folder']
    need(len(selected_loaders)==1,'Exact single selected-folder loader required')
    loader = selected_loaders[0]
    need(ast.dump(loader.body[0],include_attributes=False)==
         ast.dump(ast.parse('import export_model as EX').body[0],include_attributes=False),
         'Only the exact import of the image-export module may be isolated')
    original_ast = ast.dump(loader,include_attributes=False)
    del loader.body[0]
    context = dict(PREP.__dict__,EX=SimpleNamespace(**{name:pure[name]
                   for name in ('read_config','folder_external_data')}))
    exec(compile(ast.Module(body=[loader],type_ignores=[]),'<owned-selected-folder-loader>','exec'),context)
    proof = dict(schema='bomberman-private-byte-only-selected-folder-loader-v1',
                 source_module_sha256=pins,
                 exact_original_load_folder_AST_sha256=sha(original_ast.encode()),
                 isolated_load_folder_AST_sha256=sha(ast.dump(loader,include_attributes=False).encode()),
                 selected_function_AST_sha256={node.name:sha(ast.dump(node,include_attributes=False).encode())
                                               for node in selected},
                 sole_transform='Omit exact import export_model as EX; supply exact two byte functions privately',
                 no_PIL_stub_or_image_service_or_shared_module_mutation=True)
    return context['load_folder'],proof


def float_references(f, values, duration):
    full, reduced, key_ledger = {}, {}, {}
    for joint in f.details['hi']['joints']:
        name=f'joint_{joint.index:02d}'
        v=values[name];rest=JA.rest_values(joint)
        tracks={JA.NAMES.index(k):seq for k,seq in v.items()
                if max(abs(float(x)-rest[k]) for x in seq)>FT.WRITE_TOL[FT._kind(JA.NAMES.index(k))]/4}
        tr=sorted(tracks)
        keys=FT._linear_keys(np.array([tracks[t]for t in tr]),
                            np.array([FT.WRITE_TOL[FT._kind(t)]for t in tr])[:,None]*.6,[]) if tr else []
        key_ledger[name]=dict(retained_tracks=[JA.NAMES[t]for t in tr],integer_keys=keys)
        full[name]={};reduced[name]={}
        for channel in JA.EDITABLE:
            seq=v[channel]
            full[name][channel]=[float(np.interp(q/4,range(duration+1),seq))for q in range(duration*4+1)]
            reduced[name][channel]=([float(np.interp(q/4,keys,[seq[k]for k in keys]))for q in range(duration*4+1)]
                                    if JA.NAMES.index(channel)in tracks else [rest[channel]]*(duration*4+1))
    return full,reduced,key_ledger


def point_witness(left,right,points):
    best=None
    for owner,vertices in points.items():
        a,b=left[owner]@vertices,right[owner]@vertices
        delta=np.abs((a-b)[:3]);axis,index=np.unravel_index(np.argmax(delta),delta.shape)
        if best is None or float(delta[axis,index])>best['max_abs_component_error']:
            best=dict(owner=int(owner),component=int(axis),local_point=vertices[:,index].tolist(),
                      before=a[:3,index].tolist(),after=b[:3,index].tolist(),
                      max_abs_component_error=float(delta[axis,index]),
                      same_point_Euclidean_distance=float(np.linalg.norm((a-b)[:3,index])))
    return best


def interpolation_inputs(f,owner,local,values,full,reduced,decoded,quarter,tick,action):
    chain=[];index=owner
    while index is not None:
        chain.append(index);index=f.details['hi']['joints'][index].parent
    chain.reverse();lo=int(np.floor(tick));hi=int(np.ceil(tick));out=[]
    curves=A.curves(action)
    for index in chain:
        name=f'joint_{index:02d}';rest=JA.rest_values(f.details['hi']['joints'][index])
        prev={k:values[name][k][lo]for k in JA.EDITABLE}
        out.append(dict(joint=index,source_local_matrix=np.array(local[name]).tolist(),
            source_decomposed=JA.decompose(local[name],prev),integer_before=prev,
            integer_after={k:values[name][k][hi]for k in JA.EDITABLE},
            all_integer_linear={k:full[name][k][quarter]for k in JA.EDITABLE},
            reduced_prequantization={k:reduced[name][k][quarter]for k in JA.EDITABLE},
            decoded={k:decoded.get(name,{}).get(k,[rest[k]]*(quarter+1))[quarter]for k in JA.EDITABLE},
            actual_source_keys=[dict(path=c.data_path,index=c.array_index,
                keys=[dict(co=list(p.co),interpolation=p.interpolation,
                           handle_left=list(p.handle_left),handle_right=list(p.handle_right))
                      for p in c.keyframe_points if lo<=p.co.x<=hi])
                for c in curves if c.data_path.startswith('pose.bones["'+name+'"]')]))
    return A.plain(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source-package','study','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root heavy lease required')
    source,study,out=path(args.source_package),path(args.study),path(args.output,True)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own packet artifact required')
    for protected in (source,study,ROOT/'extra_characters/Bomberman'):
        protected=path(protected)
        need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),
             'Packet output overlaps protected input')
    author_path=path(study/'source-lunge-study.json')
    author_raw=author_path.read_bytes();author=json.loads(author_raw)
    need(author.get('passed')is True and author.get('source_saved')is True
         and author['schema']=='bomberman-source55-planted-lunge-IK-study-v5'
         and author['source_Actions']==55 and author['installed']is False,
         'Actual passing saved55 author V5 receipt required; no failed/partial row union')
    need(author['helpers'][AUTHOR_PATH]==AUTHOR_SHA and sha(path(ROOT/AUTHOR_PATH).read_bytes())==AUTHOR_SHA,
         'Exact qualified author producer required')
    need(author['asset_retention_witness_sha256']=='d43da3478df46360a2655513b742a423321f7c7c1fd2187eaa81d2835f5230f3'
         and author['retained_legacy_materials']==['BomberJetGreen','BomberJetShell']
         and author['material_retention_is_only_declared_fake_user_metadata']is True
         and author['saved_material_users_readback']==author['saved_material_users_expected'],
         'Explicit two-orphan-material retention contract required')
    protection=author['final_protection']
    need(not protection['errors'] and protection['checks'] and all(protection['checks'].values()),
         'Author input protection is not complete')
    candidate=path(author['candidate'])
    need(candidate.is_relative_to(study) and candidate.name=='bomberman-grab-lunge-source55.blend',
         'Actual private saved55 scene role differs')
    candidate_before=candidate.read_bytes()
    need(sha(candidate_before)==author['candidate_sha256'],'Saved55 scene SHA differs')
    before=V2.snapshot(source,276)
    need({n:sha(b)for n,b in before.items()}==author['source276_RAW'],'Actual private276 author inputs differ')
    private_raw=before['grab_envelope_source/profile.json']
    need(sha(private_raw)==PRIVATE_SHA,'Exact private provenance required')
    private=json.loads(private_raw)
    canonical=path(ROOT/'extra_characters/Bomberman')
    canonical_before=V2.snapshot(canonical,275)
    need({n:sha(b)for n,b in canonical_before.items()}==private['parent275_RAW'],
         'Actual unchanged275 predecessor differs')
    helpers={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}
    reference_path=path(Path(REFERENCE)/'model.gltf');reference_before=reference_path.read_bytes()
    owned=json.loads(before['animation_sources.json'])['owned']
    variants=author['variants']
    expected={'GRAB_LUNGE_STUDY_V1':('GRAB_NATIVE_V1',28),
              'GRAB_PULL_LUNGE_STUDY_V1':('GRAB_PULL_NATIVE_V1',12)}
    need(set(variants)==set(expected) and len(owned)==53,'Exact paired candidate/old53 domain required')
    out.mkdir(parents=True,exist_ok=False);(out/'animations').mkdir()
    report=dict(schema='bomberman-grab-lunge-quarter-compression-diagnosis-v1',passed=False,
        installed=False,public_producer_or_compiled_or_native_or_GPU_qualified=False,
        packet_qualified=False,BIN_files_written=False,original_policy_failed_rows=[],
        author_receipt_sha256=sha(author_raw),candidate_sha256=sha(candidate_before),
        helpers=helpers,source276_RAW={n:sha(b)for n,b in before.items()},
        source_R110_profile_is_inert_provenance=True,current_grabs_RAW_sha256=sha(before['grabs_data.asm']),
        required_later_R30_grabs_RAW_sha256=sha(base64.b64decode(private['original_grabs_RAW_base64'],validate=True)),
        R30_private_build_must_restore_authenticated_original_grabs=True,
        generic_actual_config_loader='private exact AST of scripts.bomberman.prepare.load_folder with exact byte-only EX definitions',
        legacy_author_only_canonical_pair_guard_unchanged=True,rows=[],animations={})
    rig=gs=restore=None
    try:
        # Current API reads the explicit selected config and actual resource heads.
        # The old grab_author_pair_v1 canonical/config46ba guard is never bypassed.
        load_folder,loader_proof=byte_only_loader()
        report['byte_only_loader']=loader_proof
        f=load_folder(source)
        need(FT.joint_order(f,FLAGS)==list(range(4,29)) and len(f.details['hi']['joints'])==25,
             'Actual capture25 flags/traversal changed')
        geo,_=MF.decode_model(f,f.details['hi']['joints'],f.details['hi']['mobjs'],
                            [(j.index,j.dl)for j in f.details['hi']['joints']if j.dl is not None])
        need(len(geo.tris)==286,'Exact preserved solid286 domain required')
        grouped={}
        for tri in geo.tris:
            for owner,point,*_ in tri.corners:
                grouped.setdefault(owner,set()).add(tuple(float(v)for v in point))
        points={owner:np.column_stack((list(v),np.ones(len(v)))).T for owner,v in grouped.items()}
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=BG._GameSpace.make(REFERENCE)
        need(gs is not None and gs.arm==rig and len(bpy.data.actions)==55,'Actual saved55 rig required')
        old_names=set(author['original53_Action_sha256'])
        new_names={v['action']for v in variants.values()}
        need(len(old_names)==53 and len(new_names)==2 and not(old_names&new_names)
             and {a.name for a in bpy.data.actions}==old_names|new_names,
             'Complete original53 plus exact two candidate identities required')
        need(all(v['action']=='BOMBERMAN_'+slot and v['duration']==expected[slot][1]
                 for slot,v in variants.items()),'Paired source Action roles/durations differ')
        need(all(A.digest(A.record(bpy.data.actions[n]))==h for n,h in author['original53_Action_sha256'].items()),
             'Saved55 original53 Action fingerprints differ')
        need(all(A.digest(A.record(bpy.data.actions[v['action']]))==v['record_sha256']for v in variants.values()),
             'Actual saved candidate Action fingerprints differ')
        need(A.digest(INSPECT.asset_records(rig))==author['assets_sha256'],'Actual saved55 assets/rig differ')
        need(material_users()==author['saved_material_users_expected'],
             'Actual twelve saved materials or explicit two retention flags differ')
        need(not any(not c.mute for b in rig.pose.bones for c in b.constraints),'Unexpected live source constraints')
        gloves=[o for o in bpy.data.collections['Costume 0'].objects if o.type=='MESH'and o.get('bomberman_sprite')
                and any(g.name=='joint_12'for g in o.vertex_groups)]
        need(len(gloves)==1,'Actual unique high-detail source glove required')
        glove=gloves[0];fractional=fractional_sampler();restore=gs.keep()
        decoded={};source_poses={};packed_poses={};original_decoded={};integer_count=0
        worst_solid=worst_heavy=0.
        for slot,(parent,duration)in expected.items():
            action=bpy.data.actions[variants[slot]['action']]
            gs.use(action)
            frames,values,keys=BG.sample_action(gs,action)
            raw=linear_animation(f,FLAGS,values,loop=False)
            again_frames,again_values,_=BG.sample_action(gs,action)
            again=linear_animation(f,FLAGS,again_values,loop=False)
            need(frames==again_frames==duration+1 and raw==again,'Twice saved-source packet export differs')
            loaded=FT.load(f,raw,flags=FLAGS)
            need(loaded['note']is None and loaded['entries']==25 and loaded['frames']==duration+1
                 and not loaded['loop'] and loaded['flags']==FLAGS,'Actual finite capture25 packet differs')
            qvalues,proof=quarter_values(f,raw,FLAGS,duration)
            original=FT.load(f,before['animations/'+parent+'.bin'],flags=FLAGS)
            need(original['note']is None and original['frames']==duration+1,'Actual old parent packet differs')
            original_decoded[slot]=original['values'];decoded[slot]=qvalues
            full_values,reduced_values,key_ledger=float_references(f,values,duration)
            scale_differences=[]
            root_differences=[]
            for tick in range(duration+1):
                scale_differences.extend(decoded_word_differences(f,qvalues,tick*4,original['values'],tick,
                                                                 channels=('sx','sy','sz')))
                root_differences.extend(row for row in decoded_word_differences(
                    f,qvalues,tick*4,original['values'],tick)if row['joint']==0)
            need(not scale_differences,'Decoded packet scale words changed from retained parent')
            need(not root_differences,'Decoded packet body-root words changed from retained parent')
            for tick in range(duration+1):
                exact=gs.sample(tick);q=fractional(gs,float(tick))
                need(all(np.array_equal(exact[n],q[n])for n in exact),'Source fractional sampler integer parity failed')
                integer_count+=1
            source_poses[slot]=[];packed_poses[slot]=[]
            for quarter in range(duration*4+1):
                tick=quarter/4
                local=fractional(gs,tick)
                a=source_worlds(f,local);b=packed_worlds(f,qvalues,quarter)
                need(all(np.isfinite(m).all()for m in (*a,*b)),'Nonfinite source/packed pose')
                error=0.;source_floor=packed_floor=float('inf')
                for owner,vertices in points.items():
                    av,bv=a[owner]@vertices,b[owner]@vertices
                    error=max(error,float(np.max(np.abs((av-bv)[:3]))))
                    source_floor=min(source_floor,float(np.min(av[1])))
                    packed_floor=min(packed_floor,float(np.min(bv[1])))
                heavy=float(np.max(np.abs(a[24][:3,3]-b[24][:3,3])))
                evaluated=glove.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                try:centre=gs.Ai@(sum((evaluated.matrix_world@v.co for v in mesh.vertices),Vector())/len(mesh.vertices))
                finally:evaluated.to_mesh_clear()
                anchor=float(np.linalg.norm(a[24][:3,3]-np.array(centre)))
                full_anchor=parent=='GRAB_PULL_NATIVE_V1' or 8<=tick<=11
                row=dict(slot=slot,tick=tick,solid_pose_compression_max_error=error,
                         source_solid_min_y=source_floor,packed_solid_min_y=packed_floor,
                         heavy_origin_error=heavy,source_heavy_to_actual_glove_distance=anchor,
                         full_glove_anchor_required=full_anchor)
                full_world=packed_worlds(f,full_values,quarter)
                reduced_world=packed_worlds(f,reduced_values,quarter)
                row['factor_witnesses']=dict(
                    source_to_all_integer_Euler_linear=point_witness(a,full_world,points),
                    all_integer_linear_to_reduced_prequantization=point_witness(full_world,reduced_world,points),
                    reduced_prequantization_to_decoded=point_witness(reduced_world,b,points),
                    source_to_decoded=point_witness(a,b,points))
                if error>2.:
                    owner=row['factor_witnesses']['source_to_decoded']['owner']
                    row['offending_owner_chain_inputs']=interpolation_inputs(
                        f,owner,local,values,full_values,reduced_values,qvalues,quarter,tick,action)
                report['rows'].append(row)
                row['original_2unit_policy_passed']=(error<=2. and heavy<=2. and source_floor>=-2. and packed_floor>=-2.
                     and(not full_anchor or anchor<=2.))
                if not row['original_2unit_policy_passed']:
                    report['original_policy_failed_rows'].append(dict(slot=slot,tick=tick))
                worst_solid=max(worst_solid,error);worst_heavy=max(worst_heavy,heavy)
                source_poses[slot].append(a);packed_poses[slot].append(b)
            # Exact original encoder executes in memory only; no candidate BIN is published.
            report['animations'][slot]=dict(action=action.name,flags=FLAGS,loop=False,duration=duration,
                bytes=len(raw),sha256=sha(raw),actual_pointer_entries=loaded['entries'],
                decoded_frames=loaded['frames'],decoder_proof=proof,
                decoded_scale_F32_words_exact_to_parent=True,
                decoded_body_joint0_F32_words_exact_to_parent=True,
                source_values_and_keys_sha256=sha(A.canonical(dict(values=values,keys=keys)).encode()),
                native_AObj_or_animation_heap_budget_qualified=False,
                prequantization_key_ledger=key_ledger)
        need(integer_count==42 and len(report['rows'])==162,'Exact paired integer/quarter domain changed')
        joins=[];report['joins']=joins
        for left,right in ((('GRAB_LUNGE_STUDY_V1',8),('GRAB_LUNGE_STUDY_V1',11)),
                           (('GRAB_LUNGE_STUDY_V1',8),('GRAB_PULL_LUNGE_STUDY_V1',0))):
            aa=source_poses[left[0]][left[1]*4];bb=source_poses[right[0]][right[1]*4]
            error=matrix_error(aa,bb)
            pa=packed_poses[left[0]][left[1]*4];pb=packed_poses[right[0]][right[1]*4]
            packed_error=max(float(np.max(np.abs(((pa[owner]-pb[owner])@vertices)[:3])))
                             for owner,vertices in points.items())
            packed_anchor=float(np.max(np.abs(pa[24][:3,3]-pb[24][:3,3])))
            differences=decoded_word_differences(f,decoded[left[0]],left[1]*4,decoded[right[0]],right[1]*4)
            joins.append(dict(left=left,right=right,source_all25_matrix_error=error,
                              packed_solid_join_error=packed_error,packed_heavy_join_error=packed_anchor,
                              decoded_local_word_differences=differences))
            need(error<=EPS and packed_error<=2. and packed_anchor<=2.,'Paired source/packed join exceeded bounds')
        endpoints=[];report['protected_endpoints']=endpoints
        for slot,tick in (('GRAB_LUNGE_STUDY_V1',0),('GRAB_LUNGE_STUDY_V1',28),('GRAB_PULL_LUNGE_STUDY_V1',12)):
            parent=expected[slot][0];gs.use(bpy.data.actions[owned[parent]['action']])
            reference=source_worlds(f,fractional(gs,float(tick)))
            error=matrix_error(source_poses[slot][tick*4],reference)
            differences=decoded_word_differences(f,decoded[slot],tick*4,original_decoded[slot],tick)
            endpoints.append(dict(slot=slot,tick=tick,source_all25_matrix_error=error,
                                  decoded_local_word_differences=differences))
            need(error<=EPS,'Original source endpoint changed')
        report.update(passed=True,diagnostic_completed=True,
            original_2unit_policy_passed=not report['original_policy_failed_rows'],
            source_integer_poses=integer_count,source_packed_quarters=len(report['rows']),
            solid_triangles=286,source_Actions=55,old53_Actions_preserved=True,
            max_solid_pose_compression_error=worst_solid,max_heavy_origin_error=worst_heavy,
            geometry_is_preserved_native_VTX_not_new_model_export=True,
            model_space_not_actual_native_player_world=True,
            raw_VADPCM_or_model_or_Main_or_ASM_or_binding_changed=False,
            new_stream_native_loop_END_or_capture_or_matchup_or_GPU_qualified=False)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        if restore is not None:
            try:restore()
            except Exception as error:errors.append('scene restore: '+repr(error))
        if gs is not None:
            try:
                checks['old53_Action_records_exact']=all(A.digest(A.record(bpy.data.actions[n]))==h
                    for n,h in author['original53_Action_sha256'].items())
                checks['new2_Action_records_exact']=all(A.digest(A.record(bpy.data.actions[v['action']]))==v['record_sha256']
                    for v in variants.values())
                checks['assets_exact']=A.digest(INSPECT.asset_records(rig))==author['assets_sha256']
                checks['material_retention_exact']=material_users()==author['saved_material_users_expected']
            except Exception as error:errors.append('scene identity: '+repr(error))
        for name,fn in (
            ('private276_RAW_exact',lambda:V2.snapshot(source,276)==before),
            ('canonical275_RAW_exact',lambda:V2.snapshot(canonical,275)==canonical_before),
            ('saved55_scene_RAW_exact',lambda:candidate.read_bytes()==candidate_before),
            ('actual_author_receipt_RAW_exact',lambda:author_path.read_bytes()==author_raw),
            ('reference_RAW_exact',lambda:reference_path.read_bytes()==reference_before),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:sha(path(ROOT/n).read_bytes())for n in HELPERS})):
            try:checks[name]=fn()
            except Exception as error:errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):report['passed']=False
        try:
            path(out)
            with(out/'quarter-compression-diagnosis.json').open('x',encoding='utf-8')as stream:
                json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
        except Exception:
            if primary is None:raise
            print('Paired-packet receipt unavailable',file=sys.stderr)
        if primary is None and not report['passed']:raise ValueError('Private paired-packet input protection failed')
    print(json.dumps({k:report[k]for k in ('passed','source_integer_poses','source_packed_quarters','animations')}),flush=True)


if __name__=='__main__':main()
