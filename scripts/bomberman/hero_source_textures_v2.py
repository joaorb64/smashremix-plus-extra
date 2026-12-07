"""Original texture ledger with independent CI repack and load-time scale checks."""
import numpy as np

from scripts.bomberman.hero_source_textures_v1 import Reader as Previous


class Reader(Previous):
    def __init__(self, *args):
        super().__init__(*args)
        self.vertex_scales = [None] * 32

    def payload(self, at, length):
        value = super().payload(at, length)
        # The prior parser calls payload once for every command, before dispatch.
        # Capture the actual scale in effect when vertices enter the RSP cache.
        if length == 8 and value[0] == 4:
            a = int.from_bytes(value[:4], 'big')
            count, first = a >> 10 & 63, (a >> 16 & 255) // 2
            if 0 < count <= 32 and first + count <= 32:
                for i in range(first, first + count):
                    self.vertex_scales[i] = tuple(self.scale) if self.scale else None
        return value

    def texture(self):
        result = super().texture()
        if result is not None:
            command = self.commands[-1]
            a, b = command['w0'], command['w1']
            for word in ((a, b) if a >> 24 == 0xB1 else (b,)):
                for shift in (16, 8, 0):
                    i = (word >> shift & 255) // 2
                    if self.vertex_scales[i] != tuple(self.scale):
                        raise ValueError('Vertex-load scale differs from triangle scale; explicit per-vertex support required')
        for item in self.textures.values():
            record = item['record']
            if record['fmt'] != 2 or record.get('independent_index_repack_exact'):
                continue
            raw = np.frombuffer(item['image_raw'], np.uint8)
            width, height = record['width'], record['height']
            if record['siz'] == 0:
                if width % 2:
                    raise ValueError('Odd CI4 width needs a padding-nibble contract')
                ix = np.array([(int(byte) >> shift) & 15 for byte in raw for shift in (4, 0)], np.uint8)
                rebuilt = ((ix[::2] << 4) | ix[1::2]).tobytes()
            else:
                ix, rebuilt = raw, raw.tobytes()
            if len(ix) != width * height or rebuilt != item['image_raw']:
                raise ValueError('Independent original image-index repack failed')
            record['independent_index_repack_exact'] = True
        return result
