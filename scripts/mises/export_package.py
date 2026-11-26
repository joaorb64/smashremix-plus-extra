"""Export the saved original Mises body and matched fictional signature group."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.mises.source_contract import sha,content_sha,TEXT_SUFFIXES,scene_fingerprint,action_fingerprint,actual_book_contract
from scripts.mises.signature_data import SLOTS,IMPLEMENTED,build


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--bindings',type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output_dir=args.output_dir.resolve();args.donor_dir=args.donor_dir.resolve()
    package=ROOT/'extra_characters/Mises'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    lock=json.loads((package/'signature-source.json').read_text())
    if content_sha(package/'profile.json')!=lock['profile_sha256'] or scene_fingerprint()!=lock['preserved_assets']:
        raise ValueError('Mises motion pass changed corrected body/book/native rig/profile')
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in lock['preserved_actions'].items()):raise ValueError('Original Mises idle/Actions changed')
    if content_sha(package/'source-provenance.json')!=lock['reference_provenance_sha256']:raise ValueError('Original source credits changed')
    bindings=json.loads((args.bindings or package/'animation_sources.json').read_text())
    if set(bindings)!=set(SLOTS):raise ValueError('Export the entire matched Mises original-move group')
    # This first pass is independently sculpted solid-color geometry. Reject
    # image-driven surfaces so the profile photograph cannot silently become
    # a front-face texture while provenance still claims otherwise.
    for obj in bpy.data.objects:
        if obj.type!='MESH':continue
        for material in obj.data.materials:
            if material and material.node_tree and any(node.type=='TEX_IMAGE' for node in material.node_tree.nodes):
                raise ValueError('Original Mises source must not map a photograph/image to its surfaces')
    visual_props={}
    for obj in bpy.data.objects:
        kind=obj.get('visual_prop')
        if kind is None:continue
        owner=obj['owner_joint']
        if kind in visual_props or obj.type!='MESH' or not obj.data.polygons:
            raise ValueError('Missing or duplicate original prop geometry')
        for vertex in obj.data.vertices:
            influences=[(obj.vertex_groups[item.group].name,item.weight) for item in vertex.groups if item.weight>0]
            if influences!=[(owner,1.0)]:raise ValueError('Visual prop is not rigidly bound to '+owner)
        visual_props[kind]=dict(object=obj.name,joint=owner,triangles=len(obj.data.polygons),
                                mechanics='physical held-book Neutral B and hop acting; no projectile')
    if set(visual_props)!={'book'}:raise ValueError('Original visual book mesh is required')
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    if len(model_data)>=0x3FFFC:raise ValueError('Mises model exceeds resource limit')
    if hashlib.sha256(model_data).hexdigest()!=lock['native_model_sha256'] or hashlib.sha256(main_data).hexdigest()!=lock['native_main_sha256']:
        raise ValueError('Motion-only group must retain the actual native original model/main bytes')
    files={'main.bin':main_data,'character.bin':model_data};animation_reports={}
    for slot in SLOTS:
        binding=bindings[slot]
        if binding!={'action':'MISES_'+slot,'loop':slot in ('IDLE','FALL_SPECIAL')}:raise ValueError('Unexpected Mises slot/loop binding')
        action=bpy.data.actions[binding['action']];binary,entry=export_action(profile,rig,action,loop=binding['loop']);entry['markers']={m.name:m.frame for m in action.pose_markers}
        files[f'animations/{slot}.bin']=binary;animation_reports[slot]=entry
    if hashlib.sha256(files['animations/IDLE.bin']).hexdigest()!=lock['idle_sha256']:raise ValueError('Original native idle changed')
    book=actual_book_contract(profile,model_data);moves,contract=build(animation_reports,book)
    files['moves_data.asm']=moves;files['signature-contract.json']=(json.dumps(contract,indent=2)+'\n').encode()
    files['animation_sources.json']=(json.dumps(bindings,indent=2)+'\n').encode()
    source=Path(bpy.data.filepath).resolve();files['mises.blend']=source.read_bytes()
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    runtime_sources={name:content_sha(package/name) for name in ('main.asm','MisesSpecial.asm','falcon_runtime.asm','config.yaml','signature-source.json')}
    def file_record(name,data):
        normalized=data.replace(b'\r\n',b'\n') if Path(name).suffix.lower() in TEXT_SUFFIXES else data
        return dict(bytes=len(normalized),sha256=hashlib.sha256(normalized).hexdigest(),
                    stage_bytes=len(data),stage_sha256=hashlib.sha256(data).hexdigest())
    report=dict(character='Mises',status='original_signature_group_offline_export',
        model_source_kind='original portrait-referenced suited figure',custom_moves=list(IMPLEMENTED),
        photograph_mapped_to_face=False,
        visual_props=visual_props,
        source_blend_sha256=sha(source),baseline_source_lock_sha256=content_sha(package/'signature-source.json'),
        text_identity='LF-normalized for tracked text; stage/raw capture byte hashes retained',
        original_body_rig_profile_idle_preserved=True,runtime_sources=runtime_sources,
        model=model,animation=animation_reports['IDLE'],animation_reports=animation_reports,signature_contract=contract,
        files={name:file_record(name,data) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    from scripts.mises.audit_packed_motion import audit
    packed_audit=audit(args.output_dir)
    if not packed_audit['ground_contact_pass']:raise ValueError('Actual packed Mises ground contact exceeds unchanged two-native-unit bound')
    report['offline_book_and_ground_audit']=dict(ground={k:v['maximum_absolute_native_difference'] for k,v in packed_audit['ground_contacts'].items()},
        book={k:v['minimum_margin_native'] for k,v in packed_audit['physical_book_coverage'].items()},ground_bound_native=2.)
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(character='Mises',model_bytes=len(model_data),
                         triangles=model['triangles'],clips=len(animation_reports),original_model_and_idle_exact=True)))


if __name__=='__main__':main()
