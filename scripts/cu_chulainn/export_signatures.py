"""Export the preserved actor plus reviewed actual sourced props as a matched set."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile,target
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_model import collect_material
from scripts.cu_chulainn.native_shading import collect_triangles,build_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.cu_chulainn.native_props import append_variants,spear_bytes
from scripts.cu_chulainn.native_audit import display_triangles,worlds,transform,coverage,constrained_sphere
from scripts.cu_chulainn.signature_data import SLOTS,TIMINGS,move_data,artifact_digest


@contextmanager
def only_meshes(names):
    keep=set(names);unlinked=[]
    for obj in list(bpy.context.scene.objects):
        if obj.type=='MESH' and obj.name not in keep:
            for collection in list(obj.users_collection):collection.objects.unlink(obj);unlinked.append((collection,obj))
    try:yield
    finally:
        for collection,obj in unlinked:collection.objects.link(obj)


def owned_triangles(profile,rig,names):
    with only_meshes(names):return collect_triangles(profile,rig)


def flat(triangles):return [[(tuple(round(v) for v in point),tuple(color)) for point,color in
    zip(t['vertices'],t.get('vertex_colors',[t['color']]*3))] for t in triangles]
def points(triangles):return [point for tri in triangles for point,color in tri]
def identity(data):return hashlib.sha256(data).hexdigest()
def quantized(triangles):return Counter(tuple((tuple(p),tuple(c)) for p,c in t) for t in triangles)


def evaluated_prop(obj,conversion,root_inverse,frame):
    scene=bpy.context.scene;scene.frame_set(frame);graph=bpy.context.evaluated_depsgraph_get()
    evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();mesh.calc_loop_triangles()
    colors=[collect_material(m)['color'] for m in obj.data.materials];triangles=[];discarded=[]
    for index,poly in enumerate(mesh.loop_triangles):
        row=[(tuple(root_inverse@conversion@evaluated.matrix_world@mesh.vertices[v].co),tuple(colors[poly.material_index])) for v in poly.vertices]
        packed=[tuple(round(v) for v in p) for p,c in row];a,b,c=[Vector(p) for p in packed]
        if (b-a).cross(c-a).length_squared==0:discarded.append(dict(triangle=index,actual_source_native_points=[p for p,c in row],packed=packed))
        else:triangles.append([(tuple(round(v) for v in p),c) for p,c in row])
    evaluated.to_mesh_clear()
    if not triangles or len(discarded)>max(3,.05*(len(triangles)+len(discarded))):raise ValueError('Actual sourced prop loses excessive faces at native packing: '+obj.name)
    return triangles,dict(object=obj.name,frame=frame,retained_triangles=len(triangles),native_quantized_zero_area_discarded=discarded,
        source_part=obj.get('cu_source_part'),source_role=obj.get('cu_native_prop'))


def bounds(cloud):return dict(min=[min(p[i] for p in cloud) for i in range(3)],max=[max(p[i] for p in cloud) for i in range(3)])


def actual_spear_head(obj,grip,factor):
    """The actual eight iron leaf-head faces, excluding wood/collar/buttcap."""
    faces=[p.index for p in obj.data.polygons if obj.data.materials[p.material_index].name=='Iron'
        and min(obj.data.vertices[i].co.z for i in p.vertices)>grip.z+1.10*factor]
    indices={i for face in faces for i in obj.data.polygons[face].vertices}
    if len(faces)!=8 or len(indices)!=6:raise ValueError('Actual preserved iron spear head attribution differs')
    return faces


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--donor-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);source_sha=identity(source.read_bytes());package=ROOT/'extra_characters/CuChulainn'
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    if 'cu_signatures' not in bpy.context.scene:raise ValueError('Saved reviewed signature source required')
    originals=('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')
    baseline_triangles=owned_triangles(profile,rig,originals)
    native_main=(args.donor_dir/'main.bin').read_bytes();native_model=(args.donor_dir/'character.bin').read_bytes()
    main,base_model,base_report=build_model(profile,native_main,native_model,baseline_triangles)
    if identity(base_model)!=bpy.context.scene['cu_original_model_sha256']:raise ValueError('Original warrior/spear/shield native model changed')
    visual_revision=None
    if 'cu_visual_redesign' in bpy.context.scene:
        from scripts.cu_chulainn.validate_visual_revision import validate
        visual_revision=validate(profile,rig,base_model)
    color_proof=None
    if any('vertex_colors' in t for t in baseline_triangles):
        expected=Counter((t['joint'],tuple(flat([t])[0])) for t in baseline_triangles)
        actual=Counter((joint,tuple(tri)) for joint,display in base_report['display_offsets'].items()
            for tri in display_triangles(base_model,display,head=profile['donor']['character']['table_head']))
        if actual!=expected:raise ValueError('Actual decoded actor triangles/corner colors differ from authored source')
        color_proof=dict(source_triangles=len(baseline_triangles),actual_decoded_triangles=sum(actual.values()),
            all_native_positions_and_corner_rgba_exact=True,shared_serializer_default_unchanged=True,
            explicit_smooth_geometry_joints=base_report['explicit_smooth_geometry_joints'])
    # FTData.o_attributes is +0x60, not "the end of main". The profile pins
    # that published native offset; dependency residency appends more bytes.
    attribute_offset=profile['engine']['attribute_offset'];actor_size=struct.unpack_from('>f',main,attribute_offset)[0]
    if not math.isfinite(actor_size) or not .25<=actor_size<=4:raise ValueError('Actual FTAttributes.size invalid')
    main,requests,residency=append_bullet_dependency(profile,main)
    clips={};animations={}
    for slot in ('IDLE',*SLOTS):
        action=bpy.data.actions['CUCHULAINN_'+slot];binary,report=export_action(profile,rig,action,loop=slot in ('IDLE','FALL_SPECIAL'))
        clips[slot]=dict(action=action.name,markers=[(m.name,m.frame) for m in action.pose_markers],report=report)
        animations[slot]=binary
        diagnostic=args.output_dir/'encoded-actions'/(slot+'.bin');diagnostic.parent.mkdir(parents=True,exist_ok=True);diagnostic.write_bytes(binary)
    if identity(animations['IDLE'])!=bpy.context.scene['cu_original_idle_sha256']:raise ValueError('Original idle bytes changed')
    hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R');pelvis=next(j['index'] for j in profile['joints'] if j['name']=='pelvis')
    root=next(j['index'] for j in profile['joints'] if j['engine_id']==4);rest=runtime_world_matrices(profile);root_inverse=rest[root].inverted()
    if not profile['joints'][root]['setup'] or profile['joints'][root]['name']!='root':raise ValueError('Known-created immutable root anchor differs')
    spear_local=flat(owned_triangles(profile,rig,('CuChulainnVisualSpear',)))
    original_hand=display_triangles(base_model,base_report['display_offsets'][hand],head=profile['donor']['character']['table_head'])
    if quantized(spear_local)-quantized(original_hand):raise ValueError('Actual preserved held spear triangles missing from native hand')
    empty=flat([t for t in owned_triangles(profile,rig,('CuChulainnOriginalWarrior',)) if t['joint']==hand])
    lance=flat(owned_triangles(profile,rig,('CuChulainnMountedLance',)));sword=flat(owned_triangles(profile,rig,('CuChulainnCruadin',)))
    groups=dict(hand_empty=empty,lance=lance,sword=sword);composites=dict(hand_lance=['hand_empty','lance'],hand_sword=['hand_empty','sword'])
    sampling=[];prop_clouds={};objects=[o for o in bpy.context.scene.objects if o.get('cu_native_prop') in ('chassis','wheel','horse')]
    if len([o for o in objects if o.get('cu_native_prop')=='horse'])!=2 or len([o for o in objects if o.get('cu_native_prop')=='wheel'])!=2:
        raise ValueError('Actual two-horse two-wheel chariot required')
    chassis=[];platform=None
    for obj in objects:
        if obj.get('cu_native_prop')=='chassis':
            tris,report=evaluated_prop(obj,conversion,root_inverse,0);chassis.extend(tris);sampling.append(report)
            if obj.name=='CuChariotPlatform':platform=tris
    groups['chassis']=chassis
    for phase,frame in enumerate((0,4,8)):
        wheels=[]
        for obj in objects:
            kind=obj.get('cu_native_prop')
            if kind=='chassis':continue
            tris,report=evaluated_prop(obj,conversion,root_inverse,frame);sampling.append(report)
            if kind=='wheel':wheels.extend(tris)
            else:groups['horse_'+obj.name[-1]+'_'+str(phase)]=tris
        groups['wheels_'+str(phase)]=wheels
        composites['vehicle_'+str(phase)]=['chassis','wheels_'+str(phase),'horse_L_'+str(phase),'horse_R_'+str(phase)]
    model,variants=append_variants(profile,base_model,groups,composites)
    if color_proof:
        smooth_variants=[name for name,tris in groups.items() if any(len({tuple(c) for p,c in tri})>1 for tri in tris)]
        for name in smooth_variants:
            if struct.unpack_from('>II',model,variants['variants'][name]['display']+16)!=(0xd9fdffff,0x00200005):
                raise ValueError('Colored native hand variant lacks explicit smooth shading: '+name)
        color_proof['explicit_smooth_variants']=smooth_variants
    head=profile['donor']['character']['table_head'];decoded={}
    for name,record in variants['variants'].items():
        decoded[name]=display_triangles(model,record['display'],head=head)
        expected=groups[name] if name in groups else [tri for part in composites[name] for tri in groups[part]]
        if quantized(decoded[name])!=quantized(expected):raise ValueError('Actual native decoded prop differs from source: '+name)
    (args.output_dir/'native-packed-evidence.json').write_text(json.dumps(dict(actual_groups=decoded,source_native_sampling=sampling,
        source_sha256=source_sha,original_model_sha256=identity(base_model),clips=clips),indent=2)+'\n')
    # Physical projectile derives from the entire packed held spear at release,
    # with actual default actor size and the native TopN facing prefix.
    grip_author=rig.data.bones['hand.R'].head_local+Vector((0,-.018,0));grip=rest[hand].inverted()@conversion@grip_author
    release_world=Matrix(worlds(profile,animations['SPEAR_GROUND'],12)[hand]);grip_world=release_world@grip
    r90=Matrix.Rotation(math.pi/2,4,'Y');projectile=[]
    for tri in spear_local:projectile.append([(tuple((r90@((release_world@Vector(p)-grip_world)*actor_size))),color) for p,color in tri])
    # Actual iron head vertices are above the authored1.10m collar; buttcap is excluded.
    spear_head_faces=actual_spear_head(bpy.data.objects['CuChulainnVisualSpear'],grip_author,1.)
    head_local=[Vector(p) for face in spear_head_faces for p,c in spear_local[face]]
    head_wp=[r90@((release_world@p-grip_world)*actor_size) for p in head_local]
    box=bounds(head_wp);attack_center=tuple(round((a+b)/2) for a,b in zip(box['min'],box['max']))
    attack_radius=math.ceil(max((p-Vector(attack_center)).length for p in head_wp))+3
    spear,spear_report=spear_bytes(projectile,attack_center,attack_radius);actual_wp=display_triangles(spear,target(spear,0))
    if len(spear_local)!=len(actual_wp) or any(c!=d for a,b in zip(spear_local,actual_wp) for (p,c),(q,d) in zip(a,b)):
        raise ValueError('Actual native spear face/color sequence differs from preserved held source')
    cloud_errors=[]
    for slot in ('SPEAR_GROUND','SPEAR_AIR'):
        h=Matrix(worlds(profile,animations[slot],12)[hand])
        for facing in (-1,1):
            rotation=Matrix.Rotation(facing*math.pi/2,4,'Y');wp_rotation=Matrix.Identity(4) if facing==1 else Matrix.Rotation(math.pi,4,'Y')
            for scale in ((actor_size,)*3,(.9,1.2,1.4)):
                prefix=Matrix.Translation((123,567,-33))@rotation@Matrix.Diagonal((*scale,1))
                muzzle=prefix@h@grip;ratio=Matrix.Diagonal((scale[2]/actor_size,scale[1]/actor_size,scale[0]/actor_size,1))
                maximum=max((prefix@h@Vector(p)-(muzzle+wp_rotation@ratio@Vector(q))).length
                    for held,thrown in zip(spear_local,actual_wp) for (p,color),(q,other_color) in zip(held,thrown))
                if maximum>1.5:raise ValueError('Actual held->thrown full packed cloud differs after native size/facing prefix')
                cloud_errors.append(dict(slot=slot,facing=facing,actor_scale=scale,maximum_full_cloud_error_native=maximum))
    # Charge blade head remains in hand-local space. Derive its real native
    # sphere from the exact longer lance's source head vertices.
    lance_obj=bpy.data.objects['CuChulainnMountedLance'];source_spear=bpy.data.objects['CuChulainnVisualSpear']
    lance_factor=json.loads(bpy.context.scene['cu_lance_refinement'])['charge_only_lance_factor']
    if len(lance_obj.data.vertices)!=len(source_spear.data.vertices):raise ValueError('Charge lance source topology differs')
    for a,b in zip(source_spear.data.vertices,lance_obj.data.vertices):
        if max(abs(a.co.x-b.co.x),abs(a.co.y-b.co.y),abs(grip_author.z+(a.co.z-grip_author.z)*lance_factor-b.co.z))>2e-6:
            raise ValueError('Actual charge lance differs from its recorded source axial factor')
    lance_head_faces=actual_spear_head(lance_obj,grip_author,lance_factor)
    lance_head=[Vector(p) for face in lance_head_faces for p,c in lance[face]]
    box=bounds(lance_head);tip_center=tuple(round((a+b)/2) for a,b in zip(box['min'],box['max']))
    tip_radius=math.ceil(max((p-Vector(tip_center)).length for p in lance_head))+3
    run_matrices=[worlds(profile,animations['MOUNT_RUN'],tick) for tick in range(37)]
    root_world=Matrix(run_matrices[0][root]);tip_world=[Vector(transform(m[hand],tip_center)) for m in run_matrices]
    min_tip_z=min(v.z for v in tip_world);all_vehicle=[];body_sets=[]
    (args.output_dir/'charge-coverage-inputs.json').write_text(json.dumps(dict(
        tip_local_center=tip_center,tip_local_radius=tip_radius,actual_decoded_tip_centers=[list(v) for v in tip_world],
        minimum_tip_center_z=min_tip_z,root_world=[list(row) for row in root_world],
        root_local_vehicle_bounds={name:bounds(points(decoded[name])) for name in decoded if name.startswith(('horse_','wheels_')) or name=='chassis'},
        proposed_body_forward_cap=min_tip_z-35),indent=2)+'\n')
    for kind in ('cart','L','R'):
        native=[]
        names=(['chassis',*['wheels_'+str(i) for i in range(3)]] if kind=='cart' else ['horse_'+kind+'_'+str(i) for i in range(3)])
        for name in names:native.extend(points(decoded[name]))
        cap=min(min_tip_z-35,max(p[2] for p in native)+40)
        center,radius=constrained_sphere(native,cap);body_sets.append((4,center,radius));all_vehicle.extend(native)
    body_coverage=coverage(all_vehicle,[(box[1],box[2]) for box in body_sets])
    if body_coverage>0:raise ValueError('Actual packed chariot/horse surfaces outside native body attack coverage')
    if max(center[2]+radius for joint,center,radius in body_sets)>=min_tip_z-root_world.translation.z-20:
        raise ValueError('Weaker charge sphere reaches ahead of spear sweetspot center')
    # The existing pelvis damage-collision primitive expands to encompass the
    # real mounted prop. No cloned health, invulnerability or ECB persistence.
    pelvis_local=[]
    for matrices in run_matrices:
        inverse=Matrix(matrices[pelvis]).inverted()
        pelvis_local.extend(inverse@root_world@Vector(p) for p in all_vehicle)
    hurt=bounds(pelvis_local);hurt_offset=[(a+b)/2 for a,b in zip(hurt['min'],hurt['max'])]
    hurt_size=[b-a+4 for a,b in zip(hurt['min'],hurt['max'])]
    vehicle_bounds=bounds(all_vehicle);vehicle_world=[root_world@Vector(p) for p in all_vehicle]
    if min(p.y for p in vehicle_world)<-1:raise ValueError('Actual packed native vehicle penetrates floor beyond quantization')
    probe_distances=[vehicle_bounds['min'][2]-4,(vehicle_bounds['min'][2]+vehicle_bounds['max'][2])/2,vehicle_bounds['max'][2]+4]
    low=min(p.y for p in vehicle_world);high=max(p.y for p in vehicle_world)
    probe_heights=[max(4,low+6)+(high-low-12)*i/5 for i in range(6)]
    # Feet are decoded from the actual packed preserved body and saved native
    # mount samples, rather than measuring intended IK targets.
    if not platform or quantized(platform)-quantized(decoded['chassis']):raise ValueError('Actual native platform source surfaces missing')
    contact=[];deck=max(p[1] for p in points(platform))+root_world.translation.y
    feet={side:[(t['joint'],p) for t in base_report['packed_triangles'] if profile['joints'][t['joint']]['name']=='foot.'+side for p in t['vertices']] for side in ('L','R')}
    for slot,frames in (('MOUNT_START',range(6,21)),('MOUNT_RUN',range(37)),('MOUNT_END',range(8))):
        for tick in frames:
            matrices=worlds(profile,animations[slot],tick);soles={side:min(transform(matrices[j],p)[1] for j,p in cloud) for side,cloud in feet.items()}
            error=max(abs(value-deck) for value in soles.values());contact.append(dict(slot=slot,tick=tick,actual_native_soles=soles,actual_native_deck=deck,error=error))
            if error>5:raise ValueError('Actual decoded mounted boot/deck contact exceeds5native units')
    sword_points=points(sword);box=bounds(sword_points);sword_center=tuple(round((a+b)/2) for a,b in zip(box['min'],box['max']))
    sword_radius=math.ceil(max(math.dist(p,sword_center) for p in sword_points))+3
    if sword_radius>220:raise ValueError('Sword coverage exceeds bounded first-pass blade volume')
    props=dict(**variants,default_actor_scale=actor_size,
        spear=dict(**spear_report,hand_grip_native=list(grip),full_cloud_checks=cloud_errors,
            actual_source_iron_head_polygon_indices=spear_head_faces,
            default_size_source=dict(native_FTData_o_attributes_field=0x60,main_attributes_offset=attribute_offset),
            actual_native_triangles=len(actual_wp),map_shape='whole packed source cloud enclosed by native MP diamond, head-radius forward slack'),
        sword=dict(hitboxes=[(16,sword_center,sword_radius)],source_authorship='original Cruadin double-edged interpretation'),
        vehicle=dict(body_hitboxes=body_sets,spear_hitbox=(16,tip_center,tip_radius),body_maximum_outside_native=body_coverage,
            charge_lance_axial_factor=lance_factor,actual_source_iron_head_polygon_indices=lance_head_faces,
            actual_root_local_bounds=vehicle_bounds,actual_floor_min=min(p.y for p in vehicle_world),
            minimum_sweetspot_center_forward_native=min_tip_z,maximum_body_front_native=max(c[2]+r for j,c,r in body_sets),
            pelvis_hurt_offset=hurt_offset,pelvis_hurt_size=hurt_size,probe_distances=probe_distances,probe_heights=probe_heights,
            mounted_actual_native_contacts=contact,native_sampling=sampling))
    if len(model)>256000:raise ValueError('Matched sourced-prop model exceeds working native budget')
    character_requests=('\n'.join(f'{v:04X} native donor resource' for v in profile['donor']['character']['dependencies'])+'\nEND OF REQ LIST\n').encode('ascii')
    files={'main.bin':main,'character.bin':model,'spear.bin':spear,'moves_data.asm':move_data(clips,props),
        'main_reqlist.txt':requests,'character_reqlist.txt':character_requests,'cu_chulainn.blend':source.read_bytes(),
        **{'animations/'+slot+'.bin':data for slot,data in animations.items()}}
    files['animation_sources.json']=(json.dumps({slot:dict(action=clip['action'],loop=clip['report']['loop'],
        markers=clip['markers'],duration_ticks=clip['report']['duration_ticks']) for slot,clip in clips.items()},indent=2)+'\n').encode()
    provenance=json.loads((package/'source-provenance.json').read_text())
    provenance.update(source_kind='Original Irish-warrior actor and weapons with actual acquired CC0 horse/cart-part props',
        authorship='Preserved original warrior/spear/shield; original charge-lance derivative and Cruadin sword; actual Quaternius horse and Lotnik adapted cart surfaces',
        source_game=None,source_game_asset_obtained=False,external_geometry_or_textures_used=True,
        external_assets=json.loads((ROOT/'scripts/cu_chulainn/prop-source-lock.json').read_text()),
        signature_spear_chariot='implemented_offline_gameplay_unverified',
        baseline_combat='Owned NeutralB spear, DownB chariot and UpB sword; remaining native attacks await weapon groups',
        required_next_mechanics=['Bronze hurley sweetspot/reflection','Razor shield sweep/Duban and spear A attacks','Other ranked alternatives remain tentative'],
        visual_props=dict(spear=dict(mesh='CuChulainnVisualSpear',joint='hand.R',behavior='Physical finite launched native Gae Bulg projectile'),
            mounted_lance=dict(mesh='CuChulainnMountedLance',joint='hand.R',behavior=f'Charge-only same-surface axial{lance_factor} derivative, stronger actual iron-head hitbox'),
            sword=dict(mesh='CuChulainnCruadin',joint='hand.R',behavior='Original interpreted sword, rising recovery and native blade hitbox'),
            shield=dict(mesh='CuChulainnVisualShield',joint='forearm.L',behavior='Visual only; dedicated sweep/reflection remains pending')))
    if visual_revision:
        provenance.update(source_kind='Original supplied-reference Irish-warrior redesign with preserved actual CC0 horse/cart props',
            authorship='Original authored blond warrior/anatomy/Celtic costume and baked palette shading; preserved functional spear, lance, sword and acquired CC0 vehicle sources',
            appearance_choice='Swept blond hair; cobalt brow/cheek/chest paint; bare athletic torso; fitted emerald sash/layered wrap; bronze Celtic brooch/shield; iron greaves and leather wraps',
            appearance_status='Two-pass user-requested redesign from three supplied illustrations; generated design sheet followed by authored native mesh, not an acquired human mesh/game rip',
            visual_redesign=dict(date='2026-11-26',design_document='docs/cu-chulainn-visual-design.md',
                source_reference_role='User-supplied JPG illustrations, inspiration only',native_actor_base_sha256=identity(base_model),
                preserved_signature_source_sha256=visual_revision['source_sha256'],all12_action_bytes_and_markers_exact=True,
                native_profile_rig_functional_props_and_source_prop_actions_exact=True))
        if visual_revision.get('revision',1)>=2:
            provenance.update(appearance_choice='Softer blond head/face, slimmer curved arms/hands, cobalt paint, emerald sash/short asymmetric waist cloth, loose stone-grey trousers and rounded mid-calf leather boots; hard shoulder cap and tall iron shin plates removed',
                authorship='Original authored anatomy/cloth/boot refinement and interpolated opaque native corner colors; separate spear/shield/sword/vehicle sources and all twelve Action binaries preserved',
                appearance_status='Second visual refinement responds to nutcracker-like proportions, odd arms, stiff skirt and shin-guard boots; actual source/native views reviewed; live user acceptance pending')
            provenance['visual_redesign'].update(revision=2,native_shading='CuVertexRGBA corner attribute serialized into actual native vertex RGBA',
                previous_visual_base_sha256=visual_revision['previous_visual_base_sha256'])
    files['source-provenance.json']=(json.dumps(provenance,indent=2)+'\n').encode()
    manifest=dict(schema='cu-signatures-source-export-v1',blend_sha256=source_sha,
        profile_sha256=identity((package/'profile.json').read_bytes()),original_model_sha256=identity(base_model),
        original_idle_sha256=identity(animations['IDLE']),original_actor_triangles=base_report['triangles'],
        triangles=base_report['triangles']+sum(len(value) for value in groups.values()),model_bytes=len(model),
        model_sha256=identity(model),animations=clips,props=props,projectile_residency=residency,
        actor_source='original recorded Irish-warrior baseline; no acquired human game rip',
        acquired_props='actual Quaternius CC0 Horse/Run and Lotnik CC0 selected wheel/board/axle geometry',
        prop_source_lock_sha256=identity((ROOT/'scripts/cu_chulainn/prop-source-lock.json').read_bytes()),
        original_scene_sha256=json.loads(bpy.context.scene['cu_vehicle_source_report'])['source_sha256'],
        original_prop_authorship='Gae Bulg spear, longer charge-only derivative and Cruadin sword interpretation; new cart flat finish',
        native_root_anchor='existing setup=true immutable root engine4; complete profile/hidden-parts contract unchanged',
        signature_moves_implemented_offline=True,live_gameplay_verified=False,
        generated_text_hash_mode='lf_normalized',generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    if visual_revision:
        manifest.update(visual_revision=visual_revision,
            actor_base_model_sha256=identity(base_model),actor_base_triangles=base_report['triangles'],
            original_model_sha256=visual_revision['historical_original_model_sha256'],original_actor_triangles=1416,
            actor_source='original supplied-reference redesign; original actor lineage retained; no acquired human game rip')
    if color_proof:manifest['native_vertex_color_proof']=color_proof
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(**manifest,files={name:dict(bytes=len(data),sha256=identity(data)) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.output_dir/'native-evidence.json').write_text(json.dumps(dict(actual_groups=decoded,coverage=props['vehicle'],spear=props['spear']),indent=2)+'\n')
    if identity(source.read_bytes())!=source_sha:raise ValueError('Read-only export changed source')
    print(json.dumps(dict(model_bytes=len(model),triangles=manifest['triangles'],original_model_sha256=identity(base_model),
        spear_bytes=len(spear),native_body_coverage=body_coverage,full_cloud_checks=len(cloud_errors))))


if __name__=='__main__':main()
