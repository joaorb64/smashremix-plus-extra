"""Generate Gengar's donor-compatible main resource without donor model swaps.

Keep the skeleton and gameplay attributes unchanged. Every alternate visual selects the generated Gengar common display
for that joint and detail level. This includes default/reset variant zero.
One appended dependency loads the immutable presentation resource alongside
the main resource, including menu models. It is read through attrs + 0x348.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from scripts.gengar_action_contract import fighter, PACKAGE
from scripts.build_gengar_articulated_model import chain, SENTINEL

PRESENTATION_DEPENDENCY = 0x890  # donor FTAttributes (0x548) + sizeof (0x348)


def build() -> tuple[bytes, list[dict]]:
    table = SSBtbl.fromROM(N64((ROOT / "smashremix/roms/original.z64").read_bytes()))
    data = bytearray(table[0xB7B].extract("data"))
    model = fighter()
    changes = []
    for joint, variants in model.modelparts.items():
        for variant, pair in enumerate(variants):
            for detail, part in zip(("hi", "lo"), pair):
                wrapper = model.details[detail]["joints"][joint].dl
                display = model.char_int[wrapper + 4]
                field = part["field"]
                # Rewrite only the target half of an existing external link.
                # Its successor and dependency remain identical to the donor.
                struct.pack_into(">H", data, field + 2, display // 4)
                changes.append(dict(joint=joint, variant=variant, detail=detail,
                                    field=field, display=display))
    if len(data) != PRESENTATION_DEPENDENCY:
        raise ValueError("native Gengar main layout changed; re-audit presentation dependency")
    external = chain(data, 0)
    struct.pack_into(">H", data, external[-1], PRESENTATION_DEPENDENCY // 4)
    # Resource lists load dependencies before relocation; low target 0 selects
    # presentation.bin's GPR1 header. This is an external link, not an internal
    # recursive resource list head.
    data.extend(struct.pack(">I", (SENTINEL // 4) << 16))
    if chain(data, 0) != external + [PRESENTATION_DEPENDENCY]:
        raise ValueError("main presentation dependency failed to round-trip")
    return bytes(data), changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=PACKAGE / "main.bin")
    args = parser.parse_args()
    data, changes = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(f"wrote {args.output}: {len(data)} bytes, {len(changes)} Gengar model-variant entries")


if __name__ == "__main__":
    main()
