"""Place Shadow Ball and its charge hitbox in front of Gengar's visible body.

Preserve the required auxiliary part and every authored model track. The
auxiliary position is recomputed from each action's body pose, so charging and
release follow the visual body in either facing direction and kinetic state.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_action_contract import PACKAGE, directory
from scripts.gengar_figatree_runtime import serialize_tracks, simulate
from scripts.gengar_runtime_layout import CHARACTER
from scripts.gengar_transform_contract import pack_translation

BODY_ANCHOR = (0.0, 40.0, 250.0)


def position_track(positions, loop):
    out = bytearray()
    for frame, position in enumerate(positions):
        out += struct.pack(">H", ((10 if frame == 0 else 2) << 11) | (0x070 << 1) | bool(frame))
        if frame:
            out += struct.pack(">H", 1)
        out += struct.pack(">3h", *(pack_translation(value) for value in position))
    if loop:
        out += struct.pack(">Hh", 13 << 11, -(len(out) + 2))
    out += bytes(2)
    out += bytes((-len(out)) % 4)
    return bytes(out)


def main():
    attachments = PACKAGE / "assets/special_attachments"
    manifest_path = attachments / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    for action, entry in manifest["actions"].items():
        if not action.startswith("GENGAR_NSP"):
            continue
        stem = action.removeprefix("GENGAR_").removesuffix("_ABI_V1")
        path = PACKAGE / "animations" / f"{stem}.bin"
        data = path.read_bytes()
        pointers, _ = directory(data)
        tracks = {}
        for joint in range(32):
            start = pointers[joint]
            if start is not None:
                end = min((value for value in pointers if value is not None and value > start), default=len(data))
                tracks[joint] = data[start:end]
        positions = []
        for frame in range(entry["duration"] + 1):
            body = simulate(data, CHARACTER.read_bytes(), frame)["local"][1]
            positions.append(tuple(sum(body[row][column] * BODY_ANCHOR[column] for column in range(3))
                                   + body[row][3] for row in range(3)))
        track = position_track(positions, entry["loop"])
        (attachments / entry["file"]).write_bytes(track)
        entry["placement"] = "gengar_body_local"
        entry["body_anchor"] = list(BODY_ANCHOR)
        entry["sha256"] = hashlib.sha256(track).hexdigest()
        path.write_bytes(serialize_tracks(tracks, track, motion_flags=0x10000001))
        print(stem, "body-relative attachment", positions[0])
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
