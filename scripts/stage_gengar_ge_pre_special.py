"""Stage GoldenEditor's completed Gengar CSS model scratch pair."""

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
GENGAR = ROOT / "extra_characters" / "Gengar"
ASSETS = GENGAR / "assets"
GE_TEMP = Path(r"C:\Users\jack\Tools\GoldEditor43\full\Temp")
sys.path.insert(0, str(ROOT / "smashremix" / "scripts"))

from SSB import N64, SSBtbl  # noqa: E402


def chain_count(data: bytes, head: int) -> int:
    seen: set[int] = set()
    cursor = head
    while cursor != 0x3FFFC:
        if cursor in seen or cursor + 2 > len(data):
            raise RuntimeError(f"invalid relocation chain at 0x{cursor:X}")
        seen.add(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return len(seen)


def req_lines(raw: bytes) -> list[str]:
    return [
        "${CHARACTER}" if int.from_bytes(raw[i:i + 2], "big") == 0x014C
        else f"{int.from_bytes(raw[i:i + 2], 'big'):04X} Captain donor resource"
        for i in range(0, len(raw), 2)
    ]


def main() -> None:
    # Use GoldenEditor's pointer-rewritten character output.  The later
    # tempCharForSpecialReadPre scratch file is an input to its special-texture
    # pass; staging that scratch buffer leaves CSS runtime references invalid.
    character_src = GE_TEMP / "tempssbrewritecharptr.bin"
    character = character_src.read_bytes()
    # The relocation table is the complete 549-entry chain.  0xA330 is only
    # a four-entry tail and leaves almost every model pointer unrelocated.
    assert chain_count(character, 0x15BC) == 549
    assert chain_count(character, 0x7A34) == 4

    entries = SSBtbl.fromROM(N64((ROOT / "smashremix" / "roms" / "original.z64").read_bytes()))
    captain_main = entries[0x00EC]
    # Pair the rewritten character container with the main hierarchy emitted
    # by the same GoldenEditor regeneration pass.  Mixing this character with
    # the untouched Captain main leaves stale model-part references.
    main_data = (GE_TEMP / "tempssbrewritecharmainupd.bin").read_bytes()
    main_reqs = req_lines(captain_main.idx)
    main_chain_count = chain_count(main_data, 0)
    while len(main_reqs) > main_chain_count:
        main_reqs.remove("${CHARACTER}")
    character_reqs = req_lines(entries[0x014C].idx)
    if main_chain_count != len(main_reqs) or len(character_reqs) != 4:
        raise RuntimeError("dependency list does not match imported relocation chains")

    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "main_visual_hierarchy.bin").write_bytes(main_data)
    shutil.copyfile(character_src, ASSETS / "character_visual_hierarchy.bin")
    (GENGAR / "main.bin").write_bytes(main_data)
    shutil.copyfile(character_src, GENGAR / "character.bin")
    (GENGAR / "main_reqlist.txt").write_text(
        "\n".join([*main_reqs, "END OF REQ LIST"]) + "\n", encoding="utf-8"
    )
    (GENGAR / "character_reqlist.txt").write_text(
        "\n".join([*character_reqs, "END OF REQ LIST"]) + "\n", encoding="utf-8"
    )
    print(f"staged Gengar CSS visual: {len(main_data)}/{len(character)} bytes")


if __name__ == "__main__":
    main()
