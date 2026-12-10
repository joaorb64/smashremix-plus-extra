"""Static primary/compiled audit of native tween facilities for Boris.

Reads actual ROM/trace/source bytes only. No native instruction runs and no
actor/descriptor/pose is written. This is an ABI readiness note, not a runtime
integration or a claim that attack clocks can already be preserved.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.native_jab_man_v1 import ManRom


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','native-report','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();trace=json.loads(a.native_report.read_bytes())
    need(trace['passed'] is True and trace['mode']=='chain','Actual completed native trace required')
    rp=a.capture/'EXTRA29-FINISHING-R2-SRAM96.z64';rom=ManRom(rp)
    need(sha(rp)==trace['ROM_sha256'],'Exact matched ROM required')
    words={0x8000E8A8:0x27BDFF38,0x8000E8BC:0x44866000,0x8000E8C0:0x00809025,
        0x8000E8C4:0x00E0A825,0x8000E97C:0xC7B400DC,0x8000E988:0x8FB100D8,
        0x8000EBC4:0x8FA500E0,0x8000EBC8:0x8FA600E4,0x8000EBCC:0x8FA700E8,
        0x8000EBF8:0x0C0023B9,0x8000EC08:0x0C0023B9,0x8000EC18:0xAE400070,
        0x8000EC24:0xE64A0074,0x8000EC28:0xE644007C,
        0x8000ECF0:0x0C003A2A,0x8000EDD0:0x0C003A2A,0x8000EE0C:0xE7060078,
        0x8000EE40:0x27BDFF70,0x8000EE94:0xE4960078,
        0x80008EA0:0xA0400005,0x80008EB4:0xE4400014,0x80008EB8:0xE4400010}
    need(all(rom.word(at)==w for at,w in words.items()),'Native primitive/caller/cleanup ABI differs')
    primary={n:sha(ROOT/n) for n in ('artifacts/bomberman/research/native/objanim.c',
        'artifacts/bomberman/research/native/objman.c','artifacts/bomberman/research/native/objdef.h',
        'artifacts/bomberman/research/native/ftanim.c','artifacts/bomberman/research/native/ftmain.c',
        'artifacts/bomberman/research/native/lbcommon.c')}
    spans=[(0x8000E8A8,0x8000EC64),(0x8000EC64,0x8000EE40),(0x80008E78,0x80008EE4)]
    hook_witness=[]
    for c in trace['contexts']:
        if c['scenario']!='chain':continue
        for e in c['events']:
            if e['kind']=='BorisMelee.on_action_changed_' and e['args'][1] in (0xBF,0xDC):
                hook_witness.append(dict(facing=c['facing'],new_status=e['args'][1],previous_status=e['args'][2],
                    native_hook_clock=e['before']['clock'],native_hook_pelvis_local_Y=e['before']['body'][1]['TRS'][4],
                    callsite=e['return_pc']-8,old_pose_still_present_at_this_hook=False))
    need(len(hook_witness)==4 and all(e['native_hook_clock']==0 and e['native_hook_pelvis_local_Y']==0 for e in hook_witness),
         'Actual late-hook witness differs')
    report=dict(schema='boris-native-tween-static-primary-ABI-audit-v1',passed_static_audit=True,
        ROM_sha256=trace['ROM_sha256'],native_trace_sha256=sha(a.native_report),helper_sha256=sha(Path(__file__)),
        primary_RAW=primary,native_words={hex(k):hex(v)for k,v in words.items()},
        native_spans=[dict(begin=hex(b),end_exclusive=hex(e),sha256=hashlib.sha256(rom.block(b,e-b)).hexdigest()) for b,e in spans],
        per_DObj_primitive=dict(entry='0x8000E8A8',primary_name='gcGetDObjTempAnimTimeMax',
            register_args={'a0':'actual DObj','a1':'AObjEvent32** optional target animation list, NULL for descriptor-only',
                'a2':'f32 anim_frame bits','a3':'target DObjDesc*'},
            caller_stack_args={'0x10':'s32 rate_kind','0x14':'f32 fixed length','0x18':'f32 translate limit',
                '0x1C':'f32 rotate limit','0x20':'f32 scale limit'},
            fixed_modes={'0':'native linear tween','1':'native cubic tween with sampled old/new rates'},
            reads_current_AObj_value_or_DObj_fallback=True,descriptor_only_avoids_F32_motion_parser=True,
            destroys_old_AObjs_and_clears_script_cursor=True,resumes_original_figatree_automatically=False),
        whole_GObj_wrapper=dict(entry='0x8000EC64',resets_GObj_clock_to_zero=True,
            includes_gameplay_TopN=True,rate_kind2_derives_and_clamps_duration=True,
            suitable_as_unchanged_attack_SetStatus_flag=False),
        command_initialization=dict(native16_initial_STEP_10_overwrites_values=True,
            LIN_base_is_old_value_target_not_current_value=True,new_AObj_value_base_and_target_initialize_zero=True,
            omit_STEP_is_not_current_pose_tween=True),
        actual_on_action_changed_hook=hook_witness,
        integration_constraints=['Capture actual incoming pose before SetStatus; current owned changed-hook is too late.',
            'Use only actual25 common parts; keep native TopN position/facing/physics outside a visual tween.',
            'Descriptor-only utility is supported, but it clears scripts/AObjs and has no automatic native16 continuation.',
            'A real character-only capture/initialization plus exact contact4/5 reattachment policy needs proof before code adoption.',
            'Native16 parser END of a NULL tween cursor resets frame; simply running through that boundary would change hit timing.',
            'Do not invent preserve flags, reuse a static early start, or patch actor poses from the host fixture.'],
        source_saved_or_new_packet_or_CPU_or_runtime_patch_accepted=False,
        existing_frozen_native_closure_changed=False)
    need(not a.output.exists(),'Fresh report required');a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'output':str(a.output),'SHA':sha(a.output),'ABI':'8000E8A8 descriptor-only native tween','native_execution':False}))


if __name__=='__main__':main()
