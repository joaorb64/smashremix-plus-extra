"""Native19-File Mises player successor with real A0C initialization order.

Every row, predicate, event and callback comes from the actual new ROM. No
proposed parameter array, disabled-cell mapping or assembled event buffer.
"""
import copy
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
from scripts.mises import normal41_contract as C
from scripts.mises.normal41_compiled import CapturedNormals
from scripts.mises.normals_native_context_v3 import NormalPlayer
from scripts.mises.normal_status_lifecycle import before_resource_load
from scripts.mises.battle_stale_environment import initialize as initialize_stale_environment
from scripts.mises.source_contract import display_triangles
from scripts.mises.attack_data import ATTACKS
from scripts.mises.cubic_interval import BITS
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.rodman.kit_native_fixture import (KitMips, O, FP, TOP, ATTR, NODES,
    actor_size, map_contact_reset_arrays, body_pose)
from scripts.rodman.kit_compiled_fixture import load_actual_body, MOTION
from tests.blitz_mips import word_float

BATTLE = 0x81708000


def packet_poses(slot, data):
    """Independent saved-byte samples, never native execution or source poses."""
    if slot in ATTACKS:
        duration = ATTACKS[slot]['duration']
        pointers, _ = FT.pointer_array(data, 0)
        C.need(len(pointers) == 26 and all(p is not None for p in pointers), 'Actual complete26 finite CUBIC programs required')
        values = []
        for pointer in pointers:
            track, end = FT.simulate16(data, pointer, duration + 1)
            C.need(end == duration, 'Actual CUBIC finite END changed')
            values.append([[pose[bit] for bit in BITS] for pose in track])
        return np.asarray(values).transpose(1, 0, 2)
    tracks = decode_tracks(data, 26)
    return np.asarray([[unpack_pose(tracks[j].sample(t)) for j in range(26)]
        for t in range(tracks[0].duration + 1)])


class CapturedNormalPlayer(NormalPlayer):
    """Reuse native dispatch methods only; never the prospective constructor."""
    def __init__(self, context):
        if not isinstance(context, CapturedNormals):
            raise TypeError('Actual complete41/19-File context required')
        self.context = context
        self.rom, self.labels, self.own_id, self.profile = context.rom, context.labels, context.own_id, context.profile
        self.rows = {**context.rows, **context.native_end_bindings}
        self.book = context.book
        self.attributes = context.main[context.attrs:context.attrs + context.profile['engine']['attribute_size']]
        self.size = struct.unpack_from('>f', self.attributes)[0]
        start = self.profile['descriptor']['high_offset']
        self.descriptor = context.model[start:start + 27 * 44]
        self.motion = bytes(context.table[self.rom.word(context.struct + 4)].extract('data'))
        self.book_vertices = np.asarray(sorted(set(map(tuple, self.book['local_vertices']))), float)
        field = start + self.book['joint_index'] * 44 + 4
        dl = (int.from_bytes(context.model[field:field + 4], 'big') & 65535) * 4
        vertices = set(map(tuple, self.book['local_vertices']))
        C.need(len([tri for tri in display_triangles(context.model, dl) if all(tuple(v[:3]) in vertices for v in tri)]) == 48,
               'Actual processed new File must retain all48 original book faces')
        self.expected = {}
        for row in context.rows.values():
            slot, data = row['slot'], row['binary']
            if slot in self.expected:
                continue
            self.expected[slot] = packet_poses(slot, data)

    def unchanged(self):
        C.need(C.inventory(self.context.package) == self.context.raw and
               C.sha(self.context.rom_path) == self.context.build['rom_sha256'] and
               C.sha(self.context.symbol_path) == self.context.build['symbols_sha256'], 'Actual captured subject changed')

    def event_pointer(self, row):
        event = row['event']
        if event == 0x80000000:
            return 0
        if event >= 0x80000000:
            C.need(0x80400000 <= event < self.context.resident_limit, 'Actual custom event is outside captured resident range')
            return event
        C.need(0 <= event < len(self.motion), 'Actual retained native command offset outside own captured motion File')
        return MOTION + event

    def fixture(self, action=0xA, facing=1, factor=1.):
        c = KitMips(self.rom)
        c.map(O, bytes(0x10000))
        c.map(ATTR, self.attributes)
        c.map(NODES, bytes(0x10000))
        c.map(MOTION, self.motion)
        c.write(O, 0x3E8)
        c.write(O + 0x84, FP)
        c.write(O + 0x74, TOP)
        c.write(FP + 4, O)
        c.write(FP + 8, self.own_id)
        c.write(FP + 0x9C8, ATTR)
        c.write(FP + 0x44, facing & 0xFFFFFFFF)
        c.write(FP + 0x1B4, 0x8000, 2)
        c.write(FP + 0x1B6, 0x4000, 2)
        c.write(FP + 0x8E8, TOP)
        c.write(TOP + 4, O)
        c.write(TOP + 0x14, 1)
        c.write(TOP + 0x84, 0x8100E000)
        c.write(FP + 0x78, TOP + 0x1C)
        map_contact_reset_arrays(self, c)
        actor_size(self, c, factor)
        c.map(0x80130D94, bytes(2))
        c.map(0x80130D96, bytes(2))
        c.map(0x800A50E8, struct.pack('>I', BATTLE))
        c.map(BATTLE, bytes(10))
        for off, length in ((0x54, 4), (0xD0, 4), (0xE4, 8)):
            c.map(BATTLE + off, bytes(length))
        initialize_stale_environment(self,c)
        c.map(0x800466FC, struct.pack('>I', O))
        c.map(0x80046700, bytes(4))
        c.map(0x801311A0, bytes(32))
        # Only independent cache/availability services are supplied. The actual
        # compiled predicate tables and common/native functions are not mapped.
        c.traps[0x800EB648] = lambda state: None
        for entry in (0x80149E24, 0x80146064):
            c.traps[entry] = lambda state: state.r.__setitem__(2, 0)
        c.status_requests, c.current, c.facing, c.factor = [], self.rows[action], facing, factor
        c.status_lifecycle = []
        def status(state):
            requested = state.r[5]
            C.need(requested in self.rows and state.r[4] == O and state.read(O + 0x84) == FP and state.read(FP + 4) == O,
                   'Actual captured status owner/resource differs')
            row = self.rows[requested]
            start, speed, preserve = word_float(state.r[6]), word_float(state.r[7]), state.read(state.r[29] + 0x10)
            C.need((start, speed) == (0., 1.) and (preserve == 0 or requested in self.context.native_end_bindings),
                   'Actual native constructor load ABI changed')
            previous = state.read(FP + 0x24)
            state.status_requests.append(dict(previous=previous, action=requested, slot=row['slot'], actual_File=row['file'],
                actual_events=row['event'], flags=row['flags'], source_clock_before=state.float_at(O + 0x78),
                actual_ready_before=state.read(FP + 0x180), actual_buffer_before=state.read(FP + 0xB18),
                source_pose_before=body_pose(state), native_caller=hex(state.r[31] - 8)))
            before_resource_load(self, state, row, preserve)
            load_actual_body(self, state, row, self.event_pointer(row), state.facing)
            self.callbacks(state, row, previous)
            state.current = row
            state.status_requests[-1].update(native_loaded_first_pose=body_pose(state), native_loaded_first_clock=state.float_at(O + 0x78),
                actual_pending_status_lifecycle=state.status_lifecycle[-1])
        C.need(status.__code__.co_freevars == ('self',), 'Captured status service must capture immutable context only')
        c.traps[0x800E6F24] = status
        load_actual_body(self, c, c.current, self.event_pointer(c.current), facing)
        self.callbacks(c, c.current, 0xA)
        # The real compiled FTData/parameter array are read directly from ROM.
        c.write(FP + 0x9C4, self.context.struct)
        return c


def startup_snapshot(c):
    """Observe complete actor CPU/RAM/metadata without changing read traces."""
    expected = {'rom', 'r', 'f', 'hi', 'lo', 'condition', 'regions', 'traps', 'calls', 'reads', 'writes', 'pc',
        'status_requests', 'status_lifecycle', 'battle_stale_environment', 'current', 'facing', 'factor'}
    C.need(set(vars(c)) == expected, 'New captured CPU metadata needs an explicit snapshot policy')
    row = {k: v for k, v in c.current.items() if k != 'binary'}
    row['binary_sha256'] = C.digest(c.current['binary'])
    return dict(RAM=[(address, len(data), C.digest(data)) for address, data in c.regions],
        GPR=list(c.r), FPR=list(c.f), HI=c.hi, LO=c.lo, condition=c.condition, PC=c.pc,
        status_requests=copy.deepcopy(c.status_requests), status_lifecycle=copy.deepcopy(c.status_lifecycle),
        battle_stale_environment=copy.deepcopy(c.battle_stale_environment),
        current=row, facing=c.facing, factor=c.factor,
        trap_addresses=sorted(c.traps), calls=copy.deepcopy(c.calls), reads=list(c.reads), writes=list(c.writes),
        ROM_sha256=C.digest(c.rom.data))


def snapshot_digest(record):
    return C.digest(C.encode(record))


def _mutable_ids(value):
    found, visited = set(), set()
    def visit(item):
        if id(item) in visited:
            return
        visited.add(id(item))
        if isinstance(item, (dict, list, bytearray, set)):
            found.add(id(item))
            if isinstance(item, dict):
                for key, val in item.items():
                    visit(key)
                    visit(val)
            elif not isinstance(item, bytearray):
                for val in item:
                    visit(val)
        elif isinstance(item, tuple):
            for val in item:
                visit(val)
    visit(value)
    return found


def clone_precontact_actor(original, snapshot):
    """Copy an actual native startup, never fabricate an active pose or event.

    All mutable guest state is independent. Callback functions may share only
    immutable context; no closure may retain the original actor CPU.
    """
    C.need(startup_snapshot(original) == snapshot, 'Original native startup changed before reuse')
    for callback in original.traps.values():
        C.need(all(cell.cell_contents is not original for cell in (callback.__closure__ or ())),
            'A trap closure retains the original CPU; deepcopy cannot rebind it')
    clone = copy.deepcopy(original)
    C.need(startup_snapshot(clone) == snapshot and clone.rom.data == original.rom.data,
        'Copied actor RAM/register/FPU/HI/LO/condition/metadata differ')
    # Retain these wrappers during comparison: temporary dict IDs can otherwise
    # be recycled between calls and falsely appear to be shared guest storage.
    original_metadata = {k: v for k, v in vars(original).items() if k not in ('rom', 'traps')}
    clone_metadata = {k: v for k, v in vars(clone).items() if k not in ('rom', 'traps')}
    C.need(clone.traps is not original.traps and
        not (_mutable_ids(original_metadata) & _mutable_ids(clone_metadata)),
        'Copied actor shares mutable RAM/metadata/lists with original')
    for (left_address, left), (right_address, right) in zip(original.regions, clone.regions):
        C.need(left_address == right_address and left == right and left is not right,
            'Every copied RAM mapping must retain bytes/address and independent storage')
    # These physical controls queue damage only. An unexpected status transfer
    # must fail rather than extending the supplied resource boundary silently.
    def disallowed_status(state):
        raise RuntimeError('Unexpected native status request during bounded precontact victim control: ' + hex(state.r[5]))
    clone.traps[0x800E6F24] = disallowed_status
    return clone
