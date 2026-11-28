"""Fresh captured physical-kit checks for the62/63-file source layers.

Requires actual captured Files/events/runtime. No prospective kernel, ROW,
event buffer, Wait/Fall constructor trap or ignored study path is provided.
The full native File allocator and GPU/terrain services remain separate gates.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback,unittest
from pathlib import Path
HERE=Path(__file__).resolve();ROOT=HERE.parents[1] if HERE.parent.name=='tests' else HERE.parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import numpy as np
import model_files as MF
from tests.blitz_mips import float_word
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.rodman.kit_data import KIT,PROPOSED_NATIVE
from scripts.rodman.kit_moves import move_data
from scripts.rodman.kit_compiled_resources import CapturedKit,OWN_ACTIONS,OLD_ACTIONS
from scripts.rodman.kit_compiled_fixture import FreshKitPlayer
from scripts.rodman.kit_native_fixture import O,FP,TOP,NODES,PARTS,TRS,body_pose,dispatch_callbacks,fault_context

CONFIG=None
RESULT={}

def local(v):
    x,y,z,tx,ty,tz,sx,sy,sz=v;cx,cy,cz=math.cos(x),math.cos(y),math.cos(z);ix,iy,iz=math.sin(x),math.sin(y),math.sin(z)
    return np.asarray([[cz*cy*sx,(cz*iy*ix-iz*cx)*sy,(cz*iy*cx+iz*ix)*sz,tx],[iz*cy*sx,(iz*iy*ix+cz*cx)*sy,(iz*iy*cx-cz*ix)*sz,ty],[-iy*sx,cy*ix*sy,cy*cx*sz,tz],[0.,0.,0.,1.]])

def world(profile,tracks,tick):
    out=[]
    for j in profile['joints']:
        m=local(unpack_pose(tracks[j['index']].sample(tick)));out.append(m if j['parent']is None else out[j['parent']]@m)
    return out

@unittest.skipUnless(CONFIG,'Requires actual new captured62 --capture; native discovery skips are expected')
class FreshCompiledKitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:raise RuntimeError('Explicit actual new62 capture required; no skips/fallback')
        if (Path(CONFIG.capture)/'source-inputs/tilt-source.json').is_file():
            from scripts.rodman.tilt_compiled import CapturedTilts
            cls.context=CapturedTilts(CONFIG.capture)
        else:cls.context=CapturedKit(CONFIG.capture)
        cls.player=FreshKitPlayer(cls.context);cls.labels=cls.context.labels
        cls.proofs={k:json.loads(v)for k,v in cls.context.records['proofs'].items()}
        cls.events,cls.spheres=move_data(cls.proofs['author'],cls.proofs['audit'])
        cls.tracks={s:decode_tracks(r['binary'],26)for a,r in cls.context.binding_rows.items()for s in(r['slot'],)}
        p=cls.context.profile
        fighter=MF.load(cls.context.package/'main.bin',cls.context.package/'character.bin',main_int_head=p['donor']['main']['table_head'],main_ext_head=p['donor']['main']['resource_head'],char_int_head=p['donor']['character']['table_head'])
        hi=fighter.details['hi'];body,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        expected_faces=(json.loads(cls.context.visual_records['author_RAW'])['body_triangles']
            if cls.context.visual_records is not None else 1744)
        if len(body.tris)!=expected_faces:raise AssertionError('Actual selected source actor face count differs')
        cls.clouds={}
        for t in body.tris:cls.clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
        cls.clouds={j:np.asarray(sorted(q),float)for j,q in cls.clouds.items()}
        RESULT.update(capture=str(cls.context.capture),rom_sha256=cls.context.build['rom_sha256'],symbols_sha256=cls.context.build['symbols_sha256'],fighter_id=hex(cls.context.own_id),actual_resource_rows=cls.context.resource_rows,source_sha256=cls.context.manifest['blend_sha256'],historical_kit_source_sha256=cls.proofs['author']['candidate_sha256'],actual_source_actor_faces=expected_faces,rows={},boundaries=[
            'Actual compiled File/parameter/event/runtime identities are mandatory; no prospective buffer or constructor fallback',
            'SetStatus resource selection and DObj/AObj construction are supplied services; native25 reset/load/player/parser/callback dispatch execute',
            'World matrix cache construction is supplied from actual decoded body+native Size; actual nonzero native point API executes',
            'Terrain classification, independent interrupt availability, stale-stat service and GPU draw remain explicit boundaries',
            'Actual all98-fighter File allocation/heap and captured boot/CRC remain separate required audits; no live gameplay acceptance'])

    def setUp(self):self.cpu=None;self.rows=[]
    def tearDown(self):
        RESULT['rows'][self.id()]=self.rows
        if self.cpu is not None:RESULT['last_fault_context']=getattr(self.cpu,'actual_fault_context',None)or fault_context(self.cpu,'final fresh-case state, not necessarily an exception')
    def fixture(self,*args,**kwargs):
        c=self.player.fixture(*args,**kwargs);self.cpu=c
        c.traps[0x80149E24]=lambda s:s.r.__setitem__(2,0) # explicit independent Jab1 provider unavailable
        for pc in(0x800269C0,0x800E8C70,0x800EABDC,0x801655C8):
            c.traps[pc]=lambda s,pc=pc:(_ for _ in()).throw(AssertionError('Quiet new kit reached undeclared AV/projectile service '+hex(pc)))
        return c
    def advance(self,c,tap=0,held=0):
        old=c.current_binding;before=c.float_at(O+0x78)
        next_tick=min(before+c.float_at(TOP+0x78),KIT[old['slot']]['duration'])
        c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,held,2)
        c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
        expected=np.asarray([unpack_pose(self.tracks[old['slot']][i].sample(next_tick))for i in range(25)])
        error=float(np.abs(np.asarray(body_pose(c))-expected).max());self.assertLessEqual(error,1e-4)
        active=KIT[old['slot']]['markers']['HIT_ON']<=next_tick<KIT[old['slot']]['markers']['HIT_OFF']
        for index in range(4):self.assertEqual(bool(c.read(FP+0x294+index*0xC4)),active and index<len(self.spheres[old['slot']]))
        dispatch_callbacks(self.player,c)
        return dict(old=old['slot'],tick=next_tick,new=c.current_binding['slot'],native25_TRS_error=error)

    def test_01_actual_tables_defensive_rows_and_preserved_kit(self):
        c=self.context;labels=self.labels
        self.assertEqual(len(c.resource_rows),19 if c.source_input_count==69 else 15);self.assertEqual(len(c.binding_rows),12)
        # BASS constants are not symbols. These exact native disabled targets
        # come from primary Character.asm2083/2125, not a nonexistent label.
        for name,disabled in(('jab_3',0x8014F0B4),('rapid_jab',0x8014F65C)):
            field=labels['Character.'+name+'.table']+c.own_id*4
            self.assertEqual(c.rom.word(field),disabled)
        for action in(0xDD,0xDE,0xDF,0xE7,0xE8,0xEA):
            address=labels['Character.RODMAN_action_array']+(action-0xDC)*20
            words=struct.unpack('>5I',c.rom.block(address,20));index=words[0]>>22
            file,event,flags=struct.unpack('>3I',c.rom.block(c.rom.word(c.struct+0x64)+index*12,12))
            slot='JAB_3'if action<0xE0 else'BOXOUT_AIR'
            self.assertEqual((file,event,flags),(c.files['RODMAN_ANIM_'+slot],labels['RodmanKitData.inactive'],1))
            self.assertEqual(words[1:],(labels['RodmanKit.inactive_main_'],0,0x800D8BB4,0x800DDF44))
            self.rows.append(dict(defensive_action=action,file=file,flags=flags,callbacks=list(words[1:])))
        for name,target in(('ground_nsp','RodmanBasketball.pass_ground_'),('air_nsp','RodmanBasketball.pass_air_'),('ground_usp','RodmanBasketball.dunk_ground_'),('air_usp','RodmanBasketball.dunk_air_'),('initial_script','RodmanKit.initial_script_'),('on_action_changed','RodmanKit.on_action_changed_')):
            self.assertEqual(c.rom.word(labels['Character.'+name+'.table']+c.own_id*4),labels[target])
        self.assertEqual(len(self.context.records['baseline54_RAW']),54)
        self.rows.append(dict(old7_actual_bindings=list(OLD_ACTIONS.values()),actual15_File_payloads_exact=True,processed_Main_and_reqlist_independently_exact=True))
        for facing in(-1,1):
            cpu=self.fixture(facing=facing)
            self.assertEqual([self.context.rom.word(pc)for pc in(0x8014EA7C,0x8014EA84,0x8014EA8C)],[0x240500BE,0x0C039BC9,0x0C03820C])
            cpu.run(0x8014EA44,a0=O,limit=160000)
            self.assertEqual([r['action']for r in cpu.status_requests],[0xBE]);self.assertEqual(cpu.read(FP+0x9D4),labels['RodmanKit.main_']);self.assertEqual(cpu.read(FP+0x9DC),labels['RodmanKit.queue_interrupt_'])
            self.assertTrue(all(cpu.read(FP+off)==0 for off in(0x17C,0x180,0x184)))
            expected=np.asarray([unpack_pose(self.tracks['JAB_1'][i].sample(1))for i in range(25)])
            error=float(np.abs(np.asarray(body_pose(cpu))-expected).max());self.assertLessEqual(error,1e-4);self.assertEqual(cpu.float_at(O+0x78),1.)
            self.rows.append(dict(actual_Jab1_constructor='0x8014EA44',facing=facing,actual25_body_after_extra_native_player=error,actual_native_clock=1.,post_hook_callbacks_and_flags_survive_constructor_tail=True))

    def test_02_actual_player_parser_queue_and_neutral_composition(self):
        retained=getattr(CONFIG,'retained_prefix_proof',None)
        if retained is not None:
            from scripts.rodman.kit_retry_reconcile import retained_prefix
            RESULT['retained_case02_prefix']=retained_prefix(retained,self.context.build['rom_sha256'],self.context.build['symbols_sha256'])
        for facing in(-1,1):
            if retained is None or facing!=-1:
                c=self.fixture(facing=facing);seen=[];body=1
                for update in range(70):
                    old=c.current_binding['slot'];next_tick=c.float_at(O+0x78)+1
                    tap=0x8000 if(old=='JAB_1'and next_tick==9)or(old=='JAB_2'and next_tick==11)else 0
                    row=self.advance(c,tap);body+=1
                    if row['new']!=old:
                        request=c.status_requests[-1];seam=float(np.abs(np.asarray(request['source_pose_before'])-np.asarray(body_pose(c))).max())
                        self.assertLessEqual(seam,1e-5);seen.append((old,row['new'],row['tick']));body+=row['new']!='IDLE'
                    self.rows.append(dict(facing=facing,**row))
                    if row['new']=='IDLE':break
                self.assertEqual(seen,[('JAB_1','JAB_2',18),('JAB_2','JAB_3',22),('JAB_3','IDLE',30)])
                self.assertEqual(body,73)
            for action,edges in((0xBE,(8,9,17,18)),(0xBF,(10,11,21,22))):
                slot=OWN_ACTIONS[action];duration=KIT[slot]['duration'];start,end=(9,17)if action==0xBE else(11,21)
                for press in edges:
                    if retained is not None and facing==-1 and action==0xBE and press in(8,9,17):continue
                    c=self.fixture(action,facing)
                    for tick in range(1,duration+1):self.advance(c,0x8000 if tick==press else 0)
                    wanted=(0xBF if action==0xBE else 0xDC)if start<=press<=end else 0xA
                    if press==duration:
                        # Main finishes first, then the real wrapper reloads
                        # NEW Idle9DC. Fresh endpoint A is ordinary new Jab1,
                        # never an out-of-window queued Jab2/Jab3 transition.
                        self.assertEqual([r['action']for r in c.status_requests],[0xA,0xBE])
                        self.assertEqual([r['previous']for r in c.status_requests],[action,0xA])
                        self.assertEqual(c.float_at(O+0x78),1.)
                        wanted=0xBE
                    self.assertEqual(c.status_requests[-1]['action'],wanted);self.rows.append(dict(facing=facing,action=action,press=press,next_action=wanted,status_sequence=[r['action']for r in c.status_requests],endpoint_press_uses_real_new_Idle_interrupt=press==duration))
                for pattern in('held_only','released','mash','outside','speed2','remapped_A'):
                    c=self.fixture(action,facing);button=0x4000 if pattern=='remapped_A'else 0x8000;c.write(FP+0x1B4,button,2)
                    speed=2 if pattern=='speed2'else 1
                    for i in range(25):c.float_at(NODES+i*0x100+0x78,speed)
                    c.float_at(TOP+0x78,speed)
                    for tick in range(speed,duration+1,speed):
                        tap=pattern=='mash'or(pattern in('released','remapped_A')and tick==start)or(pattern=='outside'and tick==start-1)or(pattern=='speed2'and start<=tick<=end)
                        self.advance(c,button if tap else 0,button if pattern=='held_only'else 0)
                    wanted=(0xBF if action==0xBE else 0xDC)if pattern in('released','mash','speed2','remapped_A')else 0xA
                    self.assertEqual(c.status_requests[-1]['action'],wanted);self.rows.append(dict(facing=facing,action=action,pattern=pattern,next_action=wanted))
                c=self.fixture(action,facing);c.float_at(O+0x78,-1);c.write(FP+0x17C,1);dispatch_callbacks(self.player,c)
                self.assertEqual(c.status_requests[-1]['action'],0xA)
            for returned in(0,1):
                for replacement in('status','FP_backlink','GObj_FP'):
                    c=self.fixture(facing=facing);c.float_at(O+0x78,10.);c.write(FP+0x1BE,0x8000,2);after=[]
                    def independent_interrupt(s):
                        self.assertEqual(s.r[4],O)
                        if replacement=='status':s.write(FP+0x24,0x28)
                        elif replacement=='FP_backlink':s.write(FP+4,O+0x400)
                        else:s.write(O+0x84,FP+0x800)
                        after.append(len(s.writes));s.r[2]=returned
                    c.traps[0x80149E24]=independent_interrupt;c.run(self.labels['RodmanKit.queue_interrupt_'],a0=O,limit=160000)
                    self.assertTrue(after);self.assertEqual(c.read(FP+0x17C),0)
                    self.assertFalse(any(FP<=address<FP+0xC00 for address,size in c.writes[after[0]:]))
                    self.rows.append(dict(facing=facing,independent_interrupt_supplied_return=returned,post_provider_owner_change=replacement,no_stale_private_write=True))

    def test_03_actual_contact_clouds_once_Size_both_facings_and_reset(self):
        # Exact shared native four-entry DamageDetect/AttackDetect arrays.
        # Primary ftmain.c1939..2007 and actual own compiled stores agree.
        self.assertEqual([self.context.rom.word(p)for p in(0x800E283C,0x800E2840,0x800E284C,0x800E2854)],[0x3C018013,0x3C018013,0xAC2011A0,0xAC2011B0])
        clang=self.labels['PokemonAnnouncer.clang_announcement_'];toggle=self.labels['PokemonAnnouncer.toggle_announcer_']
        self.assertEqual(self.context.rom.word(0x800E26D8),0x08000000|((clang>>2)&0x03FFFFFF))
        self.assertEqual([self.context.rom.word(clang+i)for i in(0,4,8,12)],[0x27BDFFD0,0xAFBF0004,0x0C000000|((toggle>>2)&0x03FFFFFF),0])
        for facing in(-1,1):
            for factor in(.5,1.,2.):
                for action,slot in OWN_ACTIONS.items():
                    c=self.fixture(action,facing,factor,air=action==0xE9);duration=KIT[slot]['duration'];on=KIT[slot]['markers']['HIT_ON'];off=KIT[slot]['markers']['HIT_OFF']
                    c.map(0x801311A0,struct.pack('>8I',*(0xA1000000+i for i in range(8))))
                    for tick in range(1,duration+1):
                        self.advance(c)
                        if not on<=tick<off:continue
                        matrices=world(self.context.profile,self.tracks[slot],tick);scale=self.player.size*factor
                        prefix=local([0,facing*math.pi/2,0,700,300,20,scale,scale,scale])
                        for index,box in enumerate(self.spheres[slot]):
                            hit=FP+0x294+index*0xC4;j=box['engine_joint']-4;node=c.read(hit+0x14);cache=PARTS+j*0x80
                            self.assertEqual(node,c.read(FP+0x8E8+box['engine_joint']*4))
                            if factor==1:self.assertEqual(c.read(hit+0xC),PROPOSED_NATIVE[slot]['damage'])
                            matrix=prefix@matrices[j];c.write(node+4,O);c.write(node+0x84,cache);c.write(cache+5,1,1)
                            for r in range(4):
                                for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(matrix[r,col]))
                            for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                            c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node,limit=160000)
                            center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)]);cloud=self.clouds[j]@matrix[:3,:3].T+matrix[:3,3]
                            self.assertLessEqual(float(np.linalg.norm(cloud-center,axis=1).max()),c.float_at(hit+0x24)+1e-4)
                        if tick==on:
                            victim=0x8100E800;announcer_calls=[]
                            def announcer_off(s):
                                # Exact AV toggle service, no match-state RAM
                                # fabrication. Actual clang wrapper, contact
                                # bookkeeping and its four arrays still run.
                                self.assertEqual(s.r[31],clang+0x10)
                                self.assertEqual(s.r[4:8],[FP,0,victim,0])
                                announcer_calls.append(dict(caller=s.r[31]-8,args=s.r[4:8].copy(),supplied_toggle_result=1))
                                s.r[2]=1
                            c.traps[toggle]=announcer_off
                            for repeat in range(2):
                                c.r[4:8]=[FP,0,victim,0];c.write(c.r[29]+0x10,0);c.write(c.r[29]+0x14,0);c.run(0x800E26BC,limit=160000)
                            self.assertEqual(len(announcer_calls),2)
                            count=len(self.spheres[slot])
                            for index in range(count):
                                record=FP+0x294+index*0xC4+0x5C
                                self.assertEqual([c.read(record+i*8)for i in range(4)],[victim,0,0,0]);self.assertTrue(c.read(record+4)&0x80000000)
                            self.assertEqual([c.read(0x801311A0+i*4)for i in range(8)],[0]*count+[0xA1000000+i for i in range(count,8)])
                            self.rows.append(dict(action=action,facing=facing,Size_factor=factor,actual_nonzero_native_point_API=True,contact_count=count,actual_default_Size_once=self.player.size,actual_shared_group0_victim_record_once_after_two_calls=True,announcer_AV_toggle_boundary=announcer_calls,explicit_bookkeeping_API_only_not_live_collision_or_damage=True))
                    self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))

    def test_04_real_constructor_physics_map_and_consumed_jumps(self):
        for facing in(-1,1):
            for air in(False,True):
                action=0xE9 if air else 0xE6
                for used in(0,1,self.player.max_jumps):
                    c=self.fixture(action,facing,air=air)
                    for off,value in((0x148,used),(0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):c.write(FP+off,value,1)
                    self.player.native_initial(c,air);self.assertEqual(c.read(FP+0x148,1),used)
                    c.run(self.labels['RodmanKit.box_depart_'],a0=O,limit=160000)
                    self.assertEqual(c.read(FP+0x148,1),max(1,used));self.assertEqual(c.read(FP+0x14C),1)
                    self.assertEqual([c.read(FP+x,1)for x in(0x149,0x14A,0x14B)],[0xA5,0x5A,0xD3])
                    c.run(self.labels['RodmanKit.box_land_'],a0=O,limit=160000)
                    self.assertEqual((c.read(FP+0x148,1),c.read(FP+0x14C)),(0,0))
                    self.rows.append(dict(facing=facing,air_constructor=air,used_before=used,actual_SetAir=max(1,used),native_landing_clear=True))
                own=self.fixture(action,facing,air=air);native=self.fixture(action,facing,air=air)
                for c in(own,native):
                    for off,value in((0x48,facing*16.),(0x4C,12.),(0x60,0.),(0x64,0.)):c.float_at(FP+off,value)
                self.cpu=own;own.run(self.labels['RodmanKit.box_physics_'],a0=O,limit=160000)
                self.cpu=native;native.run(self.labels['RodmanBasketball.physics_'],a0=O,limit=160000)
                self.assertEqual([own.read(FP+x*4)for x in range(0x48//4,0x88//4)],[native.read(FP+x*4)for x in range(0x48//4,0x88//4)])
                for ga,target,callback in((0,0x800DDDDC,'box_depart_'),(1,0x800DE6E4,'box_land_')):
                    c=self.fixture(action,facing,air=bool(ga));seen=[]
                    c.traps[target]=lambda s:seen.append(tuple(s.r[4:6]))
                    c.run(self.labels['RodmanKit.box_collision_'],a0=O,limit=160000)
                    self.assertEqual(seen,[(O,self.labels['RodmanKit.'+callback])])
                for mutation in('status','kind','FP_backlink','GObj_FP'):
                    c=self.fixture(action,facing,air=air);c.write(FP+0x148,self.player.max_jumps,1);after=[]
                    def changed_after_real_SetAir(s):
                        # Execute the real native byte/TopN transition first,
                        # then model an explicit post-service ownership change.
                        saved=(s.r.copy(),s.f.copy(),s.hi,s.lo,s.condition)
                        del s.traps[0x800DEEC8]
                        try:s.run(0x800DEEC8,a0=FP,limit=160000)
                        except BaseException:
                            if not hasattr(s,'actual_fault_context'):s.actual_fault_context=fault_context(s,'fresh actual SetAir before post-service register restoration')
                            raise
                        finally:
                            s.r[:],s.f[:],s.hi,s.lo,s.condition=saved;s.traps[0x800DEEC8]=changed_after_real_SetAir
                        self.assertEqual(s.read(FP+0x148,1),1)
                        if mutation=='status':s.write(FP+0x24,0x28)
                        elif mutation=='kind':s.write(FP+8,self.context.own_id^1)
                        elif mutation=='FP_backlink':s.write(FP+4,O+0x400)
                        else:s.write(O+0x84,FP+0x800)
                        after.append(len(s.writes))
                    c.traps[0x800DEEC8]=changed_after_real_SetAir;c.run(self.labels['RodmanKit.box_depart_'],a0=O,limit=160000)
                    self.assertTrue(after);self.assertEqual(c.read(FP+0x148,1),1)
                    self.assertFalse(any(FP<=address<FP+0xC00 for address,size in c.writes[after[0]:]))
                    self.rows.append(dict(facing=facing,air_constructor=air,post_real_SetAir_ownership_change=mutation,no_stale_jump_restore=True))

    def test_05_actual_initializer_delegate_phase_draw_and_restore(self):
        tail=self.labels['RodmanBasketball.initial_script_._continue'];jump=self.context.rom.word(tail)
        self.assertEqual(jump>>26,2);native_initial=((tail+4)&0xF0000000)|((jump&0x3FFFFFF)<<2)
        self.assertEqual(native_initial,self.context.rom.word(self.labels['Character.initial_script.table']+7*4))
        for draw in(0x800F293C,self.labels['RodmanBasketball.display_'],0x80112230):
            c=self.fixture();seen=[];c.write(O+0x2C,draw);c.r[3]=FP
            c.traps[native_initial]=lambda s:seen.append(s.r[3]);c.run(self.labels['RodmanKit.initial_script_'],a0=O,limit=160000)
            self.assertEqual(seen,[FP]);self.assertEqual(c.read(O+0x2C),draw if draw==0x80112230 else self.labels['RodmanKit.display_'])
        for action in(0xE6,0xE9,0xE4,0xEB,0x28):
            for tick in(0,2,11,12,19,20,29,30,44):
                c=self.fixture(0xE6);c.write(FP+0x24,action);c.float_at(O+0x78,tick);hand=c.read(FP+0x928);original=0x81410000;base=0x81400000
                c.write(hand+0x50,original);c.map(self.player.model_slot,struct.pack('>I',base));seen=[]
                c.traps[0x800F293C]=lambda s:seen.append(s.read(hand+0x50))
                c.run(self.labels['RodmanKit.display_'],a0=O,limit=160000)
                end=30 if action in(0xE6,0xE9) else 12 if action==0xE4 else 20 if action==0xEB else 0
                expected=base+self.context.manifest['basketball']['held_display'] if 2<=tick<end else original
                self.assertEqual(seen,[expected]);self.assertEqual(c.read(hand+0x50),original)
                self.rows.append(dict(action=action,tick=tick,actual_delegated_DL=expected,restored=True))
        for port in range(4):
            for missing in('none','hand','model'):
                c=self.fixture(0xE6);c.write(FP+0xD,port,1);c.float_at(O+0x78,5.)
                hand=c.read(FP+0x928);original=0x81410000;base=0x81400000
                c.write(hand+0x50,original);c.map(self.player.model_slot,struct.pack('>I',0 if missing=='model' else base))
                if missing=='hand':c.write(FP+0x928,0)
                seen=[];c.traps[0x800F293C]=lambda s:seen.append(s.read(hand+0x50))
                for repeat in range(2):c.run(self.labels['RodmanKit.display_'],a0=O,limit=160000)
                expected=base+self.context.manifest['basketball']['held_display']if missing=='none' else original
                self.assertEqual(seen,[expected,expected]);self.assertEqual(c.read(hand+0x50),original)
                self.rows.append(dict(port=port,missing=missing,repeated_draw_restored=True))
        for mutation in('FP_backlink','GObj_FP','hand_pointer','hand_DL'):
            c=self.fixture(0xE6);c.float_at(O+0x78,5.);hand=c.read(FP+0x928)
            c.write(hand+0x50,0x81410000);c.map(self.player.model_slot,struct.pack('>I',0x81400000));after=[]
            def replace_owner(s):
                if mutation=='FP_backlink':s.write(FP+4,O+0x400)
                elif mutation=='GObj_FP':s.write(O+0x84,FP+0x800)
                elif mutation=='hand_pointer':s.write(FP+0x928,hand+0x100)
                else:s.write(hand+0x50,0x81420000)
                after.append(len(s.writes))
            c.traps[0x800F293C]=replace_owner;c.run(self.labels['RodmanKit.display_'],a0=O,limit=160000)
            self.assertFalse(any(address==hand+0x50 for address,size in c.writes[after[0]:]))
            self.rows.append(dict(draw_post_delegate_owner_replaced=mutation,no_stale_hand_restore=True))

    def test_06_stale_status_owner_and_real_four_contact_reset(self):
        for action in OWN_ACTIONS:
            for mutation in('damage','KO','capture','foreign_kind','FP_backlink','GObj_FP'):
                c=self.fixture(action)
                for off in(0x17C,0x180,0x184):c.write(FP+off,1)
                if mutation in('damage','KO','capture'):c.write(FP+0x24,{'damage':0x28,'KO':0,'capture':0xBA}[mutation])
                elif mutation=='foreign_kind':c.write(FP+8,self.context.own_id^1)
                elif mutation=='FP_backlink':c.write(FP+4,O+0x400)
                else:c.write(O+0x84,FP+0x800)
                before=bytes(c.read(FP+i,1)for i in range(0xC00));requests=len(c.status_requests)
                for name in('main_','queue_interrupt_','box_depart_','box_land_','box_physics_','box_collision_'):c.run(self.labels['RodmanKit.'+name],a0=O,limit=160000)
                self.assertEqual(before,bytes(c.read(FP+i,1)for i in range(0xC00)));self.assertEqual(len(c.status_requests),requests)
                self.rows.append(dict(action=action,stale=mutation,oldFP_exact=True))
        arrays=(('hitbox_direction_.apply_direction_.p1_hitbox_dir',16,0),('set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm',8,0xFFFF),('set_hitbox_hitlag_mul.p1_hitbox',8,0xFFFF),('set_hitbox_di_mul.p1_hitbox',8,0xFFFF))
        self.assertEqual(self.context.rom.block(0x800E8518,0x24).hex(),'8c820084904e018cac400358ac40041c31cfff7f0811c3f30000000003e00008a04f018c')
        for action in(0xBE,0xBF,0xDC):
            c=self.fixture(action);c.write(FP+0x18C,0xDF5AC3A5)
            for i in range(4):c.write(FP+0x294+i*0xC4,1)
            for name,length,expected in arrays:
                address=self.labels['Command.'+name]
                for i in range(length):c.write(address+i,0xA5,1)
                c.map(address-4,bytes.fromhex('13579bdf'));c.map(address+length,bytes.fromhex('2468ace0'))
            prior_sp=c.r[29];c.run(0x800E8518,a0=O,limit=160000)
            self.assertTrue(all(c.read(FP+0x294+i*0xC4)==0 for i in range(4)))
            self.assertEqual(c.read(FP+0x18C),0x5F5AC3A5);self.assertEqual(c.r[29],prior_sp)
            for name,length,expected in arrays:
                address=self.labels['Command.'+name];width=4 if length==16 else 2
                self.assertEqual([c.read(address+i,width)for i in range(0,length,width)],[expected]*(length//width))
                self.assertEqual((c.read(address-4),c.read(address+length)),(0x13579BDF,0x2468ACE0))
            self.rows.append(dict(actual_reset_action=action,all_four_contacts_and_declared40B_hook_closure_reset=True))

def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);CONFIG=p.parse_args()
    out=CONFIG.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh actual compiled gate output required')
    out.mkdir(parents=True);FreshCompiledKitTests.__unittest_skip__=False
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(FreshCompiledKitTests);ids=[t.id()for t in suite]
    try:
        run=unittest.TextTestRunner(verbosity=2).run(suite)
        RESULT.update(pass_all=run.wasSuccessful() and run.testsRun==len(ids)==6 and not run.skipped,actual_case_ids=ids,actual_cases=run.testsRun,actual_skips=len(run.skipped),actual_errors=len(run.errors),actual_failures=len(run.failures),helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),live_gameplay_verified=False)
        if not RESULT['pass_all']:raise RuntimeError('Actual fresh six-case native gate incomplete/failed')
    except BaseException:RESULT['exception']=traceback.format_exc();raise
    finally:(out/'native-kit-fresh.json').write_text(json.dumps(RESULT,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':main()
