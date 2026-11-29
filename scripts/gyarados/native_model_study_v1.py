"""Source-specific, uninstalled male33 model study support.

No selected-source changes, ownership folding, LOD or unit-ratio fallback.
The pre/post reload schedule uses real flags1 parent/current contexts; its
static cache proof is deliberately separate from native visibility/player use.
"""
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import gbi_writer as GW
import import_fighter as IF
import jointanim as JA
import jointmap as JM
import model_files as MF
import materials as MAT
from scripts.gyarados.emit_native_tile_packets import SOURCE, RECOVERY, DAE, source_triangles
from scripts.gyarados.inspect_native_tile_seams import decode_packet

CAP, CACHE, MIN_FREE = 0x3FFFC, 32, 9
FIT_HELPER = 'c4f1271ff99e4ee5b21b45cfcb6e9b9a8522faf93573f0a85a98158bcb0384c4'
RGB_HELPER = '507678946028f113041c2db75c3c67c9c076a90fffd7287c6bcac00bcb1f4483'
PACKET_HELPER = '78c565c18324ed6b8f1cb98c85183cad831d331c3ac1ec567a5d4d2972cbdbbd'
BASE_PACKET_HELPER = 'bc1c3436ecf2b118ba31f139f7e46832fa3034b5b07bfcfd399f5b1adb7a27b0'
PERIODIC_HELPER = '257ab1df7ff0a0767f93acc5b9ef5ced4ba495552fceb82eef36885bd8e931bf'
# Actual completed evidence only. A coordinator records a reviewed literal-pin
# transition after each real job; CLI hashes cannot override these None pins.
FIT_POSITIVE = FIT_ROOT_REVIEW = RGB_POSITIVE = RGB_FULL16_REVIEW = None
PERIODIC_POSITIVE = PERIODIC_ROOT_REVIEW = SOURCE_BRIDGE_POSITIVE = None
BUDGET_POSITIVE = EMISSION_POSITIVE = BYTE_AUDIT_POSITIVE = None
NATIVE_CONSTRUCTOR_POSITIVE = NATIVE_POINT_POSITIVE = CPU_VISUAL_ROOT_REVIEW = None
STATE_OPS = {0xD7, 0xD9, 0xE2, 0xE3, 0xE6, 0xE7, 0xE8,
             0xF0, 0xF2, 0xF3, 0xF5, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD}
PROLOGUE = bytes.fromhex('e700000000000000db0a0000ffffff00db0a0004ffffff00'
    'db0a00184c4c4c00db0a001c4c4c4c00d9ffffff00020000e700000000000000fc327e05ff17fdff')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unique_fields(rows):
    out={}
    for key,value in rows:
        need(key not in out,'Duplicate JSON field: '+str(key));out[key]=value
    return out


def bad_constant(value):
    raise ValueError('Nonfinite JSON scalar: '+value)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=unique_fields,parse_constant=bad_constant)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8', newline='\n')


def json_state(value):
    """Only serialization, never subset projection or numeric normalization."""
    return json.loads(json.dumps(value, allow_nan=False),object_pairs_hook=unique_fields,parse_constant=bad_constant)


def lease():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')


def original_source_images():
    from scripts.gyarados.prepare_runtime_textures import SOURCE_IMAGES
    recovery_path=ROOT/'artifacts/gyarados/source-rig-20261128/v4/source-recovery.json'
    need(sha(recovery_path)==RECOVERY,'Immutable original62/40 recovery receipt required')
    recovery=read(recovery_path);base=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados'
    result={}
    for costume,folder in(('normal','images'),('shiny','images_shiny')):
        for region in('BodyA1','BodyB1','Eye1','Iris1'):
            path=base/folder/('pm0130_00_'+region+'.png')
            expected=(recovery['packed_original_PNGs'][SOURCE_IMAGES[region]] if costume=='normal' else
                recovery['packed_shiny_PNGs']['Gyarados_ShinySource_pm0130_00_'+region+'.png'])
            need(sha(path)==expected,'Actual selected male normal/shiny original PNG changed')
            result[costume,region]=(path,expected)
    return result


def pinned(path, positive, label):
    need(positive is not None and sha(path) == positive, 'Actual literal ' + label + ' pin required')
    return read(path)


def exact_chain(data, head):
    if head == CAP:
        return {}
    out, field = {}, head
    while True:
        need(type(field) is int and field % 4 == 0 and 0 <= field <= len(data)-4 and field not in out,
             'Invalid, duplicated or cyclic relocation field')
        following, target = struct.unpack_from('>HH', data, field)
        out[field] = target * 4
        if following == 0xFFFF:
            break
        field = following * 4
    need(out == MF.chain(data, head), 'Independent strict chain disagrees with existing reader')
    return out


def fit_inputs(fit_dir, review_path):
    fit_path, geometry_path = fit_dir/'native-fit-study.json', fit_dir/'source-geometry.json'
    fit = pinned(fit_path, FIT_POSITIVE, 'same-source full5598 neutral-fit')
    review = pinned(review_path, FIT_ROOT_REVIEW, 'personally viewed neutral-fit root review')
    need(fit['schema'] == 'gyarados-own33-neutral-giant-fit-source-payload-v1' and fit['pass_neutral_study'] and
         fit['helper_sha256'] == FIT_HELPER and fit['geometry'] == 'full5598' and fit['runtime_vertices'] == 2940 and
         fit['runtime_faces'] == 5598 and fit['original_reference_sha256'] == SOURCE and
         fit['source_recovery_sha256'] == RECOVERY and sha(geometry_path) == fit['source_geometry_sha256'] and
         sha(fit['candidate']) == fit['candidate_sha256'] and fit['actual_localLOD_report_sha256'] is None and
         fit['original62_40_5598_UVs_weights_pixels_preserved'] and
         fit['all_source33_roles_retained_including_zero_dominant_frames'] and
         fit['maximum_neutral_native_bind_error'] <= 2e-5 and
         fit['maximum_actual_s16_neutral_surface_error_native'] <= 2 and
         fit['prospective_default_Size'] == 2.5 and fit['default_Size_applied_in_geometry_zero_times'],
         'Actual full source,33 roles, neutral bounds and Size-once fit required')
    need(review['actual_neutral_fit_sha256'] == FIT_POSITIVE and
         review['personally_viewed_all_four_fitted_views'] and
         review['accepted_for_bounded_source_motion_comparison'], 'Actual fit appearance review required')
    views = fit['fitted_front_side_and_threequarter_views']
    need(set(views) == {'negative-Y','positive-X','three-quarter','reverse-three-quarter'} and
         all(sha(v['path']) == v['sha256'] for v in views.values()), 'All four actual fitted source view bytes required')
    geometry = read(geometry_path)
    need(geometry['schema'] == 'gyarados-own33-neutral-source-corners-v1' and geometry['geometry'] == 'full5598' and
         geometry['source_recovery_sha256'] == RECOVERY and geometry['selected_candidate_sha256'] == SOURCE and
         geometry['actual_source_reference62_40_5598_exact'] and geometry['native_body_joints'] == 33 and
         geometry['total_engine_slots'] == 37 and geometry['default_Size'] == 2.5 and
         geometry['default_Size_not_baked'] and len(geometry['tris']) == 5598 and
         all(len(geometry[k]) == 16794 for k in ('pos', 'nrm', 'joint', 'original_Blender_UV')),
         'Actual full geometry corner payload required; localLOD is not this branch')
    inputs = {str(p.resolve()): sha(p) for p in (fit_path, geometry_path, review_path, Path(fit['candidate']))}
    need(all(sha(p) == h for p,h in fit['actual_input_SHA256'].items()), 'Actual neutral-fit input bytes changed')
    inputs.update(fit['actual_input_SHA256'])
    inputs.update({v['path']:v['sha256'] for v in views.values()})
    return fit, geometry, inputs


def texture_inputs(textures_dir, periodic_dir, review_path):
    textures_path = textures_dir/'runtime-textures.json'
    texture = pinned(textures_path, RGB_POSITIVE, 'actual RGBV2 derivation')
    program_path = periodic_dir/'periodic-face-pass-program.json'
    program = pinned(program_path, PERIODIC_POSITIVE, 'actual whole-face periodic emission')
    review = pinned(review_path, PERIODIC_ROOT_REVIEW, 'actual full16/material/periodic root review')
    need(texture['pass_all'] and texture['helper_sha256'] == RGB_HELPER and texture['neighbor_source_ring_revision'] == 2 and
         texture['editable_source_sha256'] == SOURCE and texture['source_filter_not_changed'] and
         program['schema'] == 'gyarados-whole-source-face-periodic-filter-ST-program-v1' and program['pass_all'] and
         program['helper_sha256'] == PERIODIC_HELPER and program['actual_textures_sha256'] == RGB_POSITIVE and
         program['actual_source_full16_review_sha256'] == RGB_FULL16_REVIEW and
         program['actual_program_passes'] == 6943 and len(program['triangle_passes']) == 6943 and
         len(program['packets']) == 64 and len(program['original5598_triangles']) == 5598 and
         program['original6328_ST_bytes_exact_prefix'] and program['all64_packet_bytes_RAW_unchanged'] and
         program['all5598_positions_faces_UV_weights_pixels_unchanged'] and
         program['no_barycentric_vertex_or_owner_reassignment'], 'Actual reviewed RGBV2+whole-face6943 inputs required')
    emitted = json.loads(program['original_RGBV2_emitter_RAW'],object_pairs_hook=unique_fields,parse_constant=bad_constant)
    need(hashlib.sha256(program['original_RGBV2_emitter_RAW'].encode()).hexdigest() == program['actual_emitter_sha256'] and
         emitted['pass_all'] and emitted['helper_sha256'] == BASE_PACKET_HELPER and
         emitted['adapter_helper_sha256'] == PACKET_HELPER and emitted['textures_sha256'] == RGB_POSITIVE and
         emitted['original_DAE_sha256'] == DAE and emitted['source_recovery_sha256'] == RECOVERY and
         emitted['editable_source_sha256'] == SOURCE,
         'Actual original RGBV2 packet receipt required, not V1 seam-negative packets')
    need(review['schema'] == 'gyarados-root-periodic-material-preparation-review-v1' and
         review['actual_textures_sha256'] == RGB_POSITIVE and review['actual_program_sha256'] == PERIODIC_POSITIVE and
         review['actual_full16_review_sha256'] == RGB_FULL16_REVIEW and
         review['personally_reviewed_all16_source_views'] and review['personally_reviewed_all4_periodic_boards'] and
         review['accepted_to_prepare_full5598_model_emission'], 'Actual bounded material appearance acceptance required')
    full16 = pinned(review['full16_review_path'], RGB_FULL16_REVIEW, 'completed RGBV2 full16 review')
    need(full16['schema'] == 'gyarados-root-full16-neighbor-source-RGB-review-v2' and
         full16['actual_textures_sha256'] == RGB_POSITIVE and full16['personally_reviewed_all16_source_views'] and
         len(full16['actual16_images_RAW']) == 16 and all(sha(p) == h for p,h in full16['actual16_images_RAW'].items()),
         'All16 actually viewed images must remain exact')
    seams_path = Path(review['periodic_diagnostics_path']); seams = read(seams_path)
    need(sha(seams_path) == review['actual_periodic_diagnostics_sha256'] and seams['measurement_completed'] and seams['pass_all'] and
         seams['actual_program_sha256'] == PERIODIC_POSITIVE and seams['actual_textures_sha256'] == RGB_POSITIVE and
         seams['all64_CI4_TLUT_material_packets_decoded'] and seams['all6943_actual_ST_records_preserve5598_source_faces'] and
         all(sha(p) == h for p,h in review['actual4_periodic_boards_RAW'].items()) and
         len(review['actual4_periodic_boards_RAW']) == 4, 'Actual periodic diagnostics and all four boards required')
    packet_path, st_path = periodic_dir/'native-tile-packets.bin', periodic_dir/'native-ST-s10.5-bank.bin'
    packet, st = packet_path.read_bytes(), st_path.read_bytes()
    need(sha(packet_path) == program['packet_bank_sha256'] and sha(st_path) == program['ST_bank_sha256'] and
         hashlib.sha256(st[:75936]).hexdigest() == emitted['ST_bank_sha256'] and
         len(st) == 6943*12 and program['original_ST_prefix_bytes'] == 75936,
         'Exact actual CI4/TLUT and complete signed10.5 bank required')
    need(seams['actual_packet_bank_sha256'] == program['packet_bank_sha256'] and
         seams['actual_ST_bank_sha256'] == program['ST_bank_sha256'], 'Actual periodic diagnostics do not match selected bank bytes')
    dae_path=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
    need(sha(dae_path)==DAE and source_triangles(dae_path, texture)
         == program['original5598_triangles'], 'Original source5598 UV association changed')
    for row in program['packets']:
        decode_packet(packet, row)
    inputs = {str(p.resolve()): sha(p) for p in (textures_path, program_path, review_path, seams_path, packet_path, st_path, Path(review['full16_review_path']))}
    inputs.update(full16['actual16_images_RAW']); inputs.update(review['actual4_periodic_boards_RAW'])
    inputs[str(dae_path.resolve())]=DAE
    inputs.update({str(p.resolve()):h for p,h in original_source_images().values()})
    for row in texture['rows']:
        for tile in row['tiles']:
            for entry in tile['outputs']:
                need(sha(entry['path']) == entry['sha256'], 'Actual source-derived texture PNG changed')
                inputs[entry['path']] = entry['sha256']
    return texture, program, packet, st, inputs


def dfs_profile(geometry):
    joints = geometry['joints']; need(len(joints) == 33 and [j['index'] for j in joints] == list(range(33)), 'All33 source frames required')
    children = defaultdict(list)
    for j in joints:
        p = j['parent']; need(p is None or type(p) is int and 0 <= p < j['index'], 'Invalid source33 ancestry')
        children[p].append(j['index'])
    need(len(children[None]) == 1, 'Exactly one selected source body root required')
    order = []
    def visit(index):
        order.append(index)
        for child in children[index]: visit(child)
    visit(children[None][0]); need(sorted(order) == list(range(33)), 'Source graph cycle or missing role')
    remap = {old: new for new,old in enumerate(order)}; rows = []
    for index,old in enumerate(order):
        source = joints[old]; parent = remap.get(source['parent']); depth = 0 if parent is None else rows[parent]['depth']+1
        world = np.asarray(source['bind_world_native'], float); local = world if parent is None else np.linalg.inv(rows[parent]['bind_world_native'])@world
        need(np.isfinite(world).all() and world.shape == (4,4) and np.isfinite(local).all(), 'Nonfinite or malformed source bind')
        values = {k:float(v) for k,v in JA.decompose(local).items()}
        need(np.max(np.abs(JM.mat_of(values)-local)) <= 2e-5, 'Source bind local TRS representation exceeds original2e-5')
        rows.append(dict(index=index, source_index=old, name=source['name'], parent=parent, depth=depth,
            engine_joint=index+4, bind_world_native=world.tolist(), bind_local_values=values,
            original_source_frame=source))
    profile = dict(schema='gyarados-own33-neutral-profile-v1', joints=rows, source_to_native=remap,
        native_to_source=order, default_Size=2.5, model_units_or_Size_changed=False,
        source62_40_reference_not_modified=True, control_joints=['TopN','TransN','XRotN','YRotN'],
        authoring_world_to_native_model=geometry['authoring_world_to_native_model'],
        source_unit_already_applied=True,default_Size_not_baked=True,
        native_constructor_motion_foot_item_hurtbox_callbacks_accepted=False)
    names={j['name']:j['engine_joint']for j in rows};waist=names['Waist']
    profile['native_joint_attributes']=dict(joints=33,setup=[0xFFFFFFFF,0x80000000],animlock=[0,0],
        hidden=[[2,0,1,3],[1,0,0,3],[3,2,1,0]],
        effect=[names[n]for n in('Head','Neck','Spine3','Tail3','Tail7')],
        foot=dict(r=waist,l=waist,r_len=0.,l_len=0.),item_heavy=names['UpperBeak'],item_light=names['UpperBeak'],
        texture_parts=[[0,0,0],[0,0,0]],translate_scales=None,access_joint=None)
    profile['attribute_scope']='Own source-role neutral-study defaults only; slope/item/physical volumes/callback/animation compatibility not accepted'
    return profile


def packed_passes(geometry, bridge, program, st, profile, geometry_sha256):
    need(bridge['schema'] == 'gyarados-actual-fit-DAE-cyclic-face-binding-v1' and bridge['pass_source_binding'] and
         bridge['actual_fit_sha256'] == FIT_POSITIVE and bridge['actual_program_sha256'] == PERIODIC_POSITIVE and
         bridge['source_geometry_sha256'] == geometry_sha256, 'Actual source bridge receipt/bytes required')
    by_dae = {r['DAE_face']:r for r in bridge['faces']}
    need(set(by_dae) == set(range(5598)) and {r['Blender_face'] for r in bridge['faces']} == set(range(5598)), 'Complete5598 face bijection required')
    inverse = [np.linalg.inv(j['bind_world_native']) for j in profile['joints']]
    out = []; maximum = 0.; worst = None
    for pass_id,row in enumerate(program['triangle_passes']):
        binding = by_dae[row['face']]; face = geometry['tris'][binding['Blender_face']]; ids = face[1]
        st_rows = np.asarray(struct.unpack_from('>6h', st, row['ST_bank_offset'])).reshape(3,2)
        corners = []
        for dae_corner in range(3):
            c = ids[binding['DAE_to_Blender_corners'][dae_corner]]; old_owner = geometry['joint'][c]
            need(type(old_owner) is int and old_owner in profile['source_to_native'], 'Actual source corner owner changed')
            owner = profile['source_to_native'][old_owner]; pos = np.asarray(geometry['pos'][c]); normal = np.asarray(geometry['nrm'][c])
            local = (inverse[owner]@np.r_[pos,1.])[:3]; normal = inverse[owner][:3,:3]@normal; normal /= np.linalg.norm(normal)
            need(np.abs(local).max() < 32767.5 and np.abs(st_rows[dae_corner]).max() <= 32767,
                 'Actual signed16 position or signed10.5 ST overflow; no clipping')
            packed = GW.vertex(local,normal,st_rows[dae_corner]/32.)
            need(struct.unpack_from('>2h',packed,8) == tuple(st_rows[dae_corner]), 'Actual ST quantization changed')
            decoded = struct.unpack_from('>3h',packed); world = np.asarray(profile['joints'][owner]['bind_world_native'])@np.r_[decoded,1.]
            error = float(np.linalg.norm(world[:3]-pos));
            if error > maximum: maximum=error; worst=dict(pass_id=pass_id,face=row['face'],source_corner=c,owner=owner,error_model_units=error)
            corners.append((owner,packed.hex()))
        out.append(dict(pass_id=pass_id,face=row['face'],material=row['material'],tile=row['tile'],corners=corners))
    need(len(out) == 6943 and maximum <= 2, 'Full6943 packed source model-unit2 guard failed')
    return out, dict(maximum_s16_error_model_units=maximum,maximum_s16_error_world_at_Size2_5=maximum*2.5,
        worst=worst,continuous_bind_only=True,actual_native_LUT_point_error_accepted=False,world2_accepted=False)


def cache_plan(passes, profile):
    """Latest valid owner context reload, explicit typed intervals; no capacity waiver."""
    available = defaultdict(list); owners=[]
    for i,j in enumerate(profile['joints']):
        owners.extend([j['parent'],i]); available[j['parent']].append(2*i); available[i].append(2*i+1)
    uses = defaultdict(list)
    for row in passes:
        draw = 2*max(o for o,b in row['corners'])+1
        for key in set(map(tuple,row['corners'])):
            if key[0] != owners[draw]: uses[key].append(draw)
    episodes = defaultdict(list)
    for key,times in uses.items():
        grouped = defaultdict(list)
        for use in sorted(set(times)):
            choices = [c for c in available[key[0]] if c < use]
            need(choices, 'Foreign corner has no actual source-owner matrix context before draw')
            grouped[max(choices)].append(use)
        for start,times in grouped.items(): episodes[start].append(dict(owner=key[0],native_VTX_hex=key[1],last_use_context=max(times),uses=times))
    events=[];live={};active={};peak=0;overflow=None;seen=[]
    for context,owner in enumerate(owners):
        event=dict(context=context,node=context//2,phase='pre' if context%2==0 else 'post',owner=owner,
            retained_before=len(live),draw=[],loads=[])
        for row in passes:
            if 2*max(o for o,b in row['corners'])+1 != context: continue
            slots=[]
            for key in map(tuple,row['corners']):
                if key[0] == owner: slots.append('current_owner_scratch0..8')
                else:
                    need(key in active and live[active[key]]['last_use_context'] >= context, 'Planned foreign corner missing exact retained episode')
                    slots.append(active[key])
            event['draw'].append(dict(pass_id=row['pass_id'],material=row['material'],tile=row['tile'],corner_slots=slots));seen.append(row['pass_id'])
        for slot in list(live):
            if live[slot]['last_use_context'] == context:
                old=live.pop(slot);active.pop((old['owner'],old['native_VTX_hex']))
        for ep in sorted(episodes[context],key=lambda r:(r['owner'],r['native_VTX_hex'])):
            free=next((s for s in range(9,32) if s not in live),None)
            if free is None:
                overflow=dict(context=context,node=context//2,owner=owner,retained_demand=len(live)+1,
                    required_episode=ep,live_23=[dict(slot=s,**r)for s,r in sorted(live.items())]);break
            need(owner == ep['owner'], 'Retained VTX load matrix owner changed')
            item=dict(ep,slot=free);live[free]=item;active[(owner,ep['native_VTX_hex'])]=free;event['loads'].append(item)
        event['retained_after_load']=len(live);events.append(event);peak=max(peak,len(live))
        if overflow is not None: break
    complete=overflow is None and Counter(seen)==Counter(range(6943)) and not live
    return dict(schema='gyarados33-real-parent-pre-current-post-cache-plan-v1',static_plan_fits=complete,
        cache32=32,MIN_FREE_SLOTS=9,retained_limit=23,peak_retained=peak,events=events,
        actual_passes=6943,source_faces=5598,context_count=66,overflow=overflow,
        extra_matrix_alias_frames=0,source_owner_normal_UV_or_geometry_changed=False,
        native_hide_NULL_NOTEXTURE_electric_runtime_accepted=False)


def close_relocations(blob):
    need(len(blob.b) <= CAP, 'Actual complete character exceeds unchanged262140 cap')
    pointers=dict(blob.ptrs); need(len(pointers)==len(blob.ptrs), 'Duplicate internal pointer field')
    need(4 in pointers and all(f%4==t%4==0 and 0<=f<=len(blob.b)-4 and 0<=t<len(blob.b) and
         f//4<65535 and t//4<65535 for f,t in pointers.items()), 'Actual16-bit relocation bounds/alignment exceeded')
    fields=sorted(pointers); need(fields[0]==4, 'Own header internal head must remain4')
    data=bytearray(blob.b)
    for i,f in enumerate(fields): struct.pack_into('>HH',data,f,fields[i+1]//4 if i+1<len(fields)else 0xFFFF,pointers[f]//4)
    need(exact_chain(data,4)==pointers, 'Actual completed internal chain differs')
    return bytes(data)


class LedgerBlob(GW.Blob):
    def __init__(self):
        super().__init__(0);self.kind=None;self.entries=[];self.payloads=set()
    def add(self,data,align=8):
        before=self.here();at=super().add(data,align)
        self.entries.append(dict(offset=at,bytes=len(data),padding=at-before,
            kind=self.kind or ('VTX_batches' if id(data)in self.payloads else 'context_DLs')))
        return at
    def allocate(self,data,kind,align=8):
        self.kind=kind
        try:return self.add(data,align)
        finally:self.kind=None


class LedgerWriter(GW.DLWriter):
    def finish(self):
        self.blob.payloads={id(data)for _,data in self.vtx_loads}
        try:return super().finish()
        finally:self.blob.payloads.clear()


def emit_character(passes,profile,plan,program,packet,costume,prologue):
    need(plan['static_plan_fits'] and IF.MIN_FREE_SLOTS==9 and prologue==PROLOGUE, 'Exact cache plan/MIN9/actual own-guide state required')
    blob=LedgerBlob();blob.allocate(bytes(16),'own_header');stored={};states={};context_dls={};live={};cache={};seen=[]
    def store(data,kind):
        key=(kind,data)
        if key not in stored:stored[key]=blob.allocate(data,kind)
        return stored[key]
    header=blob.allocate(prologue+GW.g(0xDF000000),'shared_actual_native_state_header')
    packets={(p['material'],p['tile']):p for p in program['packets']if p['costume']==costume}
    need(len(packets)==32, 'Actual32 material packets for selected normal/shiny pair required')
    def setup(dw,material):
        if material not in states:
            row=packets[material];code=bytearray(packet[row['display_offset']:row['display_offset']+row['display_bytes']])
            decode_packet(packet,row);need(code[-8:]==GW.g(0xDF000000), 'Actual packet must RETURN')
            need(all(code[i]in STATE_OPS for i in range(0,len(code)-8,8)), 'State program contains cache/matrix/nested/unknown instruction')
            fix=[]
            for r in row['relocations']:
                f=r['field_relative'];kind=r['kind'];start=row[kind+'_offset'];length=row[kind+'_bytes']
                need(f%8==4 and code[f-4]==0xFD and r['target_bank_offset']==start,
                     'Only actual recorded FD image/palette operand relocation allowed')
                target=store(packet[start:start+length],kind);struct.pack_into('>I',code,f,0);fix.append((f,target))
            at=blob.allocate(code,'shared_exact_CI4_state_RETURN')
            for f,t in fix:blob.ptr(at+f,t)
            states[material]=dict(offset=at,packet=row,relocations=fix)
        # Alpha state can inherit across a prior cutout pass. Explicit native
        # alpha-off boundary precedes each exact packet; opaque packets otherwise
        # contain no alpha words. The original packet words remain unmodified.
        dw.raw(GW.g(0xE7000000)+b''.join(GW.g(*c)for c in MAT.ALPHA_COMPARE_OFF))
        dw.raw(GW.g(0xDE000000),[(0,states[material]['offset'])])
    for event in plan['events']:
        context=event['context'];owner=event['owner'];dw=LedgerWriter(blob,GW.g(0xDE000000));dw.fixups.append((0,0,header));dw.wedges={}
        runs=[]
        need(len(live)==event['retained_before'], 'Retained schedule live count changed')
        for row in event['draw']:
            source=passes[row['pass_id']];triangle=[];material=(source['material'],source['tile'])
            for key,slot in zip(map(tuple,source['corners']),row['corner_slots']):
                if isinstance(slot,str):
                    need(slot=='current_owner_scratch0..8' and key[0]==owner,'Scratch load owner changed')
                    dw.wedges[key]=bytes.fromhex(key[1]);triangle.append(key)
                else:
                    need(9<=slot<32 and slot in live and cache[slot]==key,'Foreign retained exact owner/VTX missing')
                    triangle.append(('slot',slot))
            if runs and runs[-1][0]==material:runs[-1][1].append(triangle)
            else:runs.append([material,[triangle]])
            seen.append(source['pass_id'])
        for material,triangles in runs:GW.emit_tris(dw,{material:triangles},setup,limit=9)
        for slot in list(live):
            if live[slot]==context:del live[slot]
        for load in event['loads']:
            slot=load['slot'];need(slot not in live and load['owner']==owner,'Native retained context changed')
            dw.vtx([bytes.fromhex(load['native_VTX_hex'])],slot);live[slot]=load['last_use_context'];cache[slot]=(owner,load['native_VTX_hex'])
        need(len(live)==event['retained_after_load']<=23,'Unchanged cache32/MIN9 violated')
        if event['draw']or event['loads']:
            need(owner is not None,'No fabricated root-pre matrix');context_dls[context]=dw.finish()
    need(Counter(seen)==Counter(range(6943)) and not live,'Complete6943 native passes required')
    pairs={}
    for node in range(33):
        at=blob.allocate(bytes(8),'own_pre_post_pairs');pairs[node]=at
        for phase in(0,1):
            if 2*node+phase in context_dls:blob.ptr(at+4*phase,context_dls[2*node+phase])
    descriptor=blob.allocate(bytes(33*44)+struct.pack('>I',MF.DOBJDESC_END),'own33_DObjDesc')
    for i,j in enumerate(profile['joints']):
        v=j['bind_local_values'];struct.pack_into('>II9f',blob.b,descriptor+i*44,j['depth'],0,*[v[k]for k in('tx','ty','tz','rx','ry','rz','sx','sy','sz')])
        blob.ptr(descriptor+i*44+4,pairs[i])
    blob.ptr(4,descriptor)
    arrays={k:blob.allocate(bytes(33*4),'genuine_33_NULL_'+k)for k in('mobjsubs','costume_matanim')}
    categories=Counter()
    for row in blob.entries:categories[row['kind']]+=row['bytes'];categories['alignment']+=row['padding']
    need(sum(categories.values())==len(blob.b),'Actual allocation ledger must close')
    ledger=dict(total_character_bytes=len(blob.b),native_cap=CAP,within_cap=len(blob.b)<=CAP,
        headroom=CAP-len(blob.b),category_bytes=dict(categories),allocations=blob.entries,
        relocation_count=len(blob.ptrs),maximum_field_word=max(f//4 for f,t in blob.ptrs),
        maximum_target_word=max(t//4 for f,t in blob.ptrs),unique_VTX_batches=sum(k[0]=='vtx'for k in blob.shared),
        packet_material_states=32,context_programs=len(context_dls),source_faces=5598,actual_passes=6943,
        cache32=32,MIN_FREE_SLOTS=9,retained_peak=plan['peak_retained'],native_runtime_accepted=False)
    layout=dict(descriptor=descriptor,pairs=pairs,context_dls=context_dls,arrays=arrays,states={str(k):v for k,v in states.items()},
        header=header,character_internal_head=4,character_external_head=CAP)
    return blob,ledger,layout
