"""Natural held-CU jump opportunity followed by the real air-spear initializer.

Fresh battle fixture, unchanged native physics/status/animation services. The
only new host RAM input is the declared controller-held CU bit and its release.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).absolute().parents[2]
from scripts.blitz.observe_native_tackle_lifecycle_v2 import Fields,BASE,BASE_SHA

V2=ROOT/'scripts/blitz/observe_native_tackle_lifecycle_v2.py'
V2_SHA='d46e6c71a13ed1aa65657eaac9c6b9611dd6fa6c1fa9f44c7bbad76fedee1673'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def jump(q,g,fp,run,state,events,record):
    controller=0x80045228
    need(q.read(g+0x84)==fp and q.read(fp+0x20)==0,'Actual human actor join required')
    need(q.read(0x800D847C,instruction=True)==0x8ED9002C
         and q.read(0x800D8488,instruction=True)==0xAEB901B0,
         'Actual native descriptor+2C to FP+1B0 controller-publication ABI differs')
    need(q.read(fp+0x1B0)==controller,'Native FTInput.controller differs from the constructor device')
    before=bytes(q.read(controller+i,1) for i in range(10))
    need(before==bytes(10),'Actual neutral controller required for the one CU edge')
    joypad=(ROOT/'src/Joypad.asm').read_bytes()
    need(b'constant CU(0x0008)' in joypad and b'constant struct(0x80045228)' in joypad,
         'Locked actual CU/device input constants differ')
    report=dict(controller=controller,held_mask=8,source='Joypad.CU',Joypad_source_sha256=sha(joypad),
        before_RAW=before.hex(),rows=[],actual_jump_and_airborne=False,
        no_host_FP_status_pose_velocity_or_position_write=True)
    record['air_opportunity']=report
    q.write(controller,8,2)
    try:
        for tick in range(12):
            pre=state(full=True);start=len(events);run(0x8000A5E4);post=state(full=True)
            report['rows'].append(dict(opportunity_tick=tick,before=pre,after=post,
                native_event_start=start,native_event_end=len(events)))
            if post['ga']==1 and post['status'] in (0x16,0x17):
                report['actual_jump_and_airborne']=True;break
    finally:
        # Restore only the declared held-input halfword. FP input state remains
        # native and consumes the release on the following ordinary GC update.
        q.write(controller,int.from_bytes(before[:2],'big'),2)
        report['after_release_RAW']=bytes(q.read(controller+i,1) for i in range(10)).hex()
    need(report['after_release_RAW']==before.hex(),'Controller bytes changed outside the declared CU input')
    need(report['actual_jump_and_airborne'],'No genuine native Jump/ga1 opportunity within12 updates')
    return report


class Air(ast.NodeTransformer):
    def __init__(self):
        self.hits=dict(entry_name=0,entry_label=0,initializer_word=0,status_id=0,
            schema=0,opportunity=0,controller_claim=0,context_label=0,initializer_message=0,
            air_scope=0,return_scope=0,limits=0,air_kinetics=0)

    def visit_Constant(self,node):
        changes={
            'initial_ground_':('initial_air_','entry_name'),
            'BlitzDSP.initial_ground_':('BlitzDSP.initial_air_','entry_label'),
            'blitz-grounded-native-GC-Man-spear-lifecycle-v2':('blitz-natural-CU-air-spear-native-lifecycle-v1','schema'),
            'One fresh ground actor, Dream Land, actual mapped native Man callbacks.':
                ('One fresh native actor, neutral grounding then held-CU jump, actual mapped Man callbacks.','context_label'),
            'Actual native character initializer did not enter ground spear':
                ('Actual native character initializer did not enter air spear','initializer_message'),
            'Air entry, interruptions, two-facing inputs and live feel remain separate gates.':
                ('Interruptions, two-facing inputs and live feel remain separate gates.','limits')}
        if isinstance(node.value,str) and node.value in changes:
            node.value,k=changes[node.value];self.hits[k]+=1
        elif node.value==0x340500E6:node.value=0x340500E7;self.hits['initializer_word']+=1
        elif node.value==0xE6:node.value=0xE7;self.hits['status_id']+=1
        return node

    def visit_keyword(self,node):
        if node.arg=='no_host_FP_pose_clock_velocity_or_controller_write':
            node.arg='no_host_FP_pose_clock_or_velocity_write';self.hits['controller_claim']+=1
        elif node.arg=='air_tackle_or_terrain_matrix_accepted':
            node.arg='broad_terrain_matrix_accepted';self.hits['air_scope']+=1
        elif node.arg=='air_or_controller_selection_or_live_gameplay_accepted':
            node.arg='controller_selection_of_DownB_or_live_gameplay_accepted';self.hits['return_scope']+=1
        return self.generic_visit(node)

    def visit_Call(self,node):
        node=self.generic_visit(node)
        if (isinstance(node.func,ast.Name) and node.func.id=='need' and len(node.args)==2
            and isinstance(node.args[1],ast.Constant)
            and node.args[1].value=='Actual native character initializer did not enter air spear'):
            node.args[0]=ast.BoolOp(op=ast.And(),values=[node.args[0],ast.parse("after['ga']==1",mode='eval').body])
            self.hits['air_kinetics']+=1
        return node

    def visit_Assign(self,node):
        if (len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='phase'
            and isinstance(node.value,ast.Constant) and node.value.value=='actual_character_ground_initializer'):
            self.hits['opportunity']+=1
            return ast.parse("""tick=-1
phase='natural_CU_jump_opportunity'
report['air_opportunity']=_jump(q,g,fp,run,state,events,report)
before=state(full=True)
phase='actual_character_air_initializer'
""").body
        return self.generic_visit(node)


def observe(context):
    raw=BASE.read_bytes();v2raw=V2.read_bytes()
    need(sha(raw)==BASE_SHA and sha(v2raw)==V2_SHA,'Frozen ground lifecycle sources differ')
    fields=Fields();tree=fields.visit(ast.parse(raw))
    need(fields.hits==dict(schema=1,preserve_flags=1,motion_descriptor=1),'Frozen passive metadata adapter differs')
    adapter=Air();tree=adapter.visit(tree)
    expected=dict(entry_name=1,entry_label=1,initializer_word=1,status_id=3,schema=1,opportunity=1,
                  controller_claim=1,context_label=1,initializer_message=1,air_scope=1,return_scope=1,limits=1,air_kinetics=1)
    need(adapter.hits==expected,'Frozen ground source shape differs: '+repr(adapter.hits))
    q=context['cpu'];g=context['actor'];fp=context['fp']
    def descriptor():
        need(q.read(g+0x84)==fp,'Actual actor changed')
        data=q.read(fp+0x9C4);motion=q.read(fp+0x28);count=q.read(data+0x6C);params=q.read(data+0x64)
        need(0<count<=512,'Actual motion extent differs')
        if motion>=count:return dict(FTData=data,motion=motion,count=count,descriptor=None,
                                    reason='Actual motion sentinel outside the descriptor array')
        row=[q.read(params+motion*12+i*4) for i in range(3)]
        return dict(FTData=data,motion=motion,count=count,descriptor_address=params+motion*12,
                    File_id=row[0],moveset_offset=row[1],flags=row[2])
    ns=dict(__name__='_blitz_natural_air_spear_private',__file__=str(Path(__file__).absolute()),
            _descriptor=descriptor,_jump=jump)
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<natural-CU-air-opportunity>','exec'),ns)
    receipt=Path(context['output'])/'tackle-lifecycle/native-tackle-lifecycle.json'
    try:result=ns['observe'](context)
    finally:
        need(BASE.read_bytes()==raw and V2.read_bytes()==v2raw,'Frozen ground source changed')
        if receipt.exists():
            report=json.loads(receipt.read_bytes())
            report.update(frozen_ground_V1_sha256=BASE_SHA,frozen_passive_V2_sha256=V2_SHA,
                natural_air_adapter_AST_matches=adapter.hits,passive_metadata_AST_matches=fields.hits,
                only_new_host_RAM_input='Declared held-CU0x0008 controller halfword and release',
                air_return_target_is_observation_not_prescribed=True)
            report['actual_air_entry_and_lifecycle_accepted']=report['passed'] and report['air_opportunity']['actual_jump_and_airborne']
            receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    result['receipt_sha256']=sha(receipt.read_bytes());return result
