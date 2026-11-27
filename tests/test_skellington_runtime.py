"""Execute Skellington's compiled move/display/lifecycle callbacks offline.

Run with a matching --rom and --symbols pair after build-skellington.ps1.
Native motion events, weapon physics, collision math, lifetime, reflection and
throw-update code run from the ROM. Graphics submission, weapon allocation,
stage geometry and particle services are explicit boundaries.
This suite does not establish emulator rendering or live gameplay acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.profile import chain, load_profile, target
from scripts.skellington.native_motion import offsets as native_offsets
from scripts.skellington.moves import MELEE_ACTIONS
from test_skellington_humanoid_runtime import symbols
from skellington_mips import CompiledRom, Mips, float_word, word_float

CONFIG = None
PACKAGE = ROOT / 'extra_characters/Skellington'
GOBJ, PLAYER, HEAD, HAND = 0x81000000, 0x81001000, 0x81003000, 0x81003200
TOP, ATTR = 0x81003400, 0x81003800
WEAPON_GOBJ, WEAPON, WEAPON_DOBJ = 0x81005000, 0x81005400, 0x81005800
VICTIM, MODEL = 0x81006000, 0x81200000
ATTACKS, ATTACK_STRIDE, SCRIPT = 0x294, 0xC4, 0x868


def matrix_product(left, right):
    return [[sum(left[row][k] * right[k][col] for k in range(4))
             for col in range(4)] for row in range(4)]


def native_matrix(translation=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
    """Column-vector equivalent of native gmCollisionTransformMatrixAll."""
    rx, ry, rz = rotation
    sx, sy, sz = math.sin(rx), math.sin(ry), math.sin(rz)
    cx, cy, cz = math.cos(rx), math.cos(ry), math.cos(rz)
    rows = [[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz, translation[0]],
            [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz, translation[1]],
            [-sy, sx*cy, cx*cy, translation[2]], [0, 0, 0, 1]]
    return [[value * (scale[col] if col < 3 else 1)
             for col, value in enumerate(row)] for row in rows]


def cache_joint_matrix(cpu, joint, parts, matrix):
    """Supply the same cached transform used after native model-pose update."""
    cpu.write(joint + 4, GOBJ)
    cpu.write(joint + 0x84, parts)
    cpu.write(parts + 5, 1, 1)
    for row in range(4):
        for col in range(4):
            cpu.float_at(parts + 0x50 + (col*4 + row)*4, matrix[row][col])


def constants(name):
    return {key: int(value, 0) for key, value in re.findall(
        r'constant\s+(\w+)\((0x[0-9A-Fa-f]+|\d+)\)', (PACKAGE / name).read_text())}


@unittest.skipUnless(CONFIG, 'Requires a freshly built ROM and matching symbols')
class SkellingtonCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global PACKAGE
        captured=CONFIG.rom.parent
        if (captured/'inputs/skellington.blend').is_file():PACKAGE=captured/'inputs'
        cls.rom = CompiledRom(CONFIG.rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.own_struct = cls.labels['Character.SKELLINGTON_character_struct']
        cls.own_id = cls.rom.fighter_id(cls.own_struct)
        cls.table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.model_id = cls.rom.word(cls.own_struct + 0xC)
        cls.model = bytes(cls.table[cls.model_id].extract('data'))
        cls.md, cls.moves = constants('model_data.asm'), constants('moves_data.asm')
        capture = json.loads((CONFIG.rom.parent/'build.json').read_text(encoding='utf-8-sig'))
        if (captured/'export-report.json').is_file():
            cls.export_stage=captured
            cls.export_report=json.loads((captured/'export-report.json').read_text())
        else:
            export = json.loads(Path(capture['export_manifest']).read_text(encoding='utf-8-sig'))
            cls.export_stage = Path(export['stage'])
            cls.export_report = json.loads((cls.export_stage/'package/report.json').read_text())
        if 'animations'not in cls.export_report:cls.export_report=dict(cls.export_report['original_export_report'])
        cls.bindings = load_bindings(PACKAGE/'animation_sources.json')
        if (PACKAGE/'entry_sources.json').is_file():
            entry=json.loads((PACKAGE/'entry_sources.json').read_text());cls.bindings['ENTRY_HILL']=dict(action=entry['body_action'],loop=False)
            cls.export_report['animations']['ENTRY_HILL']=json.loads((PACKAGE/'entry_source_export.json').read_text())['body']
        cls.processed_package=captured/'package'if (captured/'package/character.bin').is_file()else ROOT/'build/extra_characters/Skellington'

    def label(self, scope, name):
        return self.labels[f'Skellington{scope}.{name}']

    def fixture(self, *, action=0xA, facing=1):
        cpu = Mips(self.rom)
        cpu.map(GOBJ, bytes(0x10000))
        cpu.map(MODEL, self.model)
        cpu.write(GOBJ + 0x84, PLAYER)
        cpu.write(GOBJ + 0x74, TOP)
        cpu.write(PLAYER + 0x8E8, TOP) # actual constructor links this same TopN
        cpu.write(PLAYER + 4, GOBJ)
        cpu.write(PLAYER + 8, self.own_id)
        cpu.write(PLAYER + 0x24, action)
        cpu.write(PLAYER + 0x44, facing)
        cpu.write(PLAYER + self.md['HEAD_STRUCT_OFFSET'], HEAD)
        cpu.write(PLAYER + self.md['HAND_STRUCT_OFFSET'], HAND)
        cpu.write(HEAD + 0x50, 0x81800010)
        cpu.write(HAND + 0x50, 0x81800020)
        cpu.write(PLAYER + 0x9C8, ATTR)
        cpu.write(ATTR + 0x64, 2)
        cpu.float_at(GOBJ + 0x78, 1)
        cpu.write(WEAPON_GOBJ + 0x84, WEAPON)
        cpu.write(WEAPON_GOBJ + 0x74, WEAPON_DOBJ)
        cpu.write(WEAPON + 0x2A0, GOBJ)
        slot = self.rom.word(self.own_struct + 0x34)
        cpu.map(slot, struct.pack('>I', MODEL))
        if 'SkellingtonEntry.cache'in self.labels:
            cache=self.labels['SkellingtonEntry.cache'];cpu.map(cache,self.rom.block(cache,128))
        return cpu

    def boundaries(self, cpu):
        changes = []
        def status(state):
            gobj, action, frame, speed = state.r[4:8]
            changes.append((action, word_float(frame), word_float(speed)))
            fp = state.read(gobj + 0x84)
            state.write(fp + 0x24, action)
            state.write(gobj + 0x78, frame)
        cpu.traps[0x800E6F24] = status
        cpu.traps[0x800DEE54] = lambda state: changes.append(('wait/fall',))
        cpu.traps[0x800DEE98] = lambda state: state.write(state.r[4] + 0x14C, 0)
        cpu.traps[0x800DEEC8] = lambda state: state.write(state.r[4] + 0x14C, 1)
        return changes

    def test_all_bound_animation_resources_are_exact_full_track_exports(self):
        # The appender installs the new HUD/stock icon into its model copy.
        self.assertEqual(self.model, (self.processed_package/'character.bin').read_bytes())
        bindings = re.findall(r'Character\.edit_action_parameters\(SKELLINGTON,\s*([^,]+),\s*File\.SKELLINGTON_ANIM_(\w+),\s*([^,]+),\s*(0x[0-9A-Fa-f]+)\)', (PACKAGE / 'main.asm').read_text())
        action_ids = {'Idle': 0xA, 'Taunt': 0xBD, 'Walk1': 0xB, 'Walk2': 0xC, 'Walk3': 0xD,
                      'Dash': 0xF, 'Run': 0x10, 'RunBrake': 0x11, 'Turn': 0x12, 'TurnRun': 0x13,
                      'JumpSquat': 0x14, 'ShieldJumpSquat': 0x15, 'JumpF': 0x16, 'JumpB': 0x17,
                      'JumpAerialF': 0x18, 'JumpAerialB': 0x19, 'Fall': 0x1A, 'FallAerial': 0x1B,
                      'LandingLight': 0x1F, 'LandingHeavy': 0x20, 'ThrowF': 0xA9, 'ThrowB':0xAA,
                      'FallSpecial':0x3A,'LandingSpecial':0x3B,
                      'Crouch':0x1C,'CrouchIdle':0x1D,'CrouchEnd':0x1E,
                      'ShieldOn':0x98,'ShieldOff':0x9A,'RollF':0x9C,'RollB':0x9D}
        slots = set()
        for action_text, slot, script, expected_flags in bindings:
            action = action_ids[action_text.split('.')[1]] if action_text.startswith('Action.') else int(action_text, 0)
            record = (self.rom.block(self.labels['Character.SKELLINGTON_action_array'] + (action - 0xDC)*20, 20)
                      if action >= 0xDC else self.rom.data[0xA45D8 + action*20:0xA45D8 + (action+1)*20])
            index = struct.unpack_from('>H', record)[0] >> 6
            animation, moveset, flags = struct.unpack('>III', self.rom.block(self.rom.word(self.own_struct + 0x64) + index*12, 12))
            resource = bytes(self.table[animation].extract('data'))
            with self.subTest(slot=slot):
                self.assertEqual(resource, (PACKAGE / f'animations/{slot}.bin').read_bytes())
                self.assertEqual(flags, int(expected_flags,0))
                tracks = decode_tracks(self.body_resource(slot,resource), 26)
                self.assertEqual(set(tracks), set(range(26)))
                self.assertEqual(all(track.loop for track in tracks.values()), self.bindings[slot]['loop'])
                if script.startswith('SkellingtonMovesData.'):
                    self.assertEqual(moveset, self.labels[script])
            slots.add(slot)
        slots.update(('CSS','VICTORY','CLAP','SHIELD','SHIELD_STUN'))
        if 'ENTRY_HILL'in self.bindings:slots.add('ENTRY') # retained original menu-only entry
        self.assertEqual(slots,set(self.bindings))

    def body_resource(self,slot,resource):
        info = self.export_report['animations'][slot].get('native_compatibility')
        if info is None:
            return resource
        pointers = native_offsets(resource)
        start,end = info['body_blob_offset'],info['source_blob_offset']
        out = bytearray(26*4)+resource[start:end]
        for i,relative in enumerate(info['body_track_offsets']):
            struct.pack_into('>HH',out,i*4,i+1 if i<25 else 0xFFFF,
                             (26*4+relative)//4)
        self.assertEqual(hashlib.sha256(out).hexdigest(),info['body_sha256'])
        donor = resource[end:end+info['source_blob_bytes']]
        self.assertEqual(hashlib.sha256(donor).hexdigest(),info['source_sha256'])
        expected = (self.export_stage/f'donor/{slot}.bin').read_bytes()
        self.assertEqual(donor,expected)
        for index in info['carried_joint_slots']:
            old = native_offsets(donor)[0 if index==0 else -1]
            if old is not None:
                self.assertEqual(pointers[index]-end,old)
        return bytes(out)

    def test_all_menu_poses_are_owned_and_use_silent_full_track_commands(self):
        expected = ('IDLE','VICTORY','VICTORY','VICTORY','CSS','CLAP','IDLE',
                    'IDLE','IDLE','FALL_SPECIAL','ENTRY','IDLE','IDLE','CSS','CSS')
        menu = self.labels['Character.SKELLINGTON_menu_array']
        for index,slot in enumerate(expected):
            resource,commands,flags = struct.unpack('>III',self.rom.block(menu+index*12,12))
            self.assertEqual(bytes(self.table[resource].extract('data')),
                             (PACKAGE/f'animations/{slot}.bin').read_bytes(),slot)
            self.assertEqual(commands,self.labels['SkellingtonMovesData.empty_moveset'])
            self.assertEqual(flags,1)
        zoom = self.labels['Character.menu_zoom.table']+self.own_id*4
        self.assertAlmostEqual(struct.unpack('>f',self.rom.block(zoom,4))[0],.90,places=6)
        chant = self.labels['Character.crowd_chant_fgm.table']+self.own_id*2
        self.assertEqual(struct.unpack('>H',self.rom.block(chant,2))[0],0x2B7)

    def test_entry_initialization_and_native_exit_keep_spawn_and_emit_one_puff(self):
        self.assertEqual(struct.unpack('>2I',self.rom.block(
            self.labels['Character.entry_action.table']+self.own_id*8,8)),(0xE0,0xE1))
        expected_entry=self.labels['SkellingtonEntry.entry_begin_']if 'ENTRY_HILL'in self.bindings else 0x8013DD68
        self.assertEqual(self.rom.word(self.labels['Character.entry_script.table']+self.own_id*4),expected_entry)
        for facing in (-1,1):
            cpu = self.fixture(action=5,facing=facing)
            changes = self.boundaries(cpu)
            position = (900.,135.,0.)
            for i,value in enumerate(position):
                cpu.float_at(TOP+0x1C+i*4,value)
            cpu.write(PLAYER+0xEC,73)
            cpu.run(0x8013DBE0,a0=GOBJ)
            self.assertEqual(changes[0][0],0xE0 if facing==1 else 0xE1)
            self.assertEqual(tuple(cpu.float_at(PLAYER+0x854+i*4) for i in range(3)),position)
            self.assertEqual(cpu.read(PLAYER+0xB1C),facing&0xFFFFFFFF)
            self.assertEqual(cpu.read(PLAYER+0xB20),73)
            self.assertEqual(cpu.read(PLAYER+0x191,1)&0x4F,0x43) # native entry ghost/camera
            self.assertEqual(cpu.read(PLAYER+0x18E,1)&0x90,0x90) # hidden shadow/tag
            # The new entry intentionally has no TransN. Its package physics
            # anchors TopN directly and must never read the missing DObj.
            cpu.write(PLAYER+0x8E8,TOP)
            cpu.write(PLAYER+0x8EC,0)
            cpu.run(self.label('Presentation','entry_physics_'),a0=GOBJ)
            self.assertEqual(tuple(cpu.float_at(TOP+0x1C+i*4) for i in range(3)),position)
            puffs=[]
            cpu.traps[0x800FF590] = lambda state:puffs.append(tuple(state.float_at(state.r[4]+i*4) for i in range(3)))
            cpu.float_at(GOBJ+0x78,0)
            cpu.float_at(PLAYER+SCRIPT,1)
            cpu.float_at(TOP+0x78,1)
            cpu.write(PLAYER+SCRIPT+4,self.labels['SkellingtonPresentation.entry_moveset'])
            cpu.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5])
            cpu.run(0x800E02A8,a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER+0x184),1)
            cpu.float_at(GOBJ+0x78,1)
            for _ in range(3):
                cpu.run(self.label('Presentation','entry_main_'),a0=GOBJ)
            self.assertEqual(puffs,[position])
            self.assertEqual(cpu.read(PLAYER+0x18E,1)&0x80,0) # native flag2 reveals shadow
            cpu.float_at(GOBJ+0x78,0)
            cpu.write(PLAYER+0xEC,0xFFFFFFFF)
            cpu.run(self.label('Presentation','entry_main_'),a0=GOBJ)
            self.assertEqual(changes[-1],(0xA,0.,1.))
            self.assertEqual(cpu.read(PLAYER+0x44),facing&0xFFFFFFFF)
            self.assertEqual(cpu.read(PLAYER+0xEC),73)
            self.assertEqual(tuple(cpu.float_at(TOP+0x1C+i*4) for i in range(3)),position)

    def test_rolls_keep_native_transn_travel_and_ground_velocity_in_both_facings(self):
        sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
        import figatree as FT
        rest=dict(rx=0.,ry=0.,rz=0.,tx=0.,ty=0.,tz=0.,sx=1.,sy=1.,sz=1.)
        for slot in ('ROLL_F','ROLL_B'):
            data=(PACKAGE/f'animations/{slot}.bin').read_bytes()
            source=(self.export_stage/f'donor/{slot}.bin').read_bytes()
            arr,ptrs=FT.pointer_array(data,0)
            oldarr,oldptrs=FT.pointer_array(source,0)
            self.assertEqual(len(arr),26) # TransN plus25 actual setup joints
            current=FT.play(data,ptrs,arr[0],rest)
            original=FT.play(source,oldptrs,oldarr[0],rest)
            self.assertEqual(current,original) # exact curves/rates/spline travel
            self.assertEqual(current['frames'],42)
            for facing in (-1,1):
                cpu=self.fixture(action=0x9C if slot=='ROLL_F' else 0x9D,facing=facing)
                transn=TOP+0x100
                cpu.write(PLAYER+0x8EC,transn)
                cpu.float_at(ATTR,1.05)
                for axis in range(3):cpu.float_at(TOP+0x40+axis*4,1.05)
                cpu.float_at(TOP+0x34,facing*math.pi/2)
                cpu.traps[0x800D87D0]=lambda state:None # ground-to-air transfer boundary
                total=0.
                for frame in range(1,43):
                    for i,name in enumerate(('tx','ty','tz')):
                        cpu.float_at(transn+0x1C+i*4,current['samples'][name][frame])
                        cpu.float_at(PLAYER+0x19C+i*4,current['samples'][name][frame-1])
                    cpu.run(0x800D8C14,a0=GOBJ)
                    expected=(original['samples']['tz'][frame]-original['samples']['tz'][frame-1])*1.05
                    self.assertAlmostEqual(cpu.float_at(PLAYER+0x60),expected,places=3)
                    total+=cpu.float_at(PLAYER+0x60)
                expected_total=(original['samples']['tz'][42]-original['samples']['tz'][0])*1.05
                self.assertAlmostEqual(total,expected_total,places=3)

    def test_native_shield_file_uses_custom_body_and_preserves_orb_sectors(self):
        sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
        import model_files as MF
        import shieldpose as SP
        model_path = self.processed_package
        mainid = self.rom.word(self.own_struct)
        entry = self.table[mainid]
        main = bytes(entry.extract('data'))
        self.assertEqual(main,(model_path/'main.bin').read_bytes())
        profile = load_profile()
        fields=chain(main,entry.res)
        dependencies=dict(zip(fields,[int.from_bytes(entry.idx[i:i+2],'big') for i in range(0,len(entry.idx),2)]))
        ids={dependencies[profile['engine']['attribute_offset']+0x2D8+i*4] for i in range(9)}
        self.assertEqual(len(ids),1)
        resource = self.table[ids.pop()]
        shield=bytes(resource.extract('data'))
        self.assertEqual(shield,(PACKAGE/'shield_pose.bin').read_bytes())
        f=MF.load(model_path/'main.bin',model_path/'character.bin',
            main_int_head=entry.tbl,main_ext_head=entry.res,char_int_head=self.table[self.model_id].tbl)
        custom=SP.load(f,shield,resource.tbl)
        self.assertEqual(custom['order'],[2,*(j['engine_id'] for j in profile['joints'] if j['setup']),3])
        body=decode_tracks((PACKAGE/'animations/SHIELD.bin').read_bytes(),26)
        for joint in profile['joints']:
            if not joint['setup']:
                continue
            pose=unpack_pose(body[joint['index']].sample(0))
            actual=SP.values_of(custom['lookup'][joint['index']+1])
            self.assertEqual(tuple(actual[t] for t in (0,1,2,4,5,6,7,8,9)),pose)
        donor=self.export_stage/'donor'
        df=MF.load(donor/'main.bin',donor/'character.bin',
            main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        metadata=json.loads((donor/'native-support.json').read_text())
        original=(donor/'shield_pose.bin').read_bytes()
        native=SP.load(df,original,metadata['shield']['table_head'])
        for sector in range(8):
            for engine_id in (2,3):
                old=native['sectors'][sector]['scripts'][native['order'].index(engine_id)]
                new=custom['sectors'][sector]['scripts'][custom['order'].index(engine_id)]
                self.assertEqual(None if old is None else SP.script_bytes(original,old),
                                 None if new is None else SP.script_bytes(shield,new))

    def test_six_special_dispatches_are_character_owned(self):
        for side in ('ground', 'air'):
            for family in ('nsp', 'dsp', 'usp'):
                expected = self.label('USP', f'initial_{side}_') if family == 'usp' else self.label('Special', f'initial_{family}_{side}_')
                address = self.labels[f'Character.{side}_{family}.table']
                self.assertEqual(self.rom.word(address + self.own_id*4), expected)

    def test_a_attacks_request_one_native_voice_at_the_first_hit(self):
        for slot in MELEE_ACTIONS:
            if slot.startswith('LANDING_'):
                continue
            cursor = self.labels[f'SkellingtonMovesData.{slot}_moveset']
            tick, voices, hits = 0, [], []
            for _ in range(100):
                word = self.rom.word(cursor)
                if word == 0:
                    break
                opcode = word >> 26
                if opcode == 1:
                    tick += word & 0xFFFF
                elif opcode == 2:
                    tick = word & 0xFFFF
                elif opcode == 3:
                    hits.append(tick)
                elif word == 0x50000000:
                    voices.append(tick)
                cursor += 20 if opcode == 3 else 4
            else:
                self.fail(f'{slot}: unterminated native motion commands')
            expected = dict(self.export_report['animations'][slot]['markers'])['HIT_1_ON']
            self.assertEqual(voices, [expected], slot)
            self.assertEqual(min(hits), expected, slot)

    def fright_fixture(self, action=0xE6, facing=1):
        cpu = self.fixture(action=action, facing=facing)
        # Run the real motion interpreter, including Remix's per-port hitbox
        # override reset hooks. Audio and stale-queue state are boundaries.
        for name, size in (('hitbox_direction_.apply_direction_.hitbox_dir_table', 80),
                           ('set_hitbox_fgm_.apply_fgm_.hitbox_fgm_table', 48),
                           ('set_hitbox_hitlag_mul.player_table', 48),
                           ('set_hitbox_di_mul.player_table', 48)):
            address = self.labels['Command.' + name]
            cpu.map(address, self.rom.block(address, size))
        cpu.traps[0x800269C0] = lambda state: None
        cpu.traps[0x800EA54C] = lambda state: state.r.__setitem__(2, state.r[5])
        cpu.float_at(TOP + 0x78, 1)
        cpu.write(PLAYER + 0x8E8, TOP)
        cpu.float_at(PLAYER + SCRIPT, 1)
        cpu.write(PLAYER + SCRIPT + 4, self.labels['SkellingtonMovesData.DSP_moveset'])
        return cpu

    def test_fright_native_script_creates_one_hit_group_and_clears_on_tick_23(self):
        for action in (0xE6, 0xE7):
            cpu = self.fright_fixture(action)
            cpu.map(0x801311A0, bytes(0x20))  # native per-hitbox detection flags
            cpu.traps[self.labels['PokemonAnnouncer.toggle_announcer_']] = lambda state: state.r.__setitem__(2, 1)
            for frame in range(31):
                cpu.float_at(GOBJ + 0x78, frame)
                cpu.run(0x800E02A8, a0=GOBJ)  # native timing, dispatch, parse
                for index, joint in enumerate((12, 0)):
                    hit = PLAYER + ATTACKS + index * ATTACK_STRIDE
                    self.assertEqual(cpu.read(hit), int(15 <= frame < 23))
                    if 15 <= frame < 23:
                        self.assertEqual(cpu.read(hit + 4), 0)  # same group
                        self.assertEqual(cpu.read(hit + 8), joint)
                        self.assertEqual(cpu.read(hit + 0x14), (HEAD, TOP)[index])
                        self.assertEqual(cpu.read(hit + 0xC), 13)
                        self.assertEqual(tuple(cpu.read(hit + off) for off in (0x28, 0x2C, 0x34)), (40, 90, 45))
                        self.assertEqual(cpu.read(hit + 0x3C) & 0x01800000,
                                         0x01800000)  # ground + air
                        if frame > 15:
                            self.assertEqual(cpu.read(hit + 0x5C), VICTIM)
                            self.assertTrue(cpu.read(hit + 0x60, 1) & 0x80)
                if frame == 15:
                    # The native damage registration marks both spheres' shared
                    # victim record. Later active ticks must not clear it.
                    cpu.r[5:8] = [0, VICTIM, 0]
                    cpu.write(cpu.r[29] + 0x10, 0)
                    cpu.write(cpu.r[29] + 0x14, 0)
                    cpu.run(0x800E26BC, a0=PLAYER)

    def test_fright_native_overlap_reaches_kirby_body_below_head_in_both_facings(self):
        kirby = bytes(self.table[0xE5].extract('data'))
        attrs = len(kirby) - 0x348
        size = struct.unpack_from('>f', kirby, attrs)[0]
        desc = struct.unpack_from('>iii6f', kirby, attrs + 0x104 + 36)
        self.assertEqual(desc[:3], (6, 2, 1))
        self.assertEqual(desc[3:], (0, 30, 0, 260, 260, 260))
        # Native Kirby joint6 bind translation, read from its model resource.
        common = target(kirby, attrs + 0x2D4)
        descriptors = target(kirby, common)
        model = bytes(self.table[0x148].extract('data'))
        binds = [struct.unpack_from('>9f', model, descriptors + index*44 + 8)
                 for index in range(3)]
        for bind in binds:
            self.assertEqual((bind[0], bind[2], *bind[3:]), (0, 0, 0, 0, 0, 1, 1, 1))
        bind_y = sum(bind[1] for bind in binds)
        self.assertAlmostEqual(bind_y, 150, places=4)
        own_main = bytes(self.table[self.rom.word(self.own_struct)].extract('data'))
        own_size = struct.unpack_from('>f', own_main, self.rom.word(self.own_struct+0x60))[0]
        for action, slot in ((0xE6, 'DSP_GROUND'), (0xE7, 'DSP_AIR')):
            tracks = decode_tracks((PACKAGE / f'animations/{slot}.bin').read_bytes(), 26)
            for facing in (-1, 1):
                cpu = self.fright_fixture(action, facing)
                for frame in range(23):
                    cpu.run(0x800E02A8, a0=GOBJ)
                    if frame < 15:
                        continue
                    top = native_matrix(rotation=(0, facing*math.pi/2, 0), scale=(own_size,)*3)
                    worlds = []
                    for joint in load_profile()['joints']:
                        pose = unpack_pose(tracks[joint['index']].sample(frame))
                        local = native_matrix(pose[3:6], pose[:3], pose[6:])
                        worlds.append(local if joint['parent'] is None else matrix_product(worlds[joint['parent']], local))
                    cache_joint_matrix(cpu, TOP, 0x81007000, top)
                    cache_joint_matrix(cpu, HEAD, 0x81007200, matrix_product(top, worlds[8]))
                    hurt, hurt_joint, hurt_parts = 0x81007400, 0x81007600, 0x81007800
                    cpu.write(hurt + 8, hurt_joint)
                    cpu.write(hurt_joint + 0x84, hurt_parts)
                    cpu.write(hurt_parts + 5, 1, 1)  # cached pose/scale/inverse
                    cpu.write(hurt_parts + 6, 1, 1)
                    cpu.write(hurt_parts + 7, 1, 1)
                    for axis in range(3):
                        cpu.float_at(hurt + 0x14 + axis*4, desc[3+axis])
                        cpu.float_at(hurt + 0x20 + axis*4, desc[6+axis]/2)
                        cpu.float_at(hurt_parts + 0x90 + axis*4, size)
                    # Kirby's native inverse bind transform at the forward target.
                    inverse = native_matrix(translation=(-facing*170/size, -bind_y, 0), scale=(1/size,)*3)
                    for row in range(4):
                        for col in range(4):
                            cpu.float_at(hurt_parts + 0x9C + (col*4+row)*4, inverse[row][col])
                    for index, expected in enumerate((False, True)):
                        hit = PLAYER + ATTACKS + index*ATTACK_STRIDE
                        for axis in range(3):
                            cpu.write(hit + 0x44 + axis*4, cpu.read(hit + 0x18 + axis*4))
                        cpu.r[5] = hit + 0x44
                        cpu.run(0x800EDF24, a0=cpu.read(hit + 0x14))
                        cpu.write(hit, 2)  # native physics NEW -> TRANSFER
                        cpu.r[5] = hurt
                        cpu.run(0x800EFBA4, a0=hit)  # actual hurtbox collision
                        self.assertEqual(bool(cpu.r[2]), expected, (slot, facing, frame, index))
                        cpu.write(hit, 1)  # preserve script-only fixture state

    def test_head_display_windows_and_pointer_restoration(self):
        for action in (0xE4, 0xE5, 0xE6, 0xE7, 0xBD, 0xA, 0x25, 0x0):
            for frame in (0, 7, 8, 14, 15, 19, 20, 23, 24, 29, 30, 45, 46, 59, 60, 111, 112, 156):
                for facing in (-1, 1):
                    cpu = self.fixture(action=action, facing=facing)
                    cpu.float_at(GOBJ + 0x78, frame)
                    expected = (0x81800010, 0x81800020)
                    if action in (0xE4, 0xE5) and self.moves['NSP_HEAD_TAKE'] <= frame < self.moves['NSP_HEAD_RETURN']:
                        expected = (MODEL + self.md['EMPTY_DISPLAY'],
                                    MODEL + self.md['HELD_HEAD_DISPLAY'] if frame < self.moves['NSP_HEAD_RELEASE'] else expected[1])
                    if action in (0xE6, 0xE7) and 15 <= frame < 30:
                        expected = (MODEL + self.md['SCARE_HEAD_DISPLAY'], expected[1])
                    if action == 0xBD and self.moves['TAUNT_HEAD_TAKE'] <= frame < self.moves['TAUNT_HEAD_RETURN']:
                        expected = (MODEL + self.md['EMPTY_DISPLAY'],
                                    MODEL + self.md['HELD_HEAD_DISPLAY'] if frame < self.moves['TAUNT_HEAD_RELEASE'] else expected[1])
                    observed = []
                    cpu.traps[0x800F293C] = lambda state: observed.append((state.read(HEAD + 0x50), state.read(HAND + 0x50)))
                    cpu.run(self.label('Visuals', 'display_'), a0=GOBJ)
                    self.assertEqual(observed, [expected])
                    self.assertEqual((cpu.read(HEAD + 0x50), cpu.read(HAND + 0x50)), (0x81800010, 0x81800020))

    def test_neutral_release_once_across_repeated_or_skipped_frames(self):
        release = self.moves['NSP_HEAD_RELEASE']
        for action in (0xE4, 0xE5):
            for frames in ((1, 8, release-1, release, release, release+1, 46),
                           (1, release+6, release+6, 59)):
                cpu = self.fixture(action=action)
                fired = []
                cpu.traps[self.label('Head', 'fire_')] = lambda state: fired.append(state.float_at(GOBJ + 0x78))
                self.boundaries(cpu)
                for frame in frames:
                    cpu.float_at(GOBJ + 0x78, frame)
                    cpu.run(self.label('Special', 'main_'), a0=GOBJ)
                self.assertEqual(len(fired), 1)
                self.assertEqual(fired, [next(frame for frame in frames if frame >= release)])
                self.assertEqual(cpu.read(PLAYER + 0x17C), 1)

    def test_returned_longer_timelines_and_taunt_are_native_resources(self):
        for slot, duration, loop in (('IDLE', 160, True), ('TAUNT', 156, False),
                                     ('NSP_GROUND', 60, False), ('NSP_AIR', 60, False)):
            tracks = decode_tracks((PACKAGE / f'animations/{slot}.bin').read_bytes(), 26)
            self.assertEqual({track.duration for track in tracks.values()}, {duration})
            self.assertEqual({track.loop for track in tracks.values()}, {loop})
        self.assertEqual(tuple(self.moves['NSP_' + marker] for marker in ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN')),
                         (8, 24, 46))
        self.assertEqual(tuple(self.moves['TAUNT_' + marker] for marker in ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN')),
                         (20, 112, 112))
        cpu = self.fixture(action=0xE4)
        changes = self.boundaries(cpu)
        cpu.write(PLAYER + 0x17C, 1)
        cpu.float_at(GOBJ + 0x78, 59)
        cpu.run(self.label('Special', 'main_'), a0=GOBJ)
        self.assertEqual(changes, [])
        cpu.float_at(GOBJ + 0x78, 60)
        cpu.run(self.label('Special', 'main_'), a0=GOBJ)
        self.assertEqual(changes, [('wait/fall',)])

    def test_taunt_head_swap_does_not_dispatch_neutral_weapon_or_modify_combat_state(self):
        cpu = self.fixture(action=0xBD)
        cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
        cpu.write(PLAYER + 0x17C, 0x11223344)
        cpu.write(PLAYER + 0x294, 0xAABBCCDD)
        draws = []
        cpu.traps[self.label('Head', 'fire_')] = lambda state: self.fail('Taunt spawned a projectile')
        cpu.traps[0x800F293C] = lambda state: draws.append(state.read(HEAD + 0x50))
        for frame in (20, 32, 111, 112, 138, 156):
            cpu.float_at(GOBJ + 0x78, frame)
            cpu.run(self.label('Visuals', 'display_'), a0=GOBJ)
        self.assertEqual(draws, [MODEL + self.md['EMPTY_DISPLAY']]*3 + [0x81800010]*3)
        self.assertEqual(cpu.read(PLAYER + 0xADC), WEAPON_GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0x17C), 0x11223344)
        self.assertEqual(cpu.read(PLAYER + 0x294), 0xAABBCCDD)

    def test_head_spawn_has_real_ownership_position_and_single_active_limit(self):
        for facing in (-1, 1):
            cpu = self.fixture(action=0xE4, facing=facing)
            allocated = []
            def position(state):
                for index, value in enumerate((400., 300., 0.)):
                    state.float_at(state.r[5] + index*4, value)
            def constructor(state):
                self.assertEqual(state.r[4], GOBJ)
                self.assertEqual(state.r[17], PLAYER)
                self.assertEqual(state.r[5], self.label('Head', 'projectile'))
                allocated.append(tuple(state.float_at(state.r[6] + index*4) for index in range(3)))
                state.write(WEAPON + 0x18, state.read(PLAYER + 0x44))  # native owner-facing inheritance
                state.r[2] = WEAPON_GOBJ
            cpu.traps[0x800EDF24], cpu.traps[0x801655C8] = position, constructor
            cpu.run(self.label('Head', 'fire_'), a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER + 0xADC), WEAPON_GOBJ)
            self.assertEqual(cpu.read(WEAPON + 0x2A0), GOBJ)
            self.assertEqual(cpu.read(WEAPON + 0x298), self.label('Head', 'hit_'))
            self.assertEqual(cpu.read(WEAPON + 0x268), 36)
            self.assertEqual(cpu.float_at(WEAPON + 0x20), facing*90.)
            self.assertEqual(cpu.float_at(WEAPON + 0x24), -52.)
            self.assertEqual(allocated, [(400., 300., 0.)])
            cpu.run(self.label('Head', 'fire_'), a0=GOBJ)
            self.assertEqual(len(allocated), 1)

    def test_head_attributes_reuse_head_geometry_and_measured_center(self):
        offset = self.md['HEAD_PROJECTILE_ATTRIBUTES']
        wrapper = target(self.model, offset)
        self.assertNotEqual(wrapper, self.md['HEAD_DISPLAY'])
        self.assertEqual(struct.unpack_from('>I', self.model, wrapper)[0], 0xDA380000)
        self.assertEqual(struct.unpack_from('>I', self.model, wrapper + 8)[0], 0xDE000000)
        self.assertEqual(target(self.model, wrapper + 12), self.md['HEAD_DISPLAY'])
        self.assertEqual(struct.unpack_from('>4I', self.model, wrapper + 16),
                         (0xD8380002, 0x40, 0xDF000000, 0))
        matrix = target(self.model, wrapper + 4)
        integer = struct.unpack_from('>16h', self.model, matrix)
        fraction = struct.unpack_from('>16H', self.model, matrix + 32)
        self.assertEqual(integer, (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -37, -13, 1))
        self.assertEqual(fraction, (0,)*16)
        self.assertIn(offset, chain(self.model, self.table[self.model_id].tbl))
        self.assertEqual(struct.unpack_from('>6h', self.model, offset + 0x10), (0, 0, 0, 0, 0, 0))
        self.assertEqual(struct.unpack_from('>4h', self.model, offset + 0x1C), (55, 0, -55, 55))
        self.assertEqual(struct.unpack_from('>H', self.model, offset + 0x24)[0], 110)
        descriptor = struct.unpack('>16I', self.rom.block(self.label('Head', 'projectile'), 64))
        self.assertEqual(descriptor[2], self.rom.word(self.own_struct + 0x34))
        self.assertEqual(descriptor[3], offset)
        self.assertEqual(descriptor[11], self.label('Head', 'reflect_'))
        self.assertEqual(descriptor[13], 0)  # WPDesc has no proc_dead field

    def test_head_rolls_one_forward_turn_per_twelve_ticks_in_both_facings(self):
        for facing in (-1, 1):
            cpu = self.fixture()
            cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
            cpu.write(WEAPON + 0x18, facing)
            cpu.write(WEAPON + 0x268, 36)
            for tick in range(1, 13):
                cpu.run(self.label('Head', 'main_'), a0=WEAPON_GOBJ)
                self.assertAlmostEqual(cpu.float_at(WEAPON_DOBJ + 0x38), -facing*math.pi*tick/6, places=5)
                self.assertEqual(cpu.r[2], 0)
            self.assertEqual(cpu.read(WEAPON + 0x268), 24)
            self.assertEqual(cpu.read(PLAYER + 0xADC), WEAPON_GOBJ)

    def test_native_head_lifetime_and_cleanup_preserve_newer_objects(self):
        cpu = self.fixture()
        cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
        cpu.write(WEAPON + 0x268, 2)
        cpu.run(self.label('Head', 'main_'), a0=WEAPON_GOBJ)
        self.assertEqual(cpu.r[2], 0)
        self.assertEqual(cpu.read(WEAPON + 0x268), 1)
        cpu.run(self.label('Head', 'main_'), a0=WEAPON_GOBJ)
        self.assertEqual(cpu.r[2], 1)
        self.assertEqual(cpu.read(PLAYER + 0xADC), 0)
        cpu.write(PLAYER + 0xADC, WEAPON_GOBJ + 0x100)
        cpu.run(self.label('Head', 'hit_'), a0=WEAPON_GOBJ)
        self.assertEqual(cpu.read(PLAYER + 0xADC), WEAPON_GOBJ + 0x100)

    def test_head_owner_death_or_replacement_and_stage_contact_remove(self):
        for action, owner in ((0, self.own_id), (7, self.own_id), (0xA, 7)):
            cpu = self.fixture(action=action)
            cpu.write(PLAYER + 8, owner)
            cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
            cpu.run(self.label('Head', 'main_'), a0=WEAPON_GOBJ)
            self.assertEqual(cpu.r[2], 1)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)
        for mask in (1, 0x20, 0x400, 0x801):
            cpu = self.fixture()
            cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
            cpu.traps[0x80167A58] = lambda state: state.write(WEAPON + 0x82, mask, 2)
            cpu.run(self.label('Head', 'stage_'), a0=WEAPON_GOBJ)
            self.assertEqual(cpu.r[2], 1)
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_native_head_process_descends_and_makes_low_floor_hops_until_expiry(self):
        for facing in (-1, 1):
            cpu = self.fixture(facing=facing)
            cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
            cpu.write(WEAPON + 0x18, facing)
            cpu.write(WEAPON + 0x268, 36)
            cpu.write(WEAPON + 0x278, self.label('Head', 'main_'))
            cpu.write(WEAPON + 0x27C, self.label('Head', 'stage_'))
            cpu.write(WEAPON + 0xFC, 1)  # native airborne weapon
            cpu.float_at(WEAPON + 0x20, facing*90.)
            cpu.float_at(WEAPON + 0x24, -52.)
            cpu.float_at(WEAPON_DOBJ + 0x20, 559.6)  # restored hand release incl. model scale
            cpu.map(0x80131300, struct.pack('>I', 0x81007A00))
            for offset, bound in ((0x74, 20000), (0x76, -20000), (0x78, 20000), (0x7A, -20000)):
                cpu.write(0x81007A00 + offset, bound, 2)
            cpu.traps[0x8000DF34] = lambda state: None  # weapon graphics animation
            contacts, destroyed, heights = [], [], []
            def floor_geometry(state):
                # Stage geometry is a boundary. Native movement, previous-mask
                # update, contact-normal reflection and hop cap all execute.
                if state.float_at(WEAPON_DOBJ + 0x20) <= 55:
                    state.float_at(WEAPON_DOBJ + 0x20, 55)
                    state.write(WEAPON + 0x82, 0x800, 2)
                    state.float_at(WEAPON + 0xB0, 1)
                    contacts.append(tick)
            cpu.traps[0x80167A58] = floor_geometry
            cpu.traps[0x8016800C] = lambda state: destroyed.append(tick)
            for tick in range(1, 37):
                cpu.run(0x801662BC, a0=WEAPON_GOBJ)  # actual native weapon process
                heights.append(cpu.float_at(WEAPON_DOBJ + 0x20))
                if tick < 36:
                    self.assertAlmostEqual(cpu.float_at(WEAPON_DOBJ + 0x1C), facing*90*tick)
                    self.assertLessEqual(cpu.float_at(WEAPON + 0x24), 28)
            self.assertLess(heights[0], 559.6)
            self.assertLess(heights[3] - 55, 282.1)  # reaches native Kirby body by tick4
            self.assertEqual(contacts, [8, 26])
            self.assertLessEqual(max(heights[8:]), 185)
            self.assertEqual(destroyed, [36])
            self.assertEqual(cpu.read(PLAYER + 0xADC), 0)

    def test_native_floor_rebound_ignores_separating_and_existing_contacts(self):
        for previous, vertical in ((0, 20.), (0x800, -20.)):
            cpu = self.fixture()
            cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
            cpu.write(WEAPON + 0x80, previous, 2)
            cpu.float_at(WEAPON + 0x20, 90)
            cpu.float_at(WEAPON + 0x24, vertical)
            cpu.float_at(WEAPON + 0xB0, 1)
            cpu.traps[0x80167A58] = lambda state: state.write(WEAPON + 0x82, 0x800, 2)
            cpu.run(self.label('Head', 'stage_'), a0=WEAPON_GOBJ)
            self.assertEqual(cpu.r[2], 0)
            self.assertEqual(cpu.float_at(WEAPON + 0x24), vertical)
            self.assertEqual(cpu.float_at(WEAPON + 0x20), 90)
            self.assertEqual(cpu.read(PLAYER + 0xADC), WEAPON_GOBJ)

    def test_head_reflection_keeps_geometry_aligned_and_native_velocity_work(self):
        cpu = self.fixture()
        before = (.125, -.25, .5)
        for index, value in enumerate(before):
            cpu.float_at(WEAPON_DOBJ + 0x30 + index*4, value)
        cpu.float_at(WEAPON + 0x20, 90.)
        cpu.float_at(WEAPON + 0x24, -52.)
        cpu.write(WEAPON + 8, GOBJ)  # reflecting owner installed by native hit routing
        cpu.write(WEAPON + 0x18, -1)
        cpu.write(PLAYER + 0x44, -1)
        cpu.write(PLAYER + 0x850, 0x81007C00)
        cpu.write(0x81007C02, 1, 2)
        cpu.traps[0x8001863C] = lambda state: state.f.__setitem__(0, float_word(math.atan2(word_float(state.f[12]), word_float(state.f[14]))))
        cpu.run(self.label('Head', 'reflect_'), a0=WEAPON_GOBJ)
        self.assertEqual(cpu.float_at(WEAPON + 0x20), -90.)
        self.assertEqual(cpu.float_at(WEAPON + 0x24), -52.)
        self.assertEqual(tuple(cpu.float_at(WEAPON_DOBJ + 0x30 + index*4) for index in range(3)), before)
        cpu.write(PLAYER + 0xADC, WEAPON_GOBJ)
        cpu.write(WEAPON + 0x268, 36)
        cpu.run(self.label('Head', 'main_'), a0=WEAPON_GOBJ)
        self.assertEqual(cpu.float_at(WEAPON + 0x24), -55.)
        self.assertAlmostEqual(cpu.float_at(WEAPON_DOBJ + 0x38), before[2]+math.pi/6, places=6)

    def test_ground_air_changes_preserve_event_and_hit_records(self):
        cpu = self.fixture(action=0xE6)
        self.boundaries(cpu)
        cpu.write(PLAYER + 0x17C, 1)
        cpu.write(PLAYER + 0x294, 0xAABBCCDD)
        for procedure, kinetics in (('depart_', 1), ('land_', 0)):
            cpu.run(self.label('Special', procedure), a0=GOBJ)
            self.assertEqual(cpu.read(PLAYER + 0x14C), kinetics)
            self.assertEqual(cpu.read(PLAYER + 0x17C), 1)
            self.assertEqual(cpu.read(PLAYER + 0x294), 0xAABBCCDD)
            self.assertEqual(cpu.read(PLAYER + 0x24), 0xE6)

    def test_up_special_impulse_fires_once_and_native_flames_follow_timeline(self):
        for facing in (-1, 1):
            cpu = self.fixture(action=0xEB, facing=facing)
            self.boundaries(cpu)
            flames = []
            cpu.traps[0x800FE9B4] = lambda state: flames.append(tuple(state.float_at(state.r[4] + i*4) for i in range(3)))
            for frame in (1, 7, 8, 8, 12, 16, 20, 20, 30):
                cpu.float_at(GOBJ + 0x78, frame)
                cpu.run(self.label('USP', 'main_'), a0=GOBJ)
            self.assertEqual(cpu.float_at(PLAYER + 0x48), facing*14.)
            self.assertEqual(cpu.float_at(PLAYER + 0x4C), 85.)
            self.assertEqual(cpu.read(PLAYER + 0x14C), 1)
            self.assertEqual(len(flames), 4)
            self.assertEqual(cpu.read(PLAYER + 0x17C), 4)

    def test_up_special_initial_status_commits_jumps_and_installs_cleanup(self):
        for side, action in (('ground', 0xEB), ('air', 0xEE)):
            cpu = self.fixture()
            changes = self.boundaries(cpu)
            cpu.run(self.label('USP', f'initial_{side}_'), a0=GOBJ)
            self.assertEqual(changes, [(action, 0., 1.)])
            self.assertEqual(cpu.read(PLAYER + 0x148, 1), 2)
            self.assertEqual(cpu.read(PLAYER + 0xA0C), self.label('USP', 'cleanup_'))

    def test_up_special_finishes_helpless_and_lands_with_authored_lag(self):
        cpu = self.fixture(action=0xEB)
        changes = self.boundaries(cpu)
        falls = []
        cpu.traps[0x801438F0] = lambda state: falls.append((word_float(state.r[5]), state.read(state.r[29]+0x10), word_float(state.read(state.r[29]+0x14))))
        cpu.float_at(GOBJ + 0x78, 38)
        cpu.write(PLAYER + 0x17C, 4)
        cpu.run(self.label('USP', 'main_'), a0=GOBJ)
        self.assertEqual(len(falls), 1)
        self.assertAlmostEqual(falls[0][0], .65, places=6)
        self.assertEqual(falls[0][1:], (1, .5))
        cpu.run(self.label('USP', 'land_'), a0=GOBJ)
        self.assertEqual(changes[-1], (0x3B, 0., .5))

    def test_forward_throw_uses_native_single_release_flag_and_hit_data(self):
        script = self.labels['SkellingtonMovesData.THROW_F_moveset']
        command, hit_data, wait, release, end = struct.unpack('>5I', self.rom.block(script, 20))
        self.assertEqual((command, wait, release, end), (0x30000000, 0x0400001A, 0x5C000001, 0))
        self.assertEqual(struct.unpack('>7I', self.rom.block(hit_data, 28)), (0x34, 10, 45, 70, 0, 55, 0))
        cpu = self.fixture(action=0xA9)
        cpu.write(PLAYER + 0x840, VICTIM)
        cpu.write(PLAYER + 0x184, 1)
        releases = []
        cpu.traps[0x8014AB64] = lambda state: self.assertEqual(state.r[4], VICTIM)
        cpu.traps[0x8014AFD0] = lambda state: releases.append(tuple(state.r[4:8]))
        cpu.run(0x8014A0C0, a0=GOBJ)
        self.assertEqual(releases, [(VICTIM, 0xFFFFFFFF, 0, 1)])
        self.assertEqual(cpu.read(PLAYER + 0x840), 0)
        self.assertEqual(cpu.read(PLAYER + 0x184), 0)
        cpu.run(0x8014A0C0, a0=GOBJ)
        self.assertEqual(len(releases), 1)

    def test_both_throws_attach_to_the_hand_without_changing_joint_table(self):
        for owner, action in ((self.own_id, 0xA9), (self.own_id, 0xAA),
                              (self.own_id, 0xA7), (7, 0xA9)):
            cpu = self.fixture(action=action)
            cpu.write(PLAYER + 8, owner)
            cpu.write(VICTIM + 0x84, VICTIM + 0x200)
            cpu.write(VICTIM + 0x74, VICTIM + 0x400)
            cpu.write(VICTIM + 0x200 + 0x844, GOBJ)
            cpu.write(VICTIM + 0x400 + 0x10, VICTIM + 0x500)
            cpu.write(ATTR + 0x334, 29)
            cpu.write(PLAYER + 0x8E8 + 29*4, TOP + 0x100)
            cpu.run(0x8014A5F0, a0=VICTIM, stop_at=0x800C9A38)
            self.assertEqual(cpu.r[5], HAND if owner == self.own_id and action in (0xA9,0xAA) else TOP + 0x100)
            self.assertEqual(cpu.read(PLAYER + 0x8E8 + 29*4), TOP + 0x100)
            self.assertEqual(cpu.read(ATTR + 0x334), 29)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--symbols', type=Path, required=True)
    CONFIG = parser.parse_args()
    SkellingtonCompiledTests.__unittest_skip__ = False
    print(f'ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}')
    unittest.main(argv=[__file__], verbosity=2)
