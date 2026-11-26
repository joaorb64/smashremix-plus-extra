"""Audit an immutable Blitz ROM/symbol pair against its captured export report.

This reads the compiled character/action tables and the ROM's own resource
directory. It does not build, launch an emulator, or grant live acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.blitz_humanoid.animation import decode_track, decode_tracks
from scripts.blitz_humanoid.profile import ATTR, chain, load_profile, target
from smashremix_extra.image_appender import ia8, i8, interleave, rgba5551

PHASE1_ACTIONS = {
    "IDLE": (0xA,), "WALK": (0xB, 0xC, 0xD), "RUN": (0x10,),
    "JUMP_SQUAT": (0x14, 0x15), "JUMP": (0x16,), "JUMP_BACK": (0x17,),
    "JUMP_AERIAL": (0x18,), "JUMP_AERIAL_BACK": (0x19,),
    "FALL": (0x1A, 0x1B), "LANDING": (0x1F, 0x20)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def u32(data, offset):
    if not 0 <= offset <= len(data)-4:
        raise ValueError(f"Out-of-range u32 at {offset:#x}")
    return struct.unpack_from(">I", data, offset)[0]


def load_symbols(path):
    symbols = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9A-Fa-f]{8})\s+(\S+)", line.strip())
        if match:
            address, name = int(match[1], 16), match[2]
            if name in symbols and symbols[name] != address:
                raise ValueError("Conflicting symbol: "+name)
            symbols[name] = address
    return symbols


def encoded_image(path, encoder):
    with Image.open(path) as image:
        image = image.convert("RGBA")
        payload = encoder(image.get_flattened_data())
        interleave(payload, image.height)
        return bytes(payload), image.size


def native_portrait(bank, css_pointer):
    header = css_pointer-16
    if not 0 <= header <= len(bank)-88:
        raise ValueError("CSS portrait header escapes its ROM resource")
    width, repeated_width = struct.unpack_from(">HH", bank, header)
    height = struct.unpack_from(">H", bank, header+12)[0]
    pixels = target(bank, header+8)
    if width != repeated_width or width != 32 or height != 32 or bank[header+64:header+66] != b"\0\2":
        raise ValueError("Compiled CSS portrait is not native 32x32 RGBA16")
    raw = bytearray(bank[pixels:pixels+width*height*2])
    if len(raw) != width*height*2:
        raise ValueError("Compiled portrait pixels escape their ROM resource")
    interleave(raw, height)
    image = Image.new("RGBA", (width, height))
    values = struct.unpack(">"+"H"*(width*height), raw)
    image.putdata([(((value >> 11) & 31)*255//31, ((value >> 6) & 31)*255//31,
                    ((value >> 1) & 31)*255//31, 255 if value & 1 else 0) for value in values])
    return image, pixels


def animation_tracks(data, report):
    """Decode saved body tracks; preserve carried native spline blobs exactly."""
    compatibility = report.get("native_compatibility")
    if compatibility is None:
        return decode_tracks(data, report["pointer_count"])
    from scripts.blitz.native_motion import offsets
    if len(offsets(data)) != report["pointer_count"]:
        raise ValueError("Carried native tree pointer count differs from export")
    source_start = compatibility["source_blob_offset"]
    source_length = compatibility["source_blob_bytes"]
    if sha(data[source_start:source_start+source_length]) != compatibility["source_sha256"]:
        raise ValueError("Carried native compatibility stream differs from its donor blob")
    body_start = compatibility["body_blob_offset"]
    starts = [body_start+value for value in compatibility["body_track_offsets"]]
    if len(starts) != 26 or sorted(starts) != starts or starts[0] != body_start:
        raise ValueError("Invalid saved body track offsets in native compatibility tree")
    tracks = {index: decode_track(data[start:end]) for index, (start, end) in
              enumerate(zip(starts, starts[1:]+[source_start]))}
    return tracks


def source_routes(package):
    """Read only explicit parameter bindings from the captured ASM inputs."""
    constants = {}
    action_source = (ROOT/"smashremix/src/Action.asm").read_text(encoding="utf-8")
    for name, value in re.findall(r"constant\s+(\w+)\((0x[0-9A-Fa-f]+|[0-9]+)\)", action_source):
        constants.setdefault(name, int(value, 0))
    routes = {}
    pattern = re.compile(r"Character\.edit_(menu_)?action_parameters\(BLITZ,\s*([^,]+),\s*"
                         r"File\.BLITZ_ANIM_([A-Z0-9_]+),\s*([^,]+),\s*([^\)]+)\)")
    for filename in ("main.asm", "BlitzMeleeBindings.asm"):
        path = package/filename
        if not path.is_file():
            continue
        text = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf-8"))
        for menu, action, slot, command, flags in pattern.findall(text):
            action = action.strip()
            action_id = constants[action.removeprefix("Action.")] if action.startswith("Action.") else int(action, 0)
            routes.setdefault(slot, []).append(dict(kind="menu" if menu else "action",
                                                   action_id=action_id, command=command.strip(),
                                                   flags=int(flags.strip(), 0)))
    return routes


def audit(rom_path, symbols_path, export_report, profile_path, identity_dir, output_dir,
          processed_package=None, require_identity=False):
    rom = rom_path.read_bytes()
    if rom[:4] != bytes.fromhex("80371240"):
        raise ValueError("Expected big-endian compiled .z64")
    symbols = load_symbols(symbols_path)
    report = json.loads(export_report.read_text(encoding="utf-8"))
    profile = load_profile(profile_path)
    if sha(profile_path.read_bytes()) != report["profile_sha256"]:
        raise ValueError("Profile differs from the captured export")
    table = SSBtbl.fromROM(N64(rom))
    code_origin, code_base = 0x2C00000, 0x80400000

    def offset(address):
        value = code_origin+address-code_base
        if not code_base <= address < 0x80800000 or not 0 <= value < len(rom):
            raise ValueError(f"Symbol address is outside the compiled extension: {address:#x}")
        return value

    def symbol(name):
        if name not in symbols:
            raise ValueError("Required compiled symbol missing: "+name)
        return offset(symbols[name])

    character = symbol("Character.BLITZ_character_struct")
    struct_pointer = symbols["Character.BLITZ_character_struct"]
    fighter_ids = [index for index in range(0x100)
                   if u32(rom, 0x92610+index*4) == struct_pointer]
    if len(fighter_ids) != 1:
        raise ValueError("Blitz character pointer must have exactly one fighter ID")
    fighter_id = fighter_ids[0]
    file_ids = struct.unpack_from(">9I", rom, character)
    if any(value >= len(table) for value in file_ids):
        raise ValueError("Character struct contains an out-of-range file ID")
    params = offset(u32(rom, character+0x64))
    if params != symbol("Character.BLITZ_param_array"):
        raise ValueError("Character struct and parameter-array symbol disagree")
    parameter_count = u32(rom, character+0x6C)
    resources = {}
    raw_resources = {}

    def resource(name, file_id):
        entry = table[file_id]
        data = bytes(entry.extract("data"))
        exported = report["files"][name]
        expected = exported
        processed = processed_package/name if processed_package else None
        if processed is not None:
            if not processed.is_file():
                raise ValueError("Captured processed package is incomplete: "+name)
            source = processed.read_bytes()
            expected = dict(bytes=len(source), sha256=sha(source))
        if len(data) != expected["bytes"] or sha(data) != expected["sha256"]:
            raise ValueError(f"Compiled resource differs from captured export: {name}")
        if name.startswith("animations/") and sha(data) != exported["sha256"]:
            raise ValueError("Post-processing unexpectedly changed an animation: "+name)
        internal = chain(data, 0x3FFFC if entry.tbl is None else entry.tbl)
        external = chain(data, 0x3FFFC if entry.res is None else entry.res)
        if any(target(data, cell) >= len(data) for cell in internal):
            raise ValueError("Internal relocation target escapes resource: "+name)
        dependencies = [int.from_bytes(entry.idx[i:i+2], "big") for i in range(0, len(entry.idx), 2)]
        if len(dependencies) != len(external) or any(value >= len(table) for value in dependencies):
            raise ValueError("Dependency IDs and external chain differ: "+name)
        resources[name] = dict(file_id=file_id, bytes=len(data), sha256=sha(data),
                               exporter_sha256=exported["sha256"],
                               processor_changed_resource=sha(data) != exported["sha256"],
                               comparison_source="captured processed package" if processed else "captured export report",
                               internal_chain_head=entry.tbl, external_chain_head=entry.res,
                               internal_cells=len(internal), external_cells=len(external),
                               dependencies=dependencies)
        raw_resources[name] = data
        return data

    main = resource("main.bin", file_ids[0])
    model = resource("character.bin", file_ids[3])
    uniforms = None
    if 'uniforms.bin' in report['files']:
        uniform_data=resource('uniforms.bin',file_ids[5])
        expected=report['model']['uniforms']
        if (u32(uniform_data,0),u32(uniform_data,12),u32(uniform_data,16)) != (0x424C5531,4,len(expected['joints'])):
            raise ValueError('Compiled team uniform header differs')
        if resources['uniforms.bin']['dependencies'] != [file_ids[3]]*expected['external_fields']:
            raise ValueError('Team displays do not reference the selected Blitz model')
        if resources['main.bin']['dependencies'][-1] != file_ids[5]:
            raise ValueError('Blitz uniforms are not a resident main dependency')
        dependency=profile['engine']['attribute_offset']+expected['constants']['ATTRIBUTES_DEPENDENCY']
        if dependency != chain(main,resources['main.bin']['external_chain_head'])[-1] or target(main,dependency)!=0:
            raise ValueError('Compiled main uniform pointer is stale')
        for item in expected['textures']:
            if item['bytes']>4096 or sha(uniform_data[item['offset']:item['offset']+item['bytes']])!=item['sha256']:
                raise ValueError('Compiled team texture differs from the packed saved source')
        dispatch=symbol('CharEnvColor.override_env_color_._fix_parts')
        wrapper=symbols['BlitzUniforms.render_update_']
        pattern=struct.pack('>5I',0x34190000|fighter_id,0x15590003,0,
                            0x08000000|((wrapper>>2)&0x3FFFFFF),0)
        if rom[dispatch:dispatch+128].count(pattern)!=1:
            raise ValueError('Compiled team renderer dispatch/delay slots differ')
        costumes=symbol('Character.default_costume.table')+fighter_id*8
        if rom[costumes:costumes+7]!=bytes((0,1,2,3,2,0,1)):
            raise ValueError('Compiled CSS/team selectors can escape the four saved uniforms')
        yellow=symbol('Teams.new_costume_table')+fighter_id
        if rom[yellow]!=2:
            raise ValueError('Compiled yellow-team costume does not select a valid saved uniform')
        if processed_package is None:
            raise ValueError('Uniform stock verification requires the captured processed package')
        from smashremix_extra.character.hud_icons import _read_sprite,_read_bitmap,_unpack4
        sprites=target(main,profile['engine']['attribute_offset']+0x340)
        stock=_read_sprite(model,target(main,sprites));bitmap=_read_bitmap(model,stock['bitmap'])
        rows=_unpack4(model[bitmap['buf']:],bitmap['w_img'],bitmap['w'],bitmap['h'])
        external=chain(main,resources['main.bin']['external_chain_head'])
        if sprites+4 not in external or resources['main.bin']['dependencies'][external.index(sprites+4)]!=file_ids[3]:
            raise ValueError('Stock palette array is not a relocated Blitz character dependency')
        palettes=target(main,sprites+4);stock_reports=[]
        for costume in range(4):
            palette=target(model,palettes+costume*4)
            colors=struct.unpack_from('>16H',model,palette)
            actual=[colors[index] for row in rows for index in row]
            with Image.open(processed_package/f'stock_icon_{costume}.png') as source:
                image=source.convert('RGBA')
                pixels=[((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|(a>=128) for r,g,b,a in image.get_flattened_data()]
                if image.size!=(bitmap['w'],bitmap['h']) or actual!=pixels:
                    raise ValueError('Compiled team stock palette/CI4 layout differs')
            stock_reports.append(dict(costume=costume,palette_offset=palette,matched=True))
        uniforms=dict(bytes=len(uniform_data),teams=expected['teams'],textures=len(expected['textures']),
            stock_palettes=stock_reports,resident_dependency_offset=dependency,
            actor_render_dispatch='compiled pointer/branch/delay-slot verified')
    animations = {}
    if not set(PHASE1_ACTIONS) <= set(report["bindings"]):
        raise ValueError("Captured export lacks a Phase 1 binding")
    from scripts.blitz.moves import MELEE_ACTIONS
    action_routes = dict(PHASE1_ACTIONS, **{name: (value,) for name, value in MELEE_ACTIONS.items()})
    explicit_routes = source_routes(processed_package) if processed_package else {}
    hashes_to_ids = {}
    for file_id in range(min(file_ids[0], file_ids[3]), len(table)):
        payload = bytes(table[file_id].extract("data"))
        hashes_to_ids.setdefault(sha(payload), []).append(file_id)
    for slot in report["animations"]:
        routes = explicit_routes.get(slot, [dict(kind="action", action_id=value)
                                            for value in action_routes.get(slot, ())])
        matches = []
        for route in routes:
            action_id = route["action_id"]
            if route["kind"] == "menu":
                parameter_index = action_id
                row = symbol("Character.BLITZ_menu_array")+action_id*12
            else:
                action_offset = (0xA45D8+action_id*0x14 if action_id < 0xDC else
                                 symbol("Character.BLITZ_action_array")+(action_id-0xDC)*0x14)
                parameter_index = struct.unpack_from(">H", rom, action_offset)[0] >> 6
                if parameter_index >= parameter_count or parameter_index >= 0x3FE:
                    raise ValueError("Action points beyond Blitz parameter array")
                row = params+parameter_index*12
            file_id, commands, flags = struct.unpack_from(">3I", rom, row)
            expected_flags = report["animations"][slot].get("native_compatibility", {}).get(
                "flags", profile["engine"]["custom_action_flags"])
            if not 0 <= file_id < len(table) or flags != expected_flags:
                raise ValueError(f"Invalid compiled animation ID/flags for {slot}")
            expected_command = route.get("command", "-1")
            if expected_command != "-1" and commands != symbols.get(expected_command):
                raise ValueError("Compiled move command differs from captured ASM binding: "+slot)
            matches.append(dict(kind=route["kind"], action_id=action_id, parameter_index=parameter_index,
                                file_id=file_id, moveset=commands, flags=flags))
        if matches and len({match["file_id"] for match in matches}) != 1:
            raise ValueError("Shared locomotion states disagree: "+slot)
        name = f"animations/{slot}.bin"
        candidates = hashes_to_ids.get(report["files"][name]["sha256"], [])
        if not candidates:
            raise ValueError("Compiled ROM lacks expected saved animation: "+slot)
        file_id = matches[0]["file_id"] if matches else candidates[0]
        data = resource(name, file_id)
        entry = table[file_id]
        if entry.res is not None or entry.idx:
            raise ValueError("Native animation must have the no-resource-list sentinel")
        expected = report["animations"][slot]
        tracks = animation_tracks(data, expected)
        if len(tracks) != 26 or any((track.duration, track.loop) !=
                (expected["duration_ticks"], expected["loop"]) for track in tracks.values()):
            raise ValueError("Compiled FigaTree timing/26-joint contract differs: "+slot)
        rotation_spans = {}
        for joint in profile["joints"]:
            track = tracks[joint["index"]]
            values = [track.sample(tick) for tick in range(track.duration+1)]
            rotation_spans[joint["name"]] = max(
                max(value[axis] for value in values)-min(value[axis] for value in values)
                for axis in range(3))/512
            if joint["index"] in profile["authoring"]["immutable_joints"]:
                if any(value != values[0] for value in values):
                    raise ValueError("Compiled animation moves immutable compatibility joint")
        if slot == "RUN" and any(rotation_spans[name] < .05 for name in
                                 ("upper_arm.L", "upper_arm.R", "thigh.L", "thigh.R")):
            raise ValueError("Compiled RUN is static or misses a major limb")
        animations[slot] = dict(states=matches, tracks=len(tracks),
                                file_ids_with_identical_payload=candidates,
                                compiled_state_routing_checked=bool(matches),
                                duration_ticks=expected["duration_ticks"], loop=expected["loop"],
                                maximum_rotation_spans_radians=rotation_spans)
    if "shield_pose.bin" in report["files"]:
        resource("shield_pose.bin", file_ids[4])
    textures = []
    for item in report["model"]["textures"]:
        start, length = item["offset"], item["bytes"]
        if item["format"] != "RGBA16" or item["width"]*item["height"]*2 != length or length > 4096:
            raise ValueError("Invalid native model texture TMEM budget")
        if sha(model[start:start+length]) != item["sha256"]:
            raise ValueError("Compiled model texture differs from saved export")
        textures.append(dict(offset=start, bytes=length, sha256=item["sha256"]))
    attributes = profile["engine"]["attribute_offset"]
    common = target(main, attributes+ATTR["commonparts"])
    skeleton = []
    for detail, head in (("high", target(main, common)), ("low", target(main, common+16))):
        for joint in profile["joints"]:
            descriptor = head+joint["index"]*44
            values = struct.unpack_from(">9f", model, descriptor+8)
            bind = joint["bind_local"]
            expected = (*bind["translation"], *bind["rotation_radians"], *bind["scale"])
            if u32(model, descriptor) != joint["kind_depth"] or tuple(expected) != values:
                raise ValueError("Compiled skeleton rest contract changed")
        skeleton.append(dict(detail=detail, joints=26, descriptor_offset=head, rest_contract_passed=True))
    identity = {}
    banks = {}
    for name, file_id, encoder in (("portrait.png", 0xA05, rgba5551),
                                  ("portrait_flash.png", 0xA05, rgba5551),
                                  ("nameplate.png", 0x11, ia8),
                                  ("nameplate_singleplayer.png", 0xC, i8)):
        path = identity_dir/name
        if not path.is_file():
            identity[name] = dict(source_present=False, found=False)
            continue
        if file_id not in banks:
            banks[file_id] = bytes(table[file_id].extract("data"))
        pixels, size = encoded_image(path, encoder)
        found = banks[file_id].find(pixels)
        identity[name] = dict(source_present=True, source_sha256=sha(path.read_bytes()),
                              dimensions=list(size), file_id=file_id,
                              encoded_pixel_offset=found if found >= 0 else None, found=found >= 0)
    portrait_pointer = u32(rom, symbol("CharacterSelect.portrait_offset_by_character_table")+fighter_id*4)
    if 0xA05 not in banks:
        banks[0xA05] = bytes(table[0xA05].extract("data"))
    actual_portrait, pixel_offset = native_portrait(banks[0xA05], portrait_pointer)
    output_dir.mkdir(parents=True, exist_ok=True)
    actual_portrait.save(output_dir/"compiled-css-portrait.png")
    identity["compiled_portrait"] = dict(css_pointer=portrait_pointer, dimensions=[32, 32],
                                         rgba16_pixel_offset=pixel_offset,
                                         expected_blitz_link=identity["portrait.png"].get("encoded_pixel_offset") == pixel_offset)
    for name, table_name, data_adjustment in (
            ("nameplate.png", "CharacterSelect.name_texture_table", 72*16+16),
            ("nameplate_singleplayer.png", "SinglePlayer.name_texture_table", 32*12)):
        compiled_pointer = u32(rom, symbol(table_name)+fighter_id*4)
        expected_pixels = identity[name].get("encoded_pixel_offset")
        identity[name]["compiled_pointer"] = compiled_pointer
        identity[name]["expected_blitz_link"] = (expected_pixels is not None and
                                                  expected_pixels+data_adjustment == compiled_pointer)
    flash_pixels = identity["portrait_flash.png"].get("encoded_pixel_offset")
    identity["portrait_flash.png"]["expected_blitz_link"] = (
        flash_pixels is not None and flash_pixels == pixel_offset+0x860)
    identity_passed = (identity["compiled_portrait"]["expected_blitz_link"] and
                       all(identity[name].get("expected_blitz_link") for name in
                           ("nameplate.png", "nameplate_singleplayer.png", "portrait_flash.png")))
    if require_identity and not identity_passed:
        raise ValueError("Compiled CSS/SP identity does not match the supplied Blitz assets")
    build_manifest_path = rom_path.parent/"build.json"
    provenance = dict(status="not established; no successful companion build manifest",
                      build_manifest=None)
    if build_manifest_path.is_file():
        manifest = json.loads(build_manifest_path.read_text(encoding="utf-8-sig"))
        if (manifest["rom_sha256"].lower() != sha(rom) or
                manifest["symbols_sha256"].lower() != sha(symbols_path.read_bytes()) or
                int(manifest["fighter_id"], 0) != fighter_id):
            raise ValueError("Successful build manifest differs from audited ROM/symbols/ID")
        if manifest.get("package_sha256", {}).get("blitz.blend", "").lower() != report["source_blend_sha256"]:
            raise ValueError("Build manifest and export report name different Blender sources")
        provenance = dict(status="companion successful build manifest matches ROM/symbols/source",
                          build_manifest=str(build_manifest_path.resolve()),
                          build_manifest_sha256=sha(build_manifest_path.read_bytes()))
    result = dict(schema="blitz-compiled-rom-audit-v1", structural_status="passed",
                  live_gameplay_status="not established by this audit",
                  rom=str(rom_path.resolve()), rom_bytes=len(rom), rom_sha256=sha(rom),
                  symbols=str(symbols_path.resolve()), symbols_sha256=sha(symbols_path.read_bytes()),
                  export_report=str(export_report.resolve()), export_report_sha256=sha(export_report.read_bytes()),
                  processed_package=str(processed_package.resolve()) if processed_package else None,
                  source_blend_sha256=report["source_blend_sha256"], profile_sha256=sha(profile_path.read_bytes()),
                  fighter_id=fighter_id, rom_file_count=len(table), character_files=list(file_ids),
                  resources=resources, animations=animations, skeleton=skeleton,
                  model_textures=textures,uniforms=uniforms, identity=identity, identity_status="passed" if identity_passed else "incomplete",
                  provenance=provenance,
                  limitations=["Structural checks do not replace a successful build-input provenance record",
                               "Does not establish live movement/combat/match acceptance",
                               "A later ROM must be audited against its own captured export/symbols"])
    (output_dir/"compiled-rom-audit.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--symbols", type=Path, required=True)
    parser.add_argument("--export-report", type=Path, required=True)
    parser.add_argument("--profile", type=Path, default=ROOT/"extra_characters/Blitz/profile.json")
    parser.add_argument("--identity-dir", type=Path, default=ROOT/"extra_characters/Blitz")
    parser.add_argument("--processed-package", type=Path,
                        help="Captured post-appender package for ROMs with HUD/attribute processing")
    parser.add_argument("--require-identity", action="store_true",
                        help="Fail if CSS portrait/flash or CSS/SP name routing differs from source assets")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.rom, args.symbols, args.export_report, args.profile, args.identity_dir,
                   args.output_dir, args.processed_package, args.require_identity)
    print(json.dumps(dict(structural_status=report["structural_status"], fighter_id=report["fighter_id"],
                          resources=len(report["resources"]), animations=len(report["animations"]),
                          model_tiles=len(report["model_textures"]),
                          compiled_blitz_portrait=report["identity"]["compiled_portrait"]["expected_blitz_link"],
                          live_gameplay_status=report["live_gameplay_status"]), indent=2))


if __name__ == "__main__":
    main()
