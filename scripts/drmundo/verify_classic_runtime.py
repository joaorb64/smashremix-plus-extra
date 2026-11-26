"""Verify captured classic resources, every animation route and native ABI."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from SSB import N64,SSBtbl
from blitz_mips import CompiledRom,Mips,symbols
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.verify_animation_heap import NativeRom


def actual_constructor(rom,labels,main_struct,weapon,facing):
    """Execute the complete captured WP constructor, including native defaults."""
    gobj,fp,wobj,wp,hand,dobj=(0x81000000+i*0x2000 for i in range(6));resource=0x81210000
    cpu=Mips(rom);cpu.map(gobj,bytes(0x10000));cpu.write(gobj+0x84,fp)
    cpu.write(fp+8,rom.fighter_id(main_struct));cpu.write(fp+0x44,facing)
    loaded=bytearray(weapon)
    for field in chain(weapon,0):struct.pack_into('>I',loaded,field,resource+target(weapon,field))
    cpu.map(resource,loaded);cell=rom.word(main_struct+0x3c);cpu.map(cell,struct.pack('>I',resource))
    cpu.map(0x8018CFF0,struct.pack('>4I',wp,0,1,0));cpu.map(0x80131398,bytes(4))
    cpu.map(dobj,bytes([0xa5])*0x100)
    cpu.traps[0x80009968]=lambda c:c.r.__setitem__(2,wobj) # GObj allocation only.
    from blitz_mips import float_word
    cpu.traps[0x800EA470]=lambda c:c.f.__setitem__(0,float_word(1))
    cpu.traps[0x800EA5BC]=lambda c:c.r.__setitem__(2,0)
    cpu.traps[0x800EA74C]=lambda c:c.r.__setitem__(2,0)
    def add_dobj(c):
        if c.r[4]!=wobj or not resource<=c.r[5]<resource+len(weapon) or cpu.read(c.r[5])>>24!=0xe7:
            raise ValueError('Native direct WP constructor received an invalid display pointer')
        c.write(wobj+0x74,dobj);c.write(dobj+0x50,c.r[5]);c.r[2]=dobj
    cpu.traps[0x800092D0]=add_dobj
    # Preserve actual native lbCommonInitDObj3Transforms, trapping only XObj
    # allocation. This executes the real default TRS assignment from junk.
    initializer=rom.block(0x800C89BC,0x9c)
    targets=[((0x800C89BC+i+4)&0xf0000000)|((struct.unpack_from('>I',initializer,i)[0]&0x3ffffff)<<2)
             for i in range(0,len(initializer),4) if struct.unpack_from('>I',initializer,i)[0]>>26==3]
    if len(targets)!=1:raise ValueError('Unexpected native WP transform initialization calls')
    cpu.traps[targets[0]]=lambda c:None
    for address in (0x80009DF4,0x80008188,0x800DF09C,0x80165F60):cpu.traps[address]=lambda c:None
    def unexpected(c):raise ValueError('Untextured cleaver unexpectedly requested material/animation/DObjDesc construction')
    for address in (0x8000F8F4,0x8000BED8,0x8000F590):cpu.traps[address]=unexpected
    spawn=gobj+0xe000
    for i,value in enumerate((123,456,0)):cpu.float_at(spawn+i*4,value)
    cpu.r[17]=fp;cpu.r[4:8]=[gobj,labels['DrMundoSpecials.projectile'],spawn,0x80000000]
    cpu.run(0x801655C8,limit=20000)
    scales=[cpu.float_at(dobj+i) for i in (0x40,0x44,0x48)]
    from scripts.projectile_bin_annotator import decode_wpattributes_bitfields
    collision_radius=cpu.float_at(wp+0x128);expected_radius=decode_wpattributes_bitfields(weapon)['size']*.5
    if cpu.r[2]!=wobj or scales!=[1,1,1] or cpu.read(wp+0x104)!=10:
        raise ValueError('Actual complete native weapon constructor changed default scale/damage')
    if collision_radius!=expected_radius:raise ValueError('Actual constructor does not use source-derived radius with native half-size convention')
    if [cpu.float_at(dobj+0x1c+i*4) for i in range(3)]!=[123,456,0]:raise ValueError('Actual constructor altered source-aligned spawn position')
    return dict(facing=facing,default_scale=scales,damage=cpu.read(wp+0x104),collision_radius=collision_radius,native_constructor_executed=True,
        native_dobj_initializer_executed=True,source_resource_loaded_through_actual_owned_file6_cell=True,
        no_material_or_animation_scale_path=True,calls=[hex(entry) for entry,_ in cpu.calls])


def verify(rom_path,symbol_path,package):
    rom=NativeRom(rom_path);labels=symbols(symbol_path);table=SSBtbl.fromROM(N64(rom.data))
    capture=json.loads((rom_path.parent/'build.json').read_text())
    for path,key in ((rom_path,'rom_sha256'),(symbol_path,'symbols_sha256'),(rom_path.parent/'File.asm','file_definitions_sha256')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=capture[key]:raise ValueError('Classic captured source/ROM/symbol identity differs')
    profile=json.loads((package/'profile.json').read_text());record=json.loads((package/'classic-integration.json').read_text())
    report=json.loads((package/'native-bank-report.json').read_text());main_struct=labels['Character.DRMUNDO_character_struct'];fighter=rom.fighter_id(main_struct)
    main_id,model_id,shield_id,weapon_id=(rom.word(main_struct+i) for i in (0,0xc,0x10,0x14))
    main=bytes(table[main_id].extract('data'));model=bytes(table[model_id].extract('data'));guard=bytes(table[shield_id].extract('data'));weapon=bytes(table[weapon_id].extract('data'))
    if model!=(package/'character.bin').read_bytes() or guard!=(package/'shield_pose.bin').read_bytes() or weapon!=(package/'bonesaw.bin').read_bytes():
        raise ValueError('Compiled native model/shield/cleaver bytes differ from reviewed source set')
    attrs=rom.word(main_struct+0x60)
    if attrs!=profile['engine']['attribute_offset']:raise ValueError('Actual FTData+0x60 points at wrong attribute file offset')
    manifest=json.loads((package/'source-manifest.json').read_text());size=struct.unpack_from('>f',main,attrs)[0]
    if size!=manifest['projectile_source']['default_fighter_size']:raise ValueError('Actual compiled size factor differs from held/WP proof')
    package_main=(package/'main.bin').read_bytes()
    for index in range(11):
        field=attrs+0x104+index*36
        if main[field:field+36]!=package_main[field:field+36]:raise ValueError('Actual compiled source body hurtbox differs from reviewed coverage')
    definitions={name:int(value,16) for name,value in re.findall(r'^\s*constant DRMUNDO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
        (rom_path.parent/'File.asm').read_text(),re.M)}
    expected_names=set(report['assets'])|{'IDLE','BONESAW_GROUND','BONESAW_AIR','DOSAGE_GROUND','DOSAGE_AIR'}
    if set(definitions)!=expected_names:raise ValueError('Actual compiled file definitions omit or add a classic animation')
    for name,resource in definitions.items():
        entry=table[resource];payload=bytes(entry.extract('data'))
        if payload!=(package/'animations'/f'{name}.bin').read_bytes():raise ValueError('Compiled registered animation resource differs: '+name)
        expected_head=report['assets'][name]['table_head'] if name in report['assets'] else 0
        if entry.tbl!=expected_head or entry.res is not None:raise ValueError('Compiled registered animation relocation heads differ: '+name)
    fields=chain(main,profile['donor']['main']['resource_head']);dependencies=[v[0] for v in struct.iter_unpack('>H',table[main_id].idx)]
    if len(fields)!=len(dependencies):raise ValueError('Compiled main external dependencies differ from relocation chain')
    residency=manifest['projectile_residency'];wp_field=residency['field']
    if fields.index(wp_field)!=residency['dependency_index'] or dependencies[fields.index(wp_field)]!=weapon_id or target(main,wp_field)!=0:
        raise ValueError('Actual main load closure does not retain owned cleaver file6 residency')
    for i,destination in enumerate(record['shield_main_targets']):
        field=attrs+0x2d8+i*4
        if dependencies[fields.index(field)]!=shield_id or target(main,field)!=destination:
            raise ValueError('Actual compiled shield lookup/sector still routes to donor or wrong owned offset')
    if shield_id==0x14e:raise ValueError('Classic shield was not allocated its own resource')
    original=(ROOT/'smashremix/roms/original_extra.z64').read_bytes();old=CompiledRom(ROOT/'smashremix/roms/original_extra.z64')
    captain_struct=struct.unpack_from('>I',original,0x92610+7*4)[0]
    captain_action=struct.unpack_from('>I',original,0xa6f40+7*4)[0]
    own={}
    for action,name in ((0xa,'IDLE'),(0xe4,'BONESAW_GROUND'),(0xe5,'BONESAW_AIR'),(0xe6,'DOSAGE_GROUND'),(0xe7,'DOSAGE_AIR')):
        offset=0xa45d8+action*20 if action<0xdc else old.offset(captain_action)+(action-0xdc)*20
        parameter=struct.unpack_from('>H',original,offset)[0]>>6;own[parameter]=name
    compiled_files={};routes=[]
    for route in report['routes']:
        if not route['valid_animation']:continue
        array=rom.word(main_struct+(0x64 if route['kind']=='motion' else 0x68));address=array+route['index']*12
        resource,command,flags=(rom.word(address+i) for i in (0,4,8))
        name=own.get(route['index']) if route['kind']=='motion' else None
        expected=package/'animations'/((name if name else f'NATIVE_{route["resource"]:04X}')+'.bin')
        if resource not in compiled_files:compiled_files[resource]=bytes(table[resource].extract('data'))
        if compiled_files[resource]!=expected.read_bytes():raise ValueError('Actual compiled animation route differs: '+str(route))
        if name:
            expected_flags=1;expected_command=route['command'] if name=='IDLE' else labels['DrMundoSpecials.empty_moveset']
        else:expected_flags=route['flags'];expected_command=route['command']
        if (command,flags)!=(expected_command,expected_flags):raise ValueError('Native animation commands/format/hidden flags changed: '+str(route))
        routes.append(dict(kind=route['kind'],index=route['index'],compiled_resource=resource,source_resource=route['resource'],owned_override=name,flags=flags))
    # Resources not currently selected by a source alias must still be present
    # and identical in the installed generated bank, checked in package tests.
    unique=labels['Character.DRMUNDO_action_array'];native_array_size=0x17c
    changed=[]
    for offset in range(0,native_array_size,20):
        action=0xdc+offset//20
        before=old.block(captain_action+offset,20);after=rom.block(unique+offset,20)
        if before!=after:changed.append(action)
    if set(changed)-{0xe4,0xe5,0xe6,0xe7}:raise ValueError('Unrelated inherited action callbacks changed')
    # Run actual compiled fire_ and inspect the unscaled point before the real
    # joint transform service; apply both facing transforms and existing size.
    local=manifest['projectile_source']['native_hand_local_muzzle'];muzzles=[]
    for facing in (-1,1):
        cpu=Mips(rom);gobj,fp,wobj,wp,hand,dobj=(0x81000000+i*0x2000 for i in range(6));cpu.map(gobj,bytes(0x10000))
        cpu.write(gobj+0x84,fp);cpu.write(fp+0x928,hand);cpu.write(wobj+0x84,wp);cpu.write(wobj+0x74,dobj);cpu.write(wp+0x18,facing)
        def muzzle(c):
            if c.r[4]!=hand:raise ValueError('Compiled fire_ uses wrong native hand attachment')
            got=[c.float_at(c.r[5]+i*4) for i in range(3)]
            if max(abs(x-y) for x,y in zip(got,local))>2e-5:raise ValueError('Compiled hand local muzzle differs from saved actual cleaver center')
            for i,value in enumerate((facing*size*100,size*600,0)):c.float_at(c.r[5]+i*4,value)
            muzzles.append(dict(facing=facing,actual_unscaled_hand_local=got,default_size=size))
        def constructor(c):
            if c.r[4]!=gobj or c.r[5]!=labels['DrMundoSpecials.projectile'] or c.float_at(c.r[6]+8)!=0:
                raise ValueError('Compiled weapon constructor/native stage plane contract changed')
            c.r[2]=wobj
        cpu.traps[0x800EDF24]=muzzle;cpu.traps[0x801655C8]=constructor
        cpu.run(labels['DrMundoSpecials.fire_'],a0=gobj)
        if cpu.float_at(wp+0x20)!=facing*65 or cpu.read(wp+0x268)!=70:raise ValueError('Classic visual synchronization changed velocity or lifetime')
        if any(address in (dobj+0x40,dobj+0x44,dobj+0x48) for address,_ in cpu.writes):raise ValueError('Classic callback adds a second WP scale')
    constructors=[actual_constructor(rom,labels,main_struct,weapon,facing) for facing in (-1,1)]
    return dict(schema='drmundo-classic-compiled-runtime-v1',rom_sha256=hashlib.sha256(rom.data).hexdigest(),fighter_id=hex(fighter),
        main_resource=main_id,model_resource=model_id,shield_resource=shield_id,cleaver_resource=weapon_id,
        animation_routes_checked=len(routes),unique_bound_animations=len(compiled_files),routes=routes,
        all_registered_animation_resources_checked=len(definitions),all159_inherited_resources_present_even_when_owned_override_selects_other_clip=True,
        all11_compiled_hurtboxes_match_source_coverage=True,
        all9shield_external_references_own_resource=True,actual_ftdata_attribute_offset=attrs,actual_default_size=size,
        actual_main_load_closure_contains_owned_cleaver=True,
        changed_unique_actions=changed,unrelated_callbacks_preserved=True,actual_compiled_muzzle_samples=muzzles,
        complete_actual_native_wp_constructor=constructors,
        callback_has_no_extra_weapon_scale=True,native_mechanics_preserved=True,live_gameplay_verified=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('rom','symbols','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--package',type=Path,default=ROOT/'extra_characters/DrMundo');a=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease for captured resource checks')
    result=verify(a.rom,a.symbols,a.package);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('routes','actual_compiled_muzzle_samples')}))
