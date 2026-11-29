"""Append only eight proved Action datablocks; source-only matched33/25 study."""
import argparse,hashlib,json,os,shutil,sys,traceback
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises import presentation_merge_contract_v3 as C
from scripts.mises.taunt_scene_v1 import SourceScene,actions,assets
from scripts.mises.selected_hold_scene_v2 import SourceScene as SelectedScene
from scripts.mises.entry_hold_scene_v2 import EntryScene
from scripts.mises.menu_group_hold_scene_v4 import MenuScene
from scripts.mises.normal_layer import source_main,baseline as original_baseline,digest
from scripts.blitz_humanoid.export_model import export_model


def inventory(folder):return{p.relative_to(folder).as_posix():C.BASE.sha(p)for p in sorted(folder.rglob('*'))if p.is_file()}


def action_record(action):
    return dict(name=action.name,record=actions()[action.name],slots=[s.identifier for s in action.slots],
                layered=not action.is_action_legacy)


def other_IDs():
    return{k:sorted(x.name for x in getattr(bpy.data,k))for k in
        ('objects','meshes','armatures','materials','images','collections','scenes','worlds','texts','node_groups')}


def subject(family):return dict(taunt=SourceScene,selected=SelectedScene,group=MenuScene,entry=EntryScene)[family]()


def packet(scene,slot):
    spec=C.SPECS[slot]
    return scene.study_packet(spec['action'],spec['loop'])if spec['family']=='group'else scene.cubic_packet(spec['action'])


def cloud_rows(scene,slot,linear):
    spec=C.SPECS[slot];scene.select(spec['action']);local=[];skin=[];world=[]
    for quarter in range(spec['duration']*4+1):
        a,b,c=scene.sample(quarter/4,linear);local.append(a);skin.append(b);world.append(c)
    arrays=dict(local=np.asarray(local),skin=np.asarray(skin),world=np.asarray(world))
    C.BASE.need(arrays['local'].shape==(spec['duration']*4+1,26,9)and
                arrays['skin'].shape==(spec['duration']*4+1,723,3)and
                arrays['world'].shape==(spec['duration']*4+1,26,4,4)and
                all(np.isfinite(v).all()for v in arrays.values()),'Complete finite actual quarter clouds/locals/worlds required')
    return arrays


def array_hashes(arrays):return{k:hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()for k,v in arrays.items()}


def arrays_bitexact(left,right):
    return set(left)==set(right)and all(left[k].shape==v.shape and left[k].dtype==v.dtype and
        np.ascontiguousarray(left[k]).tobytes()==np.ascontiguousarray(v).tobytes()for k,v in right.items())


def core_guard(scene,record):
    profile=scene.profile
    for name in('main','character'):
        C.BASE.need(C.BASE.sha(C.DONOR/(name+'.bin'))==profile['donor'][name]['sha256'],'Exact donor pair changed')
    old_main,model,unused=export_model(profile,scene.rig,(C.DONOR/'main.bin').read_bytes(),(C.DONOR/'character.bin').read_bytes())
    original,unused=original_baseline(record)
    C.BASE.need(digest(old_main)==original['main.bin']and digest(model)==original['character.bin'],
                'Original source body/Main regeneration changed before owned11 overlay')
    main=source_main(old_main,profile,record['own11_source_boxes'])
    C.BASE.need(main==(C.BASE.TEMPLATE/'main.bin').read_bytes()and model==(C.BASE.TEMPLATE/'character.bin').read_bytes(),
                'Exact own Main11/body/order/request bytes required')
    return main,model


def main():
    C.BASE.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease only')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    # Held branch authorities are checked before creating an output/source file.
    raw,current,record,authors=C.require_all()
    out=a.output_dir.resolve();protected_dirs=[C.BASE.PACKAGE.resolve(),C.BASE.TEMPLATE.resolve(),
        *((ROOT/b['folder']).resolve()for b in C.BRANCHES.values())]
    C.BASE.need(not out.exists()and all(p!=out and p not in out.parents for p in protected_dirs),
                                         'Fresh isolated source study outside canonical package required')
    out.mkdir(parents=True);stage=out/'staged';stage.mkdir();(stage/'animations').mkdir();(out/'evidence').mkdir()
    result=dict(schema='mises-append-only-source33-native-format25-study-v3',pass_all=False,installed=False,
        runtime_resource_count=None,complete_fighter_package=False,native_or_audio_or_GPU_or_gameplay_accepted=False)
    def save():(out/'merge.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        source_inputs={str(p):C.BASE.sha(p)for b in C.BRANCHES.values()for p in(ROOT/b['folder']).rglob('*')
                       if p.is_file()and p.suffix in('.blend','.bin','.json')}
        bpy.ops.wm.open_mainfile(filepath=str(C.BASE.TEMPLATE/'mises.blend'),load_ui=False)
        old_actions,old_assets=actions(),assets();base_IDs=other_IDs()
        C.BASE.need(len(old_actions)==25,'Exact base25 source required')
        old17=SourceScene().reexport17();individual={};identities={};packet_bytes={};branch_arrays={}
        for family,b in C.BRANCHES.items():
            author=authors[family];bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
            C.BASE.need(assets()==old_assets and len(actions())==b['count']and
                        all(actions()[n]==v for n,v in old_actions.items()),'Branch changed original25/assets: '+family)
            scene=subject(family);C.BASE.need(scene.reexport17()==old17,'Branch protected17 reexport changed')
            for slot in C.ORDER:
                spec=C.SPECS[slot]
                if spec['family']!=family:continue
                action=bpy.data.actions[spec['action']]
                C.BASE.need(actions()[spec['action']]==C.slot_record(author,slot)and len(action.slots)==1,
                            'Actual branch Action identity/slot changed: '+slot)
                identities[slot]=action_record(action)
                binary,report,values,linear=packet(scene,slot)
                C.BASE.need(binary==(ROOT/b['folder']/'animations'/(slot+'.bin')).read_bytes()and
                            (report['duration_ticks'],bool(report.get('loop',False)))==(spec['duration'],spec['loop']),
                            'Actual per-Action source serializer/packet clock changed: '+slot)
                packet_bytes[slot]=binary;arrays=cloud_rows(scene,slot,linear)
                arrays['native_values']=np.asarray(values);branch_arrays[slot]=arrays
                individual[slot]=dict(family=family,source_sha256=b['source'],author_sha256=b['author'],
                    packet_sha256=hashlib.sha256(binary).hexdigest(),action=identities[slot],array_sha256=array_hashes(arrays),
                    quarters=spec['duration']*4+1,report=report)
        C.BASE.need(len(individual)==8 and sum(r['quarters']for r in individual.values())==3532,'Exact new8/full3532 references required')
        np.savez_compressed(out/'evidence/individual-quarter-reference.npz',
                            **{s+'__'+k:v for s,a in branch_arrays.items()for k,v in a.items()})
        bpy.ops.wm.open_mainfile(filepath=str(C.BASE.TEMPLATE/'mises.blend'),load_ui=False)
        C.BASE.need(actions()==old_actions and assets()==old_assets and other_IDs()==base_IDs,'Base source25 changed during branch reads')
        for slot in C.ORDER:
            spec=C.SPECS[slot];path=Path(authors[spec['family']]['candidate']);name=spec['action']
            C.BASE.need(name not in bpy.data.actions,'Never overwrite/rename an existing Action')
            before=set(bpy.data.actions.keys())
            with bpy.data.libraries.load(str(path),link=False)as(catalog,loaded):
                C.BASE.need(name in catalog.actions,'Exact branch Action absent');loaded.actions=[name]
            action=loaded.actions[0]
            C.BASE.need(action is not None and action.name==name and action.library is None and
                        set(bpy.data.actions.keys())==before|{name}and action_record(action)==identities[slot]and
                        assets()==old_assets and other_IDs()==base_IDs and
                        all(actions()[n]==v for n,v in old_actions.items()),
                        'Action-only append changed identity/name/slot/old25 or imported extra assets')
        C.BASE.need(len(actions())==33,'Exact source33, never combined branch scenes or fake package count')
        core=SourceScene();main_data,model_data=core_guard(core,record)
        for name,data in(('main.bin',main_data),('character.bin',model_data)):(stage/name).write_bytes(data)
        for name in('profile.json','main_reqlist.txt','character_reqlist.txt'):shutil.copyfile(C.BASE.TEMPLATE/name,stage/name)
        all33=actions();all33_identity={n:action_record(bpy.data.actions[n])for n in all33}
        candidate=stage/'mises-presentation33.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        merged_sha=C.BASE.sha(candidate);comparisons=[]
        # Reopen the actual saved source33 twice, then regenerate every packet
        # and compare all source arrays, not extrema or selected corners.
        for repeat in range(2):
            bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
            C.BASE.need(actions()==all33 and assets()==old_assets and other_IDs()==base_IDs and
                        {n:action_record(bpy.data.actions[n])for n in all33}==all33_identity and
                        (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),
                        'Saved/reloaded source33 lost exact Action/assets/slots/60Hz')
            core=SourceScene();C.BASE.need(core.reexport17()==old17,'Saved33 protected17 packets differ')
            C.BASE.need(core_guard(core,record)==(main_data,model_data),'Saved33 core model/Main regeneration differs')
            for slot in record['actual17_bindings']:
                data=(C.BASE.TEMPLATE/'animations'/(slot+'.bin')).read_bytes();(stage/'animations'/(slot+'.bin')).write_bytes(data)
            for slot in C.ORDER:
                spec=C.SPECS[slot];scene=subject(spec['family']);binary,report,values,linear=packet(scene,slot)
                arrays=cloud_rows(scene,slot,linear);arrays['native_values']=np.asarray(values)
                C.BASE.need(binary==packet_bytes[slot]and arrays_bitexact(arrays,branch_arrays[slot]),
                            'Merged per-Action packet or complete source3532 local/cloud/world array differs: '+slot)
                (stage/'animations'/(slot+'.bin')).write_bytes(binary)
                comparisons.append(dict(repeat=repeat,slot=slot,quarters=len(arrays['skin']),
                    packet_sha256=hashlib.sha256(binary).hexdigest(),all_source_and_native_arrays_bitexact=True,
                    array_sha256=array_hashes(arrays)))
        C.BASE.need(len(list((stage/'animations').glob('*.bin')))==25 and C.BASE.sha(candidate)==merged_sha and
                    C.BASE.baseline()[0]==raw and
                    all(C.BASE.sha(Path(p))==h for p,h in source_inputs.items()),
                    'Exact source33/packets25/current27/prospective41/all input branch bytes required')
        files=inventory(stage);C.BASE.need(len(files)==31,'Exact source-only31 payload files required')
        result.update(pass_all=True,source33_sha256=merged_sha,original_source25_sha256=C.BASE.SOURCE_SHA,
            original25_actions=old_actions,all33_actions=all33_identity,old17_packet_sha256=old17,
            individual_new8=individual,individual_branch_authority=C.BRANCHES,
            saved_readback_twice_all25_packets_RAW_exact=True,all3532_quarters723_vertices26locals_worlds_and_packets_bitexact=True,
            comparisons=comparisons,current27_RAW=current,prospective41_RAW=raw,
            own_Main11_model_profile_and_ordered_request_lists_exact=True,source_only_payload31_plus_receipt32=True,
            complete_source_review_RAW_frames=3556,individual_full_visual_reviews_required_and_referenced_not_new_merged_movies=True,
            reference_npz_sha256=C.BASE.sha(out/'evidence/individual-quarter-reference.npz'),files_RAW_sha256=files,
            helper_sha256=C.BASE.sha(__file__),contract_sha256=C.BASE.sha(C.__file__))
        (stage/'presentation-study.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8');save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
