"""Actual own46 capture and reviewed unbound source55/seven-resource inputs."""
import hashlib,json,re,struct,sys
from pathlib import Path
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
from tests.blitz_mips import symbols
from scripts.achilles import ground_word_export_contract_v3 as C
from scripts.achilles.identity_processing import compare as compare_processed
from scripts.rodman.kit_native_fixture import KitRom
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
import model_files as MF
import figatree as FT

BASE=ROOT/'artifacts/achilles/ground-word-codec-v2'
EXPORT=BASE/'derived-export-v3'
EXPORT_SHA='e28fe68179f58ac39961dfd73edd768d4e5a0aa7c02770315ef8cabc077a1ad4'
AUDIT=BASE/'full-audit-v3-retry2/source-packed-audit.json'
AUDIT_SHA='955ccb17e73ba692e33499f6b34504ad8536762de16f3ddd869f366e427fa70e'
AUDIT_ROOT=BASE/'root-control-v3/root-full1319-review-v3.json'
AUDIT_ROOT_SHA='4b17252dd1439b5459817af11ad9854ad1b98895c2dd20bd74d1ff7e3dbf2996'
VISUAL=BASE/'root-full-visual-review-v3/root-full-visual-review-v3.json'
VISUAL_SHA='11184dc15731bff3f3a78f2cd8b030c146af1b411698b9cb136a141878068339'
ENCODING=BASE/'full-encoded-v3/encoding.json'
ENCODING_SHA='ae15f96deb0dba14ea4c14c80eecb915381a3f228fdcf90174457c48a36f69b8'
INTEGRITY=BASE/'root-full-visual-review-v3/root-artifact-integrity.json'
INTEGRITY_SHA='8b7508ca9aa04cc88442b6a0872f9cd708ed5178769e1737a9e76e7865f05ab1'
CAPTURE=ROOT/'artifacts/achilles/builds/20261129-051922-939092'
QUALIFICATION=ROOT/'artifacts/achilles/identity-20261128/root-public46-review-v1/qualification.json'
QUALIFICATION_SHA='c919804822442f4f0ad680de7c668d7994db441f7bb07381e38161e247a3a172'
ROM_SHA='59c860afc632a3dfbdeecc8f9315536b1ad48785d1a2dc65cb23166bde5da990'
SYMBOLS_SHA='02c9a7baf64f7a38548413badb20e9ffcec5f9a4d81ffeaf92b449a59880916c'
PACKAGE=ROOT/'extra_characters/Achilles'
ROUTES={'GROUND_WALK_SLOW':0xB,'GROUND_WALK_MIDDLE':0xC,'GROUND_WALK_FAST':0xD,
        'GROUND_DASH':0xF,'GROUND_RUN':0x10,'GROUND_BRAKE':0x11,'GROUND_TURN':0x12}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def need(value,message):
    if not value:raise ValueError(message)
def inventory(folder):
    return{p.relative_to(folder).as_posix():sha(p)for p in sorted(folder.rglob('*'))if p.is_file()}


def verify_frozen(ready):
    for key,wanted in ready['helper_sha256'].items():
        need(sha(ROOT/key)==wanted and sha(ROOT/ready['helper_archives'][key])==wanted,'Current/archive helper changed: '+key)
    for key,wanted in ready['actual_input_RAW_sha256'].items():need(sha(ROOT/key)==wanted,'Frozen actual input changed: '+key)


def actual_context():
    author,export,audit=C.require_audit(EXPORT,EXPORT_SHA,AUDIT,AUDIT_SHA)
    for path,wanted in((AUDIT_ROOT,AUDIT_ROOT_SHA),(VISUAL,VISUAL_SHA),(ENCODING,ENCODING_SHA),
                       (INTEGRITY,INTEGRITY_SHA),(QUALIFICATION,QUALIFICATION_SHA)):
        need(sha(path)==wanted,'Literal actual source/visual/own46 proof changed: '+str(path))
    root,visual,encoding=read(AUDIT_ROOT),read(VISUAL),read(ENCODING)
    need(root['schema']=='achilles-root-fresh-complete1319-two-word-source-packed-review-v3'and
         root['actual_strict_sha256']==AUDIT_SHA and root['actual_derived_export_sha256']==EXPORT_SHA and
         (root['fresh1319_complete_rows'],root['joins'],root['evaluated_vertices'],root['owned_hurtboxes'])==(1319,14,6695,11)and
         root['original_predicates_unchanged']and root['prior_partial_API_V2_rows_not_used'],
         'Actual fresh full1319 source/packed scope required')
    need(visual['schema']=='achilles-root-complete-ground-two-word-source55-visual-review-v3'and
         visual['actual_encoding_sha256']==ENCODING_SHA and visual['actual_independent_pixels_timeline_integrity_sha256']==INTEGRITY_SHA and
         visual['actual_full1319_sha256']==AUDIT_SHA and visual['actual_full1319_root_sha256']==AUDIT_ROOT_SHA and
         (visual['RAW_frames'],visual['actual_decoded_frames'],visual['GIFs'],visual['boards'])==(1340,1324,28,96)and
         visual['all96_boards_personally_reviewed_in12_atlases']and visual['every_decoded_pixel_and_duration_matches_quantized_RAW_timeline']and
         visual['accepted_for_unbound_native_ground_resource_preparation_only']and
         visual['source55_old54_actions_packets_current86_unchanged']and
         visual['actual_native_full1319_installed_File_functional_or_GPU_positive']is None and
         encoding['pass_all']and encoding['derived_export_sha256']==EXPORT_SHA and encoding['audit_sha256']==AUDIT_SHA,
         'Actual complete source/packed review permits only unbound native resource preparation')
    qualified,build=read(QUALIFICATION),read(CAPTURE/'build.json')
    need(qualified['offline_qualification_passed']and qualified['actual_public_parent_exit']==0 and
         (qualified['unique_checks'],qualified['resources'],qualified['owned_payloads'])==(46,45,43)and
         qualified['complete86_source_and_first_and_direct_repeat_and_captured_and_fresh_repeat_RAW_exact'],
         'Own46 qualification means46 checks/45 resources/43 payloads, not46 clips')
    rom_path,symbol_path=Path(build['rom']),Path(build['symbols'])
    need(sha(rom_path)==ROM_SHA==qualified['rom_sha256']and sha(symbol_path)==SYMBOLS_SHA==qualified['symbols_sha256'],
         'Actual own current86 immutable ROM/symbols required')
    before=inventory(PACKAGE)
    need(len(before)==86 and before==export['canonical86_RAW']==build['source86_RAW']==inventory(CAPTURE/'source-inputs'),
         'Full current/captured86 must remain exact')
    manifest=read(PACKAGE/'source-manifest.json');profile=read(PACKAGE/'profile.json')
    need(len(manifest['animations'])==43 and len(profile['joints'])==26 and
         [j['engine_id']for j in profile['joints'][:25]]==list(range(4,29))and
         profile['joints'][25]['name']=='item_heavy'and profile['joints'][25]['engine_id']==29 and
         profile['engine']['custom_action_flags']==1 and profile['engine']['topn_owned_by_gameplay'],
         'Actual25 body plus unused compatibility26 is required; no synthetic32 assumption')
    rom=KitRom(rom_path);labels=symbols(symbol_path);actor=labels['Character.ACHILLES_character_struct'];own=rom.fighter_id(actor)
    need(hex(own).lower()==build['fighter_id'].lower()==qualified['fighter_id'].lower(),'Actual dynamic own fighter ID changed')
    table=SSBtbl.fromROM(N64(rom.data));params=rom.word(actor+0x64)
    definitions=re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CAPTURE/'File.asm').read_text())
    ids={name:int(value,16)for name,value in definitions}
    need(len(definitions)==len(ids)==45 and rom.word(actor)==ids['ACHILLES_MAIN']and rom.word(actor+0xC)==ids['ACHILLES_CHARACTER'],
         'Own captured complete45 definitions/Main/model selectors required')
    main_entry,body_entry=table[ids['ACHILLES_MAIN']],table[ids['ACHILLES_CHARACTER']]
    main,body=bytes(main_entry.extract('data')),bytes(body_entry.extract('data'))
    processing=compare_processed(PACKAGE,main,body,[v[0]for v in struct.iter_unpack('>H',main_entry.idx)],
        [v[0]for v in struct.iter_unpack('>H',body_entry.idx)],ids)
    offset=profile['descriptor']['high_offset'];attr=profile['engine']['attribute_offset']
    attributes=main[attr:attr+profile['engine']['attribute_size']]
    descriptor=body[offset:offset+27*44]
    need(len(descriptor)==27*44 and body==(EXPORT/'character.bin').read_bytes(),'Actual own model/descriptor bytes changed')
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    resources={};motions=C.D.MOTIONS
    for slot,action in ROUTES.items():
        row=motions[slot];path=EXPORT/'animations'/(slot+'.bin');binary=path.read_bytes();tracks=decode_tracks(binary,26)
        independent=FT.load(fighter,binary,0,1);array,unused=FT.pointer_array(binary,0)
        need(len(binary)<0x10000 and len(array)==26 and all(v is not None for v in array)and
             FT.joint_order(fighter,1)==list(range(4,29))and
             independent['note']=='26 entries, the flags 00000001 give 25 joints'and
             (independent['frames'],independent['loop'],independent['entries'])==(row['duration']+1,row['loop'],26)and
             set(tracks)==set(range(26))and
             all((track.duration,track.loop)==(row['duration'],row['loop'])for track in tracks.values()),
             'Actual ordinary1/26-pointer/full25-body packet contract differs: '+slot)
        integer_error=0.
        for tick in range(row['duration']+1):
            for joint in range(25):
                # Independent reader uses game IDs as its names (e.g. J4), as
                # supplied by its own joint_name implementation.
                from shieldpose import joint_name
                expected=unpack_pose(tracks[joint].sample(tick));values=independent['values'][joint_name(joint+4)]
                integer_error=max(integer_error,max(abs(values[k][tick]-v)for k,v in zip(('rx','ry','rz','tx','ty','tz','sx','sy','sz'),expected)))
        need(integer_error<=1e-9,'Independent existing reader disagrees with actual source packet')
        words=[rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=words[0]>>22
        original=[rom.word(params+index*12+i*4)for i in range(3)]
        need(index!=0x3FE and original[0]!=0 and original[2]==0,'Retain genuine existing ground row/resource/ordinary0 reference')
        resources[slot]=dict(binary=binary,tracks=tracks,action=action,index=index,flags=1,duration=row['duration'],loop=row['loop'],
            proof=dict(source_action=export['active50'][slot]['action'],sha256=sha(path),bytes=len(binary),
                proposed_ordinary_flags=1,pointer_count=26,body_game_order=list(range(4,29)),unused_compatibility_slot=25,
                independent_integer_error=integer_error,original_action_words=words,original_parameter_words=original,
                original_File=original[0],original_callbacks=words[1:],original_flags=original[2],
                inherited_events_not_adopted=original[1],new_File_or_binding_adopted=False))
    need(resources['GROUND_RUN']['proof']['sha256']=='9e5d466b75fbe0a5ab13c4beb4917b3e6bb127c80eea229c6f35670a38f07068',
         'Both measured Run word choices must be the actual reviewed packet')
    return SimpleNamespace(rom=rom,labels=labels,own=own,profile=profile,descriptor=descriptor,attributes=attributes,
        resources=resources,canonical86=before,processing=processing,
        proof=dict(capture=str(CAPTURE),qualification_sha256=QUALIFICATION_SHA,rom_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
            fighter_id=own,source55_sha256=export['source55_sha256'],derived_export_sha256=EXPORT_SHA,
            actual_source_packed1319_sha256=AUDIT_SHA,actual_full_visual_root_sha256=VISUAL_SHA,
            actual_default_Size=struct.unpack_from('>f',attributes)[0],resources=45,owned_payloads=43,qualification_checks=46,
            visual_cadence_limitation=visual['visual_findings'][-1],original_setup_words=profile['engine']['setup_words'],
            original_animation_lock_words=profile['engine']['animation_lock_words'],
            resource_fixture_does_not_execute_actual_constructor_locks_or_FTParts_cache=True))
