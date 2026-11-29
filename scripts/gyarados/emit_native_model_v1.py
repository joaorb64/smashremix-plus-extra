"""Measure or emit complete uninstalled male33 normal/shiny neutral study pairs.

Budget mode builds real blobs in memory and writes only diagnostics. Emission
requires its actual completed, unchanged-cap budget pin. There is no partial
model, reduced geometry, alternative scale or ownership fallback on failure.
"""
import argparse
from collections import Counter
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import jointattrs as JAT
from scripts.gyarados import native_model_study_v1 as S

DONOR_MANIFEST='3f98cadd9e4f0cc21f52ae814e8b41eae229a98b17a22eabf58c2187c0751279'
DONOR_MAIN='5960e52d9a41b1303bf5b7f9b5e2313cafce52871eb473a8752efb101da085eb'
ROM='6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
TOKEN='${CHARACTER}'


def donor(directory,rom_path):
    manifest=S.read(directory/'manifest.json');files=manifest['fighter_files']
    S.need(S.sha(directory/'manifest.json')==DONOR_MANIFEST and S.sha(directory/files['main'])==DONOR_MAIN and
        S.sha(rom_path)==ROM and manifest['source']['name']=='GBOWSER','Actual same geometric guide and captured ROM required')
    native=S.MF.load(directory/files['main'],directory/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
    table=SSBtbl.fromROM(N64(rom_path.read_bytes()));entry=table[0xA80]
    S.need(bytes(entry.extract('data'))==native.main and bytes(table[0xA81].extract('data'))==native.char,
        'Captured original Main/character must match actual exported guide')
    external=S.exact_chain(native.main,entry.res);raw=bytes(entry.idx);ids=list(struct.unpack('>'+str(len(raw)//2)+'H',raw))
    S.need(len(external)==len(ids)==58 and external==native.main_ext,'Complete actual ordered58 dependency cells required')
    requests=[TOKEN if i==0xA81 else f'0x{i:04X}'for i in ids]
    S.need(Counter(requests)==Counter({TOKEN:45,'0x0A77':9,'0x00F6':1,'0x0162':1,'0x0153':1,'0x0056':1}),
        'Actual donor dependency identities differ')
    cp=native.ptr_main(native.attr+S.MF.A_COMMONPARTS)
    S.need(cp is not None and cp[0]=='main' and all(native.main[cp[1]+16*i+12]&15==1 for i in(0,1)),
        'Actual guide paired native COMMON mode required')
    pair=native.details['hi']['joints'][1].dl;target=native.char_int.get(pair+4)
    S.need(pair==21032 and target==10440 and S.MF.u32(native.char,pair)==0 and pair not in native.char_int,
        'Actual guide post-inner DL routing changed')
    prologue=S.IF.prologue_of(native,target)
    S.need(prologue==S.PROLOGUE and not any(target<=f<target+64 for f in native.char_int),
        'Exact actual64-byte native state header required, not pointer-pair data')
    inputs={str(p.resolve()):S.sha(p)for p in(directory/'manifest.json',directory/files['main'],directory/files['char'],rom_path)}
    return native,requests,ids,prologue,inputs


def compose_main(native,requests,profile,layout):
    reloc=S.JM.Relocator(native.main,native.load_args['main_int_head'],native.load_args['main_ext_head'],requests)
    old_fields=list(native.main_ext);changed=[];pairs=layout['pairs'];arrays=layout['arrays'];descriptor=layout['descriptor']
    by_name={j['name']:j['index']for j in profile['joints']};head=by_name['Head'];waist=by_name['Waist']
    def point(field,target):
        old=[i for i,(f,t)in enumerate(reloc.ext)if f==field]
        if old:
            S.need(len(old)==1 and reloc.ext_lines[old[0]]==TOKEN,'Body pointer crosses non-character resource')
            reloc.ext[old[0]]=(field,target)
        else:
            S.need(field>=len(native.main) and S.MF.u32(reloc.d,field)==0,'New body field must be owned empty storage')
            reloc.add_ext(field,target,TOKEN)
        changed.append(dict(field=field,target=target))
    cp=native.ptr_main(native.attr+S.MF.A_COMMONPARTS)
    for detail in(0,1):
        field=cp[1]+16*detail
        point(field,descriptor);point(field+4,arrays['mobjsubs']);point(field+8,arrays['costume_matanim'])
        reloc.d[field+12]=(reloc.d[field+12]&0xF0)|1
    # Preserve the complete actual variant inventory. Both details and both
    # expressions use the same selected own Head art; no distinct art claim.
    S.need(set(native.modelparts)=={3} and len(native.modelparts[3])==2,'Actual donor variant inventory changed')
    for variants in native.modelparts.values():
        for pair in variants:
            for part in pair:
                field=part['field'];S.need(field is not None and S.MF.u32(native.main,field+12)==0,'Unexpected material animation program')
                point(field,pairs[head]);point(field+4,arrays['mobjsubs']);point(field+8,arrays['costume_matanim'])
                reloc.d[field+16]=(reloc.d[field+16]&0xF0)|1
    modelparts=reloc.alloc(33*4,4);reloc.int[native.attr+S.MF.A_MODELPARTS]=modelparts
    oldmp=native.ptr_main(native.attr+S.MF.A_MODELPARTS)
    S.need(oldmp is not None and oldmp[0]=='main' and oldmp[1]+3*4 in native.main_int,'Actual Main-resident variant table required')
    reloc.new_int[modelparts+head*4]=native.main_int[oldmp[1]+3*4]
    # Retarget retained old electric cells too, so no reachable old table can
    # display a Bowser part. New complete tables always use all33 own frames.
    for table in native.skeletons.values():
        for old,part in table.items():
            point(part['field'],pairs[head]);reloc.d[part['field']+4:part['field']+8]=bytes((1,0,0,0))
    header=reloc.alloc(16,4);struct.pack_into('>I',reloc.d,header,head+4)
    reloc.int[native.attr+S.MF.A_SKELETON]=header;tables={}
    for sid in(1,2,3):
        table=reloc.alloc(33*8,4);tables[sid]=table;reloc.new_int[header+sid*4]=table
        for i in range(33):
            point(table+8*i,pairs[i]);reloc.d[table+8*i+4:table+8*i+8]=bytes((1,0,0,0))
    def own_array(field,data):
        S.need(native.attr+field in reloc.int,'Expected Main-resident own control pointer')
        at=reloc.alloc(len(data),4);reloc.int[native.attr+field]=at;reloc.d[at:at+len(data)]=data;return at
    setup=own_array(JAT.A_SETUP,struct.pack('>2I',0xFFFFFFFF,0x80000000))
    locks=own_array(JAT.A_ANIMLOCK,bytes(8))
    hidden_rows=[[2,0,1,3],[1,0,0,3],[3,2,1,0]]
    hidden=own_array(JAT.A_HIDDEN,b''.join(struct.pack('>4i',*r)for r in hidden_rows)+bytes(16))
    own_array(JAT.A_TEXPARTS,bytes(8))
    # Explicit neutral-study source-role defaults. These are not a slope/IK,
    # collision, item attack or inherited Giga callback compatibility approval.
    effects=[by_name[n]+4 for n in('Head','Neck','Spine3','Tail3','Tail7')]
    for i,g in enumerate(effects):struct.pack_into('>i',reloc.d,native.attr+JAT.A_EFFECT+4*i,g)
    for id_field,length_field in((JAT.A_RFOOT_ID,JAT.A_RFOOT_LEN),(JAT.A_LFOOT_ID,JAT.A_LFOOT_LEN)):
        struct.pack_into('>if',reloc.d,native.attr+id_field,waist+4,0.)
    for field in(JAT.A_ITEMHEAVY,JAT.A_ITEMLIGHT):struct.pack_into('>i',reloc.d,native.attr+field,by_name['UpperBeak']+4)
    S.need(native.ptr_main(native.attr+JAT.A_TSCALES) is None and native.ptr_main(native.attr+JAT.A_ACCESS) is None,
        'Undeclared guide translation-scale/accessory resource')
    main,ih,eh,lines=reloc.finish()
    S.need(list(S.exact_chain(main,eh))[:58]==old_fields and lines[:58]==requests and len(lines)==157,
        'Exact original58 dependency order plus99 own electric cells required')
    S.need(len(main)<=S.CAP and main[native.attr:native.attr+4]==bytes.fromhex('40200000'),
        'Unchanged Main cap/actualSize2.5-once required')
    S.exact_chain(main,ih);S.exact_chain(main,eh)
    actual_attrs=dict(joints=33,setup=[0xFFFFFFFF,0x80000000],animlock=[0,0],hidden=hidden_rows,
        effect=effects,foot=dict(r=waist+4,l=waist+4,r_len=0.,l_len=0.),
        item_heavy=by_name['UpperBeak']+4,item_light=by_name['UpperBeak']+4,texture_parts=[[0,0,0],[0,0,0]],
        translate_scales=None,access_joint=None)
    S.need(actual_attrs==profile['native_joint_attributes'],'Actual Main/profile neutral attributes differ')
    changed_fields={r['field']for r in changed}
    unresolved=[dict(field=f,target=t)for (f,t),request in zip(native.main_ext.items(),requests)
        if request==TOKEN and f not in changed_fields]
    return main,ih,eh,lines,dict(actual_joint_attributes=actual_attrs,modelparts_container_33=modelparts,
        genuine_33_auxiliary_arrays=arrays,own_electric_tables=tables,fresh_four_word_skeleton_header=header,
        real_setup33=setup,real_zero_locks=locks,own_control_hidden_table=hidden,
        changed_body_fields=changed,ordered_original58_requests=requests,
        actual_total_requests=len(lines),normal_shiny_are_separate_complete_study_pairs=True,
        retained_unresolved_nonbody_character_cells=unresolved,
        costume_dispatch_qualified=False,all_variants_and_forms_use_same_selected_art=True,
        donor28_shield_unresolved=True,original_unrelated_requests_and_legacy_nonbody_fields_unresolved=True,
        own_Waist_zero_slope_and_mouth_item_defaults_are_unaccepted=True,
        original_donor_hurtbox_extents_stats_physics_moves_and_all_callbacks_unaccepted=True)


def main():
    S.lease();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--mode',choices=('budget','emit'),required=True)
    for k in('fit','fit-review','textures','periodic','material-review','source-binding','donor','rom','output'):
        p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--budget',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='gyarados-full5598-own33-relocatable-model-study-v1',mode=a.mode,pass_budget=False,
        pass_emission=False,installed=False,native_or_motion_or_GPU_or_functional_fighter_accepted=False)
    try:
        fit,geometry,inputs=S.fit_inputs(a.fit,a.fit_review)
        textures,program,packet,st,more=S.texture_inputs(a.textures,a.periodic,a.material_review);inputs.update(more)
        bridge=S.pinned(a.source_binding,S.SOURCE_BRIDGE_POSITIVE,'actual read-only fit/DAE source bridge')
        inputs[str(a.source_binding.resolve())]=S.sha(a.source_binding)
        S.need(all(S.sha(q)==h for q,h in bridge['actual_input_RAW_sha256'].items()),'Actual bridge inputs changed')
        profile=S.dfs_profile(geometry)
        passes,quantization=S.packed_passes(geometry,bridge,program,st,profile,S.sha(a.fit/'source-geometry.json'))
        plan=S.cache_plan(passes,profile)
        S.write(out/'cache-plan.json',plan);S.write(out/'profile.json',profile)
        result.update(actual_fit_sha256=S.FIT_POSITIVE,actual_program_sha256=S.PERIODIC_POSITIVE,
            actual_source_binding_sha256=S.SOURCE_BRIDGE_POSITIVE,actual_input_RAW_sha256=inputs,
            quantization=quantization,source_geometry_sha256=S.sha(a.fit/'source-geometry.json'),
            helper_sha256=S.sha(__file__),support_sha256=S.sha(S.__file__),cache_plan_sha256=S.sha(out/'cache-plan.json'))
        result['actual_reviewed_source_texture_quantization']=[dict(material=r['material'],errors=r['errors'],
            actual_palette_entries=r.get('actual_palette_entries'),original_source_PNGs_untouched=True)
            for r in textures['rows']]
        S.write(out/'native-model.json',result)
        S.need(plan['static_plan_fits'],'Actual source typed cache demand exceeds23 retention; preserve negative plan, no reduced-source retry')
        native,requests,ids,prologue,more=donor(a.donor,a.rom);inputs.update(more)
        pairs={};built={}
        for costume in('normal','shiny'):
            blob,ledger,layout=S.emit_character(passes,profile,plan,program,packet,costume,prologue)
            # Full sizes/word maxima are recorded before invoking cap guards.
            pairs[costume]=dict(ledger=ledger,layout=layout)
            result['pairs']=pairs;S.write(out/'native-model.json',result)
            S.need(ledger['within_cap'] and max(ledger['maximum_field_word'],ledger['maximum_target_word'])<65535,
                'Actual complete GBI/texture/VTX/container/relocation size exceeds unchanged cap')
            character=S.close_relocations(blob);main,ih,eh,lines,routes=compose_main(native,requests,profile,layout)
            pairs[costume].update(Main_bytes=len(main),Main_internal_head=ih,Main_external_head=eh,
                character_internal_head=4,character_external_head=S.CAP,Main_requests=lines,routes=routes,
                character_sha256=__import__('hashlib').sha256(character).hexdigest(),Main_sha256=__import__('hashlib').sha256(main).hexdigest())
            built[costume]=(character,main,lines)
        result.update(pass_budget=True,actual_original58_dependency_ids=ids,profile_sha256=S.sha(out/'profile.json'),
            complete5598_faces_6943_passes_33_roles_and_pixels_preserved=True,
            original_source_2940_vertices_62rig_40weights_untouched=True)
        if a.mode=='emit':
            budget=S.pinned(a.budget,S.BUDGET_POSITIVE,'actual full exact same-source budget')
            S.need(budget['mode']=='budget' and budget['pass_budget'] and not budget['pass_emission'] and
                budget['pairs']==S.json_state(pairs) and budget['actual_input_RAW_sha256']==inputs and
                budget['cache_plan_sha256']==result['cache_plan_sha256'] and budget['profile_sha256']==result['profile_sha256'],
                'Actual completed budget differs; no partial/recomputed alternative adoption')
            for costume,(character,main,lines)in built.items():
                directory=out/costume;directory.mkdir()
                (directory/'character.bin').write_bytes(character);(directory/'main.bin').write_bytes(main)
                (directory/'main_reqlist.txt').write_text('\n'.join(lines)+'\nEND OF FILE\n',encoding='utf-8',newline='\n')
                pairs[costume]['paths']={k:str((directory/n).resolve())for k,n in(('character','character.bin'),('main','main.bin'),('requests','main_reqlist.txt'))}
            result['pass_emission']=True
        S.need(all(S.sha(q)==h for q,h in inputs.items()),'Read-only model-study input changed')
        S.write(out/'native-model.json',result)
        print(__import__('json').dumps(dict(pass_budget=True,pass_emission=result['pass_emission'],
            character_bytes={k:v['ledger']['total_character_bytes']for k,v in pairs.items()},native_accepted=False)))
    except BaseException:
        result['exception']=traceback.format_exc();S.write(out/'native-model.json',result);raise


if __name__=='__main__':main()
