"""Emit an explicit opt-in SRAM profile and build-time save-layout identity.

No ROM/save/device I/O. Called once by the existing appender AFTER all source
patching. Legacy32 remains the default; banked96 is a separately named candidate.
"""
from pathlib import Path
import hashlib
import json
import re

FORMAT_VERSION = 0xF8
CAPACITY = 0x18000
BANK_SIZE = 0x8000
BANK_SHIFT = 18
TITLE = "REMIX EXTRA SRAM96"
SOURCES = ("Character.asm", "Bonus.asm", "Toggles.asm")


def layout_record(source_dir, roster, profile="legacy32"):
    if profile not in ("legacy32", "banked96"):
        raise ValueError("Unknown explicit SRAM profile")
    folder = Path(source_dir)
    names = list(roster)
    if any(not isinstance(n, str) or not n or n != n.strip() for n in names) or len(set(names)) != len(names):
        raise ValueError("Exact ordered unique character roster required")
    source = {name: (folder / name).read_bytes() for name in SOURCES}
    text = source["Character.asm"].decode("utf-8")
    match = re.search(r"constant ADD_CHARACTERS\((\d+)\)", text)
    bonus = re.search(r"constant NUM_BONUS_STAGES\((\d+)\)", source["Bonus.asm"].decode("utf-8"))
    if not match or not bonus:
        raise ValueError("Actual generated fighter/stage counts required")
    # These exact generated texts contain the concrete ordered fighter names,
    # per-fighter IDs, stage lists, toggle order and all block-size expressions.
    # Changed source with the same physical layout fails closed too; migration
    # must explicitly recognize it, never infer compatibility from equal count.
    subject = dict(schema="smash-extra-SRAM-layout-identity-v1", format_version=FORMAT_VERSION,
        ordered_extra_roster=names, fighter_slots=29 + int(match.group(1)),
        bonus_stage_rows=int(bonus.group(1)), source_LF_sha256={n: hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest() for n, b in source.items()})
    digest = hashlib.sha256(json.dumps(subject, sort_keys=True, separators=(",", ":")).encode()).digest()
    return dict(schema="smash-extra-explicit-SRAM-profile-v1", profile=profile,
        identity_subject=subject, identity_SHA256=digest.hex(), identity_u64=digest[:8].hex(),
        source_RAW_sha256={n: hashlib.sha256(b).hexdigest() for n, b in source.items()},
        banked96=dict(logical_capacity=CAPACITY, bank_bytes=BANK_SIZE, physical_bank_shift=BANK_SHIFT,
            candidate_ROM_title=TITLE, candidate_cartridge_ID="ED", ED_header_config=0x40,
            official_Pro_DevBramType="DEV_BRM_SRM96K", official_Pro_enum=4, official_Pro_brm_size=CAPACITY,
            Pro_automatic_ED_header_parsing_proven=False, Pro_manual_profile_and_hardware_acceptance=None,
            prior_save_migration_performed=False, user_save_files_opened=False))


def assembly_profile(record):
    tag = record["identity_u64"]
    return ("// Generated after existing appender source edits; no runtime overlay hash.\n"
        "if !{defined __EXTRA_SRAM_LAYOUT__} {\ndefine __EXTRA_SRAM_LAYOUT__()\n"
        f"constant EXTRA_SRAM_BANKED96({int(record['profile'] == 'banked96')})\n"
        f"constant EXTRA_SRAM_LAYOUT_HI(0x{tag[:8]})\n"
        f"constant EXTRA_SRAM_LAYOUT_LO(0x{tag[8:]})\n"
        "}\n")


def write_sram_layout(source_dir, roster, profile="legacy32", report_path=None):
    record = layout_record(source_dir, roster, profile)
    (Path(source_dir) / "ExtraSRAMLayout.asm").write_text(assembly_profile(record), encoding="utf-8")
    if report_path is not None:
        target = Path(report_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return record
