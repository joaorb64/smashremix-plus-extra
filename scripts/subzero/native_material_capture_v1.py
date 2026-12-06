"""Add actual material/viewport reads to the existing Sub-Zero GBI observer.

No CPU instructions, native state writes, renderer or GPU emulation here. The
same trace_draw call determines traversal. Source/model material reconstruction
is not substituted for live command or texture bytes.
"""
import hashlib
import struct
from scripts.subzero.native_draw_trace import trace_draw


def capture_draw(read, streams, nodes):
    commands, viewports, loads, unavailable = [], [], [], []
    segments, tiles = {}, {}
    image = None
    starts = {s['begin'] for s in streams}

    def address(pointer):
        if pointer >= 0x80000000:
            physical = pointer & 0x1fffffff
        else:
            segment = pointer >> 24
            if segment not in segments:
                raise ValueError('Unbound material segment ' + hex(pointer))
            physical = segments[segment] + (pointer & 0xffffff)
        if not 0 <= physical < 0x800000:
            raise ValueError('Material/viewport address outside captured8MB: ' + hex(pointer))
        return 0x80000000 | physical

    def payload(at, length):
        if not 0 < length <= 8192:
            raise ValueError('Read-only texture payload bound')
        raw = read(at, length)
        if len(raw) != length:
            raise ValueError('Short actual material/viewport read')
        return dict(address=at, bytes=length, raw_hex=raw.hex(),
                    sha256=hashlib.sha256(raw).hexdigest())

    def observe(pc, length):
        nonlocal image, segments, tiles
        raw = read(pc, length)
        # trace_draw uses8-byte reads only for commands. Matrix/vertex reads
        # are64 bytes or16*n; the secondary payload reader calls original read.
        if length != 8:
            return raw
        if pc in starts:
            segments, tiles, image = {0: 0}, {}, None
        a, b = struct.unpack('>II', raw)
        op = a >> 24
        commands.append(dict(pc=pc, w0=a, w1=b))
        if op == 0xDB and (a >> 16) & 255 == 6:
            offset = a & 65535
            if offset % 4 or offset // 4 > 15:
                raise ValueError('Invalid actual material segment declaration')
            segments[offset // 4] = b & 0x1fffffff
        elif a == 0xDC080008:
            row = dict(pc=pc, pointer_word=b)
            try:
                row.update(payload(address(b), 16))
                row['native_s16'] = list(struct.unpack('>8h', bytes.fromhex(row['raw_hex'])))
            except (ValueError, TypeError) as exc:
                row['unavailable'] = str(exc)
                unavailable.append(row)
            viewports.append(row)
        elif op == 0xFD:
            image = dict(pc=pc, pointer_word=b, fmt=(a >> 21) & 7,
                         size=(a >> 19) & 3, width=(a & 4095) + 1)
        elif op == 0xF5:
            tiles[(b >> 24) & 7] = dict(w0=a, w1=b)
        elif op in (0xF3, 0xF0):
            row = dict(pc=pc, opcode=op, image=None if image is None else dict(image),
                       tile=tiles.get((b >> 24) & 7), words=[a, b])
            try:
                if image is None:
                    raise ValueError('Load before actual SetTextureImage')
                # Record only source bytes of the observed load. No claim of
                # TMEM swizzling, filtering, alpha rejection or final pixels.
                if op == 0xF3:
                    if a & 0xffffff:
                        raise ValueError('Nonzero LoadBlock origin needs explicit source addressing')
                    texels = ((b >> 12) & 4095) + 1
                    count = (texels * (4 << image['size']) + 7) // 8
                else:
                    texels = ((b >> 14) & 1023) + 1
                    count = texels * 2
                row['load_units'] = texels
                row.update(payload(address(image['pointer_word']), count))
            except (ValueError, TypeError) as exc:
                row['unavailable'] = str(exc)
                unavailable.append(row)
            loads.append(row)
        return raw

    result = trace_draw(observe, streams, nodes)
    own = {}
    for node in nodes:
        start = node.get('dl')
        if not start:
            continue
        run = next((i for i, c in enumerate(commands) if c['pc'] == start), None)
        if run is None:
            continue
        pcs = []
        for i, command in enumerate(commands[run:]):
            if command['pc'] != start + i * 8 or command['w0'] >> 24 == 0xDE:
                raise ValueError('Own material list no longer has observed inline-only scope')
            pcs.append(command['pc'])
            if command['w0'] >> 24 == 0xDF:
                break
        else:
            raise ValueError('Unterminated actual own material list')
        own[node['joint']] = pcs
    own_pcs = {pc for pcs in own.values() for pc in pcs}
    own_loads = [x for x in loads if x['pc'] in own_pcs]
    result['native_material_capture'] = dict(
        schema='subzero-actual-submitted-material-inputs-v1',
        commands=commands, viewports=viewports, texture_or_TLUT_source_reads=loads,
        own_inline_command_pcs=own, own_LoadBlock_reads=len(own_loads),
        all_own_load_source_bytes_available=all('raw_hex' in x for x in own_loads),
        unavailable_reads=unavailable,
        capture_stops_before_native_task_scheduler_and_segmentF_framebuffer_resolution=True,
        actual_RSP_TMEM_or_RDP_pixels_executed=False)
    if not result['native_material_capture']['all_own_load_source_bytes_available']:
        raise ValueError('Actual owned material load payload unavailable')
    return result
