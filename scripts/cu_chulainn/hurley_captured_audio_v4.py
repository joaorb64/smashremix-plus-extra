"""Owned captured case05 audio declaration adapter; physical routes stay exact.

The original six test methods and original routes helper bytes remain frozen.
Only the observed retained9E VOICE plus original constructor audio enumeration,
positive exact sequence/count and truthful boundary description differ here.
"""
from scripts.cu_chulainn.hurley_capture_checks import *
from scripts.cu_chulainn.hurley_compiled import sha
from pathlib import Path

BASE_ROUTES_SHA='f0dddec58cecba388bba2c9b981ecbc37b8bed1b8bce9a04b33a4de15b3f1e53'

def verified_captured_voice(subject):
    if sha(Path(__file__).with_name('hurley_capture_checks.py'))!=BASE_ROUTES_SHA:
        raise ValueError('Exact unchanged base physical/case05 helper required')
    row=subject.native_end_rows[0x9E]
    offset=row['event']+16
    if subject.motion[offset:offset+4]!=bytes.fromhex('4400015f') or (subject.rom.word(0x800E8104),subject.rom.word(0x800E8108))!=(0x0C009A70,0x30A4FFFF):
        raise ValueError('Actual retained native VOICE015F command/caller ANDI required')
    return dict(fgm=0x15F,actual_motion_offset=offset,actual_command='4400015F',caller_return='0x800E810C')

def routes(s,result):
    voice=verified_captured_voice(s)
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
                if (state.pc,state.r[31],state.r[4])not in((0x800269C0,0x801494FC,0xF),(0x800269C0,0x800E810C,voice['fgm'])) or state.read(FP+0x24)!=0x9E:
                    raise ValueError('Undeclared exact captured-event/constructor audio caller/resource '+str((hex(state.pc),hex(state.r[31]),hex(state.r[4]))))
                sounds.append(dict(caller_return=hex(state.r[31]),original_FGM_ID=state.r[4],device_submission_only=True))
                state.r[2]=0 # no audio-player allocation supplied by this fixture
            c.traps[0x800269C0]=audio_submission
            before=len(c.status_requests);c.run(0x800E61EC,a0=C.O,limit=240000)
            if damage==25:
                if len(c.status_requests)!=before+1 or c.read(C.FP+0x850) or c.read(C.FP+0x18C)&0x04000000 or not effects or [(r['caller_return'],r['original_FGM_ID'])for r in sounds]!=[('0x800e810c',voice['fgm']),('0x801494fc',0xF)]:
                    raise ValueError('Native overload did not enter actual finite shield-break status/owned cleanup')
            elif len(c.status_requests)!=before or effects or sounds:
                raise ValueError('Ordinary NONE24 acquired a recoil/overload status')
            if c.read(C.FP+0x7D8):raise ValueError('Native frame did not clear consumed overload record')
            result['overload_rows'].append(dict(**active,actual_native_frame_params=True,new_native_statuses=c.status_requests[before:],
                native_reflect_damage_consumed=True,explicit_AV_effect_calls=len(effects),explicit_audio_submission_calls=sounds,ordinary_NONE_has_no_recoil=damage==24))
    if tuple(len(result[n])for n in('dispatch_rows','manager_rows','overload_rows'))!=(48,12,4):raise ValueError('Complete actual48 dispatch/12 manager/4 overload rows required')
    result.update(pass_all=True,actual19_File_context=True,actual_inherited_ShieldBreak_File=s.native_end_rows[0x9E]['file'],actual_ShieldBreak_NULL_slots=[3,9,15,18,20,23],boundaries=['Actual compiled runtime and existing hook are used, no prospective code payload','Native broad phase/can_reflect/collision/hit stats/manager/old spear callback/finite owner lifetime execute','Native overload constructor/SetAir/cleanup execute; actual captured inherited File loading is supplied with six real NULLs','Only original effect AV submission and exact original captured VOICE015F/ShieldBreak constructor000F audio devices are serviced'])

