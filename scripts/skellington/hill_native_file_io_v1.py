"""ROM I/O/VPK leaves for the fresh Jack VS File/camera prefix.

No CPU, heap, cache, FTData, File lookup, relocation, camera, or actor is made
here. The matching native File routines own those operations.
"""
import struct
from SSB import N64, NALE, NALEnum, VPK, fetch
from tests.css_native_files import compiled_file_table
from scripts.skellington.probe_native_hill_battle_v1 import need, sha


class NativeFileIO:
    def __init__(self, rom, cpu):
        self.rom, self.cpu = rom, cpu
        self.table = compiled_file_table(rom)
        image = N64(rom.data)
        self.table_start = fetch(image, NALE[0][1][0])
        self.table_count = image.getASMvalue(*NALEnum[0])
        need(self.table_count == len(self.table), 'Actual native File table count differs')
        data_start = self.table_start + (self.table_count + 1) * 12
        self.payloads = {}
        for i, entry in enumerate(self.table):
            offset = struct.unpack_from('>I', rom.data, self.table_start+i*12)[0] & 0x7FFFFFFF
            self.payloads[data_start+offset] = entry.data
        self.dma_rows, self.vpk_rows = [], []
        need(0x80002CA0 not in cpu.traps and 0x80003690 not in cpu.traps,
             'Native transport entries must not already be replaced')
        cpu.traps[0x80002CA0] = self.dma
        cpu.traps[0x80003690] = self.vpk

    def store(self, address, data):
        end = address + len(data)
        q = self.cpu
        if 0x81300000 <= address <= end <= 0x81302000:
            scope = 'explicit native-call fixture stack'
        elif 0x800D62B0 <= address <= end <= 0x800D6490:
            scope = 'native File metadata/table-entry BSS'
        elif any(row['returned'] and row['result'] <= address <= end <= row['result']+row['bytes']
                 for row in q.task_allocations):
            scope = 'actual returned native Task malloc extent'
        else:
            raise ValueError('Native I/O destination lacks a real allocation or explicit scratch extent: '+hex(address))
        region = q.region(address, len(data))
        need(region is not None, 'Native I/O outside mapped memory')
        memory, offset = region
        memory[offset:offset+len(data)] = data
        return scope

    def dma(self, q):
        offset, address, count = q.r[4] & 0x0FFFFFFF, q.r[5], q.r[6]
        need(offset + count <= len(self.rom.data), 'Native DMA exceeds matching captured ROM')
        data = self.rom.data[offset:offset+count]
        row = dict(ROM_offset=offset, destination=address, bytes=count,
            return_pc=q.r[31], sha256=sha(data))
        self.dma_rows.append(row)
        row['destination_scope'] = self.store(address, data)

    def vpk(self, q):
        offset, address = q.r[4] & 0x0FFFFFFF, q.r[5]
        need(offset in self.payloads, 'VPK request is not an actual compiled File payload')
        payload = self.payloads[offset]
        need(payload[:4] == b'vpk0', 'Actual VPK payload signature differs')
        data = VPK.dec_file(payload)
        need(len(data) == int.from_bytes(payload[4:8], 'big'), 'Actual VPK decoded size differs')
        row = dict(ROM_offset=offset, destination=address, bytes=len(data),
            return_pc=q.r[31], payload_sha256=sha(payload), decoded_sha256=sha(data))
        self.vpk_rows.append(row)
        row['destination_scope'] = self.store(address, data)
