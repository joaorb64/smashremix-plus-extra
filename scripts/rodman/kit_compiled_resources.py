"""Independent captured62 File/parameter/event reader, without prototype data.

Requires the real fresh build metadata, source-inputs, processed package and
File.asm. No current-package, private event/kernel or ignored study fallback.
This reader performs no native execution and never marks a build qualified.
"""
import hashlib,json,re,struct
from pathlib import Path
from SSB import N64,SSBtbl
from tests.blitz_mips import symbols
from scripts.rodman.kit_contract import guard
from scripts.rodman.kit_native_fixture import KitRom
from scripts.blitz_humanoid.profile import chain
from scripts.blitz.boot_check import audit as boot_audit

OWN_ACTIONS={0xBE:'JAB_1',0xBF:'JAB_2',0xDC:'JAB_3',0xE6:'BOXOUT_GROUND',0xE9:'BOXOUT_AIR'}
OLD_ACTIONS={0xA:'IDLE',0xE4:'PASS_GROUND',0xE5:'PASS_AIR',0xEB:'DUNK_GROUND',0xEE:'DUNK_AIR',0x3A:'FALL_SPECIAL',0x3B:'LANDING_SPECIAL'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes().decode('utf-8-sig'))


class CapturedKit:
    def __init__(self,capture):
        self.capture=Path(capture).resolve();self.build=read(self.capture/'build.json')
        self.rom_path=Path(self.build['rom']);self.symbol_path=Path(self.build['symbols']);self.package=self.capture/'source-inputs';self.processed=self.capture/'package'
        if not self.package.is_dir()or not self.processed.is_dir():raise ValueError('Actual captured source-inputs AND processed package are mandatory')
        for path,key in((self.rom_path,'rom_sha256'),(self.symbol_path,'symbols_sha256'),(self.capture/'File.asm','file_definitions_sha256'),(self.package/'source-manifest.json','source_manifest_sha256')):
            if sha(path)!=self.build[key]:raise ValueError('Captured kit immutable input changed: '+str(path))
        self.visual_records=None
        if (self.package/'visual-source.json').is_file():
            from scripts.rodman.visual_contract import guard as visual_guard,inventory
            self.visual_records,self.manifest=visual_guard(self.package);self.records=read(self.package/'kit-source.json')
            if self.build.get('source63_RAW')!=inventory(self.package):raise ValueError('Actual complete63 source capture differs from fresh build metadata')
        else:self.records,self.manifest=guard(self.package)
        self.source_input_count=63 if self.visual_records is not None else 62
        self.profile=read(self.package/'profile.json');self.labels=symbols(self.symbol_path);self.rom=KitRom(self.rom_path)
        self.struct=self.labels['Character.RODMAN_character_struct'];self.own_id=self.rom.fighter_id(self.struct)
        printed=re.findall(r'^RODMAN ID:\s*(0x[0-9A-Fa-f]+)',(self.capture/'output.log').read_text(encoding='utf-8',errors='strict'),re.M)
        if len(printed)!=1 or int(printed[0],16)!=self.own_id or int(self.build['fighter_id'],16)!=self.own_id:raise ValueError('Actual primary printed/captured/native Rodman ID disagree')
        self.table=SSBtbl.fromROM(N64(self.rom.data));self.files={n:int(v,16)for n,v in re.findall(r'constant\s+(RODMAN_(?:ANIM_\w+|MAIN|CHARACTER|FILE_BASKETBALL))\((?:0x)?([0-9A-Fa-f]+)\)',(self.capture/'File.asm').read_text(encoding='utf-8'))}
        self.boot=boot_audit(self.rom_path,self.symbol_path);self.resident_limit=int(self.boot['boot_dma']['custom_heap'],16)
        wanted={'RODMAN_MAIN','RODMAN_CHARACTER','RODMAN_FILE_BASKETBALL',*('RODMAN_ANIM_'+s for s in self.manifest['animations'])}
        if set(self.files)!=wanted or len(wanted)!=15 or len(set(self.files.values()))!=15:raise ValueError('Actual captured kit15-resource File definitions incomplete/aliased')
        self.resource_rows=[]
        for name,file in self.files.items():
            relative='main.bin'if name=='RODMAN_MAIN'else'character.bin'if name=='RODMAN_CHARACTER'else'basketball.bin'if name=='RODMAN_FILE_BASKETBALL'else'animations/'+name[len('RODMAN_ANIM_'):]+'.bin'
            raw=bytes(self.table[file].extract('data'));actual=(self.processed/relative).read_bytes()
            if raw!=actual:raise ValueError('Actual compiled File payload differs from processed package: '+name)
            if name!='RODMAN_MAIN'and raw!=(self.package/relative).read_bytes():raise ValueError('Actual native body/model/ball changed from matched source: '+name)
            if name.startswith('RODMAN_ANIM_')and(self.table[file].tbl,self.table[file].res)!=(0,None):raise ValueError('Actual owned animation relocation header differs: '+name)
            self.resource_rows.append(dict(name=name,file=file,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.main=self.independent_main();self.model=bytes(self.table[self.files['RODMAN_CHARACTER']].extract('data'))
        if self.rom.word(self.struct+0xC)!=self.files['RODMAN_CHARACTER']:raise ValueError('Actual own model struct does not select captured source body')
        self.binding_rows={action:self.binding(action,slot)for action,slot in{**OLD_ACTIONS,**OWN_ACTIONS}.items()}
        self.native_end_bindings={action:self.native_fall_binding(action)for action in(0x1A,0x1B)}

    def independent_main(self):
        """Old source already owns2000 footer; only exact configured mute writes."""
        source=(self.package/'main.bin').read_bytes();actual=bytes(self.table[self.files['RODMAN_MAIN']].extract('data'));profile=self.profile
        if len(source)!=2004 or len(actual)!=2004:raise ValueError('Own source Main already2004B; no new footer growth is approved')
        if chain(source,0)[-1]!=2000 or chain(source,0)!=chain(actual,0)or chain(source,0x164)!=chain(actual,0x164):raise ValueError('Existing exact Main external/internal/footer chains changed')
        expected=bytearray(source);attr=profile['engine']['attribute_offset']
        if attr!=1160:raise ValueError('Own actual attribute source offset changed')
        # Primary processor.py attr_sounds offsets, independently spelled out.
        sounds={'death_fgm':0xB4,'death_fgm_2':0xB6,'star_ko_fgm':0xB8,'damaged_fgm':0xBA,'attack_sfx_1':0xBC,'attack_sfx_2':0xBE,'attack_sfx_3':0xC0,'heavy_lift_fgm':0xE8}
        import yaml
        config=yaml.safe_load((self.package/'config.yaml').read_text(encoding='utf-8'))
        for name,offset in sounds.items():
            value=int(str(config['attributes'][name]),16)
            if value!=0x2B7:raise ValueError('Preserved configured actor mute changed')
            struct.pack_into('>H',expected,attr+offset,value)
        if actual!=bytes(expected):raise ValueError('Processed Main differs outside eight exact pre-existing configured mute halfwords')
        tokens=[line.split()[0]for line in(self.package/'main_reqlist.txt').read_text(encoding='utf-8').splitlines()if line.strip()and line.strip()!='END OF REQ LIST']
        mapping={'${CHARACTER}':self.files['RODMAN_CHARACTER'],'${FILE_6}':self.files['RODMAN_FILE_BASKETBALL']}
        dependencies=[mapping[t]if t in mapping else int(t,16)for t in tokens]
        entry=self.table[self.files['RODMAN_MAIN']]
        if len(entry.idx)%2 or [v[0]for v in struct.iter_unpack('>H',entry.idx)]!=dependencies or len(dependencies)!=len(chain(source,0)):raise ValueError('Actual complete Main reqlist IDs/order do not match original external/footer chain')
        if self.rom.word(self.struct)!=self.files['RODMAN_MAIN']:raise ValueError('Own actual character struct main ID differs')
        return actual

    def binding(self,action,slot):
        address=0x80128DD8+action*20 if action<0xDC else self.labels['Character.RODMAN_action_array']+(action-0xDC)*20
        words=struct.unpack('>5I',self.rom.block(address,20));index=words[0]>>22
        parameter=self.rom.word(self.struct+0x64)+index*12;file,event,flags=struct.unpack('>3I',self.rom.block(parameter,12));binary=bytes(self.table[file].extract('data'))
        if file!=self.files['RODMAN_ANIM_'+slot]or binary!=(self.package/'animations'/(slot+'.bin')).read_bytes()or flags!=1:raise ValueError('Actual compiled action does not bind exact ordinary owned source: '+slot)
        if action in OWN_ACTIONS:
            expected=self.labels['RodmanKitData.'+slot.lower()]
            if event!=expected:raise ValueError('Compiled own events do not select actual resident script: '+slot)
            # No private/prospective event buffer is accepted for a fresh kit.
            if not 0x80400000<=event<self.resident_limit or self.rom.word(event)!=0x18000000:raise ValueError('Compiled event pointer/header is not the real boot-resident reset script')
        return dict(action=action,slot=slot,row_address=address,index=index,file=file,event=event,flags=flags,callbacks=words[1:],binary=binary)

    def native_fall_binding(self,action):
        # Measured actual own qualified194626 native fall rows, not an invented
        # owned Idle fallback. Native base resources remain exact in the newROM.
        known={0x1A:(0x5F6,0x1C8,'dab5b17137b03bf1da7b6b98579fe2c66d167720acb9e9ec6165074739d91fc6'),
               0x1B:(0x5F7,0x1CC,'33ef1864ca43cbef9343dbbbfdebd7cb53b0a7816c3ec438548eb4fb3fc7c681')}
        if action not in known:raise ValueError('Unmeasured native end status, no generic fallback')
        address=0x80128DD8+action*20;words=struct.unpack('>5I',self.rom.block(address,20));index=words[0]>>22
        file,event,flags=struct.unpack('>3I',self.rom.block(self.rom.word(self.struct+0x64)+index*12,12));binary=bytes(self.table[file].extract('data'))
        expected_file,expected_event,expected_sha=known[action]
        if(file,event,flags)!=(expected_file,expected_event,0)or words[1:]!=(0,0x8013F9A0,0x800D9160,0x800DE99C)or hashlib.sha256(binary).hexdigest()!=expected_sha or(self.table[file].tbl,self.table[file].res)!=(0,None):raise ValueError('Actual inherited fall file/commands/callbacks changed')
        return dict(action=action,slot='NATIVE_FALL'if action==0x1A else'NATIVE_FALL_AERIAL',row_address=address,index=index,file=file,event=event,flags=flags,callbacks=words[1:],binary=binary,inherited_native_end=True)


def post_compiled_hook(context,c,binding,previous):
    """Actual captured row and global table; no prospective ROW/cell mapping."""
    from scripts.rodman.kit_native_fixture import FP,remember_fault
    field=context.labels['Character.on_action_changed.table']+context.own_id*4
    if context.rom.word(field)!=context.labels['RodmanKit.on_action_changed_']:raise ValueError('Fresh compiled hook is absent; refuse private prospective fallback')
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x180;c.r[17]=FP;c.r[16]=binding['row_address']
        c.run(0x800E7A30,stop_at=0x800E7AA4,limit=120000)
        if tuple(c.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))!=binding['callbacks']:raise ValueError('Native fresh callback stores differ from actual compiled action row')
        c.write(c.r[29]+0x94,binding['action']);c.write(c.r[29]+0x50,previous)
        c.run(0x800E7AA4,stop_at=0x800E7AAC,limit=120000)
        if c.read(FP+0x9D8)!=0:raise ValueError('Fresh hook changed native accessory9D8')
    except BaseException:
        remember_fault(c,'fresh compiled row/post-status hook before register restoration')
        raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
