"""Independently prove contact changes are common-root translation only."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import figatree as FT
import model_files as MF
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_inherited_bank import normalized_blob,values,CHANNELS


def audit(before,after,profile_path,coverage_path):
    original=json.loads((before/'retarget-report.json').read_text());corrected=json.loads((after/'retarget-report.json').read_text());profile=json.loads(profile_path.read_text());coverage=json.loads(coverage_path.read_text())
    if original['routes']!=corrected['routes'] or original['profile_sha256']!=corrected['profile_sha256']:raise ValueError('Contact changed bindings/profile')
    body_parent={j['engine_id']:None if j['parent'] is None else profile['joints'][j['parent']]['engine_id'] for j in profile['joints']}
    for box in coverage['boxes']:
        for joint in (box['engine_joint'],*box['source_body_joints']):
            while joint!=4:
                joint=body_parent[joint]
                if joint is None:raise ValueError('A covered body part does not share the compensated model root')
    maximum_rotation=maximum_scale=0;assets={}
    for name,a in corrected['assets'].items():
        b=original['assets'][name];old=(before/'animations'/f'{name}.bin').read_bytes();new=(after/'animations'/f'{name}.bin').read_bytes()
        if hashlib.sha256(old).hexdigest()!=a['source_v1_bank_sha256'] or hashlib.sha256(new).hexdigest()!=a['sha256']:raise ValueError('Contact input/output resource hash differs')
        op={f:target(old,f) for f in chain(old,b['table_head'])};npointers={f:target(new,f) for f in chain(new,a['table_head'])};start=a['contact_base_bank_offset']
        if normalized_blob(new[start:start+len(old)],op)!=normalized_blob(old,op):raise ValueError('Carried bank payload changed')
        for f,destination in op.items():
            if target(new,start+f)!=start+destination:raise ValueError('Carried original bank relocation changed meaning')
        # root is the single new top-level pointer. Other array entries either
        # still select their exact old scripts or retain NULL.
        # The old first script destination marks the end of its native array.
        count=min(op.values())//4;roots=[]
        for slot in range(count):
            field=slot*4
            if npointers.get(field)!= (start+op[field] if field in op else None):roots.append(slot)
        if len(roots)!=1:raise ValueError('Contact changed more than one native array track')
        root=roots[0];duration=corrected['contact_correction'][name]['frames']-1;rest=values(profile['joints'][0]['bind_local'])
        expected_root_slot=int(bool(a['original_flags']&0x80000000))+int(bool(a['original_flags']&0x40000000))
        if root!=expected_root_slot:raise ValueError('Contact changed a track other than native body-root4 after source hidden prefix')
        before_play=FT.play(old,op,op[root*4],rest,anim_joint=bool(b['original_flags']&8),max_frames=duration)['samples'] if root*4 in op else {k:[rest[k]]*(duration+1) for k in CHANNELS}
        after_play=FT.play(new,npointers,npointers[root*4],rest,anim_joint=bool(a['original_flags']&8),max_frames=duration)['samples']
        rotation=scale=0
        for frame in range(duration+1):
            p=[before_play[k][frame] for k in CHANNELS[:3]];q=[after_play[k][frame] for k in CHANNELS[:3]]
            rotation=max(rotation,float(abs(MF.rot_zyx(*p)-MF.rot_zyx(*q)).max()))
            scale=max(scale,max(abs(before_play[k][frame]-after_play[k][frame]) for k in ('sx','sy','sz')))
        if rotation>.0003 or scale>.0003:raise ValueError('Contact changed native root angular/scale intent')
        maximum_rotation=max(maximum_rotation,rotation);maximum_scale=max(maximum_scale,scale)
        assets[name]=dict(changed_native_array_slot=root,rotation_error=rotation,scale_error=scale,nonroot_pointer_targets_and_scripts_preserved=True)
    return dict(schema='drmundo-contact-preservation-v1',assets=assets,total_assets=len(assets),
        maximum_root_rotation_matrix_error=maximum_rotation,maximum_root_scale_error=maximum_scale,
        source_hidden_controls_and_nonroot_body_tracks_preserved=True,source_parameter_bindings_unchanged=True,
        all11hurtbox_body_groups_share_model_root=True,
        exact_coverage_invariance='For common root transform R, inverse(R*hurt_world)*(R*body_world) equals inverse(hurt_world)*body_world. Thus source vertex coverage in each assigned native hurtbox is unchanged.',
        original_coverage_sha256=hashlib.sha256(coverage_path.read_bytes()).hexdigest(),profile_sha256=hashlib.sha256(profile_path.read_bytes()).hexdigest(),
        before_bank_report_sha256=hashlib.sha256((before/'retarget-report.json').read_bytes()).hexdigest(),
        after_bank_report_sha256=hashlib.sha256((after/'retarget-report.json').read_bytes()).hexdigest(),live_gameplay_verified=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('before','after','profile','coverage','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();result=audit(a.before,a.after,a.profile,a.coverage);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='assets'}))
