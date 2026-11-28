"""Draft actual-capture42/19-resource reader and native constructor gate.

No current-package, ignored-study, prospective event/kernel or File fallback.
Requires a fresh immutable matched42 build and the actually passed prospective
physical and reflection-route receipts. No ignored-study fallback is accepted.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from tests.blitz_mips import symbols,word_float
from scripts.blitz_humanoid.profile import chain,target
from scripts.cu_chulainn import hurley_contract as contract
from scripts.cu_chulainn import hurley_processing_v2 as hurley_processing
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.cu_chulainn.probe_hurley_physical import CuBodyRom,CuBodyMips
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,map_contact_reset_arrays,body_pose
from scripts.cu_chulainn.hurley_player import load_actual_body
from scripts.cu_chulainn.hurley_native_math import CuNativeMathMips

SOURCE='d986d54b2b086a4ff002bfa98cd390f89a913fcc9a35367c2d7eaebde05f1e49'
MODEL='f7e28aa3024741a22e8ec7baf186deb765ce467eb246ff9883f57732b0851ce0'
SOURCE_PROOF='820080409abaa85f32d59d8a18409fc2a3445b70956f9217d638d1dc4f241a05'
BASE35='f1b237ef226e0f63f9c01aaff8292d200eae5a3fc8f857478063a594e571ae44'
RUNTIME='11121359fe83019015b9990b2c24be2cf1b666de1063173d9a00554e0d060176'
EVENTS='f1dbd0a62669cb1898a3c1533f0ebbbaa3bdc56d13e9435ed88400e950716883'
PHYSICAL='ec9cf17aa979023b44e46ed9019806c5f654a6267bdb95a3771fa74c4cd24e10'
ROUTES='7d71fa23e9b5d3c22723457c67e42ce36f5baeeafca4a6e6f0c0ba6f109e6eb0'
NEW_ACTIONS={action:slot for slot,row in STUDY.items()for action in row['native_actions']}
MODEL_BASE=0x81800000
OVERLAYS={'cu_chulainn.blend','character.bin','animation_sources.json','main.asm','source-manifest.json','export-manifest.json'}
ADDITIONS={'hurley-source.json','CuHurley.asm','hurley_data.asm',*('animations/'+s+'.bin'for s in STUDY)}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def encode(value):return (json.dumps(value,indent=2)+'\n').encode()
def inventory(p):return {x.relative_to(p).as_posix():sha(x)for x in sorted(p.rglob('*'))if x.is_file()}


class CuConstructorRom(CuBodyRom):
    @staticmethod
    def offset(address):
        # Exact resident ArcTan/ArcTan2/ArcSin text and their referenced
        # polynomial/quadrant float literals; same primary resident image.
        if 0x80018514<=address<0x800188C0 or 0x8003E350<=address<0x8003E398:
            return address-0x7FFFF400
        # Exact already-proved ShieldBreak post-status native DObj player and
        # referenced literals, preserved from the successful routeV5 mapping.
        if 0x8000CCBC<=address<0x8000CF6C or 0x8003DE38<=address<0x8003DE70:
            return address-0x7FFFF400
        # Actual resident syVectorRotate3D and libultra sinf/cosf with their
        # bounded polynomial literals. No supplied vector/angle/math result.
        if (0x800192D0<=address<0x8001940C or 0x800303F0<=address<0x800305B0 or
                0x80035CD0<=address<0x80035E38 or 0x8003F168<=address<0x8003F1A4 or
                0x8003F328<=address<0x8003F374 or 0x80040008<=address<0x80040028):
            return address-0x7FFFF400
        return CuBodyRom.offset(address)


class CapturedHurley:
    def __init__(self,capture,baseline):
        self.capture=Path(capture).resolve();self.baseline=Path(baseline).resolve()
        self.build,self.old_build=read(self.capture/'build.json'),read(self.baseline/'build.json')
        self.package,self.processed=self.capture/'source-inputs',self.capture/'package'
        if not self.package.is_dir() or not self.processed.is_dir():raise ValueError('Actual immutable complete source-inputs and processed package mandatory')
        for folder,build in((self.capture,self.build),(self.baseline,self.old_build)):
            for name,key in(('rom','rom_sha256'),('symbols','symbols_sha256')):
                if sha(build[name])!=build[key]:raise ValueError('Immutable native capture changed')
            if sha(folder/'File.asm')!=build['file_definitions_sha256']:raise ValueError('Captured File definitions changed')
        self.proof,self.raw=contract.guard(self.package);before=self.proof['predecessor35_RAW']
        if digest(encode(before))!=BASE35 or len(before)!=35 or len(self.raw)!=42 or set(self.raw)!=set(before)|ADDITIONS:
            raise ValueError('Exact full35 history +matched42 inventory required')
        if self.raw!=self.build['source42_RAW'] or any(self.raw[n]!=h for n,h in before.items()if n not in OVERLAYS):
            raise ValueError('Captured42/start-frozen inputs or protected29 predecessor inputs changed')
        if self.raw['cu_chulainn.blend']!=SOURCE or self.raw['character.bin']!=MODEL or self.raw['CuHurley.asm']!=RUNTIME or self.raw['hurley_data.asm']!=EVENTS:
            raise ValueError('Actual reviewed source27/model/runtime/event bytes changed')
        source_raw=self.proof['source_reexport_RAW'].encode()
        if digest(source_raw)!=SOURCE_PROOF:raise ValueError('Actual immutable source-reexport proof820080 required')
        source=json.loads(source_raw)
        if any(self.raw[n]!=r['sha256']for n,r in source['files'].items()):raise ValueError('Actual same-source all16 source exports differ')
        if PHYSICAL is None or ROUTES is None or self.proof['physical_native_sha256']!=PHYSICAL or self.proof['reflection_routes_sha256']!=ROUTES:
            raise ValueError('Pin both actually passed prospective contact/manager/overload receipts before accepting fresh compiled layer')
        self.profile=read(self.package/'profile.json');self.manifest=read(self.package/'source-manifest.json')
        if sha(self.package/'source-manifest.json')!=self.build['source_manifest_sha256'] or self.manifest['blend_sha256']!=SOURCE or len(self.manifest['animations'])!=16:
            raise ValueError('Actual captured source27/native16 manifest differs')
        self.rom=CuConstructorRom(Path(self.build['rom']));self.old_rom=CuConstructorRom(Path(self.old_build['rom']))
        self.labels=symbols(Path(self.build['symbols']));self.old_labels=symbols(Path(self.old_build['symbols']))
        self.struct=self.labels['Character.CUCHULAINN_character_struct'];old_struct=self.old_labels['Character.CUCHULAINN_character_struct']
        self.own_id=self.rom.fighter_id(self.struct)
        printed=re.findall(r'^CUCHULAINN ID:\s*(0x[0-9A-Fa-f]+)',(self.capture/'output.log').read_text(),re.M)
        if len(printed)!=1 or int(printed[0],16)!=self.own_id or int(self.build['fighter_id'],16)!=self.own_id:raise ValueError('Own printed/native capture identity differs')
        self.table=SSBtbl.fromROM(N64(self.rom.data));old_table=SSBtbl.fromROM(N64(self.old_rom.data));self.old_table=old_table;self.old_struct=old_struct
        self.files={n:int(v,16)for n,v in re.findall(r'constant\s+(CUCHULAINN_(?:MAIN|CHARACTER|FILE_SPEAR|ANIM_\w+))\((?:0x)?([0-9A-Fa-f]+)\)',(self.capture/'File.asm').read_text())}
        wanted={'CUCHULAINN_MAIN','CUCHULAINN_CHARACTER','CUCHULAINN_FILE_SPEAR',*('CUCHULAINN_ANIM_'+s for s in self.manifest['animations'])}
        if set(self.files)!=wanted or len(set(self.files.values()))!=19:raise ValueError('Exactly19 distinct actual compiled resources required')
        self.resource_rows=[]
        for name,file in self.files.items():
            relative='main.bin'if name=='CUCHULAINN_MAIN'else'character.bin'if name=='CUCHULAINN_CHARACTER'else'spear.bin'if name=='CUCHULAINN_FILE_SPEAR'else'animations/'+name[len('CUCHULAINN_ANIM_'):]+'.bin'
            data=bytes(self.table[file].extract('data'))
            if data!=(self.processed/relative).read_bytes():raise ValueError('Actual File payload differs from immutable processed capture: '+name)
            if relative=='character.bin':self.model_processing=hurley_processing.verify_model(self.package,data)
            elif relative=='main.bin':self.main_processing=hurley_processing.verify_main(self.package,data)
            elif data!=(self.package/relative).read_bytes():raise ValueError('Actual unprocessed File payload differs from matched source: '+name)
            self.resource_rows.append(dict(name=name,actual_File=file,bytes=len(data),sha256=digest(data)))
        self.main=bytes(self.table[self.files['CUCHULAINN_MAIN']].extract('data'));self.model=bytes(self.table[self.files['CUCHULAINN_CHARACTER']].extract('data'))
        hurley_processing.equal_except_external_words(self.main,bytes(old_table[self.old_rom.word(old_struct)].extract('data')),self.profile['donor']['main']['resource_head'],'Preserved35 native Main/attributes')
        self.motion=bytes(self.table[self.rom.word(self.struct+4)].extract('data'))
        if self.motion!=bytes(old_table[self.old_rom.word(old_struct+4)].extract('data')):raise ValueError('Original motion/event File changed')
        for kind in('main','character'):
            tokens=hurley_processing.expected_reqlist(self.package,kind)
            mapping={'${CHARACTER}':self.files['CUCHULAINN_CHARACTER'],'${FILE_6}':self.files['CUCHULAINN_FILE_SPEAR']}
            wanted=[mapping[t]if t in mapping else int(t,16)for t in tokens]
            entry=self.table[self.files['CUCHULAINN_'+kind.upper()]]
            actual=[v[0]for v in struct.iter_unpack('>H',entry.idx)]
            if actual!=wanted or len(wanted)!=len(chain(self.main if kind=='main' else self.model,self.profile['donor'][kind]['resource_head'])):
                raise ValueError('Complete actual native resource dependency ordering changed')
        offset=self.profile['engine']['attribute_offset'];self.attributes=self.main[offset:offset+self.profile['engine']['attribute_size']]
        self.size=struct.unpack_from('>f',self.attributes)[0];self.descriptor=self.model[self.profile['descriptor']['high_offset']:]
        self.model_slot=self.rom.word(self.struct+0x34)
        hook=self.labels['Character.on_action_changed.table']+self.own_id*4
        old_hook=self.old_labels['Character.on_action_changed.table']+self.old_rom.fighter_id(old_struct)*4
        if self.old_rom.word(old_hook)!=0 or self.rom.word(hook)!=self.labels['CuHurleyBinding.on_action_changed_']:
            raise ValueError('Actual originally unused own callback cell must bind reviewed adjunct')
        self.loaded_model=bytearray(self.model);self.internal_fields=set(chain(self.model,self.profile['donor']['character']['table_head']))
        for field in self.internal_fields:struct.pack_into('>I',self.loaded_model,field,MODEL_BASE+target(self.model,field))
        self.rows={action:self.binding(action,slot)for action,slot in NEW_ACTIONS.items()};self.idle=self.binding(0xA,'IDLE',new=False);self.native_end_rows={0x9E:self.inherited_binding(0x9E)}

    def label(self,name):
        return self.labels['CuSpecials.'+name]

    def inherited_binding(self,action):
        if action!=0x9E:raise ValueError('Only actual native ShieldBreak is supplied outside owned/Idle states')
        address=0x80128DD8+action*20;words=struct.unpack('>5I',self.rom.block(address,20));old=struct.unpack('>5I',self.old_rom.block(address,20))
        if words!=old:raise ValueError('Inherited ShieldBreak callback/staling row changed')
        index=words[0]>>22;file,event,flags=struct.unpack('>3I',self.rom.block(self.rom.word(self.struct+0x64)+index*12,12));oldfile,oldevent,oldflags=struct.unpack('>3I',self.old_rom.block(self.old_rom.word(self.old_struct+0x64)+index*12,12));binary=bytes(self.table[file].extract('data'))
        if flags!=0 or flags!=oldflags or event!=oldevent or binary!=bytes(self.old_table[oldfile].extract('data'))or [i for i in range(25)if binary[i*4:i*4+4]==bytes(4)]!=[3,9,15,18,20,23]:raise ValueError('Actual inherited ordinary ShieldBreak File/flags/six NULL slots changed')
        return dict(action=action,slot='INHERITED_SHIELD_BREAK',row_address=address,index=index,file=file,event=event,flags=flags,callbacks=words[1:],binary=binary)

    def binding(self,action,slot,new=True):
        address=0x80128DD8+action*20 if action<0xDC else self.labels['Character.CUCHULAINN_action_array']+(action-0xDC)*20
        words=struct.unpack('>5I',self.rom.block(address,20));index=words[0]>>22
        file,event,flags=struct.unpack('>3I',self.rom.block(self.rom.word(self.struct+0x64)+index*12,12))
        data=bytes(self.table[file].extract('data'))
        if file!=self.files['CUCHULAINN_ANIM_'+slot] or data!=(self.package/'animations'/(slot+'.bin')).read_bytes() or flags!=(0 if new else 1):
            raise ValueError('Actual source File/flags/body selection changed: '+slot)
        if new:
            expected=(0x800D94C4,0,0x800D8CCC,0x800DDF44)
            if words[1:]!=expected or event!=self.labels['CuHurleyData.'+slot.lower()]:raise ValueError('Actual native main/NULL interrupt/physics/map or resident event binding changed')
            if self.rom.block(address,20)!=self.old_rom.block(address,20):raise ValueError('Original shared callback row/staling ID changed')
        return dict(action=action,slot=slot,row_address=address,index=index,file=file,event=event,flags=flags,callbacks=words[1:],binary=data)

    def install_model(self,c):
        c.map(MODEL_BASE,self.loaded_model);c.map(self.model_slot,struct.pack('>I',MODEL_BASE))
        for j in self.profile['joints'][:25]:
            field=self.profile['descriptor']['high_offset']+j['index']*44+4;dl=target(self.model,field)if field in self.internal_fields else 0
            c.write(NODES+j['index']*0x100+0x50,MODEL_BASE+dl if dl else 0)

    def callbacks_after_status(self,state,row,previous):
        saved=(state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition)
        try:
            state.r[29]-=0x180;state.r[17]=FP;state.r[16]=row['row_address']
            state.run(0x800E7A30,stop_at=0x800E7AA4,limit=160000)
            if tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))!=row['callbacks']:raise ValueError('Actual original shared callback stores differ')
            state.write(state.r[29]+0x94,row['action']);state.write(state.r[29]+0x50,previous)
            state.run(0x800E7AA4,stop_at=0x800E7AAC,limit=160000)
            wanted=(self.labels['CuHurley.main_'],*row['callbacks'][1:])if 0xC1<=row['action']<=0xC5 else row['callbacks']
            if tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))!=wanted or state.read(FP+0x9D8):raise ValueError('Actual existing hook/owned callback adjunct differs')
        finally:state.r[:],state.f[:],state.hi,state.lo,state.condition=saved

    def fixture(self,action,facing=1,factor=1.):
        c=CuNativeMathMips(self.rom);self.capture_cpu=c;c.map(O,bytes(0x10000));c.map(ATTR,self.attributes)
        c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x9C8,ATTR)
        c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x8E8,TOP)
        c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C)
        map_contact_reset_arrays(self,c);actor_size(self,c,factor)
        c.traps[0x800EB648]=lambda state:None
        c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5])
        c.traps[0x80146064]=lambda state:state.r.__setitem__(2,0) # independent item interrupt provider
        c.status_requests=[]
        def status(state):
            requested=state.r[5];row=self.idle if requested==0xA else self.rows.get(requested,self.native_end_rows.get(requested))
            status_flags=0x1000 if requested==0x9E else 0
            if requested==0x9E and (state.r[31]!=0x801494C8 or self.rom.word(0x801494AC)!=0x24181000 or self.rom.word(0x801494B0)!=0xAFB80010):raise ValueError('Actual ShieldBreak caller/flag1000 native instructions changed')
            if state.r[4]!=O or row is None or (word_float(state.r[6]),word_float(state.r[7]),state.read(state.r[29]+0x10))!=(0.,1.,status_flags):raise ValueError('Unprovided exact native status/loader ABI; no prospective fallback')
            previous=state.read(FP+0x24);old=state.read(FP+0xA0C);state.write(FP+0x24,requested)
            if old:state.run(old,a0=O)
            state.write(FP+0xA0C,0)
            load_actual_body(self,state,row,self.event_pointer(row,state),facing,status_flags=status_flags);self.install_model(state)
            self.callbacks_after_status(state,row,previous)
            c.status_requests.append(dict(action=requested,actual_File=row['file'],event=row['event'],flags=row['flags'],actual_status_preservation_flags=status_flags))
        c.traps[0x800E6F24]=status
        selected=self.idle if action==0xA else self.rows[action]
        load_actual_body(self,c,selected,self.event_pointer(selected,c),facing)
        self.install_model(c);self.callbacks_after_status(c,selected,0xA)
        data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.rom.word(self.struct+0x64));c.write(FP+0x9C4,data)
        return c

    def event_pointer(self,row,c):
        event=row['event']
        if event==0x80000000:return 0
        if event>=0x80000000:return event
        if not 0<=event<len(self.motion):raise ValueError('Original captured event offset is outside actual motion File')
        c.map(0x81250000,self.motion)
        return 0x81250000+event

    def actual_constructor_rows(self):
        """Real native angle selection, status call, callback stores and tick1.

        Input fields and FTData construction are supplied with actual captured
        parameter-array pointers; resident ArcTan math executes, without a math
        trap. The unrelated item-interrupt provider is explicitly unavailable.
        """
        anchors={0x8014F760:0x27BDFFD8,0x8014F8A0:0x0C039BC9,0x8014F8A8:0x0C03820C,
            0x8014FA50:0x27BDFFE0,0x8014FAFC:0x0C039BC9,0x8014FB04:0x0C03820C,
            0x8001865C:0x0C006145,0x80018514:0x44801000}
        if any(self.rom.word(a)!=w for a,w in anchors.items()):raise ValueError('Actual common constructor/extra player or resident angle code changed')
        rows=[]
        controls=((0xC1,80,80),(0xC2,80,25),(0xC3,80,0),(0xC4,80,-25),(0xC5,80,-80),(0xC7,0,80))
        for facing in(-1,1):
            for expected,x,y in controls:
                c=self.fixture(0xA,facing);c.write(FP+0x1C2,x&255,1);c.write(FP+0x1C3,y&255,1)
                c.run(0x8014FA50 if expected==0xC7 else 0x8014F760,a0=O,limit=240000)
                if [r['action']for r in c.status_requests]!=[expected]:raise ValueError('Real native five-angle/up selection differs from actual sticks')
                binding=self.rows[expected]
                actual=tuple(c.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4))
                wanted=(self.labels['CuHurley.main_'],*binding['callbacks'][1:])if expected!=0xC7 else binding['callbacks']
                if actual!=wanted or c.read(FP+0x9D8):raise ValueError('Native constructor tail lost existing hook/own callback or NULL accessory')
                tracks=decode_tracks(binding['binary'],26)
                error=max(abs(v-w)for i,pose in enumerate(body_pose(c))for v,w in zip(pose,unpack_pose(tracks[i].sample(1))))
                if error>1e-4 or c.float_at(O+0x78)!=1. or c.read(FP+0x198)!=0:
                    raise ValueError('Actual constructor extra tick1/ordinary0 body differs from compiled source File')
                rows.append(dict(facing=facing,stick=[x,y],actual_native_action=expected,actual_File=binding['file'],
                    actual25_TRS_error=error,actual_source_clock=1.,compiled_shared_callbacks=list(binding['callbacks']),actual_effective_callbacks=list(actual),native_ArcTan_executed=True,existing_global_hook_executed=True))
        return rows
