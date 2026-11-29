"""Compose an uninstalled real Main/character container from exact Godzilla data.

The original emitted character remains an exact prefix. Only two real32-entry
NULL auxiliary arrays are appended. This is format/routing evidence, not native
constructor, motion, display, shield, heap, GPU or functional-fighter acceptance.
"""
import argparse
from collections import Counter, deque
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import jointattrs as JAT
import jointmap as JM
import model_files as MF
from scripts.godzilla import probe_constructor_loader_v2 as L
from scripts.godzilla.alias_setup import BANK_SHA,EXPANDED_SHA,EMITTED_SHA,ROM_SHA,MAIN_SHA,ORIGINAL_SETUP,ORIGINAL_LOCKS,sha,masks

SOURCE_SHA='6d0894fbe7cdc6567613f50f4b2c4e8f633aad986e3616f4b538151821a0bdfa'
MODEL_SHA='2508292c7ab3f18250d42d5f5f2f163af2daf2197ed310ef838cc37a8d9383d4'
MANIFEST_SHA='3f98cadd9e4f0cc21f52ae814e8b41eae229a98b17a22eabf58c2187c0751279'
CHARACTER_TOKEN='${CHARACTER}'
MOVING_DRAW_POSITIVE=None
FULL156_LOADER_POSITIVE=None
RUNTIME_VISIBILITY_POSITIVE=None
CAP=0x3FFFC


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)
def write(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')


def exact_chain(data,head):
    """Existing format, with bounds/cycle/terminator validation before reading."""
    if head==CAP:return {}
    result={};field=head
    while True:
        need(field%4==0 and 0<=field<=len(data)-4 and field not in result,'Invalid/cyclic actual relocation chain')
        following,target=struct.unpack_from('>HH',data,field);result[field]=target*4
        if following==0xFFFF:break
        field=following*4
    need(result==MF.chain(data,head),'Existing relocation reader disagrees')
    return result


def request_ids(entry,data):
    links=exact_chain(data,entry.res if entry.res is not None else CAP)
    raw=bytes(entry.idx or b'')
    need(len(raw)%2==0 and len(raw)//2==len(links),'Actual captured ordered requests must match every external cell')
    return links,list(struct.unpack('>'+str(len(raw)//2)+'H',raw))


def captured_dependencies(table,root_ids):
    """Finite captured resource closure; no missing resource or external fallback."""
    todo=deque(sorted(set(root_ids)));found={}
    while todo:
        fid=todo.popleft()
        if fid in found:continue
        need(0<=fid<len(table) and fid not in (0xA80,0xA81),'Unexpected recursive Main/character dependency')
        need(len(found)<32,'Bounded actual dependency closure exceeded32 Files')
        entry=table[fid];data=bytes(entry.extract('data'));need(0<len(data)<=CAP,'Actual captured dependency size exceeds native cap')
        ih=entry.tbl if entry.tbl is not None else CAP;eh=entry.res if entry.res is not None else CAP
        internal=exact_chain(data,ih);external,ids=request_ids(entry,data)
        need(not(set(internal)&set(external)) and all(t<len(data)for t in internal.values()),'Captured internal dependency target/chain invalid')
        found[fid]=dict(data=data,internal_head=ih,external_head=eh,requests=ids)
        todo.extend(ids)
    for fid,r in found.items():
        for (_,target),target_id in zip(exact_chain(r['data'],r['external_head']).items(),r['requests']):
            need(target_id in found and target<len(found[target_id]['data']),'Captured external dependency target out of real resource')
    return found


def compose(native,model,descriptor,requests):
    need(len(model)==113796 and hashlib.sha256(model).hexdigest()==MODEL_SHA and
         masks(native)=={'setup':ORIGINAL_SETUP,'animlock':ORIGINAL_LOCKS},'Exact source600/model/setup/locks required')
    reloc=JM.Relocator(native.main,native.load_args['main_int_head'],native.load_args['main_ext_head'],requests)
    original_external=list(native.main_ext)
    need(len(requests)==58 and Counter(requests)==Counter({CHARACTER_TOKEN:45,'0x0A77':9,'0x00F6':1,'0x0162':1,'0x0153':1,'0x0056':1}),
         'Exact actual donor58 dependency identities/order required')
    char=bytes(model)+bytes(256);materials=len(model);costumes=materials+128
    need(char[:len(model)]==model and char[materials:]==bytes(256),'Original model prefix/real auxiliary arrays changed')
    pointers=exact_chain(model,native.load_args['char_int_head'])
    pairs=[pointers[descriptor+i*44+4]for i in range(32)]
    need(len(set(pairs))==32 and all(p+8<=len(model)for p in pairs),'Complete actual32 paired source DLs required')
    changed=[]
    def point(field,target):
        need(field in native.main_ext and requests[original_external.index(field)]==CHARACTER_TOKEN,
             'Only existing actual character requests may be retargeted')
        reloc.ext=[(f,target if f==field else t)for f,t in reloc.ext];changed.append(dict(field=field,target=target))
    cp=native.ptr_main(native.attr+MF.A_COMMONPARTS)
    need(cp is not None and cp[0]=='main','Actual Main commonpart container required')
    for detail in range(2):
        field=cp[1]+detail*16
        need(native.main[field+12]&15==1,'Actual native paired-DL commonpart mode required')
        point(field,descriptor);point(field+4,materials);point(field+8,costumes)
    variants=[]
    need(set(native.modelparts)=={3} and len(native.modelparts[3])==2,'Exact original two head variants required')
    for joint,rows in native.modelparts.items():
        for variant,pair in enumerate(rows):
            for detail,part in enumerate(pair):
                field=part['field'];need(field is not None and MF.u32(native.main,field+12)==0,'Actual Main-resident head/material-script contract changed')
                point(field,pairs[joint]);point(field+4,materials);point(field+8,costumes)
                reloc.d[field+16]=(reloc.d[field+16]&0xF0)|1
                variants.append(dict(joint=joint,variant=variant,detail=detail+1,field=field,own_pair=pairs[joint]))
    # Preserve old request cells even where their old table becomes unreachable;
    # none of the retained original electric entries may point at donor geometry.
    need(set(native.skeletons)=={1},'Exact original active electric selector1 required')
    for joint,part in native.skeletons[1].items():
        point(part['field'],pairs[joint]);reloc.d[part['field']+4]=(reloc.d[part['field']+4]&0xF0)|1
    mp=native.ptr_main(native.attr+MF.A_MODELPARTS)
    need(mp is not None and mp[0]=='main','Actual original modelpart container required')
    modelparts=reloc.alloc(33*4,4)  # Full37-joint ABI minus four native controls.
    reloc.int[native.attr+MF.A_MODELPARTS]=modelparts
    reloc.new_int[modelparts+3*4]=native.main_int[mp[1]+3*4]
    skeleton=reloc.alloc(32*8,8)
    for joint,pair in enumerate(pairs):
        reloc.add_ext(skeleton+8*joint,pair,CHARACTER_TOKEN)
        struct.pack_into('>I',reloc.d,skeleton+8*joint+4,0x01000000)
    outer=reloc.alloc(16,4);old_outer=native.ptr_main(native.attr+MF.A_SKELETON)
    need(old_outer is not None and old_outer[0]=='main' and MF.u32(native.main,old_outer[1])==7,'Actual electric draw selector gate changed')
    struct.pack_into('>I',reloc.d,outer,7)
    for sid in (1,2,3):reloc.new_int[outer+4*sid]=skeleton
    reloc.int[native.attr+MF.A_SKELETON]=outer
    setup=native.ptr_main(native.attr+JAT.A_SETUP);need(setup is not None and setup[0]=='main','Actual setup table required')
    struct.pack_into('>2I',reloc.d,setup[1],ORIGINAL_SETUP[0]|0xF,ORIGINAL_SETUP[1])
    tex=native.ptr_main(native.attr+MF.A_TEXTUREPARTS);need(tex is not None and tex[0]=='main','Actual expression container required')
    reloc.d[tex[1]:tex[1]+6]=bytes(6)  # Existing unused-slot encoding; source art is inline, with no MObjs.
    main,ih,eh,lines=reloc.finish();chain=exact_chain(main,eh)
    need(list(chain)[:58]==original_external and lines[:58]==requests and len(lines)==len(chain)==90,
         'Original ordered58 requests must remain the exact prefix; only32 own electric requests append')
    need(len(main)<=CAP and len(char)<=CAP and
         all(f%4==t%4==0 and max(f,t)//4<65535 for f,t in exact_chain(main,ih).items()) and
         all(f%4==t%4==0 and max(f,t)//4<65535 for f,t in chain.items()),'Unchanged file/16-bit relocation cap exceeded')
    allowed=set()
    for field in set(native.main_int)|set(native.main_ext):allowed.update(range(field,field+4))
    allowed.add(setup[1]+3);allowed.update(range(tex[1],tex[1]+6))
    allowed.update(v['field']+16 for v in variants)
    allowed.update(v['field']+4 for v in native.skeletons[1].values())
    outside=[i for i,(a,b)in enumerate(zip(native.main,main))if a!=b and i not in allowed]
    need(not outside,'Unrelated original Main bytes changed')
    return main,char,ih,eh,lines,dict(actual_original58_ordered_fields=original_external,
        actual_original58_ordered_requests=requests,appended_own_electric_requests=32,
        commonparts=cp[1],own_descriptor=descriptor,real_material_array=materials,real_costume_array=costumes,
        material_and_costume_arrays_each32_NULL_words=True,modelpart_container_33=modelparts,modelpart_variants=variants,
        electric_outer=outer,electric_table_32=skeleton,electric_selectors=[1,2,3],electric_same_selected_source_art=True,
        no_distinct_electric_skin_art_claim=True,source_prefix_bytes=len(model),source_prefix_RAW_exact=True,
        matching32_attributes='Four alias setup bits; original six locks/hidden/item/foot/effect/Size fields preserved; inline texture slots unused',
        original_external_fields_retargeted=changed,original_Main_unrelated_byte_deltas=outside,
        old28_shield_A77_requests_preserved_unresolved=True,old_nine_nonbody_character_refs_preserved_presentation_special_audit_pending=True)


def validate_pair(main_path,char_path,ih,eh,ch,manifest):
    fighter=MF.load(main_path,char_path,ih,eh,ch)
    need(fighter.attr==manifest['attributes_offset'] and len(fighter.details['hi']['joints'])==len(fighter.details['lo']['joints'])==32,
         'Actual candidate Main must discover own32 in both detail records')
    need(masks(fighter)=={'setup':(ORIGINAL_SETUP[0]|0xF,ORIGINAL_SETUP[1]),'animlock':ORIGINAL_LOCKS},'Reviewed actual setup/locks changed')
    attrs=JAT.joint_attrs(fighter);original=manifest['joint_attrs']
    for name in original:
        if name not in ('joints','setup','texture_parts'):need(attrs[name]==original[name],'Unrelated original joint attributes changed: '+name)
    need(attrs['texture_parts']==[[0,0,0],[0,0,0]] and attrs['joints']==32,'Explicit source-inline32 attributes required')
    desc=fighter.details['hi']['dobjdesc'];pairs=[fighter.char_int[desc+44*i+4]for i in range(32)]
    need(fighter.details['lo']['dobjdesc']==desc and not fighter.textureparts,'Both details/source-inline unused expressions required')
    for detail in ('hi','lo'):need(not any(fighter.details[detail]['mobjs'].values()),'Candidate must use real empty material containers')
    need(set(fighter.modelparts)=={3} and len(fighter.modelparts[3])==2,'Actual complete head variant inventory changed')
    for pair in fighter.modelparts[3]:
        for part in pair:need(part['dl']==pairs[3] and part['flags']&15==1,'A modelpart still selects donor geometry or wrong paired mode')
    need(set(fighter.skeletons)=={1,2,3},'All actual supported electric selectors must resolve own assets')
    for table in fighter.skeletons.values():
        need(set(table)==set(range(32)) and all(table[i]['dl']==pairs[i] and table[i]['flags']&15==1 for i in range(32)),
             'An electric form omits own source frames or selects donor geometry')
    return fighter,attrs


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir','emitted-study','source-geometry','bank-dir','expanded-dir','setup-proof','setup-root-review','rom','output-dir'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--setup-proof-sha256',required=True);p.add_argument('--setup-root-review-sha256',required=True);a=p.parse_args()
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='godzilla-actual-Main-own32-containers-v1',pass_emission=False,installed=False,functional_fighter_qualified=False,
        native_actual_Main_constructor_positive=None,moving_default_draw_positive=MOVING_DRAW_POSITIVE,
        full156_loader_positive=FULL156_LOADER_POSITIVE,runtime_visibility_positive=RUNTIME_VISIBILITY_POSITIVE,
        heap_or_GPU_or_live_accepted=False,old28_shield_compatibility_resolved=False)
    try:
        L.require_setup(a.setup_proof,a.setup_proof_sha256,a.setup_root_review,a.setup_root_review_sha256)
        manifest_path=a.donor_dir/'manifest.json';manifest=read(manifest_path);files=manifest['fighter_files']
        bank_path=a.bank_dir/'native-axis-bank.json';expanded_path=a.expanded_dir/'render-alias-bank.json'
        emitted_path=a.emitted_study/'emitted-cache-context.json';model_path=a.emitted_study/'character-cache-study.bin'
        paths=[manifest_path,a.donor_dir/files['main'],a.donor_dir/files['char'],bank_path,expanded_path,emitted_path,model_path,a.source_geometry,a.setup_proof,a.setup_root_review,a.rom]
        inputs={str(q.resolve()):sha(q)for q in paths}
        need(sha(manifest_path)==MANIFEST_SHA and sha(a.donor_dir/files['main'])==MAIN_SHA and sha(a.rom)==ROM_SHA and
             sha(bank_path)==BANK_SHA and sha(expanded_path)==EXPANDED_SHA and sha(emitted_path)==EMITTED_SHA and
             sha(model_path)==MODEL_SHA and sha(a.source_geometry)==SOURCE_SHA,'Exact immutable actual donor/source/model/bank/setup/capture required')
        emitted=read(emitted_path);need(emitted['pass_all'] and emitted['actual_decoded_faces']==600 and emitted['actual_frames']==32,'Actual emitted source600/32 proof required')
        native=MF.load(a.donor_dir/files['main'],a.donor_dir/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
        table=SSBtbl.fromROM(N64(a.rom.read_bytes()));entry=table[0xA80]
        need(bytes(entry.extract('data'))==native.main and bytes(table[0xA81].extract('data'))==native.char and
             entry.tbl==files['main_int_head'] and entry.res==files['main_ext_head'],'Actual captured A80/A81 donor/table heads must equal extracted inputs')
        external,ids=request_ids(entry,native.main);need(external==native.main_ext,'Actual ordered donor request fields differ')
        requests=[CHARACTER_TOKEN if fid==0xA81 else f'0x{fid:04X}'for fid in ids]
        dependencies=captured_dependencies(table,[fid for fid in ids if fid!=0xA81]);resource_dir=out/'captured-resources';resource_dir.mkdir()
        resources={}
        for fid,row in dependencies.items():
            q=resource_dir/(f'{fid:04X}.bin');q.write_bytes(row['data']);resources[str(fid)]=dict(path=str(q),sha256=sha(q),internal_head=row['internal_head'],external_head=row['external_head'],requests=row['requests'],captured_original_File=fid)
        data,char,ih,eh,lines,plan=compose(native,model_path.read_bytes(),emitted['actual_DObjDesc'],requests)
        main_path,char_path=out/'main.bin',out/'character.bin';main_path.write_bytes(data);char_path.write_bytes(char)
        req=out/'main_reqlist.txt';req.write_text('\n'.join(lines)+'\nEND OF FILE\n',encoding='utf-8',newline='\n')
        fighter,attrs=validate_pair(main_path,char_path,ih,eh,files['char_int_head'],manifest)
        need(all(sha(q)==h for q,h in inputs.items()),'Actual input changed during composition')
        result.update(pass_emission=True,candidate=dict(main=str(main_path),character=str(char_path),main_reqlist=str(req),main_sha256=sha(main_path),character_sha256=sha(char_path),main_reqlist_sha256=sha(req),main_internal_head=ih,main_external_head=eh,character_internal_head=files['char_int_head'],character_external_head=CAP,attributes_offset=fighter.attr),
            actual_original58_File_ids=ids,actual_total_requests=len(lines),actual_captured_dependencies=resources,actual_layout_and_routing=plan,
            actual_joint_attributes=attrs,actual_Main_bytes=len(data),actual_character_bytes=len(char),native_cap=CAP,
            actual_source_prefix_sha256=hashlib.sha256(char[:len(model_path.read_bytes())]).hexdigest(),actual_input_RAW_sha256=inputs,
            helper_sha256=sha(__file__),pending=['Actual candidate-Main native constructor/hidden/parts/locks','Loader/player with actual containers','Moving alias refresh/default draw/full156','Runtime hide/NULL/NOTEXTURE/electric cache visibility','Old28 shield A77 compatibility and foot/hurtbox/item/native callback audits','Own presentation/nonbody special assets','Complete source fractional600 surfaces, package/build/heap/GPU/manual acceptance'])
        write(out/'actual-main-model.json',result);print(json.dumps(dict(pass_emission=True,Main_bytes=len(data),character_bytes=len(char),requests=len(lines),native_constructor=False)))
    except BaseException:
        result['exception']=traceback.format_exc();write(out/'actual-main-model.json',result);raise


if __name__=='__main__':main()
