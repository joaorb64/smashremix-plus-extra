"""Moveset .bin compilation: the extra character's sound / GFX / sword trail placeholders in
a moveset file are replaced by the ids they were given in this ROM.

The result depends on the file and the config.yaml maps only, so it is cached on disk (see
cache.py); changing the moveset, config.yaml's sounds / gfx / sword trails, the ids assigned to
them or this code rebuilds it. The messages it logs are replayed on a cache hit."""
import json
import os

from smashremix_extra import cache
from smashremix_extra.constants import COMMAND_SIZES
from smashremix_extra.logger import logger

_FINGERPRINT = cache.fingerprint(__file__, os.path.join(os.path.dirname(os.path.dirname(__file__)),
                                                         "constants.py"))


def compile_moveset_file(src_path, out_path, sounds, sound_add_list, gfx_map, trail_list,
                         last_remix_sfx_id):
    """Write src_path to out_path with the replacements applied.
    sounds: config.yaml sounds {old sfx id hex: sound name}; sound_add_list: {sound name: new
    id hex}; gfx_map: {placeholder: gfx id}; trail_list: {placeholder hex: new hex}."""
    with open(src_path, "rb") as f:
        raw = f.read()
    cache.cached_step(
        "moveset", ("moveset", _FINGERPRINT, raw, src_path.replace("\\", "/"),
                    json.dumps(sounds or {}, sort_keys=True, default=str),
                    json.dumps(sound_add_list or {}, sort_keys=True, default=str),
                    json.dumps({str(k): v for k, v in (gfx_map or {}).items()}, sort_keys=True),
                    json.dumps(trail_list or {}, sort_keys=True, default=str),
                    last_remix_sfx_id),
        [out_path],
        lambda: _compile(raw, src_path, out_path, sounds or {}, sound_add_list, gfx_map,
                         trail_list, last_remix_sfx_id))


def _compile(raw, src_path, out_path, sounds, sound_add_list, gfx_map, trail_list,
             last_remix_sfx_id):
    data = bytearray(raw)
    pos = 0

    while pos < len(data):
        command = data[pos:pos+1].hex().upper()
        command_size = (COMMAND_SIZES.get(command) or 1) * 4

        # Replace sounds
        if command in ["38", "3C", "40", "44", "48", "4C", "50", "D8"]:
            sfx = data[pos+2:pos+4].hex().upper()

            if sfx in sounds:
                logger.info(
                    f"REPLACING SFX: {command} - SOUND ID [{sfx}] -> [{sounds[sfx]}](0x{sound_add_list.get(sounds[sfx])})")
                # Replace the original 4 digits with the new ones
                new_sfx = bytes.fromhex(sound_add_list.get(sounds[sfx]))
                data[pos+2:pos+4] = new_sfx
            else:
                sfx_int = int(sfx, 16)

                if sfx_int > last_remix_sfx_id and command != "D8":
                    logger.error(
                        f"Invalid SFX ID 0x{sfx} in {src_path}. "
                        f"SFX IDs greater than the last Remix SFX ID (0x{last_remix_sfx_id:04X}) must be mapped through config['sounds']. "
                        f"Otherwise, a different character order would cause the SFX ID to point to a different sound than intended."
                    )

        # Replace GFX placeholders (commands 98-9F: opcode 6 bits, joint 7, GFX id 9, flag 10)
        if data[pos] & 0xF8 == 0x98 and gfx_map:
            word = int.from_bytes(data[pos:pos+4], "big")
            gfx_id = (word >> 10) & 0x1FF
            if gfx_id in gfx_map:
                word = (word & ~(0x1FF << 10)) | (gfx_map[gfx_id] << 10)
                data[pos:pos+4] = word.to_bytes(4, "big")
                logger.info(f"REPLACING GFX: 0x{gfx_id:X} -> 0x{gfx_map[gfx_id]:X}")

        # Replace sword trails
        if command in ["CC"]:
            trail = data[pos+1:pos+2].hex().upper()

            if trail in trail_list:
                data[pos+1:pos+2] = bytes.fromhex(trail_list[trail])

                logger.info(f"REPLACING SWORD_TRAIL: {trail} -> {trail_list[trail]}")
        pos += command_size

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(data)
