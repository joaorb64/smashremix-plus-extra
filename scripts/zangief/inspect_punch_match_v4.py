"""Read-only qualified43/six-punch native integration operands.

No MIPS, Blender, source export/stage/package or selector edit. This reconciles
current native callback/flag/input/PauseScript bytes before a later matched51
candidate. Full316 RAW/movie review and new playback/contact proofs stay gated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from tests.blitz_mips import CompiledRom,symbols
from scripts.blitz_humanoid.profile import chain
from scripts.zangief import ground_kit_contract as G
from scripts.zangief.punch_data import PUNCHES,PASSED_DISPATCH_SHA256,validate_dispatch

SOURCE='da2a412e1c486095fe2e90697f70aa50626256820e960fdbf7b7b71ab067f802'
AUTHOR='ed6d5fc7f923b4c6e4c73eaba94f8dcb928e75b2d8ca8754ac73f185bd87bfaa'
AUDIT='9418bdd01ff561eca4fa2a1aec146ee033a0b24598e2d914ea267436a5caf86c'
GROUND_REVIEW='1cc323d8e73412a9b92a55edcd2e9e7c5a61326bea354dc6df301546e58b3458'
REFERENCE='2d20be51da05604bdb1d483c9bb206174b4b5d544e3e8f874e7fc31c57377d3f'
ADDITIONS={'jab_data.asm','jab-source.json',*('animations/'+s+'.bin'for s in PUNCHES)}
OVERLAYS={'zangief.blend','animation_sources.json','main.asm','export-manifest.json'}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def script(blob,start,internal):
    pc,clock,returns=start,0,[];records=[];after_pause=False
    for _ in range(256):
        if not 0<=pc<=len(blob)-4:raise ValueError('Actual native script left immutable motion resource')
        word=struct.unpack_from('>I',blob,pc)[0];op=word>>26;row=dict(offset=pc,tick=clock,opcode=op,word=word)
        if op in(3,4):row['words']=list(struct.unpack_from('>5I',blob,pc));pc+=20
        elif op in(34,36):
            if pc+4 not in internal:raise ValueError('Actual branch operand must be an original internal relocation')
            target=(struct.unpack_from('>I',blob,pc+4)[0]&65535)*4;row['target']=target
            if op==34:returns.append(pc+8)
            elif after_pause:
                records.append(row);return dict(records=records,actual_PauseScript_then_Goto=True,pause_resumes_at=row['offset'],actual_loop_target=target)
            elif target<=pc:raise ValueError('Unexpected native backward goto before PauseScript')
            pc=target
        elif op==35:
            if not returns:raise ValueError('Actual script return without bounded caller')
            pc=returns.pop()
        elif op==0:records.append(row);return dict(records=records,actual_PauseScript_then_Goto=False)
        elif op in(1,2):clock=clock+(word&0x3FFFFFF)if op==1 else word&0x3FFFFFF;pc+=4
        elif op==37:after_pause=True;pc+=4
        elif op in(5,6,8,9,10,11,*range(14,31),40,41,42,43,44,45,47,48,49,50,51):pc+=4
        else:raise ValueError('Unspecified actual native event opcode: '+str(row))
        records.append(row)
    raise ValueError('Native script traversal exceeded explicit256-instruction bound')


def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--dispatch',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);result=dict(pass_all=False,CPU_executed=False,source_saved=False,exported_or_staged=False,source_or_native_punches_accepted=False)
    def save():(out/'punch-matched-native-contract.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        positive=a.study/'root-full-punch-visual-review-v1.json';negative=a.study.parent/'source-v1/root-full-punch-visual-review-v1.json'
        if sha(positive)!='e1e8b05317bb52a4222d4d0069018ee126e588b1ad892285507e11a0ef8c34b8'or not read(positive)['accepted_for_native_punch_kit']or sha(negative)!='92d77456daa242adf941d06034d587e71189acb35610930314908c0bc4155c19'or read(negative)['accepted_for_native_punch_kit']:raise ValueError('Actual new V4 positive full review and preserved V1 rejection required')
        package=ROOT/'extra_characters/Zangief';ground,_=G.guard(package);before=G.inventory(package);author=read(a.study/'authoring.json');audit=read(a.audit);reference=read(a.reference);dispatch=read(a.dispatch);build=read(a.capture/'build.json');review=read(a.capture/'root-fresh26-offline-review-v1.json')
        if sha(a.study/'authoring.json')!=AUTHOR or sha(author['candidate'])!=SOURCE or not author['pass_all']or(author['actual_old_Action_count'],author['actual_new_Action_count'])!=(17,23)or author['canonical43_RAW']!=before or sha(a.audit)!=AUDIT or not audit['pass_all']or audit['source_sha256']!=SOURCE or audit['authoring_sha256']!=AUTHOR or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(522,5742,204):raise ValueError('Actual unchanged43/source23/strict522 operands required')
        if sha(a.capture/'root-fresh26-offline-review-v1.json')!=GROUND_REVIEW or not review['pass_offline_scoped_build']or review['actual_unique_cases']!=26 or before!=build['matched43_RAW']or before!=G.inventory(a.capture/'source-inputs')or sha(a.reference)!=REFERENCE or sha(a.dispatch)!=PASSED_DISPATCH_SHA256:raise ValueError('Actual current/captured qualified43/retained native dispatch34df required')
        validate_dispatch(reference,dispatch)
        if(sha(build['rom']),sha(build['symbols']))!=(review['rom_sha256'],review['symbols_sha256']):raise ValueError('Immutable fresh43 ROM/symbols changed')
        rom=CompiledRom(build['rom']);labels=symbols(build['symbols']);character=labels['Character.ZANGIEF_character_struct'];own=rom.fighter_id(character);table=SSBtbl.fromROM(N64(rom.data));motion_file=rom.word(character+4);entry=table[motion_file];motion=bytes(entry.extract('data'));internal=set(chain(motion,entry.tbl));rows=[]
        for slot,timing in PUNCHES.items():
            action=timing['native_action'];old=next(r for r in reference['actual_native_rows']if r['slot']==slot);address=0x80128DD8+action*20 if action<0xDC else labels['Character.ZANGIEF_action_array']+(action-0xDC)*20;words=struct.unpack('>5I',rom.block(address,20));index=words[0]>>22;file,event,flags=struct.unpack('>3I',rom.block(rom.word(character+0x64)+index*12,12));binary=bytes(table[file].extract('data'))
            if list(words[1:])!=[int(v,16)for v in old['callbacks']]or flags!=old['flags']or event!=old['events_pointer']or hashlib.sha256(binary).hexdigest()!=old['native_clip_sha256']:raise ValueError('Fresh43 native jab/rapid route differs from actual passed discovery: '+slot)
            actual=script(motion,event,internal);hits=[r for r in actual['records']if r['opcode']in(3,4)];controls=[r for r in actual['records']if r['opcode']not in(0,1,2,3,4,34,35,36,37)]
            if slot=='RAPID_LOOP'and not actual['actual_PauseScript_then_Goto']:raise ValueError('Inspect actual native rapid event continuation before integration')
            expected_new=author['new_animation_reports'][slot]['sha256']
            if sha(a.study/'animations'/(slot+'.bin'))!=expected_new:raise ValueError('Actual source23/new6 audited BINs changed')
            rows.append(dict(slot=slot,action=action,native_row=hex(address),native_row_words=list(words),staling_id=(words[0]>>16)&63,parameter_index=index,original_File=file,original_flags=flags,proposed_owned_full_body_flags=1,original_native_callbacks=list(words[1:]),source_duration=timing['duration'],source_loop=timing['loop'],new_source_BIN_sha256=expected_new,original_event_offset=event,native_script=actual,original_hitbox_templates=hits,all_nonphysical_control_words=controls))
        selectors={}
        for name,old in reference['actual_own_tables'].items():
            cell=labels['Character.'+name+'.table']+own*4;value=rom.word(cell)
            if value!=int(old['actual_value'],16)or rom.block(value,48).hex()!=old['target_first48_hex']:raise ValueError('Actual native input/rapid selector behavior changed: '+name)
            selectors[name]=dict(cell=hex(cell),value=hex(value),first48_hex=rom.block(value,48).hex())
        for slot,row in author['preserved17_native'].items():
            if sha(package/'animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Preserved17 source/native ground/SPD/lariat clip changed')
        future=sorted(set(before)|ADDITIONS)
        if len(future)!=51 or len(ADDITIONS)!=8 or len(set(before)-OVERLAYS)!=39:raise ValueError('Deliberate complete51 matched inventory differs')
        result.update(pass_all=True,helper_sha256=sha(__file__),accepted_V4_full_review_sha256=sha(positive),preserved_V1_negative_review_sha256=sha(negative),source23_sha256=SOURCE,authoring_sha256=AUTHOR,strict522_sha256=AUDIT,retained_dispatch_sha256=PASSED_DISPATCH_SHA256,qualified43_review_sha256=GROUND_REVIEW,predecessor_ground_source_RAW_sha256=G.SOURCE_PROOF_SHA256,all43_RAW=before,all51_paths=future,additions=sorted(ADDITIONS),overlays=sorted(OVERLAYS),protected39_paths=sorted(set(before)-OVERLAYS),native_resources_if_integrated=25,source_Actions=23,native_clips=23,native_rows=rows,actual_unchanged_selectors=selectors,
            source_assets_and_old17_native_exact=True,no_new_runtime_ASM_or_own_hook_currently_required=True,all_native_callbacks_shared_rows_staling_inputs_timers_and_recovery_preserved=True,
            required_before_export_stage=['Actual completed316 RAW/12 movie/full RAW+decoded coordinator visual review for same source23 and strict522','Actual source23/model/Main/old17/new6 native export with complete51 proof','Actual full body/event/constructor/input/rapid PauseScript continuation/contact bookkeeping evidence; no inherited supplied-ready discovery promotion'],
            bounded_native_proof_plan=['Fresh43 actual constructors/selectors/callbacks with supplied actual new source body/event resources, ordinary flags1 and genuine first playback','Every135 integer source/native body pose and repeated/reversed playback; planned joins at actual native ready9/11/16 and guard checkpoints','Real native event parser: physical hand joints10/16, NONE/group0, original3/3/4/rapid1 damage and preserved other native hit fields; Size/facing/sweep/contact/reset/dedup checks','Real native tap/release/held/wrong-mask and ready flag streams, timers/buffer reset, native rapid start6/loop40/end9, at least two complete PauseScript-resumed loops and exit/Idle recovery','Later fresh compiled51 File25 resources/actual bindings/oldground19+SPD/lariat13 callbacks and boot; heap/GPU/gameplay separate'],
            boundaries=['Read-only native data/route reconciliation only; retained6/144/64 dispatch remains supplied-ready/body-service discovery, not new source/native playback acceptance','No source export/stage/install or new physical command adoption; unknown native playback behavior remains a real gate','A new own hook would be considered only for an actual proved incompatibility, not to replace working original input/main/physics callbacks'])
        if G.inventory(package)!=before:raise ValueError('Read-only integration inspection changed canonical43')
        save();print(json.dumps(dict(pass_all=True,original43_unchanged=True,proposed_complete_files=51,new_native_or_movie_acceptance=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
