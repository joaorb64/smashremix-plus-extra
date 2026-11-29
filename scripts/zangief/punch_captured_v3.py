"""Complete actual captured51/25-File reader; never an old-package projection.

New punch constructors/player use only actual captured ROM events/Files. The
old ground behavior can share the actual context, with all25 resource rows
visible. Existing DObj/resource/cache/availability service boundaries remain.
"""
import copy
import json
from pathlib import Path
import re
import struct
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
from tests.blitz_mips import symbols
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.profile import chain
from scripts.zangief import punch_contract_v2 as C
from scripts.zangief import ground_kit_native_checks as G
from scripts.zangief.probe_punch_playback_v2 import Playback
from scripts.zangief.probe_punch_playback_v2 import KitMips,O,FP,TOP,ATTR,map_contact_reset_arrays,actor_size,word_float,load_actual_body,body_pose
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.punch_status_lifecycle_v2 import before_resource_load,require_record
from scripts.zangief.punch_battle_stale_v2 import BATTLE,initialize as initialize_stale_environment
from scripts.rodman.kit_native_fixture import KitRom


class CapturedPunch(Playback):
    binding=staticmethod(G.CapturedGroundKit.binding)

    def __init__(self,capture,baseline):
        self.capture,self.baseline=Path(capture).resolve(),Path(baseline).resolve();self.build=C.read(self.capture/'build.json');self.old_build=C.read(self.baseline/'build.json');self.package=self.capture/'source-inputs';self.processed=self.capture/'package';proof,raw=C.guard(self.package)
        if raw!=self.build['source51_RAW']or len(raw)!=51 or C.inventory(self.baseline/'source-inputs')!=proof['predecessor43_RAW']:raise ValueError('Actual complete51 source and immutable complete43 baseline required; no capture9 projection')
        for folder,b in((self.capture,self.build),(self.baseline,self.old_build)):
            if(C.sha(b['rom']),C.sha(b['symbols']))!=(b['rom_sha256'],b['symbols_sha256']):raise ValueError('Immutable captured ROM/symbols changed')
        if C.sha(self.capture/'File.asm')!=self.build['file_definitions_sha256']or C.sha(self.package/'export-manifest.json')!=self.build['source_manifest_sha256']:raise ValueError('Actual captured full source/File metadata changed')
        self.proof=copy.deepcopy(proof);ground=json.loads(proof['ground_source_RAW']);self.proof['hand_spheres']=ground['hand_spheres'];self.manifest=C.manifest(self.package,proof);self.raw=raw;self.rom=KitRom(self.build['rom']);self.old_rom=KitRom(self.old_build['rom']);self.labels=symbols(self.build['symbols']);self.old_labels=symbols(self.old_build['symbols']);self.struct=self.labels['Character.ZANGIEF_character_struct'];self.old_struct=self.old_labels['Character.ZANGIEF_character_struct'];self.own_id=self.rom.fighter_id(self.struct)
        printed=re.findall(r'^ZANGIEF ID:\s*(0x[0-9A-Fa-f]+)',(self.capture/'output.log').read_text(),re.M)
        if len(printed)!=1 or int(printed[0],16)!=self.own_id or int(self.build['fighter_id'],16)!=self.own_id:raise ValueError('Unique actual printed/current native fighter ID required')
        self.table=SSBtbl.fromROM(N64(self.rom.data));self.old_table=SSBtbl.fromROM(N64(self.old_rom.data));self.profile=C.read(self.package/'profile.json');self.files={n:int(v,16)for n,v in re.findall(r'constant\s+(ZANGIEF_(?:MAIN|CHARACTER|ANIM_\w+))\((?:0x)?([0-9A-Fa-f]+)\)',(self.capture/'File.asm').read_text())};wanted={'ZANGIEF_MAIN','ZANGIEF_CHARACTER',*('ZANGIEF_ANIM_'+s for s in proof['animations'])}
        if set(self.files)!=wanted or len(set(self.files.values()))!=25:raise ValueError('All25 actual compiled Files must be explicit; no old19 inventory masking')
        self.resource_rows=[]
        for name,file in self.files.items():
            relative='main.bin'if name=='ZANGIEF_MAIN'else'character.bin'if name=='ZANGIEF_CHARACTER'else'animations/'+name[len('ZANGIEF_ANIM_'):]+'.bin';data=bytes(self.table[file].extract('data'))
            if data!=(self.processed/relative).read_bytes()or(relative.startswith('animations/')and data!=(self.package/relative).read_bytes()):raise ValueError('Actual File does not match full captured processed/source package: '+name)
            self.resource_rows.append(dict(name=name,actual_File=file,bytes=len(data),sha256=C.digest(data)))
        self.main=bytes(self.table[self.files['ZANGIEF_MAIN']].extract('data'));self.model=bytes(self.table[self.files['ZANGIEF_CHARACTER']].extract('data'));oldmain=bytes(self.old_table[self.old_rom.word(self.old_struct)].extract('data'));oldmodel=bytes(self.old_table[self.old_rom.word(self.old_struct+12)].extract('data'))
        if self.main!=oldmain or self.model!=oldmodel:raise ValueError('Actual processed original Main/model/HUD preservation differs from complete43 baseline')
        for kind,data in(('main',self.main),('character',self.model)):
            tokens=[line.split()[0]for line in(self.processed/(kind+'_reqlist.txt')).read_text().splitlines()if line.strip()and line.strip()!='END OF REQ LIST'];ids=[self.files['ZANGIEF_CHARACTER']if t=='${CHARACTER}'else int(t,16)for t in tokens];entry=self.table[self.files['ZANGIEF_'+kind.upper()]]
            if[v[0]for v in struct.iter_unpack('>H',entry.idx)]!=ids or len(ids)!=len(chain(data,self.profile['donor'][kind]['resource_head'])):raise ValueError('Complete actual dependency-list order/chain differs')
        if(self.rom.word(self.struct),self.rom.word(self.struct+12))!=(self.files['ZANGIEF_MAIN'],self.files['ZANGIEF_CHARACTER']):raise ValueError('Actual character selects wrong complete Main/model pair')
        self.motion=bytes(self.table[self.rom.word(self.struct+4)].extract('data'))
        if self.motion!=bytes(self.old_table[self.old_rom.word(self.old_struct+4)].extract('data')):raise ValueError('Original inherited motion/event resource changed')
        offset=self.profile['engine']['attribute_offset'];self.attributes=self.main[offset:offset+self.profile['engine']['attribute_size']];self.size=struct.unpack_from('>f',self.attributes)[0];self.descriptor=self.model[self.profile['descriptor']['high_offset']:];self.rows={}
        all_actions={**G.NEW_ACTIONS,**{r['native_action']:s for s,r in PUNCHES.items()}}
        for action,slot in all_actions.items():
            row=self.binding(self.rom,self.struct,self.table,action,self.labels);row.update(slot=slot,row_address=(0x80128DD8+action*20 if action<0xDC else self.labels['Character.ZANGIEF_action_array']+(action-0xDC)*20),events=0 if row['event']==0x80000000 else row['event']);self.rows[action]=row
            if(row['file'],row['flags'])!=(self.files['ZANGIEF_ANIM_'+slot],1):raise ValueError('Actual owned old/new animation File/flags binding differs')
            old=self.binding(self.old_rom,self.old_struct,self.old_table,action,self.old_labels)
            if row['callbacks']!=old['callbacks']or row['row_words']!=old['row_words']:raise ValueError('Original shared callback/staling row changed')
            if slot in PUNCHES and row['event']!=self.labels['ZangiefPunchData.'+slot.lower()]:raise ValueError('Actual new events must use captured resident symbols, no private ASM overlay')
        self.idle=self.binding(self.rom,self.struct,self.table,0xA,self.labels);self.idle.update(slot='IDLE',row_address=0x80128DD8+0xA*20,events=0 if self.idle['event']==0x80000000 else self.idle['event']);self.rows[0xA]=self.idle;self.old_rows={a:self.binding(self.old_rom,self.old_struct,self.old_table,a,self.old_labels)for a in(*G.NEW_ACTIONS,0xA,0xC6,0xC8)}
        array=self.labels['Character.ZANGIEF_action_array'];hold=[0xDC+i for i in range(64)if self.rom.word(array+i*20+4)==self.labels['ZangiefSPD.hold_main_']]
        if len(hold)!=1:raise ValueError('Actual owned SPD hold must remain unique')
        old_actions={0xA:'IDLE',0xE4:'SPD_START',0xE5:'SPD_AIR_WHIFF',hold[0]:'SPD_HOLD',hold[0]+1:'SPD_RECOVERY',0xEB:'LARIAT_GROUND',0xEE:'LARIAT_AIR',0x3A:'FALL_SPECIAL',0x3B:'LANDING_SPECIAL'};self.old_owned={a:dict(self.binding(self.rom,self.struct,self.table,a,self.labels),slot=s)for a,s in old_actions.items()};self.tracks={s:decode_tracks((self.package/'animations'/(s+'.bin')).read_bytes(),26)for s in proof['animations']};self.parameter_array=self.rom.word(self.struct+0x64);self.hook=self.labels['Character.on_action_changed.table']+self.own_id*4
        if self.rom.word(self.hook)!=0:raise ValueError('Original own hook is not unused; do not install a replacement')
        operands=json.loads(proof['operands_RAW']);self.actual_selector_rows={}
        for name,old in operands['actual_unchanged_selectors'].items():
            cell=self.labels['Character.'+name+'.table']+self.own_id*4;value=self.rom.word(cell)
            if value!=int(old['value'],16)or self.rom.block(value,48).hex()!=old['first48_hex']:raise ValueError('Actual original jab/rapid selector/input/timer code changed: '+name)
            self.actual_selector_rows[name]=dict(cell=hex(cell),value=hex(value),first48_hex=self.rom.block(value,48).hex())
        if len(self.actual_selector_rows)!=8:raise ValueError('All8 native jab/rapid selector cells required')
        for pc,word in{0x800EA5BC:0x3C048013,0x800EA5C0:0x24840D94,0x800EA74C:0x3C048013,0x800EA750:0x24840D96,0x800EA7D4:0x8F1850E8,0x800EA7D8:0x24010005}.items():
            if self.rom.word(pc)!=word:raise ValueError('Actual bounded motion/stat/non1P native globals ABI changed')
        self.fighter=MF.load(self.processed/'main.bin',self.processed/'character.bin',main_int_head=self.profile['donor']['main']['table_head'],main_ext_head=self.profile['donor']['main']['resource_head'],char_int_head=self.profile['donor']['character']['table_head']);h=self.fighter.details['hi'];g,_=MF.decode_model(self.fighter,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']]);clouds={}
        for t in g.tris:
            for c in t.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
        if len(g.tris)!=4093:raise ValueError('Selected actual acquired4093-face body changed')
        self.clouds={j:np.asarray(sorted(q),float)for j,q in clouds.items()}


    def fixture(self,action,facing):
        c=KitMips(self.rom);self.last_cpu=c;self.last_fixture_cpu=c;self.last_fixture_subject=dict(action=action,facing=facing);c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C);map_contact_reset_arrays(self,c);actor_size(self,c,1.)
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7));c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10));c.status_requests=[];c.status_lifecycle=[];c.audio=[];c.current=self.rows[action];c.facing=facing
        for off,n in((0x54,4),(0xD0,4),(0xE4,8)):c.map(BATTLE+off,bytes(n))
        initialize_stale_environment(self,c)
        c.traps[0x800EB648]=lambda state:None # supplied DObj/GPU transform cache
        for entry in(0x80149E24,0x80146064):c.traps[entry]=lambda state:state.r.__setitem__(2,0) # independent catch/item availability
        def audio(state):
            caller=state.r[31]-8;value=state.r[4]
            if self.rom.word(caller)!=0x0C009A70 or not(0x800DF0F0<=caller<0x800E02A8 or 0x800E80F0<=caller<0x800E8138)or value not in(41,43,340):raise ValueError('Undeclared native original-voice/device submission')
            state.audio.append(dict(caller=hex(caller),original_resource=value));state.r[2]=0
        c.traps[0x800269C0]=audio
        def status(state):
            requested=state.r[5];row=self.rows.get(requested)
            if row is None or state.r[4]!=O or(word_float(state.r[6]),word_float(state.r[7]),state.read(state.r[29]+0x10))!=(0.,1.,0):raise ValueError('Unsupplied native constructor/status ABI')
            previous=state.read(FP+0x24);state.status_requests.append(dict(previous=previous,action=requested,source_clock_before=state.float_at(O+0x78),actual_ready_before=state.read(FP+0x180),actual_buffer_before=state.read(FP+0xB18),source_pose_before=body_pose(state)));before_resource_load(self,state,row,0);load_actual_body(self,state,row,row['events'],state.facing);self.callbacks(state,row,previous);state.current=row
            state.status_requests[-1]['actual_pending_status_lifecycle']=state.status_lifecycle[-1]
            require_record(state.status_requests[-1])
        if audio.__code__.co_freevars!=('self',)or status.__code__.co_freevars!=('self',):
            raise ValueError('Zangief callbacks must capture immutable context, never an outer actor')
        c.traps[0x800E6F24]=status;before_resource_load(self,c,c.current,0);load_actual_body(self,c,c.current,c.current['events'],facing);self.callbacks(c,c.current,0xA);data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.parameter_array);c.write(FP+0x9C4,data);return c



def init_ground51(instance,capture,baseline):
    actual=CapturedPunch(capture,baseline);instance.__dict__.update(actual.__dict__)
