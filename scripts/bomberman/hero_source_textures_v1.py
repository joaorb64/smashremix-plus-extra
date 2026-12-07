"""Bounded original Hero F3DEX texture ledger, not a GPU emulator."""
import hashlib
import struct

import numpy as np
import model_files as MF


class Reader:
    def __init__(self, component, component_id, base):
        self.raw, self.component, self.base = component, component_id, base
        self.cache = [None] * 32
        self.tiles, self.bounds, self.blocks, self.tluts = {}, {}, {}, {}
        self.image = None
        self.tlut_mode = None
        self.scale = None
        self.enabled = False
        self.render_tile = 0
        self.triangles, self.textures, self.commands = [], {}, []

    def payload(self, at, length):
        if not 0 <= at <= len(self.raw) - length:
            raise ValueError(f'Unbounded original payload {at:#x}+{length}')
        return self.raw[at:at + length]

    def address(self, word):
        if word >> 24 != 2:
            raise ValueError(f'Unproved original segment {word:#x}')
        return word & 0xFFFFFF

    def texture(self):
        if not self.enabled:
            return None
        tile = self.tiles[self.render_tile]
        ul_s, ul_t, lr_s, lr_t = self.bounds[self.render_tile]
        if (lr_s - ul_s) % 4 or (lr_t - ul_t) % 4:
            raise ValueError('Fractional source tile extent requires explicit support')
        width, height = (lr_s - ul_s) // 4 + 1, (lr_t - ul_t) // 4 + 1
        if not 1 <= width <= 256 or not 1 <= height <= 256:
            raise ValueError('Unexpected source texture dimensions')
        image = self.blocks[tile['tmem']]
        length = MF.row_bytes(width, tile['siz']) * height
        if tile['line'] * 8 != MF.row_bytes(width, tile['siz']) or image['bytes'] < length:
            raise ValueError('Unproved source image stride or transfer extent')
        pal, palette_length = None, 0
        if tile['fmt'] == 2:
            if self.tlut_mode != 0x8000:
                raise ValueError('CI source image lacks proven RGBA16 TLUT mode')
            count = 16 if tile['siz'] == 0 else 256 if tile['siz'] == 1 else 0
            if not count:
                raise ValueError('Unsupported source CI sampling size')
            first = tile['palette'] * 16 if tile['siz'] == 0 else 0
            matches = [(tmem, item) for tmem, item in self.tluts.items()
                       if tmem - 0x100 <= first and first + count <= tmem - 0x100 + item['entries']]
            if len(matches) != 1:
                raise ValueError('Missing or ambiguous original TLUT coverage')
            tmem, item = matches[0]
            pal = item['address'] + (first - (tmem - 0x100)) * 2
            palette_length = count * 2
        image_bytes = self.payload(image['address'], length)
        palette_bytes = self.payload(pal, palette_length) if pal is not None else b''
        key = (image['address'], length, pal, palette_length, tile['fmt'], tile['siz'], width, height)
        if key not in self.textures:
            rgba = MF.decode_texture(self.raw, image['address'], tile['fmt'], tile['siz'], width, height, pal)
            record = dict(image_offset=image['address'], image_bank_offset=self.base + image['address'],
                image_bytes=length, image_sha256=hashlib.sha256(image_bytes).hexdigest(),
                palette_offset=pal, palette_bank_offset=self.base + pal if pal is not None else None,
                palette_bytes=palette_length, palette_sha256=hashlib.sha256(palette_bytes).hexdigest(),
                fmt=tile['fmt'], siz=tile['siz'], width=width, height=height,
                transparent_image_texels=int(np.count_nonzero(rgba[:, :, 3] == 0)))
            if tile['fmt'] == 2:
                if tile['siz'] == 0:
                    rows = np.frombuffer(image_bytes, np.uint8).reshape(height, -1)
                    ix = np.empty((height, rows.shape[1] * 2), np.uint8)
                    ix[:, 0::2], ix[:, 1::2] = rows >> 4, rows & 15
                    ix = ix[:, :width]
                else:
                    ix = np.frombuffer(image_bytes, np.uint8).reshape(height, -1)[:, :width]
                histogram = np.bincount(ix.ravel(), minlength=palette_length // 2)
                if len(histogram) != palette_length // 2 or int(histogram.sum()) != width * height:
                    raise ValueError('Original palette index bounds differ')
                words = np.frombuffer(palette_bytes, '>u2')
                actual = rgba.astype(np.uint16)
                roundtrip = ((actual[:, :, 0] >> 3) << 11) | ((actual[:, :, 1] >> 3) << 6) | ((actual[:, :, 2] >> 3) << 1) | (actual[:, :, 3] >= 128)
                if not np.array_equal(roundtrip, words[ix]):
                    raise ValueError('Original texture words do not reconstruct exactly')
                record['image_index_histogram'] = histogram.tolist()
                record['transparent_palette_indices'] = np.flatnonzero((words & 1) == 0).tolist()
                record['RGBA5551_roundtrip_exact'] = True
            name = 'texture%02d' % len(self.textures)
            self.textures[key] = dict(name=name, record=record, rgba=rgba,
                                      image_raw=image_bytes, palette_raw=palette_bytes)
        return dict(name=self.textures[key]['name'], tile=dict(tile), tile_bounds=[ul_s, ul_t, lr_s, lr_t],
                    scale=list(self.scale), tlut_mode=self.tlut_mode)

    def run(self, at, stack=()):
        if at in stack or len(stack) > 8:
            raise ValueError('Original display-list cycle/depth')
        stack = (*stack, at)
        for _ in range(4096):
            pc = at
            a, b = struct.unpack('>II', self.payload(at, 8))
            at += 8
            op = a >> 24
            self.commands.append(dict(pc=pc, w0=a, w1=b))
            if op == 0xB8:
                return
            if op == 4:
                count, first = a >> 10 & 63, (a >> 16 & 255) // 2
                if not 0 < count <= 32 or first + count > 32:
                    raise ValueError('Source vertex cache extent')
                source = self.address(b)
                for i in range(count):
                    offset = source + i * 16
                    self.cache[first + i] = (offset, struct.unpack('>hhhHhh4B', self.payload(offset, 16)))
            elif op in (0xB1, 0xBF):
                for word in ((a, b) if op == 0xB1 else (b,)):
                    indices = [(word >> shift & 255) // 2 for shift in (16, 8, 0)]
                    if any(i >= 32 or self.cache[i] is None for i in indices):
                        raise ValueError('Undefined original vertex slot')
                    self.triangles.append(dict(pc=pc, vertices=[self.cache[i][1] for i in indices],
                        vertex_offsets=[self.cache[i][0] for i in indices], texture=self.texture()))
            elif op == 6:
                self.run(self.address(b), stack)
                if a & 0x10000:
                    return
            elif op == 0xFD:
                self.image = dict(address=self.address(b), fmt=a >> 21 & 7, siz=a >> 19 & 3)
            elif op == 0xF5:
                self.tiles[b >> 24 & 7] = dict(fmt=a >> 21 & 7, siz=a >> 19 & 3,
                    line=a >> 9 & 511, tmem=a & 511, palette=b >> 20 & 15,
                    cmt=b >> 18 & 3, mask_t=b >> 14 & 15, shift_t=b >> 10 & 15,
                    cms=b >> 8 & 3, mask_s=b >> 4 & 15, shift_s=b & 15)
            elif op == 0xF2:
                self.bounds[b >> 24 & 7] = [a >> 12 & 4095, a & 4095, b >> 12 & 4095, b & 4095]
            elif op == 0xF0:
                tile = self.tiles[b >> 24 & 7]
                if self.image is None or (self.image['fmt'], self.image['siz']) != (0, 2):
                    raise ValueError('Original TLUT transfer source is not RGBA16')
                count = (b >> 14 & 1023) + 1
                self.payload(self.image['address'], count * 2)
                self.tluts[tile['tmem']] = dict(address=self.image['address'], entries=count)
            elif op == 0xF3:
                tile = self.tiles[b >> 24 & 7]
                if self.image is None or a & 0xFFFFFF:
                    raise ValueError('Unproved source LoadBlock origin')
                bits = 4 << self.image['siz']
                count = (b >> 12 & 4095) + 1
                length = (count * bits + 7) // 8
                self.payload(self.image['address'], length)
                self.blocks[tile['tmem']] = dict(address=self.image['address'], bytes=length)
            elif op == 0xBA:
                # Older F3DEX: literal shift and literal bit length.
                shift, length = a >> 8 & 255, a & 255
                if shift == 14 and length == 2:
                    self.tlut_mode = b & 0xC000
            elif op == 0xBB:
                self.enabled = bool(a & 255)
                self.render_tile = a >> 8 & 7
                self.scale = [b >> 16, b & 65535]
            elif op == 0xBC and a & 255 == 6:
                raise ValueError('A source DL changes a segment; prove its mapping first')
            elif op in (0x01, 0xF4):
                raise ValueError(f'Unimplemented stateful original opcode {op:#x} at {pc:#x}')
            elif op not in (0xB6, 0xB7, 0xB9, 0xBC, 0xBE, 0xE6, 0xE7, 0xE8, 0xE9, 0xFA, 0xFB, 0xFC):
                raise ValueError(f'Unrecognized original opcode {op:#x} at {pc:#x}')
        raise ValueError('Original display-list command budget exceeded')
