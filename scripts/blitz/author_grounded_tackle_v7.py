"""Original92 -> private93 GROUND-only saved/reopened matched source study.

Reuses the exact accepted temporary V7 recipe. AIR/current6/other72 motions stay
public-original; no private AIRV6 is imported. No canonical/native/physics edit.
"""
from __future__ import annotations
import argparse
import ast
import importlib.util
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import author_movement_polish_v3 as H
from scripts.blitz import author_tackle_joins_v4 as B4

SCHEMA='blitz-private-owned92-plus-one-grounded-tackle-Action-study-v7'
ACTION='BLITZ_GROUNDED_TACKLE_V7_DSP_GROUND'
PREFLIGHT_CODE_SHA='c831a066dbb949b48fec3b0a176af248d8ebca6b002c024904bdfc6f216e6f6d'
PREFLIGHT_REPORT_SHA='69441cb9efe303bc12d47f9648bf988a31ba97fb4c459e1d04ac3b5a4e4a3c58'


def save_source(a,rig,trial,reference,temporary,control,old,bindings,profile,source,parent,report,H_,O_):
    stage=O.chain(a.stage_package)
    O.need(not (stage/'blitz.blend').exists() and stage!=source and source not in stage.parents and stage not in source.parents,
           'Fresh private93 source stage required')
    # Fresh predecessor export happens with the original saved source path and
    # complete original control context. New diagnostic Actions are unbound.
    H.restore(rig,control)
    baseline=H.export(source/'profile.json',a.donor_dir,a.output/'baseline-export');H.restore(rig,control)
    O.need({n:r['sha256'] for n,r in baseline['files'].items()}==parent['profile']['generated83_RAW_sha256'],
           'Fresh original92/current83 predecessor differs')
    report.update(matched_export_files_written=True,predecessor83_fresh_RAW_exact=True)
    index=temporary.index(reference);bpy.data.actions.remove(reference);temporary.pop(index)
    trial.name=ACTION;trial.use_fake_user=True;trial['owned_tackle_join_layer']=SCHEMA
    newbindings=json.loads(json.dumps(bindings));newbindings['DSP_GROUND']['action']=ACTION
    O.need(len(bpy.data.actions)==93 and
           H.canonical({n:H.action_record(bpy.data.actions[n]) for n in old})==H.canonical(old),
           'Actual93 lost/changed original92 history')
    channels={str(n/4):{name:[list(v) for v in triple] for name,triple in H.sample(rig,trial,n/4).items()}
              for n in range(185)}
    H.restore(rig,control)
    O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Pre-save actual93 assets/control differ')
    (stage/'animation_sources.json').write_text(json.dumps(newbindings,indent=2)+'\n',encoding='utf-8')
    state=dict(old92_Action_records=old,new_Action_record=H.action_record(trial),bindings=newbindings,
               ground_quarter_channels_before_save=channels)
    (a.output/'source-state-before-save.json').write_bytes(O.canonical(state)+b'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(stage/'blitz.blend'),check_existing=False,relative_remap=False)
    report.update(source_saved=True,saved_source_Action_count=93,saved_scene=str(stage/'blitz.blend'),
        saved_scene_sha256=O.sha((stage/'blitz.blend').read_bytes()),AIR_private_V6_imported=False)


class SaveHook(ast.NodeTransformer):
    def __init__(self):self.hits=dict(schema=0,arguments=0,save=0)
    def visit_Constant(self,node):
        if node.value=='blitz-V7-one-keyed-grounded-getup-preflight-v2':
            node.value=SCHEMA;self.hits['schema']+=1
        return node
    def visit_Tuple(self,node):
        if all(isinstance(n,ast.Constant) for n in node.elts) and [n.value for n in node.elts]==['source-package','v6-profile','native-audit','output']:
            node.elts.extend(ast.Constant(value=n) for n in ('preflight-code','preflight-report','donor-dir','stage-package'))
            self.hits['arguments']+=1
        return self.generic_visit(node)
    def visit_Assign(self,node):
        expected=ast.parse("report['passed']=True").body[0]
        if ast.dump(node)==ast.dump(expected):
            self.hits['save']+=1
            return ast.parse('_save_source(a,rig,trial,ref,temporary,control,old,bindings,profile,source,parent,report,H,O)').body+[node]
        return self.generic_visit(node)


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    for n in ('preflight-code','preflight-report','source-package','stage-package','donor-dir','output','native-audit'):
        p.add_argument('--'+n,type=Path,required=True)
    a,_=p.parse_known_args(sys.argv[sys.argv.index('--')+1:])
    code=a.preflight_code.read_bytes();positive=a.preflight_report.read_bytes()
    O.need(O.sha(code)==PREFLIGHT_CODE_SHA and O.sha(positive)==PREFLIGHT_REPORT_SHA,'Exact passed V7V2 recipe/evidence required')
    accepted=json.loads(positive);O.need(accepted['passed'] is True and all(accepted['protections'].values()),'Protected positive source preflight required')
    spec=importlib.util.spec_from_file_location('_blitz_positive_V7_geometry_recipe',a.preflight_code)
    recipe=importlib.util.module_from_spec(spec);spec.loader.exec_module(recipe)
    raw=recipe.BASE.read_bytes();O.need(O.sha(raw)==recipe.BASE_SHA,'Immutable recipe V1 differs')
    correction=recipe.Correct();tree=correction.visit(ast.parse(raw))
    O.need(correction.hits==dict(schema=1,solver=1,before_inventory=1,after_inventory=1),'Passed correction shape differs')
    hook=SaveHook();tree=hook.visit(tree)
    O.need(hook.hits==dict(schema=1,arguments=1,save=1),'Exact private source-materialization hook shape differs')
    ns=dict(__name__='_blitz_original92_to_ground93_private_v7',__file__=str(Path(__file__).absolute()),
            _fixed_link=recipe.fixed_link,_save_source=save_source)
    exec(compile(ast.fix_missing_locations(tree),str(recipe.BASE)+'::<accepted-recipe-save93-only>','exec'),ns)
    report=dict(schema=SCHEMA,passed=False,source_saved=False,installed=False,native_or_GPU_or_gameplay_accepted=False,
        phase='source_recipe_and_materialization',
        positive_preflight_sha256=PREFLIGHT_REPORT_SHA,recipe_code_sha256=PREFLIGHT_CODE_SHA,
        private_recipe_AST_matches=correction.hits,materialization_AST_matches=hook.hits)
    own=Path(__file__).read_bytes();source=O.chain(a.source_package);before=O.inventory(source)
    try:
        O.need(before==accepted['source122_RAW_before'],'Actual current original122 predecessor differs from accepted recipe')
        ns['main']()
        preflight=json.loads((a.output/'grounded-getup-preflight.json').read_bytes())
        report.update(source_saved=bool(preflight.get('source_saved')),phase='saved93_reopen')
        O.need(preflight['passed'] is True and preflight['source_saved'] is True and all(preflight['protections'].values()),
               'Saved source recipe/restore checks failed')
        state=json.loads((a.output/'source-state-before-save.json').read_bytes());old=state['old92_Action_records']
        stage=O.chain(a.stage_package);bpy.ops.wm.open_mainfile(filepath=str(stage/'blitz.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];control=H.context(rig)
        actual={x.name:H.action_record(x) for x in bpy.data.actions}
        O.need(len(actual)==93 and set(actual)=={*old,ACTION} and
               H.canonical({n:actual[n] for n in old})==H.canonical(old) and
               H.canonical(actual[ACTION])==H.canonical(state['new_Action_record']),
               'Saved/reopened actual93 Action records differ')
        O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Saved/reopened actual93 full assets differ')
        action=bpy.data.actions[ACTION];reload_error=0.
        for n in range(185):
            t=n/4;got=H.sample(rig,action,t);want=state['ground_quarter_channels_before_save'][str(t)]
            reload_error=max(reload_error,max(abs(float(x)-float(y)) for name in got for av,bv in zip(got[name],want[name]) for x,y in zip(av,bv)))
        O.need(reload_error==0,'Saved/reopened source quarter channels changed')
        H.restore(rig,control)
        report['phase']='fresh_complete83_export'
        candidate=H.export(stage/'profile.json',a.donor_dir,a.output/'candidate-export');H.restore(rig,control)
        generated={n:r['sha256'] for n,r in candidate['files'].items()}
        baseline=json.loads((a.output/'baseline-export/report.json').read_bytes())
        changed={n for n in generated if (a.output/'baseline-export'/n).read_bytes()!=(a.output/'candidate-export'/n).read_bytes()}
        O.need(len(generated)==83 and changed=={'animations/DSP_GROUND.bin'},'Ground-only source93 changed a protected current83 output')
        profile=json.loads((stage/'profile.json').read_bytes());bindings=state['bindings']
        triangles=H.collect_triangles(profile,rig);geometry=[];textures={}
        for tr in triangles:
            item=dict(tr);item['native_vertices']=[[round(v) for v in p_] for p_ in item['vertices']]
            if 'texture' in item:
                texture=dict(item.pop('texture'));key=O.sha(texture['rgba16'])
                textures[key]=dict(texture,rgba16=texture['rgba16'].hex());item['texture_sha256']=key
            geometry.append(item)
        samples=dict(schema='blitz-private93-source-and-decoded-grounded-tackle-v7',profile=profile,geometry=geometry,textures=textures,
            baseline=B4.two_samples(profile,rig,json.loads((source/'animation_sources.json').read_bytes()),
                                    a.output/'baseline-export',triangles),
            candidate=B4.two_samples(profile,rig,bindings,a.output/'candidate-export',triangles),
            source_scene_sha256=O.sha((stage/'blitz.blend').read_bytes()))
        (a.output/'pose-samples.json').write_bytes(O.canonical(samples)+b'\n')
        report['phase']='source_decoded_contact_and_active_audit'
        native=json.loads(a.native_audit.read_bytes());factor=native['native_frame_support'][0]['root_basis_and_cache']['current_native_prefix_matrix'][1][1]
        body=[t for t in geometry if not t.get('role')]
        def minimum(worlds,indices=None):
            return min((worlds[t['joint']]@Vector(v)).y for t in body if indices is None or t['joint'] in indices for v in t['native_vertices'])
        rows=samples['candidate']['DSP_GROUND']['rows'];source_refs=preflight['recipe']
        idle=H.decoded_worlds(profile,H.decode_tracks((a.output/'baseline-export/animations/IDLE.bin').read_bytes(),26),0)
        at25=[Matrix(m) for m in next(r for r in rows if r['tick']==25)['decoded_worlds']]
        decoded_refs={'hand.L':minimum(at25,{6}),'foot.R':minimum(idle,{24}),'foot.L':minimum(idle,{19})}
        decoded_lower=min(minimum(at25),minimum(idle));contacts=[]
        for row in rows:
            t=row['tick']
            if not 25<=t<=45:continue
            w=[Matrix(m) for m in row['decoded_worlds']]
            selected=[]
            if t<=32:selected.append(('hand.L',6))
            if t>=32:selected.append(('foot.R',24))
            if t>=36:selected.append(('foot.L',19))
            errors=[dict(part=name,minimum_model_Y=minimum(w,{index}),reference_model_Y=decoded_refs[name],
                         relative_error_world=abs(minimum(w,{index})-decoded_refs[name])*factor) for name,index in selected]
            contacts.append(dict(tick=t,designated_contacts=errors,
                all_body_minimum_model_Y=minimum(w),extra_body_sink_world=max(0.,decoded_lower-minimum(w))*factor))
        maxsupport=max(e['relative_error_world'] for r in contacts for e in r['designated_contacts'])
        maxsink=max(r['extra_body_sink_world'] for r in contacts)
        contact_checks=dict(decoded_rows=contacts,maximum_decoded_support_relative_world=maxsupport,
            maximum_decoded_extra_body_sink_world=maxsink,decoded_reference_model_Y=decoded_refs,
            decoded_body_lower_reference_model_Y=decoded_lower,relative_transport_budget_world=2,
            absolute_floor_acceptance_claim=False)
        outside=[r for r in rows if r['tick']<9 or r['tick']>25]
        worst=max(outside,key=lambda r:r['source_to_decoded_packed_vertex_error'])
        report.update(source_and_decoded_contact_checks=contact_checks,
            outside_active_full_body_debt=dict(maximum_model=worst['source_to_decoded_packed_vertex_error'],
                maximum_derived_world=worst['source_to_decoded_packed_vertex_error']*factor,tick=worst['tick'],
                diagnostic_only=True,all_clip_two_unit_claim=False))
        (a.output/'decoded-contact-audit.json').write_bytes(O.canonical(contact_checks)+b'\n')
        O.need(maxsupport<=2 and maxsink<=2,'Decoded relative contact/body support failed; retain exact negative')
        # Existing active native body/hurt2-world scope remains unchanged.
        oldtracks=H.decode_tracks((a.output/'baseline-export/animations/DSP_GROUND.bin').read_bytes(),26)
        newtracks=H.decode_tracks((a.output/'candidate-export/animations/DSP_GROUND.bin').read_bytes(),26)
        native_life=ROOT/'artifacts/blitz/tackle-join-native-V6-ground-20261210-v1/tackle-lifecycle/native-tackle-lifecycle.json'
        life_raw=native_life.read_bytes()
        O.need(O.sha(life_raw)==native['inputs'][str(native_life)],'Actual current native hurt-shape evidence differs')
        lifecycle=json.loads(life_raw)
        hurts=B4.hurt_points(lifecycle['frames'][lifecycle['native_exit_tick']]['before'])
        active=[]
        for n in range(36,101):
            t=n/4;w=H.decoded_worlds(profile,oldtracks,t);v=H.decoded_worlds(profile,newtracks,t)
            b=max((w[tr['joint']]@Vector(p_)-v[tr['joint']]@Vector(p_)).length for tr in body for p_ in tr['native_vertices'])
            h=max((w[j]@p_-v[j]@p_).length for j,p_ in hurts)
            active.append(dict(tick=t,body_world=b*factor,hurt_world=h*factor))
        report['active_decoded_geometry']=active
        (a.output/'active-body-hurt-audit.json').write_bytes(O.canonical(active)+b'\n')
        O.need(max(r['body_world'] for r in active)<=2 and max(r['hurt_world'] for r in active)<=2,'Active body/hurt fidelity changed')
        H.restore(rig,control)
        O.need(H.canonical({x.name:H.action_record(x) for x in bpy.data.actions})==H.canonical(actual) and
               O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Fresh export/sampling changed actual93 source')
        (a.output/'pose-samples.json').write_bytes(O.canonical(samples)+b'\n')
        for n in generated:
            destination=stage/n;destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes((a.output/'candidate-export'/n).read_bytes())
        report.update(passed=True,source_saved=True,phase='complete',source_Action_count=93,old_Action_count=92,
            old92_Action_records=old,new_Action_records={ACTION:actual[ACTION]},source_bindings=bindings,
            source_assets_sha256=O.ASSETS_SHA,source_scene_sha256=samples['source_scene_sha256'],
            source_reload_channel_error=reload_error,source_preflight=preflight,
            source_and_decoded_contact_checks=contact_checks,active_decoded_geometry=active,
            current6_AIR_and_other72_motions_and_Main_model_uniforms_exact=True,
            generated83_SHA256=generated,pose_samples_sha256=O.sha((a.output/'pose-samples.json').read_bytes()))
    except BaseException as e:
        evidence=a.output/'grounded-getup-preflight.json'
        if evidence.exists():
            report['source_saved']=bool(json.loads(evidence.read_bytes()).get('source_saved'))
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        checks=dict(original122_RAW_unchanged=O.inventory(source)==before,
            positive_preflight_RAW_unchanged=a.preflight_report.read_bytes()==positive,
            recipe_code_RAW_unchanged=a.preflight_code.read_bytes()==code,
            V1_recipe_RAW_unchanged=recipe.BASE.read_bytes()==raw,
            author_RAW_unchanged=Path(__file__).read_bytes()==own)
        report.update(protections=checks,passed=report['passed'] and all(checks.values()))
        a.output.mkdir(parents=True,exist_ok=True)
        (a.output/'source-study.json').write_bytes(O.canonical(report)+b'\n')
        O.need(all(checks.values()),'Protected source-study input changed')


if __name__=='__main__':main()
