"""Actual captured19-File combat checks; no prospective kernel or source fallback.

Ordinary DObj/resource construction and decoded native hand caches are explicit
services. Native parser, transforms/collision, manager, damage/stat/group and
compiled own callbacks execute. AV sinks accept only their exact original calls.
"""
import json
import math
import struct
from types import SimpleNamespace
import numpy as np
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.hurley_moves import move_data
from scripts.cu_chulainn.hurley_runtime import model_constants
from scripts.cu_chulainn.native_audit import worlds,local
from scripts.cu_chulainn.probe_hurley_victim import cache
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,PARTS,body_pose
from tests.blitz_mips import float_word

HAND=NODES+12*0x100
ROOT_NODE=NODES
W,WP,WTOP,OTHER,OFP,BATTLE,CACHE=(0x81730000+i*0x1000 for i in range(7))
POINT,PREV,MATRIX,SCALE=(0x81780000+i*0x100 for i in range(4))
V,VFP,VT,VCACHE,VATTR=(0x81700000+i*0x1000 for i in range(5))
VICTIM_BATTLE=0x81705000
ACACHE=0x81706000
C=SimpleNamespace(O=O,FP=FP,TOP=TOP,HAND=HAND,ROOT_NODE=ROOT_NODE,W=W,WP=WP,WTOP=WTOP,OTHER=OTHER,OFP=OFP)


def inputs(s):
    geometry=json.loads(s.proof['weapon_fit_inputs_RAW']);export=json.loads(s.proof['source_reexport_RAW']);_,fit=move_data(geometry)
    constants=model_constants((s.package/'character.bin').read_bytes(),s.profile,export['model'])
    return geometry,fit,constants


def labels(s):
    return {**{n:s.labels['CuHurley.'+n]for n in('main_','display_','initial_script_','cleanup_empty_','cleanup_old_','actor_','model_')},'reflector':s.labels['CuHurleyData.head_reflector']}


def actual_body(s,action,facing=1,factor=1.):
    c=s.fixture(action,facing,factor);s.capture_cpu=c
    return c


def world_fixture(s,action=0xC3,tick=10.,port=0,facing=1):
    s.capture_active=dict(group='actual_captured_world',action=action,tick=tick,port=port,facing=facing)
    c=actual_body(s,action,facing);c.float_at(O+0x78,tick);c.write(FP+0xD,port,1)
    c.write(O+0x2C,s.labels['CuHurley.display_']);c.map(POINT,bytes(0x400))
    for address,length in((W,0x100),(WP,0x400),(WTOP,0x100),(OTHER,0x100),(OFP,0xC00)):
        c.map(address,bytes(length))
    c.write(W+0x84,WP);c.write(W+0x74,WTOP);c.write(WP+4,W);c.write(WP+8,OTHER);c.write(WP+0x18,1);c.write(WP+0x150,1)
    c.write(OTHER+0x84,OFP);c.write(OFP+4,OTHER);c.write(OFP+0x44,-1)
    for off in(0x40,0x44,0x48):c.float_at(WTOP+off,1.)
    c.traps[0x800F293C]=lambda state:None # native GPU/DL submission only
    return c


def physical(s,result):
    geometry,fit,constants=inputs(s);case=s;passed={'fit':fit};bindings=s.rows;native_labels=labels(s)
    result.update(pass_all=False,body_rows=[],contact_rows=[],parsed_hitbox_rows=[],bookkeeping_rows=[],end_rows=[])
    poison=case.labels['Size.fix_damage_._poison']
    coefficient_words=[case.rom.word(poison-8),case.rom.word(poison-4)]
    if coefficient_words!=[0x3C183F33,0x3C183FA6] or case.rom.word(poison+0x10)!=0x460031A4:
        raise ValueError('Actual captured native poison/giant damage LUI coefficients or CVT.W.S changed')
    coefficients=[struct.unpack('>f',struct.pack('>I',(w&65535)<<16))[0]for w in coefficient_words]
    result['actual_native_Size_damage']=dict(poison_label=hex(poison),coefficient_instruction_words=list(map(hex,coefficient_words)),
        poison_multiplier=coefficients[0],giant_multiplier=coefficients[1],native_round_to_nearest_even=True,source_script_damage_unchanged=True)
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,row in STUDY.items():
                action=row['native_actions'][0];binding=bindings[action]
                active=dict(group='whole_body_parser',slot=slot,action=action,facing=facing,Size_factor=factor)
                s.capture_active=active
                c=actual_body(s,action,facing,factor)
                s.capture_active=active
                tracks=decode_tracks(binding['binary'],26)
                boxes=passed['fit']['spear_up' if slot=='SPEAR_UP_TILT' else 'hurley']
                clouds=[geometry['spear_head_native_points'] if slot=='SPEAR_UP_TILT' else geometry['head_native_points']]
                clouds+=[geometry['spear_shaft_native_points'] if slot=='SPEAR_UP_TILT' else geometry['shaft_and_grip_native_points']]*3
                # Native full source playback, exact ordinary0 flags; initial
                # frame0 then every integer through finite EOF observed.
                for tick in range(row['duration']+1):
                    s.capture_active={**active,'tick':tick}
                    if tick:
                        c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
                    error=max(abs(v-w)for i,values in enumerate(body_pose(c))for v,w in zip(values,unpack_pose(tracks[i].sample(tick))))
                    if error>1e-4:raise ValueError('Actual native25 playback differs from own source BIN '+str((slot,tick,error)))
                    enabled=row['markers']['HIT_ON']<=tick<row['markers']['HIT_OFF']
                    if [bool(c.read(FP+0x294+i*0xC4))for i in range(4)]!=[enabled]*4:
                        raise ValueError('Actual native parser physical interval/count differs')
                    result['body_rows'].append(dict(**active,tick=tick,native25_TRS_error=error,actual_flags=c.read(FP+0x198),actual_four_hitboxes=enabled))
                    if enabled:
                        matrix=np.asarray(local([0,facing*math.pi/2,0,0,0,0,case.size*factor,case.size*factor,case.size*factor]))@np.asarray(worlds(case.profile,binding['binary'],tick)[12])
                        node=NODES+12*0x100;cache=PARTS+12*0x80;c.write(cache+5,1,1)
                        for r in range(4):
                            for col in range(4):c.float_at(cache+0x50+(col*4+r)*4,float(matrix[r,col]))
                        for index,box in enumerate(boxes):
                            hit=FP+0x294+index*0xC4
                            damage=box['damage'] if factor==1 else round(box['damage']*coefficients[0 if factor<1 else 1])
                            fields=(c.read(hit+4),c.read(hit+8),c.read(hit+12),c.read(hit+0x10),c.read(hit+0x14))
                            if tick==row['markers']['HIT_ON']:
                                result['parsed_hitbox_rows'].append(dict(**active,tick=tick,index=index,actual_group_joint_damage_element_node=list(fields),
                                    script_damage=box['damage'],expected_native_Size_damage=damage,expected_hand_node=node))
                            if fields!=(0,16,damage,0,node):
                                raise ValueError('Actual group0/strong-head-first/element0/native hand fields differ')
                            if abs(c.float_at(hit+0x24)-box['radius']*factor)>1e-4:raise ValueError('Native default Size or optional Size applied more than once')
                            for axis in range(3):c.write(hit+0x44+axis*4,c.read(hit+0x18+axis*4))
                            c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node,limit=160000)
                            center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)])
                            cloud=np.asarray(clouds[index],float)
                            # Head sphere contains its complete attributed
                            # head. Shaft coverage is a union of all3spheres.
                            if index==0 and float(np.linalg.norm(cloud@matrix[:3,:3].T+matrix[:3,3]-center,axis=1).max())>c.float_at(hit+0x24)+1e-4:
                                raise ValueError('Actual native world hit center/radius misses attributed head')
                        centers=np.asarray([[c.float_at(FP+0x294+i*0xC4+0x44+k*4)for k in range(3)]for i in range(1,4)])
                        shaft=np.asarray(clouds[1],float)@matrix[:3,:3].T+matrix[:3,3]
                        radii=np.asarray([c.float_at(FP+0x294+i*0xC4+0x24)for i in range(1,4)])
                        margin=float((np.linalg.norm(shaft[:,None,:]-centers[None,:,:],axis=2)-radii).min(axis=1).max())
                        if margin>1e-4:raise ValueError('Actual native shaft sphere union misses actual packed shaft/grip')
                        result['contact_rows'].append(dict(**active,tick=tick,actual_head_and_shaft_world_cloud_covered=True,shaft_maximum_outside=margin))
                        if tick==row['markers']['HIT_ON']:
                            victim=0x8100E800;c.map(0x801311A0,struct.pack('>8I',*(0xA1000000+i for i in range(8))))
                            toggle=case.labels['PokemonAnnouncer.toggle_announcer_'];clang=case.labels['PokemonAnnouncer.clang_announcement_'];av=[]
                            def announcer_off(state):
                                if state.r[31]!=clang+0x10:raise ValueError('Only exact native contact AV-toggle boundary may be serviced')
                                av.append(True);state.r[2]=1
                            c.traps[toggle]=announcer_off
                            for repeat in range(2):
                                c.r[4:8]=[FP,0,victim,0];c.write(c.r[29]+0x10,0);c.write(c.r[29]+0x14,0);c.run(0x800E26BC,limit=160000)
                            for i in range(4):
                                record=FP+0x294+i*0xC4+0x5C
                                if [c.read(record+j*8)for j in range(4)]!=[victim,0,0,0] or not c.read(record+4)&0x80000000:
                                    raise ValueError('Native shared group0 repeated victim bookkeeping differs')
                            if len(av)!=2 or [c.read(0x801311A0+i*4)for i in range(8)]!=[0]*4+[0xA1000000+i for i in range(4,8)]:
                                raise ValueError('Real contact record reset/neighbor arrays differ')
                            result['bookkeeping_rows'].append(dict(**active,actual_two_native_calls=True,all_four_group0_records_linked_once=True,victim_damage_not_executed=True,explicit_announcer_AV_calls=len(av)))
                    # Frame0 is the source/load observation, before the
                    # ordinary battle update dispatches a finite main.
                    if tick:c.run(c.read(FP+0x9D4),a0=O,limit=240000)
                if [r['action']for r in c.status_requests]!=[0xA] or c.read(FP+0x24)!=0xA or c.read(FP+0x850) or any(c.read(FP+0x294+i*0xC4)for i in range(4)):
                    raise ValueError('Actual finite native main/cleanup/physical end differs')
                result['end_rows'].append(dict(**active,actual_native_finite_Wait=True,actual_captured_Idle_File=s.idle['file'],actual_status_requests=c.status_requests,all_four_hitboxes_off=True,owned_reflector_cleared=True))
    expected=6*sum(row['duration']+1 for row in STUDY.values())
    if (len(result['body_rows']),len(result['contact_rows']),len(result['parsed_hitbox_rows']),len(result['bookkeeping_rows']),len(result['end_rows']))!=(expected,126,96,24,24):
        raise ValueError('Complete actual804 body/126 contact/96 parser/24 group/24 finite end records required')
    result.update(pass_all=True,actual19_File_context=True,boundaries=['Native actual File body/reset/load/parser and native Size execute; DObj/resource construction is supplied','Native point transform uses explicitly supplied actual decoded File hand cache; no GPU cache construction claim','Actual finite main and Wait constructor execute; FTData status loading is supplied from actual captured Files'])


def reflector(s,result):
    geometry,fit,constants=inputs(s);profile=s.profile;case=s;native_labels=labels(s);BASE=0x81800000
    binary_by_slot={r['slot']:r['binary']for r in s.rows.values()}
    result.update(pass_all=False,phase_rows=[],cleanup_rows=[],display_rows=[],collision_rows=[],owner_direction_rows=[])
    def fixture(action=0xC3,tick=10.,port=0):
        return world_fixture(s,action,tick,port)
    for port in range(4):
        for action in range(0xC1,0xC6):
            for tick in(-1.,0.,8.75,9.,13.75,14.,27.,30.):
                active=dict(group='phase',port=port,action=action,tick=tick)
                c=fixture(action,tick,port);c.float_at(C.FP+0x18,1.)
                c.run(native_labels['main_'],a0=C.O)
                enabled=9<=tick<14
                if (c.read(C.FP+0x850)==native_labels['reflector'])!=enabled or bool(c.read(C.FP+0x18C)&0x04000000)!=enabled:
                    raise ValueError('Exact physical/reflection[9,14) native-main phase differs')
                result['phase_rows'].append(dict(**active,active=enabled,native_finite_main_executed=True))
    for previous in(0,case.label('cleanup_')):
        for tick in(9.,14.):
            active=dict(group='cleanup',prior=previous,tick=tick)
            c=fixture(tick=9.);c.write(C.FP+0xA0C,previous);c.float_at(C.FP+0x18,1.)
            c.run(native_labels['main_'],a0=C.O)
            callback=c.read(C.FP+0xA0C)
            for i in range(4):c.write(C.FP+0x17C+4*i,0x771100+i)
            c.run(callback,a0=C.O)
            expected=case.label('cleanup_') if previous else 0
            if c.read(C.FP+0x850) or c.read(C.FP+0x18C)&0x04000000 or c.read(C.FP+0xA0C)!=expected:
                raise ValueError('Own descriptor cleanup/prior callback restoration differs')
            flags=[c.read(C.FP+0x17C+4*i)for i in range(4)]
            if flags!=([0]*4 if previous else [0x771100+i for i in range(4)]):raise ValueError('Retained B flags changed outside its explicit predecessor cleanup')
            result['cleanup_rows'].append(dict(**active,prior_callback_restored=True,old_flags=flags))
    for foreign in('descriptor','cleanup','GObj_FP','FP_backlink','kind','status'):
        c=fixture();active=dict(group='foreign_main',mutation=foreign)
        if foreign=='descriptor':c.write(C.FP+0x850,0x8101E000);c.write(C.FP+0x18C,0xA55A1234)
        elif foreign=='cleanup':c.write(C.FP+0xA0C,0x800D8CCC)
        elif foreign=='GObj_FP':c.write(C.O+0x84,C.OFP)
        elif foreign=='FP_backlink':c.write(C.FP+4,C.OTHER)
        elif foreign=='kind':c.write(C.FP+8,0)
        else:c.write(C.FP+0x24,0xE4)
        c.float_at(C.FP+0x18,1.);write_start=len(c.writes)
        c.run(native_labels['main_'],a0=C.O)
        if foreign=='descriptor':
            if (c.read(C.FP+0x850),c.read(C.FP+0x18C))!=(0x8101E000,0xA55A1234):raise ValueError('Foreign reflector/flags overwritten')
        elif foreign=='cleanup':
            if c.read(C.FP+0xA0C)!=0x800D8CCC or c.read(C.FP+0x850):raise ValueError('Foreign status cleanup overwritten')
        elif any(C.FP<=address<C.FP+0xC00 for address,size in c.writes[write_start:]):
            raise ValueError('Stale main wrote into foreign actor/status')
        result['cleanup_rows'].append(dict(**active,foreign_state_preserved=True))

    # Direct native render is a sink; every borrow and restoration boundary
    # is observed, including recursive, part replacement and model changes.
    for lod in('HIGH','LOW'):
        for port in range(4):
            for tick in(-1.,0.,2.75,3.,9.,14.,26.75,27.,30.):
                c=fixture(tick=tick,port=port);seen=[];default=BASE+constants[lod+'_HAND_DL'];c.write(C.HAND+0x50,default)
                c.traps[0x800F293C]=lambda state:seen.append(state.read(C.HAND+0x50))
                c.run(native_labels['display_'],a0=C.O)
                expected=BASE+constants['HAND_HURL']if 3<=tick<27 else default
                if seen!=[expected] or c.read(C.HAND+0x50)!=default:
                    raise ValueError('Actual high/low visibility[3,27)/synchronous restoration differs')
                result['display_rows'].append(dict(LOD=lod,port=port,tick=tick,draw_DL=seen[0],restored=True))
    mutations=('FP_backlink','GObj_FP','kind','model_base','hand_pointer','root_pointer','hand_owner','root_owner','hand_DL','root_DL','high_descriptor','low_descriptor','stamp','status','recursive')
    for mutation in mutations[:13]:
        active=dict(group='pre_draw_guard',mutation=mutation);c=fixture();seen=[]
        if mutation=='FP_backlink':c.write(C.FP+4,C.OTHER)
        elif mutation=='GObj_FP':c.write(C.O+0x84,C.OFP)
        elif mutation=='kind':c.write(C.FP+8,0)
        elif mutation=='model_base':c.write(case.model_slot,0)
        elif mutation=='hand_pointer':c.write(C.FP+0x928,C.HAND+0x100)
        elif mutation=='root_pointer':c.write(C.FP+0x8F8,C.ROOT_NODE+0x100)
        elif mutation=='hand_owner':c.write(C.HAND+4,C.OTHER)
        elif mutation=='root_owner':c.write(C.ROOT_NODE+4,C.OTHER)
        elif mutation=='hand_DL':c.write(C.HAND+0x50,BASE+0x100)
        elif mutation=='root_DL':c.write(C.ROOT_NODE+0x50,BASE+0x100)
        elif mutation=='high_descriptor':c.write(BASE+constants['HIGH_HAND_FIELD'],0)
        elif mutation=='low_descriptor':c.write(BASE+constants['LOW_HAND_FIELD'],0)
        else:c.write(BASE+constants['STAMP_OFFSET'],0)
        start=len(c.writes);c.traps[0x800F293C]=lambda state:seen.append(state.read(C.HAND+0x50))
        c.run(native_labels['display_'],a0=C.O)
        if len(seen)!=1 or seen[0]==BASE+constants['HAND_HURL'] or any(address in(C.HAND+0x50,C.ROOT_NODE+0x50)for address,size in c.writes[start:]):
            raise ValueError('Failed model/anatomy/ownership guard borrowed a foreign joint')
        result['display_rows'].append(dict(**active,no_borrow_or_stale_write=True))
    for mutation in mutations:
        active=dict(group='post_draw_ownership',mutation=mutation);c=fixture();after=[];seen=[]
        def draw(state):
            seen.append(state.read(C.HAND+0x50))
            if mutation=='FP_backlink':state.write(C.FP+4,C.OTHER)
            elif mutation=='GObj_FP':state.write(C.O+0x84,C.OFP)
            elif mutation=='kind':state.write(C.FP+8,0)
            elif mutation=='model_base':state.write(case.model_slot,0)
            elif mutation=='hand_pointer':state.write(C.FP+0x928,C.HAND+0x100)
            elif mutation=='root_pointer':state.write(C.FP+0x8F8,C.ROOT_NODE+0x100)
            elif mutation=='hand_owner':state.write(C.HAND+4,C.OTHER)
            elif mutation=='root_owner':state.write(C.ROOT_NODE+4,C.OTHER)
            elif mutation=='hand_DL':state.write(C.HAND+0x50,BASE+0x100)
            elif mutation=='root_DL':state.write(C.ROOT_NODE+0x50,BASE+0x100)
            elif mutation=='high_descriptor':state.write(BASE+constants['HIGH_HAND_FIELD'],0)
            elif mutation=='low_descriptor':state.write(BASE+constants['LOW_HAND_FIELD'],0)
            elif mutation=='stamp':state.write(BASE+constants['STAMP_OFFSET'],0)
            elif mutation=='status':state.write(C.FP+0x24,0xE4)
            elif len(seen)==1:
                saved=(state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition)
                state.run(native_labels['display_'],a0=C.O)
                state.r[:],state.f[:],state.hi,state.lo,state.condition=saved
            after.append(len(state.writes))
        c.traps[0x800F293C]=draw;c.run(native_labels['display_'],a0=C.O)
        if mutation in('status','recursive'):
            if c.read(C.HAND+0x50)!=BASE+constants['HIGH_HAND_DL']:raise ValueError('Still-owned borrow was not restored')
        elif any(address==C.HAND+0x50 for address,size in c.writes[after[-1]:]):
            raise ValueError('Stale draw restored through replaced model/anatomy/owner/DL')
        result['display_rows'].append(dict(**active,actual_draw_boundary_count=len(seen),post_draw_ownership_respected=True))

    # Actual native ellipsoid code receives inverse full animated hand FK,
    # actual facing/top Size, and actual axis scales. All active source and
    # packed head points are transformed to world first; identity tests do
    # not stand in for these native-axis/Size tests.
    for facing in(-1,1):
        for factor in(.5,1.,1.5):
            size=geometry['default_actor_size']*factor
            for row in geometry['actual60_active_source_head_rows']:
                active=dict(group='native_collision',facing=facing,Size_factor=factor,slot=row['slot'],tick=row['tick'])
                c=fixture(tick=row['tick']);desc=native_labels['reflector'];r=fit['reflector']
                hand=np.asarray(worlds(profile,binary_by_slot[row['slot']],row['tick'])[12],float)
                top=np.asarray(local([0,facing*math.pi/2,0,100,-40,70,size,size,size]),float)
                world=top@hand;inverse=np.linalg.inv(world)
                for i in range(4):
                    for j in range(4):c.float_at(MATRIX+i*16+j*4,float(inverse[j,i]))
                scales=np.linalg.norm(world[:3,:3],axis=0)
                for i in range(3):c.float_at(SCALE+i*4,float(scales[i]))
                sp=c.r[29]
                for off,val in((0x10,MATRIX),(0x14,desc+8),(0x18,desc+20),(0x1C,SCALE),(0x20,2),(0x24,0),(0x28,0)):c.write(sp+off,val)
                def collide(point,previous=None,hitsize=0):
                    a=world@np.asarray([*point,1.]);b=world@np.asarray([*(point if previous is None else previous),1.])
                    for i in range(3):c.float_at(POINT+4*i,float(a[i]));c.float_at(PREV+4*i,float(b[i]))
                    c.r[4:8]=[POINT,PREV,float_word(hitsize),3 if previous is not None else 1]
                    c.run(0x800EE750,limit=20000)
                    return bool(c.r[2])
                points=geometry['head_native_points']+row['source_head_in_actual_native_hand_local']
                for point in points:
                    if not collide(point):raise ValueError('Actual native transformed collision excludes measured head vertex '+str(point))
                outside=[p for p in geometry['shaft_and_grip_native_points'] if sum(((x-y)/z)**2 for x,y,z in zip(p,r['center'],r['radii']))>1.5**2]
                if not outside:raise ValueError('Actual grip/shaft outside control absent')
                for point in outside:
                    if collide(point):raise ValueError('Head reflector includes measured behind-head shaft/grip point')
                lo=list(r['center']);hi=list(lo);lo[0]-=r['radii'][0]*2;hi[0]+=r['radii'][0]*2
                if not collide(hi,lo,2):raise ValueError('Actual native swept reflector collision missed crossing projectile')
                result['collision_rows'].append(dict(**active,actual_native_head_points=len(points),actual_behind_head_shaft_misses=len(outside),native_swept_crossing=True,world_axis_scales=list(map(float,scales))))

    # Native reflected hit record/owner/stat flags and ordinary NONE facing
    # direction. Owner is preserved after our finite action cleans up.
    for facing in(-1,1):
        for damage in(12,24,25):
            c=fixture();active=dict(group='owner_direction',facing=facing,damage=damage)
            c.write(C.FP+0x850,native_labels['reflector']);c.write(C.FP+0x44,facing)
            c.write(C.WP+4,C.W);c.float_at(C.TOP+0x1C,-100);c.float_at(C.WTOP+0x1C,100)
            c.write(C.FP+0x28E,0x1234,2);c.write(C.FP+0x290,0x5678,2)
            c.write(C.WP+0x104,damage);c.float_at(C.WP+0x108,1.)
            c.r[4:8]=[C.WP,C.WP+0x100,C.FP,C.O];c.run(0x800E31B4)
            overloaded=damage>fit['reflector']['damage_resist']
            if c.read(C.WP+0x214)!=C.O or not c.read(C.WP+0x218,1)&0x20:
                raise ValueError('Real native reflector-hit owner/stat record differs')
            if bool(c.read(C.FP+0x7D8))!=overloaded or c.read(C.WP+0x254)!=(0 if overloaded else C.O):
                raise ValueError('Native ordinary resistance/overload ownership differs')
            c.float_at(C.WP+0x20,-25.);c.r[4:6]=[C.WP,C.FP];c.run(0x801680EC)
            if c.float_at(C.WP+0x20)!=25*facing:raise ValueError('Native NONE direction does not use own facing')
            owner=c.read(C.WP+0x254)
            c.write(C.FP+0xA0C,native_labels['cleanup_empty_']);c.run(native_labels['cleanup_empty_'],a0=C.O)
            if c.read(C.WP+0x254)!=owner or c.read(C.FP+0x850):raise ValueError('Action cleanup changed already-reflected projectile lifetime/owner')
            result['owner_direction_rows'].append(dict(**active,native_overload_recorded=overloaded,owner_after_cleanup=owner,reflected_world_velocity=25*facing))
    if tuple(len(result[n])for n in('phase_rows','cleanup_rows','display_rows','collision_rows','owner_direction_rows'))!=(160,10,100,360,6):
        raise ValueError('Complete actual160 phase/10 cleanup/100 high-low and pre-post draw/360 world-collision/6 owner records required')
    result.update(pass_all=True,actual19_File_context=True,boundaries=['Native actual compiled main/display/cleanup and native ellipsoid collision execute','Native draw is a sink with explicit before/after ownership observations; no GPU claim','World and inverse cache are supplied from actual decoded new File matrices; both facings and Size variants tested','Native reflector hit owner record/NONE velocity and cleanup execute; manager routes are a separate case'])


def routes(s,result):
    geometry,fit,constants=inputs(s);profile=s.profile;size=s.size;case=s;native_labels=labels(s)
    binary_by_slot={r['slot']:r['binary']for r in s.rows.values()}
    passed={'fit':fit,'display_constants':constants};result.update(pass_all=False,dispatch_rows=[],manager_rows=[],overload_rows=[])
    if (case.rom.word(0x801494F4),case.rom.word(0x801494F8))!=(0x0C009A70,0x2404000F):raise ValueError('Exact original ShieldBreak audio JAL/delay/resource required')
    def fixture(facing,slot,tick,can_reflect,damage):
        action=STUDY[slot]['native_actions'][0];c=world_fixture(s,action,tick,facing=facing)
        s.capture_active=dict(group='actual_compiled_reflection_routes',facing=facing,slot=slot,tick=tick,can_reflect=can_reflect,damage=damage)
        c.write(FP+0xC,2,1);c.write(FP+0xD,3,1);c.write(FP+0x12,6,1);c.write(FP+0x18,9);c.write(FP+0xB4C,2)
        c.write(FP+0x34,55);c.write(FP+0x5BC,0)
        c.run(native_labels['main_'],a0=O,limit=240000)
        if (c.read(FP+0x850)==native_labels['reflector'])!=(9<=tick<14):raise ValueError('Actual compiled reflector phase differs')
        matrix=np.asarray(local([0,facing*math.pi/2,0,0,0,0,size,size,size]))@np.asarray(worlds(profile,binary_by_slot[slot],tick)[12])
        c.map(CACHE,bytes(0x200));cache(c,HAND,CACHE,matrix)
        center=matrix@np.asarray([*fit['reflector']['center'],1.])
        c.write(W+4,0);c.write(WP+0x100,1);c.write(WP+0x104,damage);c.float_at(WP+0x108,1.)
        c.float_at(WP+0x128,2.);c.write(WP+0x144,1,1);c.write(WP+0x148,4 if can_reflect else 0,1);c.write(WP+0x150,1)
        for off in(0x154,0x160):
            for i in range(3):c.float_at(WP+off+i*4,float(center[i]))
        c.write(WP+0x268,17);c.float_at(WP+0x20,-25.);c.write(WP+0x290,case.rom.word(case.label('spear_projectile')+44))
        c.map(0x80046704,struct.pack('>I',W));c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10));c.map(0x801311A0,bytes(32))
        return c
    for facing in(-1,1):
        for slot in('HURLEY_HIGH','HURLEY_MID','HURLEY_LOW'):
            for tick in(8.75,9.,13.75,14.):
                for can_reflect in(False,True):
                    active=dict(group='actual_search_dispatch',facing=facing,slot=slot,tick=tick,can_reflect=can_reflect)
                    c=fixture(facing,slot,tick,can_reflect,12)
                    c.run(0x800E4ED4,a0=C.O,limit=180000)
                    expected=can_reflect and 9<=tick<14
                    if bool(c.read(C.WP+0x254))!=expected or bool(c.read(C.WP+0x218,1)&0x20)!=expected:
                        raise ValueError('Actual native broad-phase/can_reflect/finite dispatch differs')
                    result['dispatch_rows'].append(dict(**active,actual_hit_search_ran=True,actual_reflected_hit_record=expected,
                        actual_original_attributes_broad_phase=True,reflection_only_no_hurt_collision_fixture=True))
                    if not expected:continue
                    c.run(0x80166BE4,a0=C.W,limit=180000)
                    if (c.read(C.WP+8),c.read(C.WP+0x254),c.read(C.WP+0x268))!=(C.O,0,17) or c.float_at(C.WP+0x20)!=25*facing:
                        raise ValueError('Actual projectile manager did not transfer owner/clear transient hit/retain lifetime and NONE direction')
                    if [c.read(C.WP+off,1)for off in(0x10,0x11,0x12)]!=[2,3,6] or c.read(C.WP+0x14)!=9 or c.read(C.WP+0x2BC)!=2:
                        raise ValueError('Actual manager did not copy new owner team/port/handicap/player/display roles')
                    # Leaving the action must not revoke already transferred
                    # projectile ownership or reset its remaining lifetime.
                    callback=c.read(C.FP+0xA0C);c.run(callback,a0=C.O)
                    c.run(case.label('spear_projectile_main_'),a0=C.W,limit=180000)
                    if c.read(C.WP+8)!=C.O or c.read(C.WP+0x268)!=16 or c.read(C.FP+0x850):
                        raise ValueError('Actual finite projectile lifetime/owner survives source action cleanup incorrectly')
                    result['manager_rows'].append(dict(**active,actual_manager_owner=C.O,transient_reflect_gobj_cleared=True,
                        actual_spear_callback_none_direction=25*facing,lifetime_before_after=[17,16],
                        actual_reflected_damage=c.read(C.WP+0x104),owner_survives_action_cleanup=True))

    for facing in(-1,1):
        for damage in(24,25):
            active=dict(group='native_overload',facing=facing,damage=damage)
            c=fixture(facing,'HURLEY_MID',10.,True,damage);c.run(0x800E4ED4,a0=C.O,limit=180000)
            if bool(c.read(C.FP+0x7D8))!=(damage==25):raise ValueError('Actual search/stat resistance threshold differs')
            # Explicit AV effect sink only; real shield-break constructor,
            # native point lookup, native SetAir and cleanup route continue.
            effects=[];sounds=[];c.traps[0x8010155C]=lambda state:effects.append(tuple(state.r[4:6]))
            def audio_submission(state):
                if (state.pc,state.r[31],state.r[4])!=(0x800269C0,0x801494FC,0xF):
                    raise ValueError('Undeclared audio device caller/resource '+str((hex(state.pc),hex(state.r[31]),hex(state.r[4]))))
                sounds.append(dict(caller_return=hex(state.r[31]),original_FGM_ID=state.r[4],device_submission_only=True))
                state.r[2]=0 # no audio-player allocation supplied by this fixture
            c.traps[0x800269C0]=audio_submission
            before=len(c.status_requests);c.run(0x800E61EC,a0=C.O,limit=240000)
            if damage==25:
                if len(c.status_requests)!=before+1 or c.read(C.FP+0x850) or c.read(C.FP+0x18C)&0x04000000 or not effects or len(sounds)!=1:
                    raise ValueError('Native overload did not enter actual finite shield-break status/owned cleanup')
            elif len(c.status_requests)!=before or effects or sounds:
                raise ValueError('Ordinary NONE24 acquired a recoil/overload status')
            if c.read(C.FP+0x7D8):raise ValueError('Native frame did not clear consumed overload record')
            result['overload_rows'].append(dict(**active,actual_native_frame_params=True,new_native_statuses=c.status_requests[before:],
                native_reflect_damage_consumed=True,explicit_AV_effect_calls=len(effects),explicit_audio_submission_calls=sounds,ordinary_NONE_has_no_recoil=damage==24))
    if tuple(len(result[n])for n in('dispatch_rows','manager_rows','overload_rows'))!=(48,12,4):raise ValueError('Complete actual48 dispatch/12 manager/4 overload rows required')
    result.update(pass_all=True,actual19_File_context=True,actual_inherited_ShieldBreak_File=s.native_end_rows[0x9E]['file'],actual_ShieldBreak_NULL_slots=[3,9,15,18,20,23],boundaries=['Actual compiled runtime and existing hook are used, no prospective code payload','Native broad phase/can_reflect/collision/hit stats/manager/old spear callback/finite owner lifetime execute','Native overload constructor/SetAir/cleanup execute; actual captured inherited File loading is supplied with six real NULLs','Only original effect AV submission and exact ShieldBreak audio caller/resource0F are serviced'])


def victim(s,result):
    case=s;BATTLE=VICTIM_BATTLE;result.update(pass_all=False,rows=[])
    stock=struct.unpack_from('>I',case.rom.data,0x92610)[0];stock_main=bytes(s.table[case.rom.word(stock)].extract('data'));offset=case.rom.word(stock+0x60);stock_attrs=stock_main[offset:offset+0x348]
    if len(stock_attrs)!=0x348:raise ValueError('Actual stock-kind0 victim attributes required')
    for facing in (-1,1):
        for slot,row in STUDY.items():
            tick=row['markers']['HIT_ON'];action=row['native_actions'][0]
            binding=s.rows[action]
            for control in ('head_shaft_overlap','shaft_only','miss'):
                active=dict(facing=facing,slot=slot,tick=tick,control=control)
                c=actual_body(s,action,facing);s.capture_active=active
                for _ in range(tick):c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000)
                matrix=np.asarray(local([0,facing*math.pi/2,0,0,0,0,case.size,case.size,case.size]))@np.asarray(worlds(case.profile,binding['binary'],tick)[12])
                c.map(ACACHE,bytes(0x200));cache(c,NODES+12*0x100,ACACHE,matrix)
                centers=[];radii=[]
                for i in range(4):
                    h=FP+0x294+i*0xC4
                    if c.read(h)!=1 or (c.read(h+4),c.read(h+8),c.read(h+12),c.read(h+0x10))!=(0,16,12 if i==0 else 8,0):raise ValueError('Actual native new4 group0/body16/12+8 parsed event differs')
                    for axis in range(3):c.write(h+0x44+axis*4,c.read(h+0x18+axis*4))
                    c.r[5]=h+0x44;c.run(0x800EDF24,a0=NODES+12*0x100,limit=160000)
                    centers.append(np.asarray([c.float_at(h+0x44+k*4)for k in range(3)]));radii.append(c.float_at(h+0x24))
                    # Explicit fresh-transfer position finalization; no
                    # swept travel or full battle frame is claimed here.
                    c.write(h,2)
                    for axis in range(3):c.write(h+0x50+axis*4,c.read(h+0x44+axis*4))
                if control=='head_shaft_overlap':
                    delta=centers[1]-centers[0];distance=float(np.linalg.norm(delta));lo=max(0.,distance-radii[1]+2.);hi=min(distance,radii[0]-2.)
                    if lo>=hi:raise ValueError('Measured native head/first shaft have no genuine overlap control')
                    point=centers[0]+delta/distance*((lo+hi)/2);expected=12;expected_index=0
                elif control=='shaft_only':point=centers[3];expected=8;expected_index=next(i for i in range(1,4)if np.linalg.norm(point-centers[i])<radii[i])
                else:point=centers[0]+np.asarray([0,0,1.])*10000;expected=0;expected_index=None
                c.map(V,bytes(0x100));c.map(VFP,bytes(0xC00));c.map(VT,bytes(0x100));c.map(VCACHE,bytes(0x200));c.map(VATTR,stock_attrs)
                c.write(V+0x84,VFP);c.write(V+0x74,VT);c.write(VFP+4,V);c.write(VFP+8,0);c.write(VFP+0xC,1,1);c.write(VFP+0xD,1,1)
                c.write(VFP+0x9C8,VATTR);c.float_at(VFP+0x81C,1.);c.write(VFP+0x8E8,VT);c.write(VT+4,V)
                for off in (0x5AC,0x5B4,0x5B8,0x5BC):c.write(VFP+off,1)
                c.write(VFP+0x5BC+4,4);c.write(VFP+0x5BC+8,VT)
                for axis in range(3):c.float_at(VT+0x1C+axis*4,float(point[axis]));c.float_at(VFP+0x5BC+0x20+axis*4,1.)
                vm=np.eye(4);vm[:3,3]=point;cache(c,VT,VCACHE,vm)
                c.write(O+4,V);c.write(V+4,0);c.map(0x800466FC,struct.pack('>I',O))
                c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10))
                # Exact native player0 stale/stat fields and player1 damage
                # fields, witnessed by EA614/EA98C stride0x74 instructions.
                for off,n in ((0x54,4),(0x7C,20),(0xD0,4),(0xE4,8)):c.map(BATTLE+off,bytes(n))
                c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28))
                av=[];ann=case.labels['PokemonAnnouncer.toggle_announcer_'];clang=case.labels['PokemonAnnouncer.clang_announcement_']
                def announcer(state):
                    if state.r[31]!=clang+0x10:raise ValueError('Unexpected announcer AV caller')
                    state.r[2]=1
                c.traps[ann]=announcer
                original=case.labels['Command.set_hitbox_fgm_.apply_fgm_._original']
                def sound(state):
                    if state.r[31]!=original+8:raise ValueError('Unexpected impact audio submission caller')
                    h=FP+0x294+(0 if expected_index is None else expected_index)*0xC4;flags=state.read(h+0x3C,2);kind=(flags>>9)&15;level=(flags>>13)&7
                    if kind>=8 or level>=3:raise ValueError('Actual hit sound descriptor outside original table')
                    wanted=struct.unpack('>H',case.rom.block(0x80128D00+kind*6+level*2,2))[0]
                    if state.r[4]!=wanted:raise ValueError('Original parsed impact audio resource differs')
                    av.append(dict(caller_return=hex(state.r[31]),actual_original_resource=wanted));state.r[2]=0
                c.traps[0x800C8654]=sound
                overlaps=[]
                for i in range(4):c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=FP+0x294+i*0xC4,limit=180000);overlaps.append(bool(c.r[2]))
                if (control=='head_shaft_overlap'and not all(overlaps[:2]))or(control=='shaft_only'and overlaps[0])or(control=='miss'and any(overlaps)):raise ValueError('Actual native collision control geometry differs')
                queues=[]
                for _ in range(2):c.run(0x800E4870,a0=V,limit=250000);queues.append(c.read(VFP+0x7F0))
                if queues!=[expected,expected] or c.read(FP+0x7B0)!=expected or c.read(0x801311C0)!=bool(expected):raise ValueError('Actual victim queue/head priority/shared group once differs')
                if [c.read(BATTLE+off)for off in (0x54,0xD0,0xE4,0xE8)]!=[expected,expected,expected,int(bool(expected))]:raise ValueError('Actual native player damage/combo statistics differ')
                if len(av)!=bool(expected):raise ValueError('Impact AV submission count differs from actual unique hit')
                if expected and c.read(0x801311C8+4)!=FP+0x294+expected_index*0xC4:raise ValueError('Actual hit log does not attribute first native head/shaft')
                result['rows'].append(dict(**active,actual_native_sphere_rectangle_overlaps=overlaps,actual_victim_damage_queue=queues,actual_native_attack_damage=c.read(FP+0x7B0),actual_hitlog_count=c.read(0x801311C0),actual_first_hit_index=expected_index,actual_player_statistics=True,actual_native_stale_queue=True,explicit_AV_calls=av))
    if len(result['rows'])!=24:raise ValueError('Complete actual24 victim controls required')
    import hashlib
    result.update(pass_all=True,actual19_File_context=True,stock_victim_attributes_sha256=hashlib.sha256(stock_attrs).hexdigest(),boundaries=['Actual captured new File playback/parser/point/search/collision/damage queue/hitlog/stale/stat/group execute','One stock-kind0 normal1-unit hurtbox, fresh-transfer current=previous position and fresh unstaled attack input are supplied','Only exact original native impact audio resource and announcer AV toggle are serviced','No battle-frame/knockback response/GPU/manual gameplay claim'])
