"""Observe real Scorpion air-spear status, animation, WP construction and first update.

No source/model modification, GPU/emulator operation or native pose injection.
Reuses the previously executed actor fixture's exact CPU implementation only.
"""
import argparse, ast, hashlib, json, math, os, struct, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.test_css_preview_runtime import CssRom
from tests.blitz_mips import Mips, symbols, signed, word_float
import tests.css_native_files as files
from scripts.blitz_humanoid.profile import target
from scripts.scorpion.source_contract import display_triangles
from scripts.scorpion.native_spear_capture import validate_capture, size_seed
from scripts.scorpion.native_spear_fpu_v1 import NativeSpearFpu

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--control',choices=('natural','centered','miss'),required=True)
    ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--rom',type=Path,required=True)
    ap.add_argument('--symbols',type=Path,required=True);ap.add_argument('--animation-sizes',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args();assert os.environ.get('BLITZ_HEAVY_LOCK_HELD')=='1'
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    actual=ROOT/'artifacts/scorpion/native-spear-spawn-20261206-v2/native-spear-spawn.json'
    assert sha(actual)=='aa630e19444d43bc9b0ed8fe2e3afebbf1f24d60a41e4d72261b77052072ebd5'
    prior=json.loads(actual.read_text());assert prior['actual_native_spear_spawn'] and prior['actual_native_first_weapon_update']
    rompath=a.rom.resolve();capture=a.capture.resolve();metadata=validate_capture(capture,rompath,a.symbols.resolve())
    package=capture/'inputs';profile=json.loads((package/'profile.json').read_text());model=(package/'character.bin').read_bytes()
    protected={str(p.relative_to(package)).replace('\\','/'):sha(p) for p in package.rglob('*') if p.is_file()}
    # Use only the exact existing Cpu class AST; never run the old full-roster job.
    old=ROOT/'artifacts/css-stability-audit-20261129';support=old/'probe_all_extra_graphics.py'
    node=next(n for n in ast.parse(support.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='Cpu')
    seed=(old/'initial-live.ram').read_bytes();namespace=dict(Mips=Mips,signed=signed,word_float=word_float,math=math,seed=seed)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(support),'exec'),namespace)
    class SpearCpu(NativeSpearFpu,namespace['Cpu']):
        def write(self,address,value,size=4):
            if address in getattr(self,'pull_watch',()):
                self.observed_pull_writes.append(dict(pc=hex(self.pc),address=hex(address),bytes=size,value=value & ((1<<(size*8))-1)))
            return super().write(address,value,size)
        def ordinary(self,pc):
            ins=self.read(pc,instruction=True)
            if ins>>26==17 and (ins>>21)&31==16 and ins&63==5:
                self.pc=pc;self.f[(ins>>6)&31]=self.f[(ins>>11)&31]&0x7FFFFFFF
            else:super().ordinary(pc)
    files.Mips=SpearCpu;rom=CssRom(rompath);labels=symbols(a.symbols.resolve())
    f=files.NativePreviewFiles(rom,labels);q=f.cpu
    fixture_metadata=dict(helper_sha256=sha(Path(files.__file__)),fighter_count=(labels['Character.SEGMENT_SIZE_TABLE_END']-labels['Character.SEGMENT_SIZE_TABLE'])//12)
    report=dict(schema='scorpion-native-spear-opponent-observation-v8',rom_sha256=sha(rompath),symbols_sha256=sha(a.symbols.resolve()),
        matching_capture=metadata,actual_File_fixture=fixture_metadata,animation_sizes_sha256=sha(a.animation_sizes),
        private_double_fpu_sha256=sha(ROOT/'scripts/scorpion/native_spear_fpu_v1.py'),
        actual_spawn_receipt_sha256=sha(actual),control=a.control,support_sha256=sha(support),seed_sha256=sha(old/'initial-live.ram'),source_package_RAW=protected,
        boundaries=['ROM DMA','VPK decompression','particle registration','lighting','libc bzero','audio device commands','controller mailbox','task scheduler/GPU submission'],
        actual_native_constructor=False,actual_native_CPU_draw=False,GPU_or_live_acceptance=False,rows=[],phase='setup')
    def save():(out/'native-spear-opponent.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    def run(entry,**kw):report['active_entry']=hex(entry);q.run(entry,limit=2000000,**kw)
    def block(at,n):
        region=q.region(at,n)
        if region is None:raise ValueError(f'GBI observation unmapped native address {at:#010x}, bytes={n:#x}')
        data,offset=region;return bytes(data[offset:offset+n])
    def zero(c):
        data,offset=c.region(c.r[4],c.r[5]);data[offset:offset+c.r[5]]=bytes(c.r[5])
    def snap(actor):
        fp=q.read(actor+0x84);rows=[]
        for joint in profile['joints']:
            game=joint['engine_id'];d=q.read(fp+0x8E8+4*game)
            if not d:rows.append(dict(joint=joint['name'],game=game,DObj=None));continue
            parts=q.read(d+0x84)
            rows.append(dict(joint=joint['name'],game=game,DObj=d,parent=q.read(d+0x14),dl=q.read(d+0x50),flags=q.read(d+0x54,1),
                TRS_words=[q.read(d+o) for o in (0x1C,0x20,0x24,0x30,0x34,0x38,0x40,0x44,0x48)],parts=parts,
                parts_mode=q.read(parts) if parts else None,parts_flags=q.read(parts+0xC,1) if parts else None))
        return fp,rows
    # All mapped regions / device boundaries are copied from the passed native graphics fixture.
    q.map(0x80000400,rom.data[0x1000:0x1000+0x3F6D0])
    for begin,end,delta in ((0x800C7840,0x800D62E0,0x80084620),(0x800D6FE0,0x80116000,0x80084800),(0x80390000,0x80392FF0,0x80288A20),(0x80131B00,0x8013BA88,0x80001D80)):
        q.map(begin,rom.data[begin-delta:end-delta])
    q.traps[0x800315B0]=zero;q.traps[0x803904E0]=lambda c:None;q.traps.pop(0x80009968)
    q.traps[0x800269C0]=lambda c:c.r.__setitem__(2,0)
    q.traps[0x804A2C40]=lambda c:None
    task_roots=[]
    def submit(c):task_roots.append(dict(kind=c.r[4],begin=c.r[5],bytes=16))
    q.traps[0x80005240]=submit
    for at in (0x80004368,0x80005DA0):q.traps[at]=lambda c:None
    started=time.monotonic()
    try:
        data,at=q.region(0x8013BA88,0xA38);data[at:at+0xA38]=bytes(0xA38)
        start,end=labels['Character.SEGMENT_SIZE_TABLE'],labels['Character.SEGMENT_SIZE_TABLE_END']
        fresh_sizes=size_seed(a.animation_sizes,rompath,a.symbols.resolve(),start,end)
        data,at=q.region(start,end-start);data[at:at+end-start]=fresh_sizes
        report['actual_animation_size_table_bytes']=len(fresh_sizes)
        q.write(0x8013B99C+0xC,0x8013C4C0);q.write(0x8013B99C+0x10,0x803903E0-0x8013C4C0)
        report['phase']='native_scene_start';q.run(0x8000683C,a0=0x8013B99C,limit=15000000)
        own=rom.fighter_id(labels['Character.SCORPION_character_struct']);report['fighter_id']=own
        for port in range(4):q.write(0x8013BA88+port*0xBC+0x84,0)
        panel=0x8013BA88;q.write(panel+0x48,own);run(0x80136128,a0=0)
        for frame in range(20):
            q.write(0x8003CB30,q.read(0x8003CB30)+1);run(labels['CharacterSelect.sync_slot_used_by_port'])
            if q.read(labels['CharacterSelect.dynamic_css.pending_ids'])==0xFFFFFFFF:break
        else:raise AssertionError('Scorpion preview queue did not drain')
        actor=q.read(panel+8);fp=q.read(actor+0x84);assert q.read(fp+8)==own
        report.update(actual_native_constructor=True,actor=actor,fp=fp)
        # Actual stock-kind0 opponent is built through the native CSS setter;
        # no synthetic victim GObj/FP/body/hurtbox/point cache is supplied.
        vpanel=0x8013BA88+0xBC;q.write(vpanel+0x48,0);run(0x80136128,a0=1)
        for frame in range(20):
            q.write(0x8003CB30,q.read(0x8003CB30)+1);run(labels['CharacterSelect.sync_slot_used_by_port'])
            if q.read(labels['CharacterSelect.dynamic_css.pending_ids']+4)==0xFFFFFFFF:break
        else:raise AssertionError('Native stock opponent constructor queue did not drain')
        victim=q.read(vpanel+8);vfp=q.read(victim+0x84);assert q.read(vfp+8)==0 and q.read(vfp+0xD,1)==1
        report.update(actual_native_stock_opponent_constructor=True,victim=victim,victim_FP=vfp)
        def scale_state(label,obj,game=None):
            state=q.read(obj+0x84);top=q.read(obj+0x74);attr=q.read(state+0x9C8);port=q.read(state+0xD,1)
            node=q.read(state+0x8E8+4*game) if game is not None else top
            parts=q.read(node+0x84) if node else 0
            row=dict(label=label,object=obj,FP=state,pkind=q.read(state+0x20),port=port,status=hex(q.read(state+0x24)),
                attr_size_word=q.read(attr),attr_size=q.float_at(attr),TopN=top,
                TopN_TRS_words=[q.read(top+off)for off in(0x1C,0x20,0x24,0x30,0x34,0x38,0x40,0x44,0x48)],
                TopN_scale=[q.float_at(top+off)for off in(0x40,0x44,0x48)],
                Size_base=q.float_at(labels['Size.base_multiplier_table']+port*4),
                Size_multiplier=q.float_at(labels['Size.multiplier_table']+port*4),sample_game=game,sample_node=node,
                actual_parts=parts,actual_parts_mode=q.read(parts) if parts else None,
                actual_cache_valid_bytes=[q.read(parts+off,1)for off in(5,6,7)]if parts else None,
                actual_native_world_matrix_words=[q.read(parts+0x50+i*4)for i in range(16)]if parts else None)
            row['attrs_times_native_Size_multiplier']=row['attr_size']*row['Size_multiplier']
            report.setdefault('actual_scale_observations',[]).append(row)
        scale_state('owner_CSS_before_InitFighter',actor,16)
        scale_state('victim_CSS_before_InitFighter',victim)
        report['ordinary_InitFighter_scale_words']={hex(at):hex(rom.word(at))for at in range(0x800D7CB4,0x800D7CD8,4)}
        # Switch only the already resident overlay code needed by the native WP manager.
        q.map(0x8013D930,rom.data[0x8013D930-0x800855C0:0x80190000-0x800855C0])
        BATTLE,GEOMETRY,GROUND,DESC=0x81010000,0x81011000,0x81012000,0x81013000
        # SCBattleState:32B header + four116B SCPlayerData records. Fresh controlled
        # non-team/non1P state; native queue initialization runs below, no fresh-return trap.
        q.map(BATTLE,bytes(0x1F0));q.write(0x800A50E8,BATTLE);q.write(BATTLE+4,1,1);q.write(BATTLE+11,100,1)
        init_words={0x800E7C4C:0x3C08800A,0x800E7C50:0x000410C0,0x800E7C54:0x250850E8,0x800E7C58:0x00441023,0x800E7C5C:0x8D0E0000,0x800E7C60:0x00021080,0x800E7C64:0x00441021,0x800E7C6C:0x00021080,0x800E7D88:0xAD20007C,0x800E7D9C:0xA5800080,0x800E7DB0:0xA5C00082,0x800E7DD4:0xA5400080,0x800E7ED0:0xA560008E}
        assert all(rom.word(pc)==word for pc,word in init_words.items()),'Native typed stale initializer ABI changed'
        for port in range(4):
            stale=BATTLE+port*0x74+0x7C
            data,offset=q.region(stale,24);data[offset:offset+24]=bytes([0xA5])*24
            player=BATTLE+0x20+port*0x74;q.write(player+1,9,1);q.write(player+4,port,1);q.write(player+5,port,1)
            before_writes=len(q.writes)
            # Same independently proven native initializer tail and real port stride.
            for pc in (0x800E7C4C,0x800E7C50,0x800E7C54,0x800E7C58,0x800E7C5C,0x800E7C60,0x800E7C64,0x800E7C6C):
                if pc==0x800E7C4C:q.r[4]=port
                q.ordinary(pc)
            q.run(0x800E7CF0,stop_at=0x800E7CF8,limit=16);q.r[11]=q.r[2];q.run(0x800E7D78,limit=300)
            assert block(stale,24)==bytes(24)
            expected=[(stale,4)]+[(stale+4+i*4+j,2)for i in range(5)for j in(0,2)]
            report.setdefault('native_queue_initializations',[]).append(dict(port=port,actual_writes=q.writes[before_writes:],expected_writes=expected))
            assert q.writes[before_writes:]==expected,'Native typed queue write domain differs'
        # Explicit typed zero-line open-world environment. There are no surfaces
        # to project onto; real native COLLPROJECT/map code still executes.
        q.map(GEOMETRY,bytes(0x1C));q.map(GROUND,bytes(0xA8));q.write(GROUND+0x40,GEOMETRY)
        for off,val in ((0x74,10000),(0x76,-10000),(0x78,10000),(0x7A,-10000)):q.write(GROUND+off,val&0xFFFF,2)
        q.write(0x80131300,GROUND);q.write(0x80131304,0);q.write(0x80131368,GEOMETRY)
        for at in range(0x80131348,0x80131368,4):q.write(at,0)
        for at in (0x8013136C,0x80131370,0x80131374,0x80131378,0x8013137C,0x80131380,0x80131384,0x8013138C):q.write(at,0)
        # Real battle ground-element initialization is required when leaving
        # the CSS overlay's BSS interpretation. No external hazards are supplied
        # in this zero-line world; run the native initializer, never a result trap.
        fields=(0x80131180,0x80131188,0x80131190,0x80131198,0x8013119C)
        report['native_ground_element_initialization']=dict(entry='0x800E1CF0',before={hex(at):q.read(at)for at in fields})
        run(0x800E1CF0)
        report['native_ground_element_initialization']['after']={hex(at):q.read(at)for at in fields}
        assert all(q.read(at)==0 for at in fields),'Native zero-hazard initialization differs'
        # Actual InitFighter establishes attrs.size/pos and clears the demo's
        # animation/attack state; this is still a demo-constructed owner, not a match.
        q.map(DESC,rom.block(0x80116DD0,0x40));q.write(DESC,own)
        q.float_at(DESC+4,0);q.float_at(DESC+8,1600);q.float_at(DESC+12,0);q.write(DESC+16,1)
        q.r[5]=DESC;report['phase']='native_InitFighter';run(0x800D79F0,a0=actor)
        scale_state('owner_after_native_InitFighter',actor,16)
        report.update(controlled_environment=dict(SCBattleState_bytes=0x1F0,SCPlayerData_stride=0x74,
            native_initialized_stale_records=4,zero_line_MPGeometry_bytes=0x1C,MPGroundData_bytes=0xA8,
            native_stage_projection_replaced=False,real_stage_or_match_initialization_proved=False,
            actor_creation_context='actual CSS constructor then actual InitFighter; pkind remains native demo'))
        report['phase']='native_WP_pool';run(0x801654B0)
        def label(name):
            values=[v for k,v in labels.items()if k.endswith('.ScorpionSpear.'+name)]
            assert len(values)==1,(name,values)
            return values[0]
        assert all(at not in q.traps for at in (0x801655C8,0x800DF09C,0x80165F60,0x800EA470,0x800EA54C))
        report['phase']='native_air_NSP_initial';run(label('air_initial_'),a0=actor)
        assert q.read(fp+0x24)==0xE5 and q.read(fp+0xA0C)==label('cleanup_')
        scale_state('owner_after_native_NSP_SetStatus',actor,16)
        report['phase']='native_air_NSP_animation_and_release'
        for tick in range(14):
            if tick:run(0x800E0830,a0=actor)
            run(label('main_'),a0=actor)
            weapon=q.read(label('active_by_port'))
            row=dict(update=tick,actual_GObj_clock=q.float_at(actor+0x78),status=hex(q.read(fp+0x24)),
                release_consumed=q.read(fp+0x17C),weapon=weapon)
            if weapon:
                wp=q.read(weapon+0x84);dobj=q.read(weapon+0x74)
                row.update(WP=wp,native_owner=q.read(wp+8),native_damage=q.read(wp+0x104),
                    native_radius=q.float_at(wp+0x128),native_hit_count=q.read(wp+0x150),attack_state=q.read(wp+0x100),
                    hand_spawn_point=[q.float_at(dobj+x)for x in(0x1C,0x20,0x24)],velocity=[q.float_at(wp+x)for x in(0x20,0x24,0x28)],
                    lifetime=q.read(wp+0x268),source_release_timer=q.read(wp+0x2AC))
            report['rows'].append(row);save()
        created=[row for row in report['rows']if row['weapon']]
        assert created,'Actual spear did not allocate by source release12/updates13'
        first=created[0];assert first['native_owner']==actor and first['native_hit_count']==1 and first['native_radius']==120.
        assert first['native_damage']==5 and first['velocity']==[100.,0.,0.]
        assert len({row['weapon']for row in created})==1
        scale_state('owner_after_native_release12_point',actor,16)
        report['phase']='native_WP_first_update';weapon=created[-1]['weapon'];wp=q.read(weapon+0x84)
        run(0x801662BC,a0=weapon)
        report['actual_first_weapon_update']=dict(lifetime=q.read(wp+0x268),phase=q.read(wp+0x2A0),
            timer=q.read(wp+0x2AC),hit_state=q.read(wp+0x100),position=[q.float_at(q.read(weapon+0x74)+x)for x in(0x1C,0x20,0x24)])
        assert q.read(wp+0x268)==59 and q.read(wp+0x2AC)==15
        # Independent scenario placement goes through actual InitFighter and
        # SetStatus. Hurt descriptors/size, native caches/status and damage data
        # remain native outputs. Natural = equal roots at1600,600X separation.
        q.map(DESC+0x100,rom.block(0x80116DD0,0x40));vd=DESC+0x100;q.write(vd,0);q.write(vd+0x15,1,1)
        q.write(vd+0x10,0xFFFFFFFF);q.float_at(vd+4,600);q.float_at(vd+8,1600);q.float_at(vd+12,0)
        def victim_idle():
            q.r[5]=vd;run(0x800D79F0,a0=victim)
            q.r[5]=0xA;q.r[6]=0;q.r[7]=0x3F800000;q.write(q.r[29]+0x10,0)
            run(0x800E6F24,a0=victim);run(0x800E0830,a0=victim)
            scale_state('victim_after_native_InitFighter_Idle',victim)
        # CSS deliberately publishes no gameplay MainMotion File. Native stock
        # Idle uses offset0x24 into that File, unlike Scorpion's resident empty
        # stream. Load the actual matching File through the native allocator/
        # relocator, then execute the ORIGINAL mainmotion publication fragment.
        data=q.read(0x80116E10);file=q.read(data+4);cell=q.read(data+0x2C)
        main_before=q.read(cell);assert file==0xCA and main_before==0
        report['phase']='native_stock_gameplay_mainmotion_File_bridge'
        report['stock_mainmotion_bridge']=dict(FTData=data,File=file,root_cell=cell,root_before=main_before,
            stock_Idle_event_offset=0x24,native_entries=['800CDBD0','80004980','800CDC88','800D7710..800D7748'],
            source_or_shared_runtime_change=False)
        # Bound every possible immediate damage/Idle clip in this experiment to
        # the actual already allocated figatree arena; no menu-heap assumption.
        params=q.read(data+0x64);heapsize=q.read(0x80130D9C);resource_rows=[]
        for state in (0xA,*range(0x25,0x38)):
            index=q.read(0x80128DD8+state*20)>>22;anim=q.read(params+index*12);flags=q.read(params+index*12+8)
            if anim and not flags&2:
                entry=f.table[anim];assert not entry.idx,'Prospective hurt clip has undeclared dependencies'
                payload=bytes(entry.extract('data'));assert len(payload)<=heapsize,'Actual hurt clip exceeds existing animation arena'
                resource_rows.append(dict(status=hex(state),File=anim,bytes=len(payload)))
        report['stock_mainmotion_bridge']['existing_figatree_arena_bytes']=heapsize
        report['stock_mainmotion_bridge']['bounded_Idle_damage_clips']=resource_rows
        run(0x800CDBD0,a0=file);required=q.r[2];assert 0<required<0x80000
        q.r[5]=16;run(0x80004980,a0=required);allocation=q.r[2];assert allocation
        q.r[5]=allocation;run(0x800CDC88,a0=file);loaded=q.r[2];assert loaded
        report['stock_mainmotion_bridge'].update(native_required_bytes=required,native_allocation=allocation,native_loaded_pointer=loaded)
        assert rom.word(0x800D7738)==0x0C03359E and rom.word(0x800D7744)==0xADE20000
        saved=q.r.copy(),q.f.copy(),q.hi,q.lo,q.condition
        try:
            run(0x800D7710,a0=0,stop_at=0x800D7748)
            assert q.read(cell)==loaded,'Native mainmotion root publication differs from loaded File'
        except BaseException:
            report['native_File_publication_fault_before_restore']=dict(pc=hex(q.pc),GPR=q.r.copy(),FPR=q.f.copy())
            raise
        finally:q.r[:],q.f[:],q.hi,q.lo,q.condition=saved
        report['stock_mainmotion_bridge']['root_after']=q.read(cell)
        report['stock_mainmotion_bridge']['actual_Idle_event_address']=q.read(cell)+0x24
        report['stock_mainmotion_bridge']['actual_Idle_first_word']=q.read(q.read(cell)+0x24)
        report['phase']='native_stock_opponent_InitFighter_Idle';victim_idle()
        hb=vfp+0x5BC;assert q.read(hb)==1 and q.read(hb+8)!=0
        point=DESC+0x200;q.map(point,bytes(32))
        for i in range(3):q.write(point+4*i,q.read(hb+20+4*i))
        q.r[5]=point;run(0x800EDF24,a0=q.read(hb+8))
        first_center=[q.float_at(point+4*i)for i in range(3)]
        report['natural_first_hurt_center']=first_center
        if a.control in('centered','miss'):
            wpnode=q.read(weapon+0x74);target=[q.float_at(wpnode+o)for o in(0x1C,0x20,0x24)];target[0]+=300
            if a.control=='miss':target[1]+=5000
            top=q.read(victim+0x74)
            positions=[target[i]-(first_center[i]-q.float_at(top+0x1C+4*i))for i in range(3)]
            for i,value in enumerate(positions):q.float_at(vd+4+4*i,value)
            victim_idle()
        for port,obj in ((0,actor),(1,victim)):q.write(BATTLE+0x20+port*0x74+0x58,obj)
        report['initial_root_positions']={name:[q.float_at(q.read(obj+0x74)+0x1C+4*i)for i in range(3)]for name,obj in(('owner',actor),('victim',victim))}
        for i in range(3):q.write(point+4*i,q.read(hb+20+4*i))
        q.r[5]=point;run(0x800EDF24,a0=q.read(hb+8))
        report['placed_actual_first_hurt_center']=[q.float_at(point+4*i)for i in range(3)]
        scale_state('victim_after_native_placed_hurt_point',victim,q.read(hb+4))
        report['initial_hurtboxes']=[dict(hitstatus=q.read(vfp+0x5BC+44*i),joint=q.read(vfp+0x5BC+44*i+4),native_node=q.read(vfp+0x5BC+44*i+8),offset_half_size_words=[q.read(vfp+0x5BC+44*i+20+j*4)for j in range(6)])for i in range(11)]
        report['native_knockback_inputs']=dict(WP_scale=q.read(wp+0x130),WP_weight=q.read(wp+0x134),WP_base=q.read(wp+0x138),WP_handicap=q.read(wp+0x12,1),victim_handicap=q.read(vfp+0x12,1),battle_damage_ratio=q.read(BATTLE+11,1))
        report['actual_ProcParams_knockback_branch_words']={hex(at):hex(rom.word(at))for at in range(0x800E62D0,0x800E62E4,4)}
        assert rom.word(0x800E62D0)==0xC60007E0
        report['opponent_rows']=[];report['initial_native_victim_percent']=q.read(vfp+0x2C)
        assert (q.read(wp+0x130),q.read(wp+0x134),q.read(wp+0x138))==(100,80,0),'Fresh generated weapon must contain the declared100/80/0 correction'
        report['phase']='native_opponent_search_damage_weapon_notification'
        for update in range(8):
            # Real animation/update ordering within this explicitly bounded
            # resource experiment; no whole task scheduler or match claim.
            run(0x800E0830,a0=actor);run(label('main_'),a0=actor)
            run(0x801662BC,a0=weapon)
            run(0x800E6178,a0=victim)
            queued=q.read(vfp+0x7F0);status_before=q.read(vfp+0x24)
            before_params_knockback=q.float_at(vfp+0x7E0)
            run(0x800E61EC,a0=victim)
            run(0x80166BE4,a0=weapon)
            phase=q.read(wp+0x2A0)
            row=dict(update=update,weapon_phase=phase,actual_queued_damage=queued,actual_before_ProcParams_knockback=before_params_knockback,native_status_before=hex(status_before),
                native_status_after=hex(q.read(vfp+0x24)),native_hitstun=q.read(vfp+0xB18),native_percent=q.read(vfp+0x2C),
                actual_damage_class=q.read(vfp+0x820),actual_damage_kind=q.read(vfp+0x824),actual_damage_player=q.read(vfp+0x80C),
                actual_weapon_records=[(q.read(wp+0x214+i*8),q.read(wp+0x218+i*8))for i in range(4)],
                actual_victim_velocities=[q.float_at(vfp+x)for x in(0x54,0x58,0x6C)])
            if phase==1:
                # Native hurt knockback itself points left; a negative speed is
                # not proof of our pull. Let actual native update consume its
                # own hitlag, then require writes by the compiled drag stores.
                row['native_hitlag_before_resume']=q.read(vfp+0x40)
                row['native_hitlag_progression']=[]
                for lagtick in range(24):
                    if q.read(vfp+0x40)==0:break
                    previous=q.read(vfp+0x40)
                    run(0x800E1260,a0=victim)
                    current=q.read(vfp+0x40)
                    row['native_hitlag_progression'].append(dict(before=previous,after=current))
                    assert current==previous-1,'Actual native hitlag must decrement once'
                assert q.read(vfp+0x40)==0,'Native hitlag exceeded bounded24 updates'
                q.pull_watch={vfp+x for x in(0x54,0x58,0x6C)};q.observed_pull_writes=[]
                run(0x801662BC,a0=weapon)
                row['actual_next_pull_velocities']=[q.float_at(vfp+x)for x in(0x54,0x58,0x6C)]
                row['actual_next_weapon_phase']=q.read(wp+0x2A0)
                row['actual_compiled_pull_writes']=q.observed_pull_writes
                expected=[(label('update_._velocity'),vfp+0x54),(label('update_._velocity')+4,vfp+0x6C),(label('update_._apply_y'),vfp+0x58)]
                row['actual_attributed_drag_stores_observed']=all(any(int(w['pc'],16)==pc and int(w['address'],16)==address and w['bytes']==4 for w in row['actual_compiled_pull_writes'])for pc,address in expected)
                q.pull_watch=set()
            report['opponent_rows'].append(row);save()
            if phase==1:break
        hits=[row for row in report['opponent_rows']if row['actual_queued_damage']>0]
        report.update(phase='complete',actual_native_spear_spawn=True,actual_native_first_weapon_update=True,
            actual_native_opponent_search_damage_observed=bool(hits),
            actual_native_opponent_damage_applied=any(row['actual_queued_damage']==5 and row['actual_before_ProcParams_knockback']>0 and 0x25<=int(row['native_status_after'],16)<=0x37 and row['native_hitstun']>0 and row['native_percent']==report['initial_native_victim_percent']+5 for row in report['opponent_rows']),
            actual_native_attributed_pull_observed=any(row.get('actual_attributed_drag_stores_observed') and row.get('actual_next_weapon_phase')==1 and row.get('actual_next_pull_velocities',[0])[0]<0 for row in report['opponent_rows']),
            actual_match_or_GPU_or_live_gameplay_verified=False,
            native_enemy_hurt_status_records_or_velocities_supplied=False)
        if a.control=='miss':assert not hits and not report['actual_native_opponent_damage_applied'] and all(row['weapon_phase']==0 and row['native_percent']==report['initial_native_victim_percent'] for row in report['opponent_rows'])
        if a.control=='centered':assert report['actual_native_opponent_search_damage_observed'] and report['actual_native_opponent_damage_applied'] and report['actual_native_attributed_pull_observed']

    except BaseException:
        report.update(exception=traceback.format_exc(),fault_pc=hex(q.pc),registers=[hex(v)for v in q.r],last_calls=[(hex(pc),args)for pc,args in q.calls[-16:]])
        raise
    finally:
        report['actual_native_double_instruction_count']=getattr(q,'native_double_instructions',0)
        report['seconds']=time.monotonic()-started
        report['package_unchanged']=all(sha(package/n)==h for n,h in protected.items());save()
    print(json.dumps({k:report[k]for k in ('phase','seconds','fighter_id','actual_native_spear_spawn','actual_native_first_weapon_update','package_unchanged')}))

if __name__=='__main__':main()
