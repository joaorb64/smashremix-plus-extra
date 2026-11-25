"""Execute Boris projectile families and native collision/effect lifecycles.

Run with a matching --rom/--symbols pair. These are bounded native MIPS checks,
not emulator gameplay. Native search, attack records, contact dispatch, in-place
blast helper, timer and particle-effect constructors execute compiled code.
Generic particle allocation, stage geometry and fighter overlap services are
explicit boundaries, so these tests do not claim full engine simulation.
"""
from __future__ import annotations

import argparse
import hashlib
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from test_boris_nsp_runtime import (BattleRom, Mips, STACK, GOBJ, PLAYER, HAND,
                                   BULLET_GOBJ, BULLET, BULLET_DOBJ, float_word,
                                   word_float, symbols)
from scripts.boris.weapons import load_weapons, projectile_config

CONFIG = None
NATIVE_BLAST, NATIVE_EXPLODE = 0x80168F00, 0x80168F2C
CONTACTS, PROCESS, SEARCH = 0x80166BE4, 0x801662BC, 0x800E4ED4
PARTICLE, TRANSFORM, BATTLE, GROUND = 0x81100000, 0x81100200, 0x81101000, 0x81103000
VICTIM, VICTIM_FP, VICTIM_DOBJ = 0x81008000, 0x81009000, 0x8100B000


class ProjectileRom(BattleRom):
    @staticmethod
    def offset(address):
        # Same battle-overlay mapping as native constructor; include bomb
        # explosion code and the native interaction-type jump tables.
        if 0x80165558 <= address < 0x80190000:
            return address - 0x800855C0
        return BattleRom.offset(address)


class ProjectileMips(Mips):
    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        op, rs, rt = ins >> 26, ins >> 21 & 31, ins >> 16 & 31
        fn, rd = ins & 63, ins >> 11 & 31
        if op == 0 and fn in (16, 18, 25):
            if fn == 25:  # multu: native hit-position array byte stride
                product = self.r[rs] * self.r[rt]
                self.hi, self.lo = product >> 32, product & 0xFFFFFFFF
            else:
                self.r[rd] = self.hi if fn == 16 else self.lo
            self.r[0] = 0
            return
        if op in (53, 61):  # ldc1/sdc1 save native callee-saved float pairs
            self.pc = pc
            immediate = ins & 0xFFFF
            immediate -= 0x10000 if immediate & 0x8000 else 0
            address = (self.r[rs] + immediate) & 0xFFFFFFFF
            if rt % 2 or address % 8:
                raise AssertionError("Unaligned native paired floating point transfer")
            for index in range(2):
                if op == 61:
                    self.write(address + index * 4, self.f[rt + index])
                else:
                    self.f[rt + index] = self.read(address + index * 4)
            return
        return super().ordinary(pc)


@unittest.skipUnless(CONFIG, "Run explicitly against a matching Boris ROM and symbols")
class CompiledProjectileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom = ProjectileRom(CONFIG.rom)
        cls.labels = symbols(CONFIG.symbols)
        cls.weapons = load_weapons()

    def callback(self, name):
        return self.labels["BorisProjectiles." + name]

    def fixture(self, kind="rocket"):
        damage, radius, angle, growth, base, lifetime, speed = {
            "rocket": (12, 45, 60, 60, 30, 60, 70),
            "laser": (5, 40, 361, 25, 15, 18, 260),
            "knife": (6, 35, 361, 30, 20, 30, 110),
        }[kind]
        cpu = ProjectileMips(self.rom)
        cpu.map(0x81000000, bytes(0x10000))
        cpu.map(PARTICLE, bytes(0x5000))
        cpu.map(0x80046704, struct.pack(">I", BULLET_GOBJ))
        cpu.map(0x800A50E8, struct.pack(">I", BATTLE))
        cpu.map(0x80131180, bytes(0xC0))
        cpu.map(0x801313C4, struct.pack(">I", 9))
        cpu.write(BULLET_GOBJ + 0x84, BULLET)
        cpu.write(BULLET_GOBJ + 0x74, BULLET_DOBJ)
        cpu.write(BULLET + 4, BULLET_GOBJ)
        cpu.write(BULLET + 8, GOBJ)
        cpu.write(GOBJ + 0x84, PLAYER)
        cpu.write(GOBJ + 0x74, HAND)
        cpu.write(PLAYER + 0x44, 1)
        cpu.write(PLAYER + 0x850, HAND)
        cpu.write(BULLET + 0x18, 1)
        cpu.write(BULLET + 0xFC, 1)  # air
        cpu.write(BULLET + 0x100, 1)
        cpu.write(BULLET + 0x104, damage)
        cpu.float_at(BULLET + 0x108, 1)
        cpu.float_at(BULLET + 0x128, radius)
        cpu.write(BULLET + 0x12C, angle)
        cpu.write(BULLET + 0x130, growth)
        cpu.write(BULLET + 0x138, base)
        cpu.write(BULLET + 0x144, 7, 1)  # fighter/weapon/item classes
        cpu.write(BULLET + 0x146, 28, 2)
        cpu.write(BULLET + 0x148, 0x86 if kind == "laser" else 0x84, 1)
        cpu.write(BULLET + 0x149, 0x80, 1)
        cpu.write(BULLET + 0x150, 1)
        cpu.write(BULLET + 0x268, lifetime)
        cpu.float_at(BULLET + 0x20, speed)
        cpu.float_at(BULLET_DOBJ + 0x1C, 640)
        cpu.float_at(BULLET_DOBJ + 0x20, 120)
        cpu.float_at(BULLET_DOBJ + 0x24, 0)
        for offset in (0x40, 0x44, 0x48):
            cpu.float_at(BULLET_DOBJ + offset, 1)
        cpu.write(BULLET_DOBJ + 0x50, 0x81400100)
        cpu.write(BULLET + 0x278, self.labels["BorisNSP.projectile_main_"] if kind == "laser"
                  else self.callback(kind + "_main_"))
        cpu.write(BULLET + 0x27C, self.labels["BorisNSP.projectile_stage_"] if kind == "knife"
                  else self.callback(kind + "_stage_"))
        for offset in (0x280, 0x284, 0x288, 0x28C):
            cpu.write(BULLET + offset, self.labels["BorisNSP.projectile_hit_"] if kind == "knife"
                      else self.callback("rocket_detonate_" if kind == "rocket" else "laser_hit_"))
        cpu.write(BULLET + 0x290, self.callback("knife_reflect_") if kind == "knife" else 0x80168A14)
        cpu.write(BULLET + 0x294, self.labels["BorisNSP.projectile_hit_"] if kind == "laser" else 0)
        # Native initialization of all four victim records, including group 7.
        cpu.run(0x80168158, a0=BULLET)
        cpu.effects, cpu.sounds, cpu.removed = [], [], []
        cpu.write(PARTICLE + 0x5C, TRANSFORM)
        cpu.write(TRANSFORM + 0x2A, 1, 2)

        def particle(state):
            state.effects.append(tuple(state.r[4:6]))
            state.r[2] = PARTICLE

        cpu.traps[0x800CE9E8] = particle
        cpu.traps[0x800CE1DC] = lambda s: s.r.__setitem__(2, TRANSFORM)
        cpu.traps[0x800CEA14] = lambda s: None
        cpu.traps[0x800CEA40] = lambda s: None
        cpu.traps[0x800269C0] = lambda s: cpu.sounds.append(s.r[4])
        cpu.traps[0x8016800C] = lambda s: cpu.removed.append(s.r[4])
        cpu.traps[0x8001863C] = lambda s: s.f.__setitem__(0, float_word(
            math.atan2(word_float(s.f[12]), word_float(s.f[14]))))
        cpu.traps[0x8000DF34] = lambda s: None  # gcPlayAnimAll
        cpu.map(0x80131300, struct.pack(">I", GROUND))
        cpu.map(0x80131398, bytes(4))
        cpu.write(BULLET + 0x2C, BULLET_DOBJ + 0x1C)
        for offset, bound in ((0x74, 20000), (0x76, -20000), (0x78, 20000), (0x7A, -20000)):
            cpu.write(GROUND + offset, bound, 2)
        return cpu

    def victim(self, cpu, x=640, *, base=VICTIM, team=1):
        """One native fighter damage box; animation matrix updates are boundaries.

        Broad phase, swept rectangle collision, damage queue, attack records,
        shields and ownership/team filtering all execute their actual code.
        """
        fp, dobj, parts, attr = base + 0x1000, base + 0x3000, base + 0x3200, base + 0x3400
        cpu.write(base + 0x84, fp)
        cpu.write(base + 0x74, dobj)
        cpu.write(dobj + 0x84, parts)
        cpu.write(fp + 0xC, team, 1)
        cpu.write(fp + 0xD, 1, 1)
        cpu.write(fp + 0x44, -1)
        cpu.write(fp + 0x9C8, attr)
        cpu.float_at(fp + 0x81C, 1)  # damage multiplier
        for offset in (0x5AC, 0x5B4, 0x5B8, 0x5BC):
            cpu.write(fp + offset, 1)  # normal hitstatus
        cpu.write(fp + 0x5BC + 8, dobj)
        cpu.write(fp + 0x8F4, dobj)
        cpu.write(fp + 0x850, parts + 0x180)
        cpu.write(parts + 0x1A0, 100)  # reflector damage resist
        cpu.float_at(dobj + 0x1C, x)
        cpu.float_at(dobj + 0x20, 120)
        for axis in range(3):
            cpu.float_at(attr + 0x290 + axis * 4, 300)
            cpu.float_at(fp + 0x5BC + 0x20 + axis * 4, 20)
            cpu.float_at(parts + 0x90 + axis * 4, 1)
        for row in range(4):
            cpu.float_at(parts + 0x9C + (row * 4 + row) * 4, 1)
        cpu.float_at(parts + 0x9C + 12 * 4, -x)
        cpu.float_at(parts + 0x9C + 13 * 4, -120)
        cpu.traps[0x800EDE00] = lambda s: None
        cpu.traps[0x800EDE5C] = lambda s: None
        cpu.traps[0x800EA98C] = lambda s: None  # match statistics
        cpu.traps[0x800EA614] = lambda s: None  # staling queue bookkeeping
        cpu.traps[0x800F0C4C] = lambda s: None  # shield feedback position
        cpu.traps[0x80100BF0] = lambda s: None  # generic shield clash effect
        cpu.traps[0x80018EE0] = lambda s: None  # shield direction normalization
        return base, fp

    def search(self, cpu, target):
        cpu.run(SEARCH, a0=target, limit=20000)

    def test_native_fighter_search_preserves_direct_hit_and_hits_neighbor_once(self):
        cpu = self.fixture()
        direct, direct_fp = self.victim(cpu)
        # Keep the second full fighter outside the first fighter fixture region.
        cpu.map(0x81500000, bytes(0x5000))
        neighbor, neighbor_fp = self.victim(cpu, 800, base=0x81500000)
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        self.search(cpu, direct)
        self.search(cpu, neighbor)
        self.assertEqual(cpu.read(direct_fp + 0x7F0), 12)
        self.assertEqual(cpu.read(neighbor_fp + 0x7F0), 0)
        records = bytes(cpu.read(BULLET + offset, 1) for offset in range(0x214, 0x234))
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        self.assertEqual(bytes(cpu.read(BULLET + offset, 1) for offset in range(0x214, 0x234)), records)
        for _ in range(4):
            cpu.run(0x80165F60, a0=BULLET_GOBJ)
            self.search(cpu, direct)
            self.search(cpu, neighbor)
            cpu.run(CONTACTS, a0=BULLET_GOBJ)
            cpu.run(NATIVE_BLAST, a0=BULLET_GOBJ)
        self.assertEqual(cpu.read(direct_fp + 0x7F0), 12)
        self.assertEqual(cpu.read(neighbor_fp + 0x7F0), 12)
        self.assertEqual(cpu.effects, [(9, 0x22)])

    def test_native_team_and_owner_rules_apply_to_flight_and_blast(self):
        for blast in (False, True):
            for team_attack, same_team, same_owner in ((0, True, False), (1, True, False),
                                                     (0, False, False), (1, False, True)):
                cpu = self.fixture()
                victim, fp = self.victim(cpu, team=0 if same_team else 1)
                cpu.write(BATTLE + 2, 1, 1)
                cpu.write(BATTLE + 9, team_attack, 1)
                if same_owner:
                    cpu.write(BULLET + 8, victim)
                if blast:
                    self.detonate(cpu)
                cpu.run(0x80165F60, a0=BULLET_GOBJ)
                self.search(cpu, victim)
                allowed = not same_owner and (team_attack or not same_team)
                self.assertEqual(cpu.read(fp + 0x7F0), 12 if allowed else 0)

    def test_native_shield_search_records_contact_then_blast_cannot_rehit_shield(self):
        cpu = self.fixture()
        victim, fp = self.victim(cpu)
        cpu.write(fp + 0x18C, 0x20)
        # Shield's actual sphere uses the supplied transform and shield scale;
        # isolate that overlap result, while search/stat/record/dispatch execute.
        def shield_overlap(s):
            s.float_at(s.read(s.r[29] + 0x10), 0)
            vector = s.read(s.r[29] + 0x14)
            s.float_at(vector, 1)
            s.r[2] = 1
        cpu.traps[0x800EFF00] = shield_overlap
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        self.search(cpu, victim)
        self.assertEqual(cpu.read(fp + 0x7CC), 12)
        self.assertEqual(cpu.read(fp + 0x7F0), 0)
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        self.search(cpu, victim)
        self.assertEqual(cpu.read(fp + 0x7CC), 12)
        self.assertEqual(cpu.effects, [(9, 0x22)])

    def test_native_pre_search_map_and_expiry_vs_post_search_hit_phase(self):
        for phase, opportunities in (("map", 4), ("expiry", 4), ("hurt", 3)):
            cpu = self.fixture()
            victim, fp = self.victim(cpu, 800)
            cpu.traps[0x800DA034] = lambda s: s.r.__setitem__(2, int(phase == "map"))
            if phase == "expiry":
                cpu.write(BULLET + 0x268, 1)
            if phase == "hurt":
                cpu.write(BULLET + 0x234, 12)
                cpu.run(CONTACTS, a0=BULLET_GOBJ)
            else:
                cpu.run(PROCESS, a0=BULLET_GOBJ)
            observed = 0
            if phase != "hurt":
                self.search(cpu, victim)
                observed += 1
            for _ in range(4):
                cpu.run(PROCESS, a0=BULLET_GOBJ)
                if cpu.removed:
                    break
                self.search(cpu, victim)
                observed += 1
            self.assertEqual(observed, opportunities)
            self.assertEqual(cpu.removed, [BULLET_GOBJ])
            self.assertEqual(cpu.read(fp + 0x7F0), 12)
            self.assertEqual(cpu.effects.count((9, 0x22)), 1)

    def test_sniper_native_swept_rectangle_hits_between_disjoint_endpoints(self):
        cpu = self.fixture("laser")
        victim, fp = self.victim(cpu, 0)
        cpu.write(BULLET + 0x104, 8)
        cpu.write(BULLET + 0x148, 0x84, 1)
        cpu.float_at(BULLET + 0x128, 30)
        cpu.float_at(BULLET_DOBJ + 0x1C, -160)
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        self.search(cpu, victim)
        self.assertEqual(cpu.read(fp + 0x7F0), 0)
        cpu.float_at(BULLET_DOBJ + 0x1C, 160)
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        self.search(cpu, victim)
        self.assertEqual(cpu.read(fp + 0x7F0), 8)
        self.assertNotIn(0x800EFE6C, cpu.traps)
        self.assertNotIn(0x800EE300, cpu.traps)

    def test_high_speed_native_stage_substeps_sweep_across_wall_and_stop(self):
        for facing in (-1, 1):
            cpu = self.fixture("laser")
            cpu.float_at(BULLET_DOBJ + 0x1C, -160 * facing)
            cpu.float_at(BULLET + 0x20, 320 * facing)
            cpu.write(BULLET + 0x27C, self.labels["BorisNSP.projectile_stage_"])
            segments = []

            def wall(s):
                coll = s.r[4]
                previous = s.float_at(coll + 8)
                current = s.float_at(s.read(coll))
                segments.append((previous, current))
                s.r[2] = int(min(previous, current) <= facing * 80 <= max(previous, current))

            # Actual native mpProcessUpdateMain subdivisions and WP map
            # callback execute. The stage's wall dataset is this line fixture.
            cpu.traps[0x800DB838] = wall
            for routine in (0x800DC3C8, 0x800DCF58, 0x800DD578):
                cpu.traps[routine] = lambda s: s.r.__setitem__(2, 0)
            cpu.run(PROCESS, a0=BULLET_GOBJ)
            self.assertEqual(segments, [(-160 * facing, 0), (0, 160 * facing)])
            self.assertEqual(cpu.removed, [BULLET_GOBJ])
            self.assertNotIn(0x80167C04, cpu.traps)
            self.assertNotIn(0x800DA034, cpu.traps)

    def test_native_common_effect_initializer_loads_smoke_and_explosion_resources(self):
        cpu = self.fixture()
        bounds = []
        cpu.traps[0x80009968] = lambda s: s.r.__setitem__(2, GOBJ)
        cpu.traps[0x80009DF4] = lambda s: None

        def bank(s):
            bounds.append(tuple(s.r[4:8]))
            s.r[2] = 9

        cpu.traps[0x801159F8] = bank
        cpu.run(0x800FD18C)
        self.assertEqual(cpu.read(0x801313C4), 9)
        self.assertEqual(len(bounds), 1)
        script_start, script_end, texture_start, texture_end = bounds[0]
        self.assertTrue(0 < script_start < script_end <= len(self.rom.data))
        self.assertTrue(0 < texture_start < texture_end <= len(self.rom.data))
        scripts = self.rom.data[script_start:script_end]
        textures = self.rom.data[texture_start:texture_end]
        script_count = struct.unpack_from(">I", scripts)[0]
        texture_count = struct.unpack_from(">I", textures)[0]
        self.assertGreater(script_count, 0x57)
        self.assertGreater(texture_count, 0)
        for index in (0x22, 0x57):
            offset = struct.unpack_from(">I", scripts, 4 + index * 4)[0]
            self.assertGreaterEqual(offset, 4 + script_count * 4)
            self.assertLess(offset + 48, len(scripts))
            texture = struct.unpack_from(">H", scripts, offset + 2)[0]
            self.assertLess(texture, texture_count)
            texture_offset = struct.unpack_from(">I", textures, 4 + texture * 4)[0]
            self.assertTrue(4 + texture_count * 4 <= texture_offset < len(textures))
        # The constructors use the same initialized common bank, not Samus's
        # loaded model or a character-private bank.
        cpu.run(self.callback("rocket_launch_"), a0=BULLET_GOBJ)
        self.detonate(cpu)
        self.assertEqual(cpu.effects, [(9, 0x57), (9, 0x22)])

    def detonate(self, cpu):
        cpu.run(self.callback("rocket_detonate_"), a0=BULLET_GOBJ)

    def protected(self, cpu):
        # Native owner/team/port/current damage/knockback and all victim records.
        return tuple(cpu.read(BULLET + offset, 1) for start, length in
                     ((8, 0x14), (0x104, 0x24), (0x12C, 0x18), (0x214, 0x20))
                     for offset in range(start, start + length))

    def test_actual_native_explosion_abi_preserves_owner_damage_and_all_victims(self):
        cpu = self.fixture()
        cpu.write(BULLET + 0x104, 19)  # reflected/staled state is already owned
        for offset in range(0x214, 0x234, 4):
            cpu.write(BULLET + offset, 0xA1000000 + offset)
        before = self.protected(cpu)
        cpu.run(NATIVE_EXPLODE, a0=BULLET_GOBJ)
        self.assertEqual(self.protected(cpu), before)
        self.assertEqual(cpu.read(BULLET + 0x278), NATIVE_BLAST)
        self.assertEqual(cpu.read(BULLET + 0x268), 6)
        self.assertEqual(cpu.float_at(BULLET + 0x128), 180)
        self.assertEqual([cpu.read(BULLET + o) for o in (0x20, 0x24, 0x28)], [0] * 3)
        self.assertEqual([cpu.read(BULLET + o) for o in range(0x27C, 0x294, 4)], [0] * 6)
        self.assertEqual(cpu.read(BULLET_DOBJ + 0x50), 0)
        self.assertEqual(cpu.calls, [])

    def test_detonation_is_idempotent_stationary_four_updates_with_impact_effect(self):
        cpu = self.fixture()
        cpu.write(BULLET + 0x148, 0xFF, 1)
        before = self.protected(cpu)
        self.detonate(cpu)
        self.assertEqual(self.protected(cpu), before)
        self.assertEqual(cpu.read(BULLET + 0x100), 1)
        self.assertEqual(cpu.read(BULLET + 0x148, 1) & 0x7E, 0)
        self.assertEqual(cpu.read(BULLET + 0x149, 1) & 0x80, 0x80)
        self.assertEqual(cpu.effects, [(9, 0x22)])
        self.assertEqual(cpu.sounds, [0])
        self.assertEqual([cpu.float_at(TRANSFORM + o) for o in (4, 8, 12)], [640, 120, 0])
        for expected in (3, 2, 1, 0):
            self.detonate(cpu)
            cpu.run(NATIVE_BLAST, a0=BULLET_GOBJ)
            self.assertEqual(cpu.read(BULLET + 0x268), expected)
            self.assertEqual(cpu.r[2], int(expected == 0))
        self.assertEqual(cpu.effects, [(9, 0x22)])
        self.assertEqual(cpu.sounds, [0])
        self.assertEqual(cpu.r[29], STACK)

    def test_native_contact_dispatch_hurt_shield_clash_and_simultaneous_contacts(self):
        for fields in ((0x234,), (0x238,), (0x240,), (0x23C,), (0x234, 0x240, 0x23C)):
            with self.subTest(fields=fields):
                cpu = self.fixture()
                for field in fields:
                    cpu.write(BULLET + field, 12)
                cpu.run(CONTACTS, a0=BULLET_GOBJ)
                self.assertEqual(cpu.effects, [(9, 0x22)])
                self.assertEqual(cpu.read(BULLET + 0x268), 4)
                self.assertEqual(cpu.read(BULLET + 0x278), NATIVE_BLAST)
                self.assertEqual(cpu.removed, [])
                self.assertEqual([cpu.read(BULLET + o) for o in (0x234, 0x238, 0x23C, 0x240)], [0] * 4)
                # A later contact cannot reset lifetime or reenter flight.
                cpu.run(NATIVE_BLAST, a0=BULLET_GOBJ)
                cpu.write(BULLET + 0x240, 12)
                cpu.run(CONTACTS, a0=BULLET_GOBJ)
                self.assertEqual(cpu.read(BULLET + 0x268), 3)
                self.assertEqual(cpu.effects, [(9, 0x22)])

    def test_simultaneous_hurt_and_reflector_cannot_modify_new_blast(self):
        cpu = self.fixture()
        cpu.write(BULLET + 0x234, 12)
        cpu.write(BULLET + 0x254, VICTIM)
        cpu.write(VICTIM + 0x84, VICTIM_FP)
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        self.assertEqual(cpu.read(BULLET + 8), GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x104), 12)
        self.assertEqual(cpu.read(BULLET + 0x254), 0)

    def test_reflected_flight_uses_native_new_owner_team_facing_and_damage(self):
        for kind in ("rocket", "laser"):
            cpu = self.fixture(kind)
            cpu.write(VICTIM + 0x84, VICTIM_FP)
            cpu.write(VICTIM_FP + 0x44, -1)
            cpu.write(VICTIM_FP + 0xC, 2, 1)
            cpu.write(VICTIM_FP + 0xD, 3, 1)
            cpu.write(VICTIM_FP + 0xF, 7, 1)
            cpu.write(VICTIM_FP + 0x18, 99)
            cpu.write(VICTIM_FP + 0x850, VICTIM_DOBJ)
            cpu.write(BULLET + 0x254, VICTIM)
            original_damage = cpu.read(BULLET + 0x104)
            cpu.run(CONTACTS, a0=BULLET_GOBJ)
            self.assertEqual(cpu.read(BULLET + 8), VICTIM)
            self.assertEqual(cpu.read(BULLET + 0x10, 1), 2)
            self.assertEqual(cpu.read(BULLET + 0x11, 1), 3)
            self.assertLess(cpu.float_at(BULLET + 0x20), 0)
            self.assertGreater(cpu.read(BULLET + 0x104), original_damage)
            self.assertEqual(cpu.read(BULLET + 0x268), 60 if kind == "rocket" else 18)
            if kind == "rocket":
                damage = cpu.read(BULLET + 0x104)
                # wpFoxBlasterProcReflector keeps the original WP.lr. The
                # rear smoke must follow the now-negative velocity instead.
                self.assertEqual(cpu.read(BULLET + 0x18), 1)
                cpu.write(BULLET + 0x268, 57)
                cpu.run(self.callback("rocket_main_"), a0=BULLET_GOBJ)
                self.assertEqual(cpu.float_at(TRANSFORM + 4), 690)
                self.detonate(cpu)
                self.assertEqual(cpu.read(BULLET + 8), VICTIM)
                self.assertEqual(cpu.read(BULLET + 0x104), damage)

    def test_smoke_uses_actual_native_script_transform_scale_and_rear_cadence(self):
        for facing in (-1, 1):
            cpu = self.fixture()
            cpu.write(BULLET + 0x18, facing)
            cpu.float_at(BULLET + 0x20, facing * 70)
            cpu.run(self.callback("rocket_launch_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.effects, [(9, 0x57)])
            self.assertEqual([cpu.float_at(TRANSFORM + o) for o in (4, 8, 12)], [640, 120, 0])
            self.assertEqual([cpu.float_at(TRANSFORM + o) for o in (0x1C, 0x20, 0x24)], [0.5] * 3)
            for remaining in range(59, 0, -1):
                before = len(cpu.effects)
                cpu.run(self.callback("rocket_main_"), a0=BULLET_GOBJ)
                self.assertEqual(len(cpu.effects) - before, int(remaining % 4 == 0))
                if remaining % 4 == 0:
                    self.assertEqual(cpu.float_at(TRANSFORM + 4), 640 - facing * 50)
            cpu.run(self.callback("rocket_main_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.effects[-1], (9, 0x22))
            count = len(cpu.effects)
            cpu.run(self.callback("rocket_main_"), a0=BULLET_GOBJ)
            self.assertEqual(len(cpu.effects), count)

    def test_effect_allocation_transform_failure_and_dead_script_still_cleanup(self):
        for fail in ("particle", "transform", "empty"):
            cpu = self.fixture()
            if fail == "particle":
                cpu.traps[0x800CE9E8] = lambda s: s.r.__setitem__(2, 0)
            elif fail == "transform":
                cpu.traps[0x800CE1DC] = lambda s: s.r.__setitem__(2, 0)
            else:
                cpu.write(TRANSFORM + 0x2A, 0, 2)
            cpu.run(self.callback("rocket_launch_"), a0=BULLET_GOBJ)
            cpu.write(BULLET + 0x268, 1)
            cpu.run(self.callback("rocket_main_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.read(BULLET + 0x268), 4)
            self.assertEqual(cpu.read(BULLET + 0x100), 1)
            for _ in range(4):
                cpu.run(NATIVE_BLAST, a0=BULLET_GOBJ)
            self.assertEqual(cpu.r[2], 1)
            self.assertEqual(cpu.sounds, [0])

    def test_laser_end_spark_has_no_attack_motion_reflection_or_explosion(self):
        cpu = self.fixture("laser")
        cpu.write(BULLET + 0x234, 5)
        cpu.write(BULLET + 0x240, 5)
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x100), 0)
        self.assertEqual(cpu.read(BULLET + 0x278), self.callback("laser_end_"))
        self.assertEqual(cpu.read(BULLET + 0x268), 2)
        self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x40), 0.125)
        self.assertNotEqual(cpu.read(BULLET_DOBJ + 0x50), 0)
        self.assertEqual([cpu.read(BULLET + o) for o in (0x20, 0x24, 0x28)], [0] * 3)
        self.assertEqual([cpu.read(BULLET + o) for o in range(0x27C, 0x298, 4)], [0] * 7)
        cpu.run(self.callback("laser_end_"), a0=BULLET_GOBJ)
        self.assertEqual(cpu.r[2], 0)
        cpu.run(self.callback("laser_hit_"), a0=BULLET_GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x268), 1)
        cpu.run(self.callback("laser_end_"), a0=BULLET_GOBJ)
        self.assertEqual(cpu.r[2], 1)
        self.assertEqual(cpu.effects, [])
        self.assertEqual(cpu.sounds, [])

    def test_laser_native_absorb_dispatch_deletes_without_visual_tail(self):
        cpu = self.fixture("laser")
        cpu.write(BULLET + 0x25C, VICTIM)
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        self.assertEqual(cpu.removed, [BULLET_GOBJ])
        self.assertEqual(cpu.read(BULLET + 0x268), 18)
        self.assertEqual(cpu.effects, [])

    def test_native_absorb_search_accepts_laser_and_rejects_physical_rocket(self):
        for kind in ("laser", "rocket"):
            cpu = self.fixture(kind)
            victim, fp = self.victim(cpu)
            cpu.write(fp + 0x18C, 0x00800000)
            cpu.write(fp + 0x2C, 100)
            cpu.traps[0x800EFFCC] = lambda s: s.r.__setitem__(2, 1)
            cpu.run(0x80165F60, a0=BULLET_GOBJ)
            self.search(cpu, victim)
            self.assertEqual(cpu.read(BULLET + 0x25C), victim if kind == "laser" else 0)
            self.assertEqual(cpu.read(fp + 0x2C), 90 if kind == "laser" else 100)
            self.assertEqual(cpu.read(fp + 0x7F0), 0 if kind == "laser" else 12)
            cpu.run(CONTACTS, a0=BULLET_GOBJ)
            self.assertEqual(cpu.removed, [BULLET_GOBJ] if kind == "laser" else [])

    def test_actual_weapon_clash_search_dispatches_one_detonation(self):
        cpu = self.fixture()
        other, other_wp, other_dobj = 0x8100C000, 0x8100C100, 0x8100C500
        cpu.write(BULLET_GOBJ + 4, other)
        cpu.write(other + 0x84, other_wp)
        cpu.write(other + 0x74, other_dobj)
        for offset in range(0, 0x2A0, 4):
            cpu.write(other_wp + offset, cpu.read(BULLET + offset))
        cpu.write(other_wp + 4, other)
        cpu.write(other_wp + 8, VICTIM)
        for offset in range(0, 0x60, 4):
            cpu.write(other_dobj + offset, cpu.read(BULLET_DOBJ + offset))
        cpu.run(0x80165F60, a0=BULLET_GOBJ)
        cpu.run(0x80165F60, a0=other)
        cpu.traps[0x80100BF0] = lambda s: None
        cpu.run(0x80166954, a0=BULLET_GOBJ)
        self.assertEqual(cpu.read(BULLET + 0x23C), 12)
        self.assertEqual(cpu.read(other_wp + 0x23C), 12)
        cpu.run(CONTACTS, a0=BULLET_GOBJ)
        self.assertEqual(cpu.effects, [(9, 0x22)])
        self.assertEqual(cpu.read(BULLET + 0x278), NATIVE_BLAST)

    def test_knife_launch_and_clockwise_spin_are_facing_independent_and_bounded(self):
        phases = []
        for facing in (-1, 1):
            cpu = self.fixture("knife")
            cpu.write(BULLET + 0x18, facing)
            cpu.float_at(BULLET + 0x20, facing * 110)
            cpu.float_at(BULLET_DOBJ + 0x38, math.pi if facing == -1 else 0)
            cpu.run(self.callback("knife_launch_"), a0=BULLET_GOBJ)
            self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x38), 0)
            rotation = []
            previous = 0
            for remaining in range(29, -1, -1):
                # An emitted knife owns its update irrespective of selected
                # weapon or its owner's next action (including death).
                cpu.write(PLAYER + 0xADC, remaining % 10)
                cpu.write(PLAYER + 0x24, 0 if remaining < 15 else 0xE4)
                cpu.run(self.callback("knife_main_"), a0=BULLET_GOBJ)
                angle = cpu.float_at(BULLET_DOBJ + 0x38)
                self.assertTrue(math.isfinite(angle))
                self.assertTrue(-2 * math.pi - 1e-6 <= angle <= 0)
                self.assertEqual(cpu.read(BULLET + 0x268), remaining)
                self.assertEqual(cpu.r[2], int(remaining == 0))
                if remaining:
                    clockwise = (previous - angle) % (2 * math.pi)
                    self.assertAlmostEqual(clockwise, math.pi / 6, places=5)
                else:
                    self.assertEqual(angle, previous)
                self.assertEqual(cpu.float_at(BULLET + 0x20), facing * 110)
                self.assertEqual(cpu.float_at(BULLET + 0x24), 0)
                self.assertEqual(cpu.float_at(BULLET + 0x128), 35)
                rotation.append(angle)
                previous = angle
            self.assertEqual(cpu.r[29], STACK)
            self.assertEqual(cpu.effects, [])
            self.assertEqual(cpu.sounds, [])
            phases.append(rotation)
        self.assertEqual(phases[0], phases[1])

    def test_knife_native_physics_remains_straight_while_visual_rotates_and_expires(self):
        for facing in (-1, 1):
            cpu = self.fixture("knife")
            cpu.float_at(BULLET + 0x20, facing * 110)
            cpu.run(self.callback("knife_launch_"), a0=BULLET_GOBJ)
            cpu.traps[0x800DA034] = lambda s: s.r.__setitem__(2, 0)
            for tick in range(1, 31):
                cpu.run(PROCESS, a0=BULLET_GOBJ)
                self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x1C), 640 + min(tick, 29) * facing * 110)
                self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x20), 120)
                self.assertEqual(cpu.float_at(BULLET_DOBJ + 0x24), 0)
                self.assertEqual(cpu.removed, [BULLET_GOBJ] if tick == 30 else [])
            self.assertEqual(cpu.effects, [])

    def test_knife_reflection_preserves_spin_phase_and_native_owner_damage_lifetime(self):
        for facing in (-1, 1):
            cpu = self.fixture("knife")
            cpu.float_at(BULLET + 0x20, facing * 110)
            cpu.float_at(BULLET_DOBJ + 0x38, -2.61799)
            cpu.write(BULLET + 0x268, 17)
            angle = cpu.read(BULLET_DOBJ + 0x38)
            victim, fp = self.victim(cpu, team=2)
            cpu.write(fp + 0x44, -facing)
            cpu.write(BULLET + 0x254, victim)
            cpu.run(CONTACTS, a0=BULLET_GOBJ)
            self.assertEqual(cpu.read(BULLET + 8), victim)
            self.assertEqual(cpu.read(BULLET + 0x10, 1), 2)
            self.assertEqual(cpu.float_at(BULLET + 0x20), -facing * 110)
            self.assertGreater(cpu.read(BULLET + 0x104), 6)
            self.assertEqual(cpu.read(BULLET + 0x268), 17)
            self.assertEqual(cpu.read(BULLET_DOBJ + 0x38), angle)
            cpu.run(self.callback("knife_main_"), a0=BULLET_GOBJ)
            self.assertAlmostEqual(cpu.float_at(BULLET_DOBJ + 0x38), word_float(angle) - math.pi / 6, places=5)
            self.assertEqual(cpu.read(BULLET + 0x268), 16)
            self.assertEqual(cpu.r[29], STACK)

    def test_knife_native_hurt_and_absorb_search_deal_one_physical_hit_then_delete(self):
        for absorbing in (False, True):
            cpu = self.fixture("knife")
            victim, fp = self.victim(cpu)
            if absorbing:
                cpu.write(fp + 0x18C, 0x00800000)
                cpu.write(fp + 0x2C, 100)
                cpu.traps[0x800EFFCC] = lambda s: self.fail("Physical knife reached absorption overlap")
            cpu.run(0x80165F60, a0=BULLET_GOBJ)
            self.search(cpu, victim)
            self.assertEqual(cpu.read(fp + 0x7F0), 6)
            self.assertEqual(cpu.read(BULLET + 0x25C), 0)
            self.search(cpu, victim)
            self.assertEqual(cpu.read(fp + 0x7F0), 6)
            cpu.run(CONTACTS, a0=BULLET_GOBJ)
            self.assertEqual(cpu.removed, [BULLET_GOBJ])
            self.assertEqual(cpu.effects, [])
            if absorbing:
                self.assertEqual(cpu.read(fp + 0x2C), 100)

    def test_knife_shield_clash_and_stage_contacts_delete_without_blast_or_tail(self):
        for event in ("shield", "clash", "stage"):
            cpu = self.fixture("knife")
            if event == "stage":
                cpu.traps[0x800DA034] = lambda s: s.r.__setitem__(2, 1)
                cpu.run(PROCESS, a0=BULLET_GOBJ)
            else:
                cpu.write(BULLET + (0x240 if event == "shield" else 0x23C), 6)
                cpu.run(CONTACTS, a0=BULLET_GOBJ)
            self.assertEqual(cpu.removed, [BULLET_GOBJ])
            self.assertEqual(cpu.read(BULLET + 0x278), self.callback("knife_main_"))
            self.assertEqual(cpu.effects, [])
            self.assertEqual(cpu.sounds, [])

    def test_family_descriptors_launch_callback_and_sound_contract(self):
        for weapon in self.weapons:
            descriptor = self.labels["BorisWeaponsData.projectile_" + weapon["key"]]
            values = struct.unpack(">8I", self.rom.block(descriptor + 0x14, 32))
            kind = projectile_config(weapon)["kind"]
            nsp = lambda name: self.labels["BorisNSP." + name]
            if kind == "rocket":
                hit = self.callback("rocket_detonate_")
                expected = (self.callback("rocket_main_"), self.callback("rocket_stage_"),
                            hit, hit, hit, hit, 0x80168A14, 0)
            elif kind == "laser":
                hit = self.callback("laser_hit_")
                expected = (nsp("projectile_main_"), self.callback("laser_stage_"),
                            hit, hit, hit, hit, 0x80168A14, nsp("projectile_hit_"))
            elif kind == "knife":
                hit = nsp("projectile_hit_")
                expected = (self.callback("knife_main_"), nsp("projectile_stage_"),
                            hit, hit, hit, hit, self.callback("knife_reflect_"), 0)
            else:
                hit = nsp("projectile_hit_")
                expected = (nsp("projectile_main_"), nsp("projectile_stage_"),
                            hit, hit, hit, hit, 0x80168A14, 0)
            self.assertEqual(values, expected, weapon["key"])
            record = self.labels["BorisWeaponsData.weapons"] + weapon["id"] * 0x50
            self.assertEqual(self.rom.word(record + 0x44), self.callback(kind + "_launch_") if kind in {"rocket", "knife"} else 0)
            self.assertEqual(self.rom.word(record + 0x24), {"rocket": 0, "laser": 7, "knife": 0x12}.get(kind, 0x4C2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    CONFIG = parser.parse_args()
    CompiledProjectileTests.__unittest_skip__ = False
    print(f"Compiled-ROM projectile checks: {CONFIG.rom}")
    print(f"ROM SHA256: {hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest()}")
    unittest.main(argv=[__file__], verbosity=2)
