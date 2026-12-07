"""Verify scales from actual command records, and independently repack CI indices."""
import numpy as np

from scripts.bomberman.hero_source_textures_v1 import Reader as Previous


class Reader(Previous):
    def run(self, *args, **kwargs):
        super().run(*args, **kwargs)
        scales = [None] * 32
        scale, enabled = None, False
        # These are command fetches recorded by run(), never arbitrary payloads.
        for command in self.commands:
            a, b = command['w0'], command['w1']
            op = a >> 24
            if op == 0xBB:
                scale, enabled = (b >> 16, b & 65535), bool(a & 255)
            elif op == 4:
                count, first = a >> 10 & 63, (a >> 16 & 255) // 2
                if not 0 < count <= 32 or first + count > 32:
                    raise ValueError('Invalid source vertex cache extent')
                for index in range(first, first + count):
                    scales[index] = scale
            elif op in (0xB1, 0xBF) and enabled:
                if scale is None:
                    raise ValueError('Missing source BB scale initialization')
                for word in ((a, b) if op == 0xB1 else (b,)):
                    for shift in (16, 8, 0):
                        index = (word >> shift & 255) // 2
                        if index >= 32 or scales[index] != scale:
                            raise ValueError('Source VTX-load scale differs from later TRI scale')
        for item in self.textures.values():
            record = item['record']
            if record['fmt'] != 2 or record.get('independent_index_repack_exact'):
                continue
            raw = np.frombuffer(item['image_raw'], np.uint8)
            width, height = record['width'], record['height']
            if record['siz'] == 0:
                if width % 2:
                    raise ValueError('Odd CI4 width needs padding-nibble support')
                indices = np.array([(int(byte) >> shift) & 15 for byte in raw for shift in (4, 0)], np.uint8)
                rebuilt = ((indices[::2] << 4) | indices[1::2]).tobytes()
            else:
                indices, rebuilt = raw, raw.tobytes()
            if len(indices) != width * height or rebuilt != item['image_raw']:
                raise ValueError('Independent original image-index repack failed')
            record['independent_index_repack_exact'] = True
            record['actual_command_VTX_and_TRI_BB_scales_equal'] = True
