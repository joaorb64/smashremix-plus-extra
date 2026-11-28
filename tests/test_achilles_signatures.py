"""Captured native charge/reflector/damage/renderer ABI; no emulator claim.

Status/animation loading, terrain and renderer display-list IO are explicit
boundaries. Native stale queue, attack event parsing, Size hitbox/damage code,
special sphere collision, reflector ownership/stats, direction and fog RGBA
calculation execute actual captured instructions.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from scripts.achilles.signature_data import TIMINGS,ANGER_MULTIPLIERS,ANGER_COLORS,move_data,artifact_digest,anger_tier
from scripts.achilles.native_audit import display_triangles,shaft_spheres,worlds,transform
from scripts.achilles.attack_data import ATTACKS
from scripts.achilles.combat_data import COMBAT,AERIALS
from scripts.achilles.recovery_data import RECOVERY
from scripts.achilles.identity_data import IDENTITY
from scripts.achilles.identity_build_contract import identity_branch
from scripts.blitz_humanoid.profile import target,chain
from blitz_mips import CompiledRom,Mips,symbols,float_word,word_float,signed

CONFIG=None
O,FP,OTHER,OFP,ATTR,BATTLE,SCRIPT,TOP,WTOP,W,WP,MATRIX,POINT,SCALE,PARTS,HAND=(0x81000000+i*0x1000 for i in range(16))


class AchillesRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Actual resident syVectorMag3D at ROM0x19B7C. Native sphere path
        # calls it and actual resident sqrtf; no vector/collision stub.
        if 0x80018f7c<=address<0x80018fbc:return address-0x7ffff400
        return CompiledRom.offset(address)


class AchillesMips(Mips):
    """Native Size cvt.w.s uses the default round-to-nearest-even FCSR."""
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==17 and (word>>21)&31==16 and word&63==36:
            self.pc=pc;self.f[(word>>6)&31]=round(word_float(self.f[(word>>11)&31]))&0xffffffff
        else:super().ordinary(pc)


class AchillesDataTests(unittest.TestCase):
    def test_explicit_native_new_action_allocation_cannot_silently_underflow(self):
        source=(ROOT/'extra_characters/Achilles/main.asm').read_text()
        self.assertEqual(len(re.findall(r'Character\.add_new_action\(ACHILLES,',source)),10)
        self.assertIn('Character.ACHILLES_NEW_ACTION_SLOTS != 10',source)
    def test_actual_native_display_decoder_preserves_all_source_triangles_and_returns(self):
        package=ROOT/'extra_characters/Achilles';profile=json.loads((package/'profile.json').read_text());model=(package/'character.bin').read_bytes()
        total=0;expected={'pelvis','spine','neck','head','upper_arm.L','forearm.L','hand.L','upper_arm.R','forearm.R','hand.R','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
        for joint in profile['joints']:
            field=profile['descriptor']['high_offset']+joint['index']*44+4
            if field in set(chain(model,4)):
                start=target(model,field)
                if struct.unpack_from('>I',model,start)[0]>>24==0xdf:
                    self.assertNotIn(joint['name'],expected)
                else:
                    self.assertIn(joint['name'],expected);total+=len(display_triangles(model,start))
        self.assertEqual(total,2383)

    def test_bounded_anger_tiers_and_physical_grouped_spear_events(self):
        self.assertEqual([anger_tier(n) for n in (-1,0,49,50,99,100,149,150,999)], [0,0,0,1,1,2,2,3,3])
        clips={s:dict(report=dict(duration_ticks=n,source_fps=60,source_start=0,loop='HOLD' in s),markers=list(m.items())) for s,(n,m) in TIMINGS.items()}
        geometry=dict(spear=dict(hitboxes=[dict(center=(0,0,i*100),radius=90) for i in range(4)]),shield=dict(center=(1,2,3),radius=100))
        data=move_data(clips,geometry)
        self.assertIn(b'dh 0,Reflect.reflect_type.NONE',data);self.assertNotIn(b'CUSTOM',data)
        self.assertEqual(data.count(b'Moveset.HITBOX(16,'),12);self.assertIn(b'0,75,35,0,2)',data)
        clips['SPEAR_RELEASE_AIR']['markers']=[('HIT_ON',5),('HIT_OFF',10)]
        with self.assertRaisesRegex(ValueError,'markers'):move_data(clips,geometry)

    def test_entire_long_shaft_surface_has_continuous_three_sphere_coverage(self):
        points=[(x,y,z) for x,y in ((-3,0),(0,3),(3,0),(0,-3)) for z in (-240,640)]
        boxes,proof=shaft_spheres(points)
        for z in range(-240,641):
            for x,y in ((-3,0),(0,3),(3,0),(0,-3)):
                self.assertLessEqual(min(math.dist((x,y,z),b['center'])-b['radius'] for b in boxes),0)
        self.assertLess(proof['radial_bound'],4)

    def test_installed_signature_hashes_decoded_actions_and_exact_actual_model(self):
        package=ROOT/'extra_characters/Achilles';manifest=json.loads((package/'source-manifest.json').read_text())
        identity=identity_branch(package,manifest)
        if manifest.get('schema') not in ('achilles-signature-source-export-v2','achilles-signature-attacks-source-export-v3','achilles-combat-source-export-v4','achilles-recovery-throws-source-export-v5','achilles-quiet-identity-source-export-v6'):self.skipTest('Reviewed signature stage not yet installed')
        for name,digest in manifest['generated_files'].items():self.assertEqual(artifact_digest(name,(package/name).read_bytes()),digest,name)
        self.assertTrue(manifest['original_baseline_model_exact']);self.assertEqual(set(manifest['animations']),set(TIMINGS)|(set(ATTACKS) if manifest.get('own_spear_normals') else set())|(set(COMBAT) if manifest.get('own_spear_combat') else set())|(set(RECOVERY) if manifest.get('own_recovery_throws') else set())|(set(IDENTITY) if identity else set()))
        profile=json.loads((package/'profile.json').read_text())
        for slot,(duration,markers) in TIMINGS.items():
            data=(package/'animations'/(slot+'.bin')).read_bytes()
            for tick in (0,duration//2,duration):self.assertEqual(len(worlds(profile,data,tick)),26)
        self.assertLessEqual(manifest['geometry']['spear_maximum_outside_native'],0)
        self.assertLessEqual(manifest['geometry']['shield_maximum_outside_native'],0)


@unittest.skipUnless(CONFIG,'Requires matching captured --rom and --symbols')
class AchillesCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build=json.loads((CONFIG.rom.parent/'build.json').read_text(encoding='utf-8-sig'))
        for path,key in ((CONFIG.rom,'rom_sha256'),(CONFIG.symbols,'symbols_sha256')):
            if hashlib.sha256(path.read_bytes()).hexdigest().lower()!=build[key].lower():raise AssertionError('Captured Achilles identity differs')
        snapshot=CONFIG.rom.parent/'source-inputs'
        cls.package=snapshot if snapshot.is_dir() else ROOT/'extra_characters/Achilles'
        cls.manifest=json.loads((cls.package/'source-manifest.json').read_text())
        if hashlib.sha256((cls.package/'source-manifest.json').read_bytes()).hexdigest()!=build['source_manifest_sha256']:raise AssertionError('Captured source manifest differs')
        cls.rom=AchillesRom(CONFIG.rom);cls.labels=symbols(CONFIG.symbols);cls.own_id=cls.rom.fighter_id(cls.labels['Character.ACHILLES_character_struct'])
        table=cls.labels['Character.ACHILLES_action_array'];params=cls.labels['Character.ACHILLES_param_array']
        cls.entries=[]
        for i in range(64):
            address=table+i*20;callback=cls.rom.word(address+4)
            if callback in {cls.labels['AchillesSpecials.'+s] for s in ('wind_main_','hold_main_','release_main_','shield_main_')}:
                parameter=params+(cls.rom.word(address)>>22)*12
                cls.entries.append((i+0xdc,callback,cls.rom.word(parameter),cls.rom.word(parameter+4),cls.rom.word(address+12),cls.rom.word(address+16)))
        cls.holds=[r[0] for r in cls.entries if r[1]==cls.labels['AchillesSpecials.hold_main_']]
        cls.releases=[r[0] for r in cls.entries if r[1]==cls.labels['AchillesSpecials.release_main_']]
        cls.reacts=[r[0] for r in cls.entries if r[1]==cls.labels['AchillesSpecials.shield_main_'] and r[0] not in (0xe6,0xe7)]
        if (len(cls.holds),len(cls.releases),len(cls.reacts))!=(2,6,2):raise AssertionError('Compiled owned phase bindings incomplete')
        cls.reflector=cls.labels['AchillesMovesData.shield_reflector']

    def label(self,name):return self.labels['AchillesSpecials.'+name]

    def fixture(self):
        c=AchillesMips(self.rom);c.map(O,bytes(0x12000));c.map(0x800466FC,struct.pack('>I',O));c.map(0x800A50E8,struct.pack('>I',BATTLE))
        c.map(0x801312F4,bytes(4));c.events=[];c.statuses=[]
        c.write(O,0x3e8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0xd,0,1)
        c.write(FP+0x24,0xe);c.write(FP+0x44,1);c.write(FP+0x9c8,ATTR);c.write(FP+0x8e8,TOP);c.write(ATTR+0xfc,255,1)
        c.write(OTHER,0x3e8);c.write(OTHER+0x84,OFP);c.write(OTHER+0x74,WTOP);c.write(OFP+4,OTHER);c.write(OFP+8,0);c.write(OFP+0xd,1,1)
        c.write(OFP+0x9c8,ATTR)
        c.write(FP+0x1b6,0x4000,2);c.write(FP+0x1bc,0x4000,2);c.write(FP+0x8e8+16*4,HAND);c.write(FP+0x8e8+10*4,HAND)
        c.map(self.labels['Size.multiplier_table'],struct.pack('>4f',1,1,1,1))
        # Native event parser initializes per-port hitbox-direction storage.
        # Keep real pointer table/code and the captured initial array bytes.
        direction=self.labels['Command.hitbox_direction_.apply_direction_.p1_hitbox_dir']
        c.map(direction,self.rom.block(direction,4*16))
        fgm=self.labels['Command.set_hitbox_fgm_.apply_fgm_.p1_hitbox_fgm']
        c.map(fgm,self.rom.block(fgm,4*8)) # actual four ports x four initialized0xFFFF sound slots
        for name in ('Command.set_hitbox_hitlag_mul.p1_hitbox','Command.set_hitbox_di_mul.p1_hitbox'):
            address=self.labels[name];c.map(address,self.rom.block(address,4*8))
        toggle=self.labels['Toggles.entry_charged_smashes'];c.map(toggle,self.rom.block(toggle,8));c.write(toggle+4,0)
        def status(cpu):
            actor=cpu.r[4];fp=cpu.read(actor+0x84);old=cpu.read(fp+0xa0c);action=cpu.r[5];frame=cpu.r[6]
            if old:cpu.run(old,a0=actor)
            cpu.run(0x800E8518,a0=actor) # real native hitbox reset at the status-loader boundary
            cpu.write(fp+0xa0c,0);cpu.write(fp+0x24,action);cpu.write(actor+0x78,frame)
            cpu.write(fp+0x18c,cpu.read(fp+0x18c)&~0x04000000);cpu.statuses.append(action)
        c.traps[0x800E6F24]=status # native animation/event loader boundary; lifecycle cleanup still executes
        def finish(cpu):
            old=cpu.read(FP+0xa0c)
            if old:cpu.run(old,a0=O)
            cpu.run(0x800E8518,a0=O)
            cpu.write(FP+0xa0c,0);cpu.write(FP+0x24,0xe if not cpu.read(FP+0x14c) else 0x1d);cpu.events.append('end')
        c.traps[0x800DEE54]=finish
        c.traps[0x800D8BB4]=lambda cpu:cpu.events.append('ground_physics')
        c.traps[0x800D90E0]=lambda cpu:cpu.events.append('air_physics')
        c.traps[0x800DDDDC]=lambda cpu:cpu.run(cpu.r[5],a0=cpu.r[4]) # deliberate floor loss
        c.traps[0x800DE6E4]=lambda cpu:cpu.run(cpu.r[5],a0=cpu.r[4]) # deliberate landing
        return c

    def tick(self,c,callback,tick):c.float_at(O+0x78,tick);c.run(self.label(callback),a0=O)

    def test_charge_latched_early_release_finite_hold_and_terminal_zero(self):
        c=self.fixture();c.run(self.label('spear_ground_'),a0=O);self.tick(c,'wind_main_',0)
        self.assertEqual(c.statuses,[0xe4]);c.write(FP+0x1bc,0,2);self.tick(c,'wind_main_',3)
        c.write(FP+0x1bc,0x4000,2);self.tick(c,'wind_main_',12);self.assertEqual(c.read(FP+0x24),self.releases[0])
        self.tick(c,'release_main_',0);self.assertNotIn('end',c.events)
        self.tick(c,'release_main_',2);self.tick(c,'release_main_',0);self.assertEqual(c.events.count('end'),1)
        self.tick(c,'release_main_',32);self.assertEqual(c.events.count('end'),1) # stale callback
        c=self.fixture();c.run(self.label('spear_air_'),a0=O);c.write(FP+0x14c,1);self.tick(c,'wind_main_',12)
        self.assertEqual(c.read(FP+0x24),self.holds[1])
        for n in range(60):
            c.write(FP+0x1c,n);self.tick(c,'hold_main_',n%12)
            if n<59:self.tick(c,'hold_main_',n%12);self.assertEqual(c.read(FP+0x17c),n+1)
        self.assertEqual((c.read(FP+0x17c),c.read(FP+0x24)),(60,self.releases[5]))
        self.tick(c,'release_main_',32);self.assertEqual(c.read(FP+0x17c),0)

    def test_charge_bands_all_ga_and_interruption_no_repeat_on_terrain(self):
        for charge,level in ((0,0),(29,0),(30,1),(59,1),(60,2),(999,2)):
            for ga in (0,1):
                c=self.fixture();c.run(self.label('spear_ground_'),a0=O);c.write(FP+0x17c,charge);c.write(FP+0x14c,ga)
                c.run(self.label('release_'),a0=O);self.assertEqual(c.read(FP+0x24),self.releases[level*2+ga])
                prior=(c.read(FP+0x24),c.read(FP+0x17c),tuple(c.statuses));c.float_at(O+0x78,7.5)
                c.run(self.label('collision_'),a0=O);self.assertEqual(c.read(FP+0x14c),1-ga)
                self.assertEqual((c.read(FP+0x24),c.read(FP+0x17c),tuple(c.statuses)),prior);self.assertEqual(c.float_at(O+0x78),7.5)
                c.run(self.label('cleanup_'),a0=O);c.write(FP+0x24,0x34);self.tick(c,'release_main_',32)
                self.assertEqual(c.events,[]);self.assertEqual(c.read(FP+0x17c),0)

    def test_shield_window_finite_recoil_owned_cleanup_and_overload(self):
        for ga in (0,1):
            c=self.fixture();c.write(FP+0x14c,ga);c.run(self.label('shield_air_' if ga else 'shield_ground_'),a0=O)
            self.tick(c,'shield_main_',0);self.assertFalse(c.read(FP+0x18c)&0x04000000)
            self.tick(c,'shield_main_',5);self.assertFalse(c.read(FP+0x18c)&0x04000000)
            self.tick(c,'shield_main_',6);self.assertEqual(c.read(FP+0x850),self.reflector);self.assertTrue(c.read(FP+0x18c)&0x04000000)
            c.write(FP+0x7d8,81);c.run(self.label('reflect_react_'),a0=O);self.assertEqual(c.read(FP+0x24),0xe7 if ga else 0xe6)
            c.write(FP+0x7d8,0);c.run(self.label('reflect_react_'),a0=O);self.assertEqual(c.read(FP+0x24),self.reacts[ga])
            count=len(c.statuses);c.run(self.label('reflect_react_'),a0=O);self.assertEqual(len(c.statuses),count)
            self.tick(c,'shield_main_',8);self.assertEqual(c.read(FP+0x850),0);self.assertFalse(c.read(FP+0x18c)&0x04000000)
            self.tick(c,'shield_main_',16);self.assertEqual(c.events.count('end'),1)
        c=self.fixture();c.run(self.label('shield_ground_'),a0=O);self.tick(c,'shield_main_',26)
        self.assertEqual(c.read(FP+0x850),0)
        c.write(FP+0x850,ATTR);c.write(FP+0x18c,0x04000001);c.run(self.label('cleanup_'),a0=O)
        self.assertEqual((c.read(FP+0x850),c.read(FP+0x18c)),(ATTR,0x04000001))

    def test_real_stale_queue_applies_anger_once_to_direct_damage_and_throw_abi(self):
        for hp,tier in ((0,0),(49,0),(50,1),(100,2),(150,3),(999,3)):
            for base in (10,22):
                c=self.fixture();c.write(FP+0x2c,hp);c.r[4:8]=[0,base,0,123];c.run(0x800EA54C)
                self.assertEqual(c.r[2],math.ceil(base*ANGER_MULTIPLIERS[tier]-.001))
                self.assertEqual(c.read(FP+0x2c),hp);self.assertEqual(c.read(FP+0x30),0) # no incoming armor
        c=self.fixture();c.write(FP+0x2c,150);c.write(BATTLE+0x80+4*4,1,2);c.write(BATTLE+0x82+4*4,8,2)
        c.r[4:8]=[0,20,1,9];c.run(0x800EA54C);factor=word_float(self.rom.word(0x8012b820))
        self.assertAlmostEqual(factor,.75,places=4);self.assertEqual(c.r[2],math.ceil(26*factor-.001))

    def test_strength_port_resolution_fails_closed_for_tagteam_other_owner_and_cycles(self):
        for mode in ('other_kind','other_port','duplicate_sameport','duplicate_otherkind','replaced_owner','cycle'):
            c=self.fixture();c.write(FP+0x2c,999)
            if mode=='other_kind':c.write(FP+8,0)
            elif mode=='other_port':c.write(FP+0xd,1,1)
            elif mode.startswith('duplicate'):
                c.write(O+4,OTHER);c.write(OFP+0xd,0,1)
                if mode=='duplicate_sameport':c.write(OFP+8,self.own_id);c.write(OFP+0x2c,999)
            elif mode=='replaced_owner':c.write(FP+4,OTHER)
            else:c.write(O+4,O)
            c.r[4:8]=[0,20,0,1];c.run(0x800EA54C);self.assertEqual(c.r[2],20,mode)

    def test_native_melee_parser_size_and_stale_damage_all_execute(self):
        for size in (.7,1.,1.3):
            c=self.fixture();c.write(FP+0x2c,150);c.float_at(self.labels['Size.multiplier_table'],size)
            c.write(SCRIPT+4,self.labels['AchillesMovesData.spear_level_2']+8)
            c.r[4:8]=[O,FP,SCRIPT,3];c.run(0x800DF0F0)
            # Actual native event parser writes attack_coll[0].damage at +294+0C.
            base=20 if size==1 else round(20*(word_float(0x3f330000) if size<1 else word_float(0x3fa60000)))
            self.assertEqual(c.read(FP+0x2a0),math.ceil(base*1.3-.001))
            self.assertEqual(c.read(SCRIPT+4),self.labels['AchillesMovesData.spear_level_2']+28)
            self.assertNotIn(0x800EA54C,c.traps) # central scaling and native staling execute

    def test_compiled_spear_bands_use_actual_bounds_one_group_and_exact_saved_timing(self):
        geometry=self.manifest['geometry']['spear']['hitboxes']
        for level,(tip,shaft) in enumerate(((10,6),(15,9),(20,12))):
            pc=self.labels['AchillesMovesData.spear_level_'+str(level)];frame=0;hits=[];clears=[]
            for unused in range(16):
                word=self.rom.word(pc);op=word>>26
                if op==0:break
                if op==1:frame+=word&0x3ffffff;pc+=4
                elif op==6:clears.append(frame);pc+=4
                elif op==3:
                    words=[self.rom.word(pc+i*4) for i in range(5)];hits.append((frame,(word>>23)&7,(word>>20)&7, (word>>13)&127,(word>>5)&255,word&15,
                        tuple(signed(v,16) for v in (words[1]&65535,words[2]>>16,words[2]&65535)),words[1]>>16))
                    pc+=20
                else:raise AssertionError('Unexpected owned spear opcode '+str(op))
            self.assertEqual(clears,[0,10]);self.assertEqual(len(hits),4)
            for index,(hit,box) in enumerate(zip(hits,geometry)):
                frame,attack_id,group,joint,damage,element,center,size=hit
                self.assertEqual((frame,attack_id,group,joint,damage,element,center,size),(6,index,0,16,tip if index==0 else shaft,0,tuple(box['center']),box['radius']*2))

    def normal_events(self,slot,scope='AchillesAttacksData'):
        pc=self.labels[scope+'.'+slot.lower()];frame=0;events=[]
        for unused in range(32):
            word=self.rom.word(pc);op=word>>26
            if op==0:return events
            if op==1:frame+=word&0x3ffffff;pc+=4
            elif op in (6,22):events.append(dict(pc=pc,frame=frame,op=op,value=word&0x3ffffff));pc+=4
            elif op==3:
                events.append(dict(pc=pc,frame=frame,op=op,id=(word>>23)&7,group=(word>>20)&7,joint=(word>>13)&127,damage=(word>>5)&255,
                    element=word&15,center=tuple(signed(v,16) for v in (self.rom.word(pc+4)&65535,self.rom.word(pc+8)>>16,self.rom.word(pc+8)&65535)),
                    radius=(self.rom.word(pc+4)>>16)/2,angle=(self.rom.word(pc+12)>>22)&1023));pc+=20
            else:raise AssertionError('Unexpected owned normal opcode '+str(op))
        raise AssertionError('Owned normal script is not finite')

    def test_owned_normals_actual_parameters_tip_timing_size_rage_and_stale(self):
        if not self.manifest.get('own_spear_normals'):self.skipTest('Historical KIT capture before spear normal group')
        file_text=(CONFIG.rom.parent/'File.asm').read_text();file_ids={k:int(v,16) for k,v in re.findall(r'constant\s+(ACHILLES_ANIM_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',file_text)}
        params=self.labels['Character.ACHILLES_param_array'];geometry=self.manifest['geometry']['spear']['hitboxes']
        expected={0xbe:'JAB_1',0xbf:'JAB_2',0xc1:'FTILT_HIGH',0xc2:'FTILT_HIGH',0xc3:'FTILT',0xc4:'FTILT_LOW',0xc5:'FTILT_LOW',0xc7:'UTILT',0xc9:'DTILT'}
        for action,slot in expected.items():
            # Actual shared native status table at ROM0xA45D8, not a Bass
            # constant assumed to be a symbol. Its encoded parameter index
            # selects this actor's real compiled parameter entry.
            parameter=params+(self.rom.word(0x80128dd8+action*20)>>22)*12
            self.assertEqual(self.rom.word(parameter),file_ids['ACHILLES_ANIM_'+slot])
            self.assertEqual(self.rom.word(parameter+4),self.labels['AchillesAttacksData.'+slot.lower()])
        for slot,row in ATTACKS.items():
            events=self.normal_events(slot);hits=[r for r in events if r['op']==3]
            self.assertEqual([r['frame'] for r in events if r['op']==6],[0,row['off']]);self.assertEqual(len(hits),4)
            for index,(hit,box) in enumerate(zip(hits,geometry)):
                damage=row['tip'] if index==0 else row['shaft']
                self.assertEqual((hit['frame'],hit['id'],hit['group'],hit['joint'],hit['damage'],hit['element'],hit['center'],hit['radius']),
                    (row['on'],index,0,16,damage,0,tuple(box['center']),box['radius']))
                for size in (.7,1.,1.3):
                    c=self.fixture();c.write(FP+0x2c,150);c.write(FP+0x24,next(a for a,s in expected.items() if s==slot));c.float_at(self.labels['Size.multiplier_table'],size)
                    c.write(SCRIPT+4,hit['pc']);c.r[4:8]=[O,FP,SCRIPT,3];c.run(0x800DF0F0)
                    base=damage if size==1 else round(damage*(word_float(0x3f330000) if size<1 else word_float(0x3fa60000)))
                    coll=FP+0x294+index*0xc4
                    self.assertEqual(c.read(coll+0xc),math.ceil(base*1.3-.001))
                    self.assertEqual(c.float_at(coll+0x24),math.trunc(box['radius']*2*size)/2)

    def test_actual_native_two_jab_combo_flag_and_disabled_donor_third_rapid_paths(self):
        if not self.manifest.get('own_spear_normals'):self.skipTest('Historical KIT capture before spear normal group')
        self.assertEqual(self.rom.word(self.labels['Character.jab_3.table']+self.own_id*4),0x8014f0b4)
        self.assertEqual(self.rom.word(self.labels['Character.rapid_jab.table']+self.own_id*4),0x8014f65c)
        flag=[r for r in self.normal_events('JAB_1') if r['op']==22 and r['value']==1]
        self.assertEqual([(r['frame'],r['value']) for r in flag],[(ATTACKS['JAB_1']['combo'],1)])
        self.assertFalse(any(r['op']==22 and r['value'] for r in self.normal_events('JAB_2')))
        self.assertEqual(self.rom.word(0x8014e7bc),0x8c4e0180);self.assertEqual(self.rom.word(0x8014e7c8),0x8c4f0b18)
        c=self.fixture();c.write(FP+0xb18,1);c.write(FP+0x24,0xbe);c.float_at(O+0x78,11.)
        c.run(0x8014e7b0,a0=O);self.assertEqual(c.statuses,[]) # early followup remains buffered
        c.write(SCRIPT+4,flag[0]['pc']);c.r[4:8]=[O,FP,SCRIPT,22];c.run(0x800DF0F0);self.assertEqual(c.read(FP+0x180),1)
        c.run(0x8014e7b0,a0=O,stop_at=0x8014ead8);self.assertEqual(c.pc,0x8014ead8) # real native jab1 branch selects jab2
        c=self.fixture();c.write(FP+0x24,0xbf);c.write(FP+0x180,1);c.write(FP+0x1b4,0x8000,2);c.write(FP+0x1be,0x8000,2)
        for entry in (0x8014efe0,0x8014f4ec):
            c.run(entry,a0=O);self.assertEqual(c.r[2],0);self.assertEqual(c.statuses,[])

    def test_native_combat_parameters_physical_windows_autocancel_and_damage_once(self):
        if not self.manifest.get('own_spear_combat'):self.skipTest('Historical capture before smash/aerial group')
        file_ids={k:int(v,16) for k,v in re.findall(r'constant\s+(ACHILLES_ANIM_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CONFIG.rom.parent/'File.asm').read_text())}
        expected={0xca:'FSMASH_HIGH',0xcb:'FSMASH_HIGH',0xcc:'FSMASH',0xcd:'FSMASH_LOW',0xce:'FSMASH_LOW',0xcf:'USMASH',0xd0:'DSMASH',
            **dict(zip(range(0xd1,0xd6),AERIALS)),**dict(zip(range(0xd6,0xdb),('LANDING_'+s for s in AERIALS)))}
        params=self.labels['Character.ACHILLES_param_array'];geometry=self.manifest['geometry']['spear']['hitboxes']
        for action,slot in expected.items():
            parameter=params+(self.rom.word(0x80128dd8+action*20)>>22)*12
            self.assertEqual(self.rom.word(parameter),file_ids['ACHILLES_ANIM_'+slot]);self.assertEqual(self.rom.word(parameter+4),self.labels['AchillesCombatData.'+slot.lower()])
        for slot,row in COMBAT.items():
            events=self.normal_events(slot,'AchillesCombatData');hits=[r for r in events if r['op']==3]
            self.assertEqual([r['frame'] for r in events if r['op']==6],[0,*[off for on,off in row['windows']]])
            self.assertEqual(len(hits),4*len(row['windows']))
            if slot in AERIALS:self.assertEqual([(r['frame'],r['value']) for r in events if r['op']==22],[(0,0),(row['lag_on'],100),(row['lag_off'],0)])
            for hit in hits:
                index=hit['id'];box=geometry[index];damage=row['tip'] if index==0 else row['shaft']
                self.assertEqual((hit['group'],hit['joint'],hit['damage'],hit['element'],hit['center'],hit['radius'],hit['angle']),
                    (0,16,damage,0,tuple(box['center']),box['radius'],row['angle'] if not index else row.get('shaft_angle',row['angle'])))
                for size in (.7,1.,1.3):
                    c=self.fixture();c.write(FP+0x2c,150);c.write(FP+0x24,next(a for a,s in expected.items() if s==slot));c.float_at(self.labels['Size.multiplier_table'],size)
                    c.write(SCRIPT+4,hit['pc']);c.r[4:8]=[O,FP,SCRIPT,3];c.run(0x800DF0F0)
                    base=damage if size==1 else round(damage*(word_float(0x3f330000) if size<1 else word_float(0x3fa60000)))
                    coll=FP+0x294+index*0xc4
                    self.assertEqual(c.read(coll+0xc),math.ceil(base*1.3-.001));self.assertEqual(c.float_at(coll+0x24),math.trunc(box['radius']*2*size)/2)

    def test_actual_optional_native_smash_charge_restores_clock_and_scales_once(self):
        if not self.manifest.get('own_spear_combat'):self.skipTest('Historical capture before smash/aerial group')
        pointer=self.rom.word(self.labels['ChargeSmashAttacks.frame_table']+self.own_id*4)
        self.assertEqual(self.rom.block(pointer,4),bytes((10,8,10,0)))
        for action,frame in ((0xcc,10),(0xcf,8),(0xd0,10)):
            c=self.fixture();charge=self.labels['ChargeSmashAttacks.charged_smash_fighter_array'];c.map(charge,self.rom.block(charge,32))
            c.write(self.labels['Toggles.entry_charged_smashes']+4,1);c.write(FP+0x24,action);c.write(FP+0x1bc,0x8000,2)
            c.float_at(TOP+0x78,1);c.write(FP+0x78,TOP+0x1c)
            c.traps[0x8000BB04]=lambda cpu:cpu.write(TOP+0x78,cpu.r[5]) # native animation-clock service boundary, actual freeze/restore decisions execute
            c.traps[0x800269C0]=lambda cpu:None # native optional charge audio IO
            c.traps[0x800FF278]=lambda cpu:None # native optional charge dust IO
            for tick in range(60):
                c.write(FP+0x1c,frame-1+tick);c.run(self.labels['ChargeSmashAttacks.smash_attack_logic'],a0=O)
                self.assertEqual(c.read(charge),tick+1)
                self.assertEqual(c.float_at(TOP+0x78),1. if tick==59 else 0.)
            self.assertEqual(c.read(charge+4),0);self.assertEqual(c.read(FP+0x276,2),0)
            c.write(FP+0x2c,150);c.float_at(self.labels['Size.multiplier_table'],1.3)
            slot={0xcc:'FSMASH',0xcf:'USMASH',0xd0:'DSMASH'}[action];hit=next(r for r in self.normal_events(slot,'AchillesCombatData') if r['op']==3)
            c.write(SCRIPT+4,hit['pc']);c.r[4:8]=[O,FP,SCRIPT,3];c.run(0x800DF0F0)
            charged=round(COMBAT[slot]['tip']*1.4);sized=round(charged*word_float(0x3fa60000))
            self.assertEqual(c.read(FP+0x2a0),math.ceil(sized*1.3-.001))

    def test_actual_native_air_landing_selection_autocancel_clear_and_no_donor_bounce(self):
        if not self.manifest.get('own_spear_combat'):self.skipTest('Historical capture before smash/aerial group')
        for index,slot in enumerate(AERIALS):
            for landed,lag in ((False,100),(True,100),(True,0)):
                c=self.fixture();action=0xd1+index;motion=self.rom.word(0x80128dd8+action*20)>>22
                data,table=PARTS,0x81010000;c.write(FP+0x9c4,data);c.write(data+0x64,table);c.write(table+(motion+5)*12,1)
                c.write(FP+0x24,action);c.write(FP+0x28,motion);c.write(FP+0x14c,1);c.write(FP+0x148,2,1);c.write(FP+0x160,255)
                for offset,value in ((0x149,0xa5),(0x14a,0x5a),(0x14b,0xd3)):c.write(FP+offset,value,1)
                flag=next(r for r in self.normal_events(slot,'AchillesCombatData') if r['op']==22 and r['value']==lag)
                c.write(SCRIPT+4,flag['pc']);c.r[4:8]=[O,FP,SCRIPT,22];c.run(0x800DF0F0)
                self.assertEqual(c.read(FP+0x180),lag)
                for n in range(4):c.write(FP+0x294+n*0xc4,1)
                c.float_at(FP+0x4c,-30);c.traps[0x800DE6B0]=lambda cpu:cpu.r.__setitem__(2,int(landed)) # native terrain landing query boundary
                for toggle in ('entry_improved_ai','entry_z_cancel_opts','entry_punish_on_failed_z_cancel','entry_flash_on_z_cancel'):
                    address=self.labels['Toggles.'+toggle];c.map(address,self.rom.block(address,8));c.write(address+4,0)
                for tracker in ('VsStats.z_cancel_miss_tracker','VsStats.z_cancel_success_tracker'):
                    address=self.labels[tracker];c.map(address,self.rom.block(address,16))
                c.run(0x80150A08,a0=O)
                if not landed:
                    self.assertEqual(c.statuses,[]);self.assertEqual((c.read(FP+0x14c),c.read(FP+0x148,1)),(1,2))
                    self.assertTrue(all(c.read(FP+0x294+n*0xc4)==1 for n in range(4)))
                else:
                    if lag:self.assertEqual(c.statuses[-1],action+5)
                    else:self.assertIn(c.statuses[-1],(0x1f,0x20)) # actual native light/heavy landing selection
                    self.assertEqual(c.read(FP+0x14c),0);self.assertEqual(c.read(FP+0x148,1),0)
                    self.assertTrue(all(c.read(FP+0x294+n*0xc4)==0 for n in range(4)))
                self.assertEqual(tuple(c.read(FP+offset,1) for offset in (0x149,0x14a,0x14b)),(0xa5,0x5a,0xd3))
        c=self.fixture();c.write(FP+0x14c,1);c.write(FP+0x148,2,1);c.float_at(FP+0x4c,-12.);c.write(FP+0x294,1)
        c.run(0x801508E0,a0=O) # actual native down-air hit routine only bounces Link kinds
        self.assertEqual((c.read(FP+0x148,1),c.float_at(FP+0x4c),c.read(FP+0x294)),(2,-12.,1))

    def test_native_shield_sphere_collision_includes_actual_scaled_mesh_and_rejects_far_point(self):
        shield=self.manifest['geometry']['shield'];center=shield['center'];radius=shield['radius']
        for scale in (.7,1.05,1.365):
            for outside in (False,True):
                c=self.fixture()
                for row in range(4):
                    for col in range(4):c.float_at(MATRIX+row*16+col*4,(1/scale if row==col and row<3 else 1 if row==col else 0))
                for i in range(3):
                    c.float_at(POINT+i*4,(center[i]+((radius+20) if outside and i==0 else 0))*scale)
                    c.float_at(SCALE+i*4,scale)
                sp=c.r[29]
                for offset,value in ((0x10,MATRIX),(0x14,self.reflector+8),(0x18,self.reflector+20),(0x1c,SCALE),(0x20,2),(0x24,0),(0x28,0)):c.write(sp+offset,value)
                c.r[4:8]=[POINT,POINT,float_word(0),1];c.run(0x800EE750)
                self.assertEqual(bool(c.r[2]),not outside)

    def test_native_reflector_stat_transfers_actual_owner_and_records_overload(self):
        for damage in (12,81):
            c=self.fixture();c.write(FP+0x850,self.reflector);c.write(WP+4,W);c.write(W+0x74,WTOP)
            c.float_at(TOP+0x1c,-100);c.float_at(WTOP+0x1c,100)
            c.write(FP+0x28e,0x1234,2);c.write(FP+0x290,0x5678,2)
            c.write(WP+0x104,damage);c.float_at(WP+0x108,1.)
            c.r[4:8]=[WP,WP+0x100,FP,O];c.run(0x800E31B4)
            self.assertEqual(c.read(WP+0x214),O);self.assertTrue(c.read(WP+0x218,1)&0x20) # actual native reflect hit record
            if damage==12:self.assertEqual(c.read(WP+0x254),O);self.assertEqual(c.read(WP+0x258,2),0x1234);self.assertEqual(c.read(FP+0x7d8),0)
            else:self.assertEqual(c.read(WP+0x254),0);self.assertEqual(c.read(FP+0x7d8),81)
            self.assertEqual(c.read(FP+0x18c,1)&3,1)

    def test_real_none_reflected_direction_uses_actor_facing_without_custom_override(self):
        for facing in (-1,1):
            for speed in (-25.,25.):
                c=self.fixture();c.write(FP+0x850,self.reflector);c.write(FP+0x44,facing);c.float_at(WP+0x20,speed)
                c.r[4:6]=[WP,FP];c.run(0x801680EC)
                self.assertEqual(c.float_at(WP+0x20),abs(speed)*facing)

    def test_actual_none_dispatch_recoil_preserves_native_registers_and_does_not_extend(self):
        c=self.fixture();c.run(self.label('shield_ground_'),a0=O);self.tick(c,'shield_main_',9)
        c.r[16]=FP;c.r[11]=self.reflector
        originals={r:0x11223300+r for r in (2,3,4,5,6,7,8,9,10,12,13,14,15,24,25)}
        for r,value in originals.items():c.r[r]=value
        c.f[:20]=[0x3f000000+i for i in range(20)];f=c.f[:20]
        c.run(self.labels['Reflect.extend_reflect_types.achilles_recoil_route'],stop_at=0x800e667c)
        self.assertEqual(c.read(FP+0x24),self.reacts[0]);self.assertEqual(c.f[:20],f)
        # Existing dispatcher is allowed to alter a1 while reading kind, and at/t6.
        for r,value in originals.items():
            if r not in (5,14):self.assertEqual(c.r[r],value)
        before=len(c.statuses);c.r[11]=self.reflector;c.run(self.labels['Reflect.extend_reflect_types.achilles_recoil_route'],stop_at=0x800e667c)
        self.assertEqual(len(c.statuses),before)

    def test_transient_per_actor_red_uses_real_native_fog_rgba_and_restores_fields(self):
        for hp,tier in ((0,0),(50,1),(100,2),(150,3)):
            c=self.fixture();c.write(FP+0x2c,hp);c.write(FP+0xa68,0x01020304);c.write(FP+0xa88,0x24,1)
            seen=[]
            def draw(cpu):
                fp=cpu.read(cpu.r[4]+0x84);seen.append((cpu.read(fp+0xa68),cpu.read(fp+0xa88,1)))
                cpu.run(0x800F17E8,a0=fp)
            c.traps[0x800F293C]=draw;c.run(self.labels['AchillesStrength.display_'],a0=O)
            self.assertEqual((c.read(FP+0xa68),c.read(FP+0xa88,1)),(0x01020304,0x24))
            color=0x01020304 if not tier else int.from_bytes(bytes(ANGER_COLORS[tier]),'big')
            self.assertEqual(seen,[(color,0x24 if not tier else 0xa4)]);self.assertEqual(c.read(0x801312F4),color)
            c.write(FP+0xa88,0x80,1);c.write(FP+0xa68,0xabcdef12);c.run(self.labels['AchillesStrength.display_'],a0=O)
            self.assertEqual(seen[-1],(0xabcdef12,0x80)) # existing damage/starman color has priority
            c.run(self.labels['AchillesStrength.display_'],a0=OTHER);self.assertEqual(c.read(OFP+0xa68),0)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path);p.add_argument('--symbols',type=Path);args,remaining=p.parse_known_args()
    if bool(args.rom)!=bool(args.symbols):p.error('Provide both captured ROM and symbols')
    if args.rom:
        CONFIG=args;AchillesCompiledTests.__unittest_skip__=False
    unittest.main(argv=[sys.argv[0],*remaining],verbosity=2)
