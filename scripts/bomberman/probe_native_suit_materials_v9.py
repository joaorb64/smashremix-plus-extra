"""Genuine local GC/File/MObj construction and costume scripts, with no actor seed.

This does not construct a fighter or test its warm costume/expression setter.
Native image indices are read alongside independently qualified image hashes;
no draw, lighting, RSP/RDP or gameplay claim is made.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from tests.blitz_mips import Mips, symbols, STACK, float_word, word_float
from tests.test_css_preview_runtime import CssRom
import tests.css_native_files as FILES
from scripts.bomberman.prepare import load_folder


class LocalRom(CssRom):
    def offset(self, address):
        # Newly exercised lbCommon helper is in ovl0, not the fighter overlay.
        if 0x800C7840 <= address < 0x800D62B0:
            return address - 0x80084620
        return super().offset(address)


class LocalCpu(Mips):
    fcr31 = 0
    initialization_context = 'bomberman-pinned-US-initialized-segments-v3'

    def run(self, entry, *args, **kwargs):
        if entry == 0x800CDF78 and not hasattr(self, 'initialization_receipt'):
            # NativePreviewFiles declares only its task heap and scene input
            # before this first native call. Check whole BSS spans, not merely
            # the controller bytes that exposed the original SYS overmapping.
            spans = [('SYS', 0x8003FAD0, 0x800A1980),
                     ('SC-zbuffer', 0x800A44D0, 0x800C7840),
                     ('ovl0', 0x800D62B0, 0x800D6490),
                     ('ovl2', 0x80130D40, 0x80131B00),
                     ('ovl3', 0x8018CF80, 0x8018D0C0)]
            declared = {0x800A4AD0: self.read(0x800A4AD0, 1)}
            heap = [0x10000, 0x8013C4C0, 0x803903E0, 0x802459D0]
            for i, wanted in enumerate(heap):
                at = 0x800465E8 + i * 4
                if self.read(at) != wanted:
                    raise ValueError('Declared task-heap input differs')
                declared.update({at + j: b for j, b in enumerate(wanted.to_bytes(4, 'big'))})
            rows = []
            for name, begin, end in spans:
                values = bytes(self.read(at, 1) for at in range(begin, end))
                if any(value != declared.get(begin + i, 0) for i, value in enumerate(values)):
                    raise ValueError('Native initialized-segment context has nonzero BSS: ' + name)
                rows.append(dict(name=name, begin=hex(begin), end=hex(end), bytes=len(values),
                                 sha256=hashlib.sha256(values).hexdigest()))
            initialized = []
            for begin, end, delta in ((0x800D6490, 0x800D6FE0, 0x80084800),
                                      (0x80130D00, 0x80130D40, 0x80084800)):
                expected = self.rom.data[begin-delta:end-delta]
                effective = bytes(self.read(at, 1) for at in range(begin, end))
                if effective != expected:
                    raise ValueError('Effective initialized ovl2 prefix/tail differs from ROM')
                initialized.append(dict(begin=hex(begin), end=hex(end),
                    sha256=hashlib.sha256(effective).hexdigest()))
            adapter = Path(__file__).resolve()
            consumer = Path(sys.modules[type(self).__module__].__file__).resolve()
            self.initialization_receipt = dict(context=self.initialization_context,
                first_native_entry=hex(entry), checked_BSS=rows,
                checked_initialized_prefix_and_tail=initialized,
                adapter_sha256=hashlib.sha256(adapter.read_bytes()).hexdigest(),
                consumer_sha256=hashlib.sha256(consumer.read_bytes()).hexdigest(),
                declared_task_heap=heap, declared_scene_byte=declared[0x800A4AD0],
                controller_bytes=bytes(self.read(0x80045228+i, 1) for i in range(10)).hex(),
                initialized_frame_counter=self.read(0x8003CB30),
                no_controller_or_frame_counter_seed=True)
        return super().run(entry, *args, **kwargs)
    def ordinary(self, pc):
        ins = self.read(pc, instruction=True)
        if ins >> 26 == 17:
            rs, rt, rd = ins >> 21 & 31, ins >> 16 & 31, ins >> 11 & 31
            if rs in (2, 6) and rd == 31:
                self.pc = pc
                if rs == 2:
                    self.r[rt] = (self.fcr31 & ~(1 << 23)) | (int(self.condition) << 23)
                else:
                    self.fcr31 = self.r[rt]
                    self.condition = bool(self.fcr31 & (1 << 23))
                self.r[0] = 0
                return
        if ins >> 26 == 17 and ins >> 21 & 31 == 16 and ins & 63 in (12, 13, 14, 15, 36):
            self.pc = pc
            rd, fd, fn = ins >> 11 & 31, ins >> 6 & 31, ins & 63
            value = word_float(self.f[rd])
            mode = {12: 0, 13: 1, 14: 2, 15: 3}.get(fn, self.fcr31 & 3)
            if not math.isfinite(value):
                raise ArithmeticError('Nonfinite native FPU conversion')
            converted = (round, math.trunc, math.ceil, math.floor)[mode](value)
            if not -0x80000000 <= converted < 0x80000000:
                raise ArithmeticError('Out-of-range native int32 FPU conversion')
            self.f[fd] = converted & 0xFFFFFFFF
            return
        return super().ordinary(pc)

    def map(self, at, data):
        # Pinned US ROM segment identities and initialized extents. These are
        # initial mappings only; native writes/DMA remain ordinary RAM writes.
        ends = {0x80000400: 0x8003FAD0, 0x800C7840: 0x800D62B0,
                0x80116000: 0x80130D40}
        if at == 0x80116000:
            # The generic File fixture omits the ovl2 prefix. It is initialized
            # text, not BSS; preserve its real ROM bytes in this native context.
            super().map(0x800D6490, self.rom.data[0x51C90:0x527E0])
        ovl0_before = None
        if at == 0x800C7840 and hasattr(self, 'initialization_receipt'):
            ovl0_before = bytes(self.read(a, 1) for a in range(0x800D62B0, 0x800D6490))
        if at in ends:
            requested = len(data)
            data = data[:ends[at] - at]
            if not hasattr(self, 'initialization_maps'):
                self.initialization_maps = []
            self.initialization_maps.append(dict(begin=hex(at), requested_bytes=requested,
                mapped_end=hex(at + len(data)), sha256=hashlib.sha256(data).hexdigest()))
        result = super().map(at, data)
        if ovl0_before is not None:
            after = bytes(self.read(a, 1) for a in range(0x800D62B0, 0x800D6490))
            if after != ovl0_before:
                raise ValueError('Late ovl0 ROM map overwrote already initialized File BSS')
            self.initialization_receipt['late_ovl0_map_preserved_File_BSS'] = True
        return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--asset-report', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh diagnostic output required')
    build = json.loads((a.capture / 'build.json').read_bytes())
    rom = LocalRom(a.capture / 'ssb64asm_extra.z64')
    if rom.word(0x800C8CB8) != 0x27BDFFC0:
        raise ValueError('Matching native lbCommon entry prologue required')
    if hashlib.sha256(rom.data).hexdigest() != build['rom_sha256']:
        raise ValueError('Matching immutable suit capture required')
    # Independent finite rounding witnesses before using this private CPU.
    test = LocalCpu(rom)
    test.map(0x81000500, (0x46001024).to_bytes(4, 'big')) # cvt.w.s f0,f2
    for mode, expected in enumerate(((2, -2), (1, -1), (2, -1), (1, -2))):
        for value, wanted in zip((1.75, -1.75), expected):
            test.fcr31 = mode
            test.f[2] = float_word(value)
            test.ordinary(0x81000500)
            if test.f[0] != wanted & 0xFFFFFFFF:
                raise AssertionError('Private finite rounding witness failed')
    labels = symbols(a.capture / 'symbols.log')
    FILES.Mips = LocalCpu
    f = FILES.NativePreviewFiles(rom, labels)
    q = f.cpu
    helper_bytes = rom.block(0x800C8CB8, 0x800C8DB4 - 0x800C8CB8)
    q.map(0x800C8CB8, helper_bytes)
    memory, offset = q.region(0x800C8CB8, len(helper_bytes))
    if bytes(memory[offset:offset + len(helper_bytes)]) != helper_bytes:
        raise ValueError('Full effective helper text differs from matching ROM')
    q.traps.pop(0x80009968)
    q.map(0x81000000, bytes(0x10000))
    own_kind = rom.fighter_id(labels['Character.BOMBERMAN_character_struct'])
    if q.read(labels['Costumes.extra_costumes_table'] + own_kind * 4) != 0:
        raise ValueError('This local identity context cannot cover custom-costume tables')
    identity = 0x82000000
    q.map(identity, bytes(8) + own_kind.to_bytes(4, 'big'))
    report = dict(schema='bomberman-local-native-suit-materials-v9', passed=False,
        rom_sha256=build['rom_sha256'], rows=[], phase='setup',
        native_actor_or_warm_costume_setter_or_draw_GPU_accepted=False,
        service_boundaries=['ROM DMA', 'VPK decoder', 'unused particle-registration boundaries'])
    report['native_initialization_context'] = q.initialization_receipt
    def save():
        a.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    def run(pc, a0=None, a1=0, a2=0, a3=0):
        report['last_entry'] = hex(pc)
        if q.read(pc, instruction=True) != rom.word(pc):
            raise ValueError('Effective CPU entry differs from exact native ROM: ' + hex(pc))
        if pc in q.traps:
            raise ValueError('Required native function is trapped')
        q.r[5:8] = [a1, a2, a3]
        q.run(pc, a0=a0, limit=2000000)
        return q.r[2]
    try:
        task = 0x8013B99C - 0x80001D80
        size = lambda off: struct.unpack_from('>I', rom.data, task + off)[0]
        setup = [0, 0, size(0x44), 0, 0, 0, 0, 0, 0, 0, size(0x58), 0, 0, 0, 0, 0, 0, 0, 0, 0, size(0x74), 0, 0, size(0x7C), 0, 0, size(0x84)]
        for i, value in enumerate(setup):
            q.write(0x81008000 + i * 4, value)
        run(0x8000A6E0, 0x81008000)
        for i, value in enumerate([f.table_start, f.table_count, 0, 0, 0x803A1000, 120, 0x803A2000, 7]):
            q.write(0x81009000 + i * 4, value)
        run(0x800CDF78, 0x81009000)
        resource = json.loads((a.capture / 'qualification-v1/resource-boot.json').read_bytes())
        table = {r['name']: int(r['file_id'], 16) for r in resource['resources']}
        closure = resource['computed_main_dependency_bytes']
        reservation = run(0x80004980, closure + 32, 16)
        dest = reservation + 16
        guard = bytes.fromhex('D15EA5E5') * 4
        for address in (reservation, dest + closure):
            for i, value in enumerate(guard):
                q.write(address + i, value, 1)
        report['phase'] = 'native-files'
        main_base = run(0x800CDC88, table['BOMBERMAN_MAIN'], dest)
        char_base = run(0x800CDC88, table['BOMBERMAN_CHARACTER'], dest)
        source = load_folder(a.capture / 'inputs')
        fields = [field for field, target in source.main_ext.items() if target == source.details['hi']['dobjdesc']]
        if len(fields) != 1:
            raise ValueError('Unique actual high-detail common-parts row required')
        field = fields[0]
        if q.read(main_base + field) != char_base + source.details['hi']['dobjdesc']:
            raise ValueError('Native Main/model relocation identity differs')
        mobj_array = q.read(main_base + field + 4)
        anim_array = q.read(main_base + field + 8)
        body_subs, face_subs = q.read(mobj_array + 4 * 4), q.read(mobj_array + 8 * 4)
        body_events, face_events = q.read(anim_array + 4 * 4), q.read(anim_array + 8 * 4)
        asset_receipt = json.loads(a.asset_report.read_bytes())
        if not asset_receipt['passed'] or asset_receipt['rom_sha256'] != build['rom_sha256']:
            raise ValueError('Exact same-ROM native asset receipt required')
        expected = asset_receipt['costume_words']
        report.update(main_base=hex(main_base), char_base=hex(char_base),
            native_body_subs=hex(body_subs), native_face_subs=hex(face_subs),
            native_body_events=hex(body_events), native_face_events=hex(face_events))
        def bytes_at(address, length):
            memory, offset = q.region(address, length)
            return bytes(memory[offset:offset + length])
        lengths = {row['name']: row['bytes'] for row in resource['resources']}
        immutable = [(main_base, bytes_at(main_base, lengths['BOMBERMAN_MAIN'])),
                     (char_base, bytes_at(char_base, lengths['BOMBERMAN_CHARACTER']))]
        report['phase'] = 'native-materials'
        for costume in range(5):
            objects = []
            selected = []
            for name, subs, events in [('Body', body_subs, body_events), ('Face', face_subs, face_events)]:
                obj = run(0x80009968, 0x3E8, 0, 0, 0x80000000)
                q.write(obj + 0x84, identity) # declared12-byte kind-only hook input, not a fighter graph
                dobj = run(0x800092D0, obj, 0)
                objects.append(obj)
                q.write(STACK + 16, float_word(float(costume)))
                run(0x800C8CB8, dobj, subs, events, 0)
                mobj = q.read(dobj + 0x80)
                report['attempt'] = dict(name=name, costume=costume, gobj=hex(obj), dobj=hex(dobj), mobj=hex(mobj),
                    subs_words=[hex(q.read(subs + i * 4)) for i in range(4)],
                    event_words=[hex(q.read(events + i * 4)) for i in range(4)] if events else [],
                    dobj_words=[hex(q.read(dobj + i * 4)) for i in range(36)],
                    mobj_words=[hex(q.read(mobj + i * 4)) for i in range(44)] if mobj else [])
                if not mobj or q.read(mobj) != 0:
                    raise ValueError('Expected one genuinely allocated material')
                index = q.read(mobj + 0x80, 2)
                sprites = q.read(mobj + 0x0C)
                image = q.read(sprites + index * 4)
                memory, offset = q.region(image, 1024)
                digest = hashlib.sha256(bytes(memory[offset:offset + 1024])).hexdigest()
                wanted = expected[costume if name == 'Body' else 0]['sha256']
                if index != (costume if name == 'Body' else 0) or digest != wanted:
                    raise ValueError('Native material application differs: ' + name)
                selected.append(dict(name=name, gobj=hex(obj), dobj=hex(dobj), mobj=hex(mobj),
                    texture_index=index, image=hex(image), image_sha256=digest))
            for obj in objects:
                run(0x80009A84, obj)
            for address in (reservation, dest + closure):
                if bytes(q.read(address + i, 1) for i in range(16)) != guard:
                    raise ValueError('Native file/material allocator guard changed')
            report['rows'].append(dict(costume=costume, materials=selected,
                                      heap_after_destroy=hex(q.read(0x800465F4))))
            save()
        report['phase'] = 'local-removal-recreation'
        pairs = []
        for name, subs, events in [('Body', body_subs, body_events), ('Face', face_subs, face_events)]:
            obj = run(0x80009968, 0x3E8, 0, 0, 0x80000000)
            q.write(obj + 0x84, identity)
            dobj = run(0x800092D0, obj, 0)
            pairs.append((name, subs, events, obj, dobj))
        report['local_recreation_rows'] = []
        for step, costume in enumerate((0, 4, 0)):
            states = []
            for name, subs, events, obj, dobj in pairs:
                if step:
                    run(0x800091F4, dobj)
                    if q.read(dobj + 0x80):
                        raise ValueError('Genuine material removal left a list')
                q.write(STACK + 16, float_word(float(costume)))
                run(0x800C8CB8, dobj, subs, events, 0)
                mobj = q.read(dobj + 0x80)
                if not mobj or q.read(mobj) or q.read(mobj + 0x90):
                    raise ValueError('Fresh material/AObj cleanup contract differs')
                index = q.read(mobj + 0x80, 2)
                image = q.read(q.read(mobj + 0x0C) + index * 4)
                digest = hashlib.sha256(bytes_at(image, 1024)).hexdigest()
                expected_index = costume if name == 'Body' else 0
                if index != expected_index or digest != expected[expected_index]['sha256']:
                    raise ValueError('Local material recreation selected a wrong image')
                states.append(dict(name=name, texture_index=index, image_sha256=digest, mobj=hex(mobj)))
            report['local_recreation_rows'].append(dict(step=step, costume=costume, materials=states))
        for _name, _subs, _events, obj, _dobj in pairs:
            run(0x80009A84, obj)
        if any(bytes_at(address, len(raw)) != raw for address, raw in immutable):
            raise ValueError('Loaded Main/model resource bytes changed')
        for address in (reservation, dest + closure):
            if bytes_at(address, 16) != guard:
                raise ValueError('File guard changed during local recreation')
        report['loaded_Main_model_immutable'] = True
        report['loaded_Main_bytes'] = len(immutable[0][1])
        report['loaded_model_bytes'] = len(immutable[1][1])
        report['heap_after_local_recreation'] = hex(q.read(0x800465F4))
        identity_reads = sorted(set(addr - identity for addr in q.reads if identity <= addr < identity + 12))
        if identity_reads != [8]:
            raise ValueError('Unexpected fields read from declared kind-only identity')
        report.update(passed=True, phase='complete', identity_context_bytes=12, identity_field_reads=identity_reads,
            synthetic_identity_not_actor_construction=True, DMA_reads=len(f.dma_reads),
            decompressions=len(f.decompressions), matching_native_120_and7_status_bounds=True,
            selected_images_resolved_by_reading_native_index_and_array_not_draw=True)
        save()
        print(json.dumps(report), flush=True)
    except BaseException:
        report.update(exception=traceback.format_exc(), pc=hex(q.pc), registers=[hex(r) for r in q.r])
        save()
        raise


if __name__ == '__main__':
    main()
