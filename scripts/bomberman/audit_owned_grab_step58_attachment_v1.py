"""Read-only attachment-role audit; no CPU, model decode, raster or native call.

The exact recorded C9A38 result is authority for replay. Source/native FK is
only a position diagnostic. A hypothetical helper Y is never applied to actors.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom
from tests.css_native_files import compiled_file_table
import model_files as MF
import jointattrs as J
from scripts.bomberman.analyze_capture_alignment_expected_v1 import alignment_from_actual_matrix

ROM_SHA = 'dcc606892a0873e3a74df94eb2cc80e9480ea0462b90f8413180ddad7d72e465'
NATIVE = ROOT/'artifacts/bomberman'
CAP = NATIVE/'owned-grab-step58-build-20261208-v1/capture'
INPUTS = {
    NATIVE/'owned-grab-step58-native-DK-20261208-v1/lower-grab-control.json': '7a7517836ae90b50a741621be94077eecd7cc61b3102f435160aa53df632417b',
    NATIVE/'owned-grab-step58-native-DK-20261208-v1/actor.json': '5f40a2a72e24368ce6f887e3dbffea9f25874ecf678f472864a848dbb63414bb',
    NATIVE/'owned-grab-step58-native-Kirby-20261208-v1/lower-grab-control.json': 'd33bd32be8317641b858a6e81a2c483c6c9f4cb09b56d3167d744cdfcddd6f9e',
    NATIVE/'owned-grab-step58-native-Kirby-20261208-v1/actor.json': '2fc3e80b347bf845145ee69ed5272f526b8eecbec9da88e89ca3cd8ccf4fb393',
    NATIVE/'owned-grab-step58-native-DK-paired-surfaces-20261208-v2/native-DK-paired-surfaces.json': '0cebb3e82046c412a16cbb0c03089ceb66e94f68ecfa059d0d11afdff5488b10',
    NATIVE/'native-grab-owner-controls-20261208-v1/mario-stationary/actor.json': '5d1ba8d5544eccbdc74a46ebb024ccf5e08f4a527892ac724e26368044e3e19f',
}


def sha(raw): return hashlib.sha256(raw).hexdigest()
def need(value, message):
    if not value: raise ValueError(message)
def vec(raw, offset=0): return np.array(struct.unpack_from('>3f', raw, offset))


def local(raw):
    result = np.eye(4)
    result[:3,:3] = MF.rot_zyx(*vec(raw,0x30))*vec(raw,0x40)
    result[:3,3] = vec(raw,0x1C)
    return result


def origins(actor):
    nodes = {int(k):v for k,v in actor['dobjs'].items()};worlds={};visiting=set()
    def visit(at):
        need(at in nodes and at not in visiting, 'Missing/cyclic native position ancestor')
        if at in worlds:return worlds[at]
        visiting.add(at);row=nodes[at];raw=bytes.fromhex(row['header88'])
        need(len(raw)==0x88 and int.from_bytes(raw[4:8],'big')==actor['gobj']
             and int.from_bytes(raw[0x14:0x18],'big')==row['parent14'],'Native DObj ownership/parent mismatch')
        matrix=local(raw)
        if at==actor['TopN']:need(row['parent14']==1,'Native root sentinel mismatch')
        else:matrix=visit(row['parent14'])@matrix
        worlds[at]=matrix;visiting.remove(at);return matrix
    return {str(game):visit(actor['joint_slots32'][game])[:3,3].tolist() for game in (4,6,12,16,28)
            if actor['joint_slots32'][game]}


def compiled_roles(rom, table):
    result={}
    for kind in (0,2,8,77):
        st=rom.word(0x80116E10+kind*4);mi,ci=rom.word(st),rom.word(st+12)
        me,ce=table[mi],table[ci];main,char=(bytes(e.extract('data'))for e in(me,ce))
        head=lambda value:0x3FFFC if value is None else value
        f=MF.Fighter(main,char,MF.chain(main,head(me.tbl)),MF.chain(main,head(me.res)),MF.chain(char,head(ce.tbl)),MF.attributes_offset(main))
        need(f.attr==rom.word(st+0x60),'Actual FTData/Main attribute role mismatch')
        cp=f.ptr_main(f.attr+MF.A_COMMONPARTS);need(cp is not None and cp[0]=='main','Main commonparts route required')
        arr=f.ptr_main(cp[1]);need(arr is not None and arr[0]=='char','Native high skeleton route required')
        f.details['hi']=dict(joints=MF.read_skeleton(char,f.char_int,arr[1]));attrs=J.joint_attrs(f)
        motions=rom.word(st+0x64);descriptors={}
        for action in (166,171,177):
            index=rom.word(0x80128DD8+action*20)>>22
            descriptors[str(action)]=dict(parameter=index,words=list(struct.unpack('>3I',rom.block(motions+12*index,12))))
        result[str(kind)]=dict(FTData=st,Main_File=mi,model_File=ci,Main_sha256=sha(main),model_sha256=sha(char),
            attribute_offset=f.attr,heavy_capture_joint=attrs['item_heavy'],light_item_joint=attrs['item_light'],
            actual_hidden_parts=attrs['hidden'],descriptors=descriptors)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    from scripts.bomberman.owned_grab_step58_contract_v1 import chain,encode
    out=chain(a.output,missing=True);need(not out.exists()and out.is_relative_to(NATIVE),'Fresh own artifact directory required')
    for parent in (CAP,*(f.parent for f in INPUTS),ROOT/'extra_characters/Bomberman'):
        need(not(out==parent or out.is_relative_to(parent)or parent.is_relative_to(out)),'Audit output overlaps protected input')
    raw={f:f.read_bytes()for f in INPUTS};need(all(sha(raw[f])==h for f,h in INPUTS.items()),'Exact completed native/preview receipts required')
    rom=CompiledRom(CAP/'ssb64asm_extra.z64');need(sha(rom.data)==ROM_SHA,'Actual284 ROM mismatch')
    data={f:json.loads(b)for f,b in raw.items()};rows=[];pose_rows=[]
    for kind in ('DK','Kirby'):
        control=data[NATIVE/f'owned-grab-step58-native-{kind}-20261208-v1/lower-grab-control.json']
        actor=data[NATIVE/f'owned-grab-step58-native-{kind}-20261208-v1/actor.json']
        need(control['passed']is True and actor['passed']is True,'Complete native positive required')
        events={e['id']:e for e in actor['events']}
        for snap in control['capture_alignment_snapshots']:
            event=next(events[i]for i in reversed(snap['pending_event_ids'])if i in events and events[i]['kind']=='CapturePhysics')
            matrix=bytes.fromhex(snap['matrix_after_actual_C9A38_RAW'])
            value=alignment_from_actual_matrix(matrix,bytes.fromhex(snap['victim_neighbor_RAW']),bytes.fromhex(snap['victim_TopN_RAW']))
            after=vec(bytes.fromhex(event['target_after']['position']));point=np.array(value['transformed_point'])
            need(max(abs(after[[0,2]]-point[[0,2]]))==0,'Actual CapturePhysics X/Z did not replay exactly')
            rows.append(dict(target=kind,tick=snap['tick'],event=event['id'],capture_joint=snap['capture_joint'],
                actual_C9A38_anchor=vec(matrix,0x30).tolist(),victim_neighbor_T=vec(bytes.fromhex(snap['victim_neighbor_RAW']),0x1C).tolist(),
                victim_TopN_S=vec(bytes.fromhex(snap['victim_TopN_RAW']),0x40).tolist(),helper_output=point.tolist(),
                actual_committed_root=after.tolist(),XZ_error=0.,unused_helper_Y_minus_actual_Y=float(point[1]-after[1])))
        for row in control['paired_pose_snapshots']:
            pose_rows.append(dict(target=kind,tick=row['tick'],owner=origins(row['actors']['owner']),victim=origins(row['actors']['target']),
                local_TRS_FK_positions_only_not_draw_or_surface_measurement=True))
    view=data[NATIVE/'owned-grab-step58-native-DK-paired-surfaces-20261208-v2/native-DK-paired-surfaces.json']
    hand=[dict(tick=x['tick'],hand=x['actual_postGC_hand_point'],heavy=x['actual_postGC_capture_anchor'],
        distance=float(np.linalg.norm(np.array(x['actual_postGC_hand_point'])-x['actual_postGC_capture_anchor'])),
        actual_solid_helmet_DK=x['actual_native_helmet88_vs_actual_native_DK'])for x in view['surface_rows']]
    roles=compiled_roles(rom,compiled_file_table(rom))
    mario=data[NATIVE/'native-grab-owner-controls-20261208-v1/mario-stationary/actor.json']
    need(mario['passed']is True and mario['control_actor_owner_kind']==0,'Historical genuine original-Mario control required')
    hit=next(e for e in mario['events']if e['kind']=='geometry'and e['result']==1)
    attack=bytes.fromhex(hit['attack_bytes'])
    need(int.from_bytes(attack[8:12],'big')==28 and int.from_bytes(attack[0x24:0x28],'big')==0x43110000,
         'Historical actual Mario catch role differs')
    held=next(e for e in mario['events']if e['kind']=='SetStatus'and e['args'][1]==168)
    held_parts={v[0]:v for v in held['local_pose_after']}
    mario_role=dict(historical_ROM_sha256=mario['rom_sha256'],fresh_current_ROM_native_control=False,
        actual_attack_game_joint=28,radius=145,local_offset=list(struct.unpack_from('>3f',attack,0x18)),
        actual_A8_heavy28_TRS=held_parts[28][2:5],actual_A8_body4_TRS=held_parts[4][2:5],
        heavy28_translation=vec(bytes.fromhex(held_parts[28][2])).tolist(),body4_translation=vec(bytes.fromhex(held_parts[4][2])).tolist())
    report=dict(schema='bomberman-owned58-native-attachment-role-audit-v1',passed=True,ROM_sha256=ROM_SHA,
        input_sha256={str(f):h for f,h in INPUTS.items()},helper_sha256=sha(Path(__file__).read_bytes()),
        exact_F32_CapturePhysics_rows=rows,actual_postGC_joint_origin_positions=pose_rows,actual_hand_capture_pivot=hand,compiled_roles=roles,
        historical_original_Mario_role=mario_role,
        native_caller_words=[dict(PC=pc,word=rom.word(pc))for pc in range(0x8014A6B4,0x8014A72C,4)],
        findings=['Actual CapturePhysics commits helper X/Z only. Helper Y is deliberately not a TopN Y commit; ground-held Y remains904 in these contexts.',
            'Joint334 is the heavy/capture pivot. It is distinct from a visible surface-contact sphere unless the event deliberately uses that same joint.',
            'Bom uses hand16/R30/local3,2,1; original Mario native observed catch uses its separate28/R145/local0. Do not infer a universal pivot-equals-glove contract.',
            'Recorded captured owner heavy and actual hand agree closely; no omitted-parent/cache-staleness fix is justified by these rows.'],
        proposed_next_scope='Study an authored grasp-to-victim-pivot relation or captor Pull articulation under the existing native X/Z-only equation, with actual DK/short/mirror whole-body surfaces and visible grip. No arbitrary hidden-anchor offset, engine/Y/yaw override, or source change is selected.',
        limits=['This is a static/read-only replay and joint-origin diagnostic, not new native execution, display publication or geometric clearance acceptance.',
            'Inherited t18 facing and normal captured motion/prefix effects must remain separately attributed.','Changing only capture-anchor Y cannot vertically move a ground-held victim through this native caller.'])
    need(all(f.read_bytes()==b for f,b in raw.items()),'Native/preview evidence changed')
    out.mkdir();dest=out/'attachment-audit.json';dest.write_bytes(encode(report));print(json.dumps(dict(passed=True,rows=len(rows),path=str(dest),sha256=sha(dest.read_bytes()))))


if __name__=='__main__':main()
