"""Actual captured69/File19 reader; no projected63 or prospective payload.

The inherited old12 reader operations still inspect the actual new ROM/model.
Every19 resource is retained and checked, alongside six real new parameter rows.
"""
import json
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]

from SSB import N64,SSBtbl
from tests.blitz_mips import symbols
from scripts.blitz.boot_check import audit as boot_audit
from scripts.rodman import tilt_contract as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.tilt_native_player import TiltRom,NEW_ACTIONS
from scripts.rodman.kit_compiled_resources import CapturedKit,OWN_ACTIONS,OLD_ACTIONS


def event_bytes(slot,proof):
    """Independent packed form of the unchanged primary Moveset macros."""
    row=TILTS[slot];on,off=row['markers']['HIT_ON'],row['markers']['HIT_OFF']
    words=[0x18000000]+([0xBC000002]if slot.startswith('FTILT')else[])+[0x04000000|on]
    data=bytearray(struct.pack('>'+str(len(words))+'I',*words))
    for box in proof['new_hand_contacts'][slot]:
        joint,index=box['joint'],box['index'];x,y,z=box['center']
        half=(0x0C00+(index<<7)+(joint>>3),(joint<<13)+(box['damage']<<5)+0x10,
              box['radius']<<1,x,y,z,(box['angle']<<6)+(box['scaling']>>4),
              (box['scaling']<<12)+3,0x20,box['base']<<7)
        data.extend(struct.pack('>10H',*(v&65535 for v in half)))
    data.extend(struct.pack('>4I',0x04000000|(off-on),0x18000000,0x04000000|(row['duration']-off),0))
    return bytes(data)


class CapturedTilts(CapturedKit):
    """Full69 context satisfying old player ABI without invoking old guards."""
    def __init__(self,capture):
        self.capture=Path(capture).resolve();self.build=C.read(self.capture/'build.json')
        self.rom_path,self.symbol_path=Path(self.build['rom']),Path(self.build['symbols'])
        self.package,self.processed=self.capture/'source-inputs',self.capture/'package'
        if not self.package.is_dir()or not self.processed.is_dir():raise ValueError('Actual full69 source snapshot and processed package required')
        for path,key in((self.rom_path,'rom_sha256'),(self.symbol_path,'symbols_sha256'),(self.capture/'File.asm','file_definitions_sha256'),(self.package/'source-manifest.json','source_manifest_sha256')):
            if C.sha(path)!=self.build[key]:raise ValueError('Actual captured immutable input changed: '+str(path))
        self.tilt_records,raw=C.guard(self.package)
        if raw!=self.build['source69_RAW']:raise ValueError('Actual captured69 differs from start-frozen complete inputs')
        self.source_input_count=69
        self.visual_records=C.read(self.package/'visual-source.json');self.records=C.read(self.package/'kit-source.json')
        self.manifest=C.read(self.package/'source-manifest.json');self.profile=C.read(self.package/'profile.json')
        if self.manifest['blend_sha256']!=C.SOURCE or self.manifest['editable_source_Action_count']!=25 or len(self.manifest['animations'])!=16:
            raise ValueError('Actual captured source25/native16 manifest required')
        self.labels=symbols(self.symbol_path);self.rom=TiltRom(self.rom_path)
        self.struct=self.labels['Character.RODMAN_character_struct'];self.own_id=self.rom.fighter_id(self.struct)
        printed=re.findall(r'^RODMAN ID:\s*(0x[0-9A-Fa-f]+)',(self.capture/'output.log').read_text(),re.M)
        if len(printed)!=1 or int(printed[0],16)!=self.own_id or int(self.build['fighter_id'],16)!=self.own_id:
            raise ValueError('Actual captured printed/native Rodman ID disagree')
        baseline=Path(self.build['baseline63_capture']);qualified=C.read(baseline/'visual-qualification.json');old=C.read(baseline/'build.json')
        if (C.sha(baseline/'visual-qualification.json')!=C.QUALIFIED63
                or C.inventory(baseline/'source-inputs')!=self.tilt_records['predecessor63_RAW']
                or C.sha(old['rom'])!=old['rom_sha256']or C.sha(old['symbols'])!=old['symbols_sha256']):
            raise ValueError('Actual immutable qualified63 capture/history required; no ignored source fallback')
        self.baseline63=baseline;self.old_rom=TiltRom(Path(old['rom']));self.old_labels=symbols(Path(old['symbols']))
        self.table=SSBtbl.fromROM(N64(self.rom.data))
        self.files={n:int(v,16)for n,v in re.findall(r'constant\s+(RODMAN_(?:ANIM_\w+|MAIN|CHARACTER|FILE_BASKETBALL))\((?:0x)?([0-9A-Fa-f]+)\)',(self.capture/'File.asm').read_text())}
        wanted={'RODMAN_MAIN','RODMAN_CHARACTER','RODMAN_FILE_BASKETBALL',*('RODMAN_ANIM_'+s for s in self.manifest['animations'])}
        if set(self.files)!=wanted or len(wanted)!=19 or len(set(self.files.values()))!=19:
            raise ValueError('All actual19 File definitions must be present and unaliased')
        self.boot=boot_audit(self.rom_path,self.symbol_path);self.resident_limit=int(self.boot['boot_dma']['custom_heap'],16)
        self.resource_rows=[]
        for name,file in self.files.items():
            relative='main.bin'if name=='RODMAN_MAIN'else'character.bin'if name=='RODMAN_CHARACTER'else'basketball.bin'if name=='RODMAN_FILE_BASKETBALL'else'animations/'+name[len('RODMAN_ANIM_'):]+'.bin'
            data=bytes(self.table[file].extract('data'))
            if data!=(self.processed/relative).read_bytes():raise ValueError('Actual compiled File differs from processed package: '+name)
            if name!='RODMAN_MAIN'and data!=(self.package/relative).read_bytes():raise ValueError('Actual19 source payload differs: '+name)
            if name.startswith('RODMAN_ANIM_')and(self.table[file].tbl,self.table[file].res)!=(0,None):raise ValueError('Actual native clip relocation format differs')
            self.resource_rows.append(dict(name=name,file=file,bytes=len(data),sha256=C.digest(data)))
        self.main=self.independent_main();self.model=bytes(self.table[self.files['RODMAN_CHARACTER']].extract('data'))
        if self.rom.word(self.struct+0xC)!=self.files['RODMAN_CHARACTER']:raise ValueError('Actual captured own model struct selects a different File')
        # Keep all19 resources visible to old tests. The old12 bindings stay a
        # named subset, while new six state rows are exposed separately.
        self.binding_rows={a:self.binding(a,s)for a,s in{**OLD_ACTIONS,**OWN_ACTIONS}.items()}
        self.native_end_bindings={a:self.native_fall_binding(a)for a in(0x1A,0x1B)}
        self.tilt_rows={}
        for action,slot in NEW_ACTIONS.items():
            at=0x80128DD8+action*20;words=struct.unpack('>5I',self.rom.block(at,20));old_words=struct.unpack('>5I',self.old_rom.block(at,20))
            if words!=old_words or words[1:]!=(0x800D94C4,0,0x800D8CCC,0x800DDF44):
                raise ValueError('Actual new shared row/callback/staling changed from qualified63')
            index=words[0]>>22;file,event,flags=struct.unpack('>3I',self.rom.block(self.rom.word(self.struct+0x64)+index*12,12))
            binary=bytes(self.table[file].extract('data'));commands=event_bytes(slot,self.tilt_records)
            if (file!=self.files['RODMAN_ANIM_'+slot]or binary!=(self.package/'animations'/(slot+'.bin')).read_bytes()
                    or flags!=0 or event!=self.labels['RodmanTiltData.'+slot.lower()]
                    or not 0x80400000<=event<self.resident_limit or self.rom.block(event,len(commands))!=commands):
                raise ValueError('Actual new native File/ordinary0/resident source-hand event binding differs')
            self.tilt_rows[action]=dict(action=action,slot=slot,row_address=at,index=index,file=file,event=event,flags=flags,callbacks=words[1:],binary=binary)


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve each actual compiled19 audit')
    c=CapturedTilts(a.capture)
    if not c.boot['offline_boot_checks_passed']:raise ValueError('Actual boot checks required')
    rows=[{k:v for k,v in row.items()if k!='binary'}for row in(*c.binding_rows.values(),*c.tilt_rows.values())]
    result=dict(pass_all=True,schema='rodman-tilt69-actual19-capture-audit-v1',rom_sha256=c.build['rom_sha256'],symbols_sha256=c.build['symbols_sha256'],fighter_id=hex(c.own_id),
                resources=c.resource_rows,bindings=rows,actual_resource_count=19,actual_unique_native_clips=16,actual_parameter_bindings=18,
                all19_compiled_File_payloads_exact=True,all_processed_Main_bytes_independently_derived=True,actual_all69_inputs_RAW=C.inventory(c.package),
                boot=c.boot,source_sha256=C.SOURCE,source_Actions=25,helper_sha256=C.sha(__file__),live_gameplay_verified=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(C.encode(result))
    print(C.encode(dict(pass_all=True,resources=19,unique_native_clips=16,parameter_bindings=18)).decode())


if __name__=='__main__':main()
