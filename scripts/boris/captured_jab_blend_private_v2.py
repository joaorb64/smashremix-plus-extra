"""V2 typed source131 readback; never calls the historical129 initializer.

Only the neutral native binding reader is inherited. Current source/ROM and
private code/data identities are established here from the actual build.
"""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.captured_jab_subject_v2 import (CapturedBoris129,ACTIONS,SOURCE,PROFILE,
    safe,sha,load,inventory,need,ManRom,asm_value,N64,SSBtbl,symbols)
from scripts.humanoid.animation import decode_tracks
from scripts.boris.stage_jab_blend_private_v1 import encode


PRIOR_MICRO48_SHA='e30febced7bfe318080211e84d651373a253ff7cdceee817c899971199362ab3'
GUARDS_SHA='a31d6c7d19703e8ce11bad068bd8304c980fb798956a58a7cbbe177669fdc5ba' # Actual stage6 Micro52; stage5 remains historical synthetic evidence.
BUILD_PROTECTIONS={'canonical129_unchanged','private131_unchanged','helper_and_input_readsets_unchanged',
    'appender_code_unchanged','private_generated_InputDelay_matches','shared_generated_outputs_untouched'}


class CapturedBoris131Private(CapturedBoris129):
    def __init__(self,capture,package,ready=None):
        need(type(GUARDS_SHA) is str and len(GUARDS_SHA)==64,'DISABLED: actual current-stage Micro52 pin required')
        self.capture,self.package=safe(capture),safe(package)
        self.authority=self.capture/'build.json';build=load(self.authority)
        need(build['schema']=='boris-private-runtime131-scoped-capture-v1'and build['passed']is True
             and set(build['protections'])==BUILD_PROTECTIONS
             and all(v is True for v in build['protections'].values()),'Actual protected scoped131 build required')
        if ready is not None:
            need(sha(self.authority)==ready['build_sha256'],'Actual current build receipt pin differs')
        need(sha(self.capture/'source-stage.json')==build['source_stage_sha256']
             and sha(self.capture/'guard-controls.json')==build['guard_controls_sha256']==GUARDS_SHA,
             'Exact build-linked source-stage and actual current Micro52 receipts required')
        guard=load(self.capture/'guard-controls.json')
        need(guard['passed'] is True and guard['cases_count']==52
             and guard['stage_sha256']==build['source_stage_sha256']
             and all(v is True for v in guard['protections'].values()),'Whole matching Micro52 prerequisite required')
        self.stage=load(self.capture/'source-stage.json');self.RAW=inventory(self.package)
        self.source=self.capture/'inputs';self.processed=self.capture/'processed'
        need(self.stage['passed']is True and self.RAW==self.stage['private131_RAW']==build['source_inputs_RAW']
             and len(self.RAW)==131 and inventory(self.source)==self.RAW,'Exact current private131 inputs required')
        self.baseline=safe(build['baseline_capture'])
        need(sha(self.baseline/'Boris-capture-authority.json')==build['baseline_capture_authority_sha256'],
             'Exact original capture authority changed')
        old=load(self.baseline/'Boris-capture-authority.json')
        need(old['source129_RAW']==self.stage['baseline129_RAW']==build['baseline129_RAW'],
             'Explicit authenticated predecessor129 differs')
        need(self.RAW['boris.blend']==SOURCE and self.RAW['profile.json']==PROFILE
             and all(self.RAW[n]==h for n,h in self.stage['baseline129_RAW'].items()
                     if n not in('main.asm','BorisMelee.asm')),
             'Historical scene/model/all82 clips/other127 source paths must remain exact')
        self.processed_RAW=inventory(self.processed)
        need(self.processed_RAW==build['processed_inputs_RAW'],'Actual processed package differs')
        self.rom_path=safe(self.capture/'Boris-private.z64');self.symbol_path=safe(self.capture/'symbols.log')
        need(sha(self.rom_path)==build['rom_sha256']and sha(self.symbol_path)==build['symbols_sha256']
             and sha(self.capture/'File.asm')==build['File_sha256'],'Current ROM/symbol/File identities differ')
        self.rom,self.labels=ManRom(self.rom_path),symbols(self.symbol_path)
        need(self.rom.data[:4]==bytes.fromhex('80371240')
             and self.rom.data[0x20:0x34].startswith(b'REMIX EXTRA')
             and build['sram_profile']=='legacy32-scoped-single-character','Explicit private scoped ROM role required')
        self.table_position=int.from_bytes(self.rom.data[0x41F08:0x41F0C],'big')
        self.table_count=asm_value(self.rom.data,0x527E8,0x527F8)
        need(self.table_position==asm_value(self.rom.data,0x527E4,0x527F4)
             and 0<self.table_count<65536
             and 0<self.table_position<len(self.rom.data)-(self.table_count+1)*12,
             'Actual File table data/code extent differs')
        self.table=SSBtbl.fromROM(N64(self.rom.data),pos=self.table_position,num=self.table_count)
        need(len(self.table)==self.table_count,'Decoded File domain differs from actual native extent')
        import re
        pairs=re.findall(r'constant\s+(BORIS_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
                         (self.capture/'File.asm').read_text())
        self.definitions={n.upper():int(v,16)for n,v in pairs}
        need(len(pairs)==len(self.definitions)==len(set(self.definitions.values())),
             'Actual private Boris File definitions alias or duplicate')
        self.profile,self.animations=load(self.source/'profile.json'),load(self.source/'animation_sources.json')
        need(len(self.animations)==82 and len(self.profile['joints'])==26,'Unchanged82/26 source domain required')
        self.tracks,self.resource_rows={},[]
        for slot in self.animations:
            fid=self.definitions['BORIS_ANIM_'+slot]
            need(0<=fid<self.table_count,'Absent actual own animation File: '+slot)
            entry=self.table[fid];raw=bytes(entry.extract('data'))
            need(raw==(self.source/'animations'/f'{slot}.bin').read_bytes()
                 ==(self.processed/'animations'/f'{slot}.bin').read_bytes()
                 and(entry.tbl,entry.res)==(0,None),'Actual full current source/processed/compiled motion differs: '+slot)
            self.tracks[slot]=tracks=decode_tracks(raw,26)
            need(set(tracks)==set(range(26)) and len({t.duration for t in tracks.values()})==1
                 and all(t.loop is self.animations[slot]['loop'] for t in tracks.values()),
                 'Actual initialized native16 clip domain differs: '+slot)
            self.resource_rows.append(dict(slot=slot,file=fid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.struct=self.labels['Character.BORIS_character_struct']
        count,rem=divmod(self.labels['Character.SEGMENT_SIZE_TABLE_END']-self.labels['Character.SEGMENT_SIZE_TABLE'],12)
        need(not rem and count==build['roster_count'],'Actual roster extent differs')
        ids=[i for i in range(count)if self.rom.word(0x80116E10+4*i)==self.struct]
        need(ids==[build['fighter_id']],'Actual Boris identity differs from source build')
        self.fighter_id=ids[0];self.static_rows=[]
        need((self.rom.word(self.struct),self.rom.word(self.struct+12))==
             (self.definitions['BORIS_MAIN'],self.definitions['BORIS_CHARACTER']),
             'Actual fighter struct Main/model File fields differ')
        import yaml
        cfg=yaml.safe_load((self.processed/'config.yaml').read_text())
        for role,name,key in(('BORIS_MAIN','main.bin','main'),('BORIS_CHARACTER','character.bin','character')):
            fid=self.definitions[role];need(0<=fid<self.table_count,'Absent actual own static File: '+role)
            entry=self.table[fid];raw=bytes(entry.extract('data'))
            need(sha(self.baseline/'processed-Boris'/name)==build['baseline_Main_model_RAW'][name],
                 'Actual native-qualified baseline static payload changed: '+name)
            heads=tuple(None if int(str(v),16)==0x3FFFC else int(str(v),16)for v in cfg['offsets'][key])
            need(raw==(self.processed/name).read_bytes()==(self.baseline/'processed-Boris'/name).read_bytes()
                 and(entry.tbl,entry.res)==heads,'Whole unchanged baseline/current Main/model or relocation differs: '+name)
            self.static_rows.append(dict(role=role,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.bindings={s:self.binding(s,a)for s,a in ACTIONS.items()}
        for slot,row in self.stage['typed_descriptor_controls']['targets'].items():
            at=self.labels['BorisJabBlendData.'+slot+'_TARGET'];end=self.labels['BorisJabBlendData.'+slot+'_TARGET_END']
            need(end-at==1100 and hashlib.sha256(self.rom.block(at,1100)).hexdigest()==row['descriptor_sha256'],
                 'Actual compiled contact descriptor differs: '+slot)
        record_begin,record_end=[self.labels[n]for n in('BorisJabBlend.records','BorisJabBlend.records_end')]
        need(record_end-record_begin==4288 and self.rom.block(record_begin,4288)==bytes(4288),
             'Compiled bounded snapshot storage differs')
        table=self.labels['Character.on_action_changed.table']
        need(self.rom.word(table+4*self.fighter_id)==self.labels['BorisMelee.on_action_changed_'],
             'Current Boris-owned late hook is not installed')
        start,end=[self.labels[n]for n in('BorisMelee.on_action_changed_','BorisMelee.jab2_main_')]
        jal=0x0C000000|((self.labels['BorisJabBlend.on_status_']>>2)&0x3FFFFFF)
        need(sum(self.rom.word(p)==jal for p in range(start,end,4))==1,'Exact one owned late-hook extension required')
        self.capture_RAW={n:sha(self.capture/n)for n in('build.json','source-stage.json','guard-controls.json',
            'File.asm','symbols.log','Boris-private.z64')}
        self.baseline_RAW={str(self.baseline/'Boris-capture-authority.json'):build['baseline_capture_authority_sha256']}
        self.baseline_RAW.update({str(self.baseline/'processed-Boris'/n):h for n,h in build['baseline_Main_model_RAW'].items()})


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('capture','package','output'):ap.add_argument('--'+n,type=Path,required=True)
    a=ap.parse_args();out=safe(a.output);cap=safe(a.capture);package=safe(a.package)
    need(not out.exists() and out==cap/'compiled-reader-v2.json' and not out.is_relative_to(package)
         and out.is_relative_to(ROOT/'artifacts/boris'),'Fresh exact static-reader artifact path required')
    view=CapturedBoris131Private(a.capture,a.package)
    report=dict(schema='boris-private131-compiled-static-readback-v2',passed=True,
        build_sha256=sha(view.authority),ROM_sha256=sha(view.rom_path),symbols_sha256=sha(view.symbol_path),
        fighter_id=view.fighter_id,source131_RAW=view.RAW,processed_RAW=view.processed_RAW,
        all82_compiled_motion_rows=view.resource_rows,whole_Main_model_exact=view.static_rows,
        native_motion_bindings={s:{k:v for k,v in r.items()if k!='binary'}for s,r in view.bindings.items()},
        source_or_native_actor_attack_visual_public_accepted=False,helper_sha256=sha(__file__))
    need(inventory(view.package)==view.RAW and inventory(view.source)==view.RAW
         and inventory(view.processed)==view.processed_RAW
         and all(sha(view.capture/n)==h for n,h in view.capture_RAW.items())
         and all(sha(n)==h for n,h in view.baseline_RAW.items()),
         'Static read-only input changed before report write')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb')as f:f.write(encode(report))
    print(sha(out))


if __name__=='__main__':main()
