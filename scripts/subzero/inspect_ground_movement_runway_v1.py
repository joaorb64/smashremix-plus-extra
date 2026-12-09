"""Read-only collision-file runway inventory from the matching public104 ROM.

No native instructions execute. Logical File relocations retain their File IDs;
this does not substitute a collision array or prove runtime ground contact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.subzero import ground_compact_public_contract_v1 as P
from scripts.subzero.compiled_ground_compact_private_v1 import CompiledRom, table_metadata

C = P.C


class LogicalFiles:
    def __init__(self, table):
        self.table, self.loaded = table, {}

    def file(self, fid):
        if fid not in self.loaded:
            if type(fid) is not int or not 0 <= fid < len(self.table):
                raise ValueError('Invalid logical File ID')
            entry = self.table[fid]
            raw = bytes(entry.extract('data'))
            dependencies = [x[0] for x in struct.iter_unpack('>H', entry.idx)]
            refs = {}
            for head, external in ((entry.tbl, False), (entry.res, True)):
                if head is None:
                    continue
                site, seen, ordinal = head, set(), 0
                while True:
                    if site in seen or site % 4 or not 0 <= site <= len(raw)-4 or site in refs:
                        raise ValueError('Cyclic, duplicate or out-of-bounds logical relocation')
                    seen.add(site)
                    word = struct.unpack_from('>I', raw, site)[0]
                    if external and ordinal >= len(dependencies):
                        raise ValueError('External relocation exceeds its dependency list')
                    refs[site] = (dependencies[ordinal] if external else fid, (word & 0xFFFF)*4)
                    ordinal += int(external)
                    if word >> 16 == 0xFFFF:
                        break
                    site = (word >> 16)*4
                if external and ordinal != len(dependencies):
                    raise ValueError('External relocation omits a dependency')
            self.loaded[fid] = (raw, refs)
        return self.loaded[fid]

    def read(self, point, fmt):
        raw, _ = self.file(point[0])
        length = struct.calcsize(fmt)
        if not 0 <= point[1] <= len(raw)-length:
            raise ValueError('Logical typed read escapes File payload')
        return struct.unpack_from(fmt, raw, point[1])

    def pointer(self, point):
        return self.file(point[0])[1][point[1]]


def plus(point, offset):
    return point[0], point[1]+offset


def stage_record(rom, logical, stage):
    pair = 0x8012C520+8*stage
    fid, head = rom.word(pair), rom.word(pair+4)
    header = fid, head
    geometry = logical.pointer(plus(header, 0x40))
    vdata, ids, links, info, objects = [logical.pointer(plus(geometry, n)) for n in (4, 8, 12, 16, 24)]
    count = logical.read(geometry, '>H')[0]
    object_count = logical.read(plus(geometry, 20), '>H')[0]
    if not 1 <= count <= 32 or not 0 <= object_count <= 512:
        raise ValueError('Stage geometry cardinality exceeds the native domain')
    descriptors = logical.pointer(plus(header, 16))
    groups = []
    for number in range(count):
        row = plus(info, number*18)
        yak, start, total = logical.read(row, '>HHH')
        descriptor = logical.read(plus(descriptors, 44*yak), '>II9f')
        floors = []
        for line in range(start, start+total):
            first, length = logical.read(plus(links, 4*line), '>HH')
            if not 2 <= length <= 512:
                raise ValueError('Floor polyline vertex count outside native domain')
            indices = logical.read(plus(ids, first*2), '>'+'H'*length)
            points = [logical.read(plus(vdata, 6*i), '>hhH') for i in indices]
            floors.append(dict(line=line, points=points))
        groups.append(dict(yakumono=yak, descriptor_id=descriptor[0],
            descriptor_TRS=list(descriptor[2:]), floors=floors))
    raw, _ = logical.file(objects[0])
    return dict(stage=stage, file=fid, ground_header_offset=head, geometry=geometry,
        mapobj_count=object_count, mapobj_pointer=objects,
        mapobj_first96_hex=raw[objects[1]:objects[1]+96].hex(),
        map_objects_stride6=[logical.read(plus(objects, i*6), '>Hhh') for i in range(object_count)],
        collision_groups=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    cap = args.capture.resolve()
    if args.output.exists():
        raise ValueError('Fresh diagnostic output required')
    P.require_public_compile(cap, cap/'inputs')
    build = C.read(cap/'build.json')
    rom = CompiledRom(Path(build['captured_rom']))
    _, _, table = table_metadata(rom, build)
    logical = LogicalFiles(table)
    stages = [stage_record(rom, logical, s) for s in (6, 10)]
    report = dict(schema='subzero-public104-static-native-map-runway-inventory-v1', passed=True,
        build_sha256=C.sha(cap/'build.json'), ROM_sha256=P.ROM_SHA, symbols_sha256=P.SYMBOLS_SHA,
        helper_sha256=C.sha(Path(__file__)), stages=stages,
        map_spawn_consumer_words=[hex(rom.word(a)) for a in range(0x800FAF64, 0x800FB010, 4)],
        loaded_File_payload_SHA={str(fid): hashlib.sha256(raw).hexdigest() for fid, (raw, _) in logical.loaded.items()},
        native_CPU_or_runtime_collision_or_movement_accepted=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as stream:
        stream.write(C.encode(report))
    print(json.dumps(dict(passed=True, report=str(args.output), sha256=C.sha(args.output),
        floors={s['stage']: [f for g in s['collision_groups'] for f in g['floors']] for s in stages})))


if __name__ == '__main__':
    main()
