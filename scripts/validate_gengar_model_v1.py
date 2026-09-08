#!/usr/bin/env python3
"""Strict, static acceptance audit for Gengar Model ABI v1.

This validator intentionally does not trust the model builder's summary.  It
re-loads the contract and source partition, walks the N64 relocation chain,
decodes both descriptor tables, follows every generated display wrapper, and
compares the emitted N64 Vtx records with independently reconstructed records.

The audit proves file/ABI determinism and structural model correctness.  It is
not gameplay evidence; live Project64 qualification remains a separate gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_gengar_articulated_model import build  # noqa: E402
from scripts.gengar_mesh_partition import Triangle, load_partition  # noqa: E402
from scripts.gengar_model_contract import (  # noqa: E402
    CONTRACT, CONTRACT_PATH, canonical_sha256, contract_definition_sha256,
    load_contract,
)
from scripts.gengar_model_geometry import (  # noqa: E402
    converted, inverse_affine, local_matrix, matmul, position_key,
    quantized_xyz, source_to_runtime, transform,
)
from scripts.gengar_runtime_layout import (  # noqa: E402
    BIND_LOCAL, CHARACTER, DESCRIPTOR_OFFSET, DESCRIPTOR_STRIDE,
    JOINT_COUNT, LOW_DESCRIPTOR_OFFSET, MATERIALS, PARENTS,
    RUNTIME_TEXTURES, SMD,
)


RELOCATION_HEAD = 0x0004
RELOCATION_SENTINEL = 0x3FFFC
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
KNOWN_GENERATED_OPCODES = {
    0x01, 0x05, 0x06, 0xD7, 0xD9, 0xDB, 0xDF, 0xE3, 0xE6, 0xE7,
    0xE8, 0xF0, 0xF2, 0xF3, 0xF5, 0xFA, 0xFC, 0xFD,
}
DISPLAY_PROLOGUE = (
    bytes.fromhex("E7000000 00000000"),
    bytes.fromhex("DB0A0000 FFFFFF00"),
    bytes.fromhex("DB0A0004 FFFFFF00"),
    bytes.fromhex("DB0A0018 4C4C4C00"),
    bytes.fromhex("DB0A001C 4C4C4C00"),
    bytes.fromhex("D9FFFFFF 00020000"),
    bytes.fromhex("E3001001 00008000"),
    bytes.fromhex("FC127E05 FF17F3FF"),
    bytes.fromhex("E7000000 00000000"),
    bytes.fromhex("FA000000 FFFFFFFF"),
    bytes.fromhex("D7000002 FFFFFFFF"),
)
DISPLAY_EPILOGUE = (
    bytes.fromhex("E7000000 00000000"),
    bytes.fromhex("D7000000 00000000"),
    bytes.fromhex("D9FFFFFF 00020000"),
    bytes.fromhex("DF000000 00000000"),
)
PHASE_GATE_STATUSES = {"passed", "pending", "failed"}
GATE_EVIDENCE_SCHEMA = "gengar-model-gate-evidence-v1"
RUNTIME_EVIDENCE_SCHEMA = "gengar-model-runtime-evidence-v1"
GENERIC_DURABLE_KINDS = {
    "manifest_audit", "static_audit", "static_model_audit",
    "semantic_parity_audit", "test_suite",
}
FROZEN_DURABLE_KINDS = GENERIC_DURABLE_KINDS | {
    "paired_generator_audit", "headless_blender_audit",
    "deterministic_blender_preview", "strict_collision_audit",
    "goldeneditor_validation", "runtime_lifecycle",
}
STATIC_REPORT_KINDS = {"manifest_audit", "static_audit", "static_model_audit"}
STATIC_REPORT_GATES = (
    "candidate_and_control_provenance_recorded",
    "runtime_skeleton_immutable_32_joint",
    "joint_roles_classified",
    "model_contract_complete",
    "static_bind_topology_and_closure",
    "output_hashes_pinned",
)
REQUIRED_EVIDENCE_KINDS_BY_GATE = {
    # A preview alone cannot stand in for a strict mechanical/collision verdict.
    "right_arm_blender_mechanical": {"strict_collision_audit"},
    "mirrored_limbs_blender_mechanical": {"strict_collision_audit"},
    "full_model_blender_mechanical": {"strict_collision_audit"},
    # The output gate covers both raw/static identity and Blender semantics.
    "output_hashes_pinned": {"static_model_audit", "headless_blender_audit"},
}
RUNTIME_STAGE_ORDER = (
    "Css", "Spawn", "Idle", "Movement", "JumpFall", "Shield",
    "Articulation", "Damage", "DeathRespawn",
)
RUNTIME_MINIMUM_STAGE_BY_GATE = {
    "css_and_spawn_model_intact": "Spawn",
    "right_arm_runtime_mechanical": "Articulation",
    "right_leg_runtime_mechanical": "Articulation",
    "full_model_runtime_diagnostics": "Articulation",
    "runtime_lifecycle": "DeathRespawn",
}
EXPECTED_PHASE_GATE_LAYOUT = (
    (0, "Preserve and isolate the experiments", (
        "experiment_checkpoint_preserved",
        "candidate_and_control_provenance_recorded",
    )),
    (1, "Freeze the engine-facing skeleton", (
        "runtime_skeleton_immutable_32_joint",
        "joint_roles_classified",
    )),
    (2, "Write the model contract", (
        "model_contract_complete",
        "shared_contract_consumption",
    )),
    (3, "Rebuild one canonical model candidate", (
        "paired_candidate_generated",
        "blender_runtime_geometry_parity",
        "animation_free_validation_scene",
    )),
    (4, "Prove the bind pose", (
        "static_bind_topology_and_closure",
        "blender_runtime_bind_parity",
        "goldeneditor_model_intact",
        "css_and_spawn_model_intact",
    )),
    (5, "Qualify one arm", (
        "right_arm_blender_mechanical",
        "right_arm_runtime_mechanical",
    )),
    (6, "Qualify one leg", (
        "right_leg_attachment_preview",
        "right_leg_collision_qualification",
        "right_leg_runtime_mechanical",
        "mirrored_limbs_blender_mechanical",
    )),
    (7, "Full-model runtime qualification", (
        "full_model_blender_mechanical",
        "full_model_runtime_diagnostics",
        "runtime_lifecycle",
    )),
    (8, "Freeze Gengar Model ABI v1", (
        "output_hashes_pinned",
        "model_regression_suite",
        "deterministic_regeneration",
        "abi_v1_frozen_and_tagged",
    )),
)
EVIDENCE_KINDS_BY_GATE = {
    "experiment_checkpoint_preserved": {"git_checkpoint"},
    "candidate_and_control_provenance_recorded": {"manifest_audit"},
    "runtime_skeleton_immutable_32_joint": {"static_audit"},
    "joint_roles_classified": {"static_audit"},
    "model_contract_complete": {"static_audit"},
    "shared_contract_consumption": {"paired_generator_audit"},
    "paired_candidate_generated": {"paired_generator_audit"},
    "blender_runtime_geometry_parity": {"semantic_parity_audit"},
    "animation_free_validation_scene": {"headless_blender_audit"},
    "static_bind_topology_and_closure": {"static_audit"},
    "blender_runtime_bind_parity": {"headless_blender_audit"},
    "goldeneditor_model_intact": {"goldeneditor_validation"},
    "css_and_spawn_model_intact": {"runtime_lifecycle"},
    "right_arm_blender_mechanical": {
        "deterministic_blender_preview", "strict_collision_audit",
    },
    "right_arm_runtime_mechanical": {"runtime_lifecycle"},
    "right_leg_attachment_preview": {"deterministic_blender_preview"},
    "right_leg_collision_qualification": {"strict_collision_audit"},
    "right_leg_runtime_mechanical": {"runtime_lifecycle"},
    "mirrored_limbs_blender_mechanical": {
        "deterministic_blender_preview", "strict_collision_audit",
    },
    "full_model_blender_mechanical": {
        "deterministic_blender_preview", "strict_collision_audit",
    },
    "full_model_runtime_diagnostics": {"runtime_lifecycle"},
    "runtime_lifecycle": {"runtime_lifecycle"},
    "output_hashes_pinned": {
        "static_model_audit", "headless_blender_audit",
    },
    "model_regression_suite": {"test_suite"},
    "deterministic_regeneration": {"paired_generator_audit"},
    "abi_v1_frozen_and_tagged": {"git_tag"},
}


class ModelABIAuditError(RuntimeError):
    """A Model ABI v1 acceptance invariant was violated."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ModelABIAuditError(message)


def _sha256(data: bytes | bytearray) -> str:
    return hashlib.sha256(data).hexdigest()


def _repo_path(value: str, label: str) -> Path:
    _require(isinstance(value, str) and value, f"{label} path must be a non-empty string")
    path = (ROOT / Path(value)).resolve()
    try:
        path.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise ModelABIAuditError(f"{label} path escapes the repository: {value}") from exc
    return path


def _git(*arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments], cwd=ROOT, check=False,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    _require(result.returncode == 0,
             f"git {' '.join(arguments)} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def _revision_blob_oid(revision: str, relative: str) -> str:
    return _git("rev-parse", "--verify", f"{revision}:{relative}")


def _assert_path_matches_revision(path: Path, revision: str) -> None:
    """Require the working file, index, HEAD, and revision to name one blob.

    ``git hash-object --path`` applies the repository's clean filters.  This is
    the byte identity that Git will commit and avoids false failures from a
    checkout's configured CRLF conversion while still detecting any content
    change, including staged-only evidence.
    """
    relative = path.resolve().relative_to(ROOT.resolve()).as_posix()
    revision_blob = _revision_blob_oid(revision, relative)
    head_blob = _revision_blob_oid("HEAD", relative)
    index_blob = _git("rev-parse", "--verify", f":{relative}")
    worktree_blob = _git("hash-object", f"--path={relative}", relative)
    _require(revision_blob == head_blob,
             f"tracked evidence {relative} differs between {revision} and HEAD")
    _require(index_blob == head_blob,
             f"tracked evidence {relative} has staged content that differs from HEAD")
    _require(worktree_blob == head_blob,
             f"tracked evidence {relative} has working-tree content that differs from HEAD")


def _assert_json_matches_head(path: Path) -> None:
    _require(path.suffix.lower() == ".json",
             f"durable evidence is not JSON: {path}")
    _assert_path_matches_revision(path, "HEAD")


def _evidence_paths(reference: str) -> list[Path]:
    tokens = re.findall(
        r"(?:artifacts|extra_characters|scripts|tests)[/\\][^\s,;]+?"
        r"(?:\.json|\.py|\.ps1|\.blend|\.bin)",
        reference,
    )
    return [_repo_path(token.replace("\\", "/"), "gate evidence") for token in tokens]


def _validate_static_report(path: Path, contract: dict) -> None:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ModelABIAuditError(f"invalid static audit evidence {path}: {exc}") from exc
    _require(isinstance(report, dict), f"static audit evidence is not an object: {path}")
    report_contract = report.get("contract", {})
    _require(isinstance(report_contract, dict),
             f"static audit contract section is not an object: {path}")
    definition_values = {
        value for value in (
            report.get("contract_definition_sha256"),
            report_contract.get("contract_definition_sha256"),
        ) if isinstance(value, str)
    }
    _require(
        report_contract.get("contract_sha256") == canonical_sha256(contract)
        or contract_definition_sha256(contract) in definition_values,
             f"static audit evidence is stale for the current contract: {path}")
    files = report_contract.get("output_files", {})
    for label in ("character", "blender"):
        pinned = contract["outputs"][label]
        actual = files.get(label, {})
        _require(actual.get("bytes") == pinned.get("bytes")
                 and actual.get("sha256") == pinned.get("sha256"),
                 f"static audit evidence has stale {label} output pins: {path}")
    expected = contract["geometry"]["expected_counts"]
    geometry = report.get("geometry", {})
    _require(geometry.get("runtime_triangles") == expected["runtime_triangles"]
             and geometry.get("runtime_vertices") == expected["runtime_vertices"],
             f"static audit evidence has stale geometry counts: {path}")


def _validate_git_evidence(kind: str, reference: str, contract: dict) -> None:
    if kind == "git_checkpoint":
        match = re.fullmatch(r"([^@\s]+)@([0-9a-f]{40})", reference)
        _require(match is not None,
                 "git_checkpoint evidence must be name@40-hex-commit")
        name, expected_commit = match.groups()
        commit = _git(
            "rev-parse", "--verify", f"refs/heads/{name}^{{commit}}")
        _require(commit == expected_commit,
                 f"git_checkpoint evidence {name} resolves to {commit}, "
                 f"not {expected_commit}")
        return

    # A commit hash embedded in the manifest that creates that same commit is
    # an infeasible SHA-1 fixed point.  The immutable tag name is sufficient:
    # below we require it to resolve to HEAD and bind every frozen artifact.
    name = reference
    _require(isinstance(name, str) and name.strip() == name and name and
             "@" not in name and not any(character.isspace() for character in name),
             "git_tag evidence must be a tag name without an embedded commit hash")
    _git("check-ref-format", f"refs/tags/{name}")
    commit = _git("rev-parse", "--verify", f"refs/tags/{name}^{{commit}}")
    _require(_git("rev-parse", "HEAD^{commit}") == commit,
             "frozen ABI tag must resolve to the current HEAD commit")
    paths = [CONTRACT_PATH]
    paths.extend(_repo_path(contract["outputs"][label]["path"], label)
                 for label in ("character", "blender"))
    for phase in contract["phase_gates"]["phases"]:
        for gate in phase["gates"]:
            for item in gate["evidence"]:
                paths.extend(
                    path for path in _evidence_paths(item["reference"])
                    if path.suffix.lower() == ".json"
                )
    for path in dict.fromkeys(path.resolve() for path in paths):
        _assert_path_matches_revision(path, commit)


def _validate_durable_json_evidence(
    gate_id: str, kind: str, paths: list[Path], contract: dict,
) -> None:
    json_paths = [path for path in paths if path.suffix.lower() == ".json"]
    _require(json_paths, f"frozen {kind} evidence requires a JSON report")
    expected_semantic = canonical_sha256(contract)
    expected_definition = contract_definition_sha256(contract)
    expected_file = _sha256(CONTRACT_PATH.read_bytes())
    expected_blend = contract["outputs"]["blender"]["sha256"]
    expected_character = contract["outputs"]["character"]["sha256"]
    for path in json_paths:
        _assert_json_matches_head(path)
        try:
            report = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelABIAuditError(f"invalid durable evidence {path}: {exc}") from exc
        _require(isinstance(report, dict), f"durable evidence is not an object: {path}")
        compact = report.get("compact_summary", {})
        model_abi = report.get("model_abi", {})
        nested_contract = report.get("contract", {})
        compact = compact if isinstance(compact, dict) else {}
        model_abi = model_abi if isinstance(model_abi, dict) else {}
        nested_contract = nested_contract if isinstance(nested_contract, dict) else {}
        nested_files = (
            nested_contract.get("output_files", {})
            if isinstance(nested_contract, dict) else {}
        )
        definition_values = {
            value for value in (
                report.get("contract_definition_sha256"),
                compact.get("contract_definition_sha256"),
                model_abi.get("contract_definition_sha256"),
                nested_contract.get("contract_definition_sha256"),
            ) if isinstance(value, str)
        }
        semantic_values = {
            value for value in (
                report.get("contract_semantic_sha256"),
                compact.get("contract_semantic_sha256"),
                nested_contract.get("contract_sha256"),
                report.get("contract_sha256"),
            ) if isinstance(value, str)
        }
        file_values = {
            value for value in (
                report.get("contract_file_sha256"),
                compact.get("contract_file_sha256"),
                model_abi.get("contract_file_sha256"),
            ) if isinstance(value, str)
        }
        _require(expected_definition in definition_values
                 or expected_semantic in semantic_values
                 or expected_file in file_values,
                  f"durable evidence is stale for the current contract: {path}")

        blend_values = {
            value for value in (
                report.get("source_blend_sha256"), report.get("blend_sha256"),
                compact.get("source_blend_sha256"), model_abi.get("blender_sha256"),
                report.get("canonical_blend_container_sha256"),
                nested_files.get("blender", {}).get("sha256")
                if isinstance(nested_files.get("blender"), dict) else None,
            ) if isinstance(value, str)
        }
        character_values = {
            value for value in (
                report.get("character_sha256"), report.get("source_character_sha256"),
                report.get("generated_character_sha256"),
                report.get("canonical_character_sha256"),
                compact.get("character_sha256"), model_abi.get("character_sha256"),
                nested_files.get("character", {}).get("sha256")
                if isinstance(nested_files.get("character"), dict) else None,
                report.get("character", {}).get("sha256")
                if isinstance(report.get("character"), dict) else None,
            ) if isinstance(value, str)
        }
        if kind in {"headless_blender_audit", "deterministic_blender_preview",
                    "strict_collision_audit", "semantic_parity_audit",
                    "paired_generator_audit", "test_suite"}:
            _require(expected_blend in blend_values,
                     f"durable Blender evidence has a stale blend hash: {path}")
        if kind in {"goldeneditor_validation", "runtime_lifecycle",
                    "paired_generator_audit", "semantic_parity_audit",
                    "test_suite"}:
            _require(expected_character in character_values,
                     f"durable runtime evidence has a stale character hash: {path}")

        if kind in GENERIC_DURABLE_KINDS:
            evidence_kinds = report.get("evidence_kinds")
            covered_gates = report.get("covered_gates")
            _require(report.get("schema") == GATE_EVIDENCE_SCHEMA,
                     f"generic durable evidence has wrong schema: {path}")
            _require(isinstance(evidence_kinds, list) and kind in evidence_kinds,
                     f"durable evidence does not attest kind {kind}: {path}")
            _require(isinstance(covered_gates, list) and gate_id in covered_gates,
                     f"durable evidence does not cover gate {gate_id}: {path}")
            _require(report.get("passed") is True,
                     f"durable evidence is not passing: {path}")
            if kind in STATIC_REPORT_KINDS:
                _validate_static_report(path, contract)
            if kind == "test_suite":
                test_count = report.get("test_count")
                _require(isinstance(test_count, int) and not isinstance(test_count, bool)
                         and test_count > 0,
                         f"test-suite evidence has no positive test count: {path}")
        elif kind == "headless_blender_audit":
            _require(report.get("passed") is True,
                     f"headless Blender evidence is not passing: {path}")
        elif kind in {"deterministic_blender_preview", "strict_collision_audit"}:
            covered_gates = report.get("covered_gates")
            _require(isinstance(covered_gates, list) and gate_id in covered_gates,
                     f"Blender qualification evidence does not cover gate {gate_id}: {path}")
            verdicts = (
                report.get("passed"), report.get("aggregate_pass"),
                report.get("qualification_pass"), compact.get("aggregate_pass"),
            )
            _require(any(value is True for value in verdicts),
                     f"Blender qualification evidence is not passing: {path}")
            if kind == "strict_collision_audit":
                _require(report.get("collision_pass") is True,
                         f"strict collision evidence is not passing: {path}")
        elif kind == "goldeneditor_validation":
            _require(str(report.get("result", "")).upper() == "PASS",
                     f"GoldenEditor evidence is not passing: {path}")
        elif kind == "runtime_lifecycle":
            _require(report.get("schema") == RUNTIME_EVIDENCE_SCHEMA,
                     f"runtime evidence has wrong schema: {path}")
            _require(report.get("evidence_kind") == "runtime_lifecycle",
                     f"runtime evidence has wrong kind: {path}")
            covered_gates = report.get("covered_gates")
            _require(isinstance(covered_gates, list) and gate_id in covered_gates,
                     f"runtime evidence does not cover gate {gate_id}: {path}")
            completed_stage = report.get("completed_through_stage")
            required_stage = RUNTIME_MINIMUM_STAGE_BY_GATE[gate_id]
            _require(completed_stage in RUNTIME_STAGE_ORDER and
                     RUNTIME_STAGE_ORDER.index(completed_stage) >=
                     RUNTIME_STAGE_ORDER.index(required_stage),
                     f"runtime evidence for {gate_id} does not reach {required_stage}: {path}")
            _require(report.get("manual_verdict") == "passed",
                     f"runtime evidence lacks an explicit passed manual verdict: {path}")
        elif kind == "paired_generator_audit":
            _require(report.get("semantic_regeneration") == "passed",
                     f"paired-regeneration evidence is not passing: {path}")


def _validate_gate_evidence(
    gate_id: str, status: str, evidence: list[dict], contract: dict,
    evidence_refresh_path: Path | None = None,
) -> None:
    allowed = EVIDENCE_KINDS_BY_GATE[gate_id]
    if status == "passed" and gate_id in REQUIRED_EVIDENCE_KINDS_BY_GATE:
        observed_kinds = {item["kind"] for item in evidence}
        required_kinds = REQUIRED_EVIDENCE_KINDS_BY_GATE[gate_id]
        _require(required_kinds <= observed_kinds,
                 f"gate {gate_id} lacks required evidence kinds: "
                 f"{sorted(required_kinds - observed_kinds)}")
    for item in evidence:
        kind = item["kind"]
        reference = item["reference"]
        _require(kind in allowed,
                 f"gate {gate_id} does not accept evidence kind {kind!r}")
        paths = _evidence_paths(reference)
        refreshing = kind in STATIC_REPORT_KINDS and evidence_refresh_path is not None and any(
            path.resolve() == evidence_refresh_path.resolve() for path in paths)
        for path in paths:
            if not (refreshing and path.resolve() == evidence_refresh_path.resolve()):
                _require(path.is_file(), f"gate {gate_id} cites missing evidence: {path}")
        if kind in {"git_checkpoint", "git_tag"}:
            _validate_git_evidence(kind, reference, contract)
        if kind == "static_model_audit":
            _require(len(paths) == 1 and paths[0].suffix.lower() == ".json",
                     "static model audit evidence must cite exactly one JSON report")
            if not refreshing:
                _validate_static_report(paths[0], contract)
        if (contract.get("status") == "frozen"
                and kind in FROZEN_DURABLE_KINDS
                and status == "passed"):
            _require(any(path.suffix.lower() == ".json" for path in paths),
                     f"frozen passed gate {gate_id} requires a durable JSON report")
            _require(all("artifacts" not in path.relative_to(ROOT).parts for path in paths),
                     f"frozen passed gate {gate_id} cannot rely on ignored artifacts")
            _validate_durable_json_evidence(gate_id, kind, paths, contract)


def _u32(data: bytes | bytearray, offset: int) -> int:
    _require(0 <= offset <= len(data) - 4, f"u32 read escapes resource at 0x{offset:X}")
    return struct.unpack_from(">I", data, offset)[0]


def _pointer_target(data: bytes | bytearray, field: int) -> int:
    """Decode the low-halfword resource pointer stored in a relocation field."""
    return (_u32(data, field) & 0xFFFF) * 4


def _position(corner: tuple[float, ...]) -> tuple[float, float, float]:
    return tuple(round(float(value), 6) for value in corner[1:4])


def _edge(start, end):
    return tuple(sorted((start, end)))


def _world_bind_matrices():
    world = []
    for joint, values in enumerate(BIND_LOCAL):
        matrix = local_matrix(values)
        parent = PARENTS[joint]
        world.append(matrix if parent is None else matmul(world[parent], matrix))
    return tuple(world)


def _png_size(data: bytes, label: str) -> tuple[int, int]:
    _require(data[:8] == b"\x89PNG\r\n\x1a\n", f"{label} is not a PNG")
    _require(len(data) >= 24 and data[12:16] == b"IHDR", f"{label} has no PNG IHDR")
    return struct.unpack_from(">II", data, 16)


def audit_phase_gates(
    contract: dict, missing_output_pins: list[str],
    evidence_refresh_path: Path | None = None,
) -> dict:
    """Validate the immutable v1 gate ledger and enforce its freeze policy."""
    ledger = contract.get("phase_gates")
    _require(isinstance(ledger, dict), "contract must contain a phase_gates ledger")
    _require(set(ledger) == {"schema_version", "freeze_policy", "phases"},
             "phase-gate ledger field set changed")
    _require(ledger["schema_version"] == 1, "unsupported phase-gate schema version")
    _require(ledger["freeze_policy"] == {
        "required_gate_status": "passed",
        "require_all_required_gates": True,
        "require_pinned_outputs": True,
    }, "phase-gate freeze policy changed")

    phases = ledger["phases"]
    _require(isinstance(phases, list), "phase-gate phases must be a list")
    _require(len(phases) == len(EXPECTED_PHASE_GATE_LAYOUT),
             "phase-gate ledger must contain phases 0 through 8 exactly once")
    seen_ids = set()
    flat_gates = []
    for phase, expected in zip(phases, EXPECTED_PHASE_GATE_LAYOUT):
        expected_number, expected_name, expected_ids = expected
        _require(isinstance(phase, dict) and set(phase) == {"phase", "name", "gates"},
                 f"phase {expected_number} ledger field set changed")
        _require(phase["phase"] == expected_number,
                 f"phase-gate ledger order/number changed at phase {expected_number}")
        _require(phase["name"] == expected_name,
                 f"phase {expected_number} ledger name changed")
        gates = phase["gates"]
        _require(isinstance(gates, list), f"phase {expected_number} gates must be a list")
        _require(tuple(gate.get("id") if isinstance(gate, dict) else None
                       for gate in gates) == expected_ids,
                 f"phase {expected_number} required gate set/order changed")
        for gate in gates:
            gate_id = gate["id"]
            _require(set(gate) == {
                "id", "required_for_freeze", "status", "evidence", "note",
            }, f"gate {gate_id} field set changed")
            _require(gate_id not in seen_ids, f"duplicate phase-gate id: {gate_id}")
            seen_ids.add(gate_id)
            _require(gate["required_for_freeze"] is True,
                     f"Model ABI v1 gate {gate_id} must remain required for freeze")
            status = gate["status"]
            _require(status in PHASE_GATE_STATUSES,
                     f"gate {gate_id} has invalid status {status!r}")
            _require(isinstance(gate["note"], str) and gate["note"].strip(),
                     f"gate {gate_id} must explain its current verdict")
            evidence = gate["evidence"]
            _require(isinstance(evidence, list),
                     f"gate {gate_id} evidence must be a list")
            if status in {"passed", "failed"}:
                _require(evidence,
                         f"{status} gate {gate_id} must cite machine-readable evidence")
            for item in evidence:
                _require(isinstance(item, dict) and set(item) == {
                    "kind", "reference", "outcome",
                }, f"gate {gate_id} evidence field set changed")
                _require(all(isinstance(item[field], str) and item[field].strip()
                             for field in ("kind", "reference", "outcome")),
                         f"gate {gate_id} evidence values must be non-empty strings")
                _require(item["outcome"] == status,
                         f"gate {gate_id} evidence outcome contradicts gate status")
            _validate_gate_evidence(
                gate_id, status, evidence, contract,
                evidence_refresh_path=evidence_refresh_path,
            )
            flat_gates.append({"phase": expected_number, **gate})

    required_blockers = [
        gate["id"] for gate in flat_gates
        if gate["required_for_freeze"] and gate["status"] != "passed"
    ]
    gates_by_id = {gate["id"]: gate for gate in flat_gates}
    output_gate_passed = gates_by_id["output_hashes_pinned"]["status"] == "passed"
    _require(output_gate_passed == (not missing_output_pins),
             "output_hashes_pinned gate contradicts unpinned outputs")
    if contract.get("status") == "candidate":
        _require(gates_by_id["abi_v1_frozen_and_tagged"]["status"] != "passed",
                 "candidate contract cannot claim ABI v1 is frozen and tagged")
    if contract.get("status") == "frozen":
        _require(not missing_output_pins,
                 f"frozen contract has unpinned outputs: {missing_output_pins}")
        _require(not required_blockers,
                 f"frozen contract has non-passing required gates: {required_blockers}")

    status_counts = Counter(gate["status"] for gate in flat_gates)
    return {
        "schema_version": ledger["schema_version"],
        "gate_count": len(flat_gates),
        "status_counts": {
            status: status_counts.get(status, 0)
            for status in ("passed", "pending", "failed")
        },
        "required_blockers": required_blockers,
        "freeze_ready": not missing_output_pins and not required_blockers,
    }


@lru_cache(maxsize=1)
def donor_resource() -> bytes:
    """Extract the locally owned, pinned Mewtwo character resource."""
    from SSB import N64, SSBtbl

    rom = ROOT / "smashremix/roms/original.z64"
    _require(rom.is_file(), f"missing locally owned donor ROM: {rom}")
    resource_id = CONTRACT["runtime_abi"]["character_resource_id"]
    return bytes(SSBtbl.fromROM(N64(rom.read_bytes()))[resource_id].extract("data"))


def audit_contract_and_assets(
    *, evidence_refresh_path: Path | None = None,
) -> dict:
    """Validate schema relationships plus every contract-pinned source hash."""
    contract = load_contract(CONTRACT_PATH)
    _require(contract == CONTRACT, "imported contract differs from a fresh contract load")
    _require(contract.get("status") in {"candidate", "frozen"}, "invalid contract status")
    _require(set(contract) == {
        "abi", "status", "description", "phase_gates", "runtime_abi", "geometry",
        "qualification_poses", "provenance", "outputs",
    }, "contract top-level field set changed")

    runtime = contract["runtime_abi"]
    descriptor = runtime["descriptor"]
    _require(descriptor.get("stride_bytes") == 44, "descriptor stride must be 44 bytes")
    _require(descriptor.get("fields") == [
        "kind_and_depth", "display_wrapper", "translation_xyz",
        "rotation_xyz_radians", "scale_xyz",
    ], "descriptor field order changed")
    kind_depth = descriptor.get("kind_depth_words")
    _require(isinstance(kind_depth, list) and len(kind_depth) == 32,
             "contract must pin exactly 32 kind/depth words")
    _require(all(isinstance(word, int) and 0 <= word <= 0xFFFFFFFF for word in kind_depth),
             "kind/depth words must be unsigned 32-bit integers")
    high = descriptor.get("high_offset")
    low = descriptor.get("low_offset")
    _require(all(isinstance(value, int) and value >= 0 and value % 4 == 0
                 for value in (high, low)), "descriptor offsets must be aligned integers")
    descriptor_bytes = JOINT_COUNT * DESCRIPTOR_STRIDE
    _require(high + descriptor_bytes <= low or low + descriptor_bytes <= high,
             "high/low descriptor tables overlap")

    expected_depths = []
    for joint, parent in enumerate(PARENTS):
        expected_depths.append(0 if parent is None else expected_depths[parent] + 1)
        _require((kind_depth[joint] & 0xFFF) == expected_depths[joint],
                 f"joint {joint} kind/depth word contradicts its parent")
    _require(PARENTS.count(None) == 1 and PARENTS[0] is None,
             "the 32-joint ABI must have exactly one root at joint 0")

    geometry = contract["geometry"]
    expected = geometry["expected_counts"]
    integer_counts = (
        "input_triangles", "partitioned_surface_triangles", "cap_triangles",
        "runtime_triangles", "runtime_vertices",
    )
    _require(all(isinstance(expected.get(name), int) and expected[name] > 0
                 for name in integer_counts), "geometry counts must be positive integers")
    _require(expected["runtime_triangles"] ==
             expected["partitioned_surface_triangles"] + expected["cap_triangles"],
             "runtime triangle total does not equal surface plus caps")
    _require(expected["runtime_vertices"] == expected["runtime_triangles"] * 3,
             "rigid display ABI requires three Vtx records per triangle")
    declared_cap_count = 2 * sum(loop["edge_count"] for loop in geometry["boundary_loops"])
    _require(expected["cap_triangles"] == declared_cap_count,
             "cap count must be two fans times all declared boundary edges")
    _require(geometry["triangle_ownership"] == {
        "mode": "one_runtime_joint_per_triangle",
        "corner_weight": 1.0,
        "source_joint_to_runtime_joint": geometry["triangle_ownership"][
            "source_joint_to_runtime_joint"
        ],
    }, "triangle ownership mode or rigid corner weight changed")
    _require(geometry["cap_construction"] == {
        "method": "per_owner_boundary_fan",
        "center": "boundary_loop_centroid",
        "winding": "reverse_adjacent_surface_edge",
        "material": "inherit_adjacent_triangle",
        "uv": "edge_midpoint",
    }, "cap construction contract changed")

    cut_planes = geometry.get("limb_cut_planes", {})
    _require(set(cut_planes) == {"arms", "legs", "leg_length_scale"},
             "limb-cut contract field set changed")
    arms = cut_planes["arms"]
    _require(set(arms) == {
        "method", "measure", "upper_to_forearm", "forearm_to_hand",
        "quad_triangulation", "source_triangle_owner_overrides",
    }, "arm partition contract field set changed")
    _require(arms["method"] == "exact_symmetric_absolute_source_x_double_clip"
             and arms["measure"] == "absolute_source_x",
             "arm double-clip method changed")
    _require(arms["quad_triangulation"] == {
        "primary": "maximize_minimum_nearest_local_integer_cross_squared",
        "secondary": "maximize_total_nearest_local_integer_cross_squared",
        "stable_tie_break": "original_fan_diagonal",
    }, "arm clipped-quad triangulation rule changed")
    _require(all(math.isfinite(float(arms[name])) for name in
                 ("upper_to_forearm", "forearm_to_hand")) and
             0.0 < float(arms["upper_to_forearm"]) < float(arms["forearm_to_hand"]),
             "arm clipping planes must be finite and ordered")
    _require(arms["source_triangle_owner_overrides"] == {},
             "double-clipped arms must not use source-owner overrides")
    _require(cut_planes["legs"] == {
        "axis": "source_z", "upper_to_lower": 3.5, "lower_to_foot": 1.0,
    }, "leg cut-plane contract changed")
    _require(math.isfinite(float(cut_planes["leg_length_scale"])) and
             float(cut_planes["leg_length_scale"]) > 0.0,
             "leg length scale must be positive and finite")

    quantization = geometry.get("position_quantization", {})
    _require(set(quantization) == {
        "mode", "source_position_key_decimals", "reason", "overrides",
    }, "position quantization contract field set changed")
    _require(quantization["mode"] ==
             "nearest_s16_local_with_shared_position_overrides",
             "position quantization mode changed")
    _require(quantization["source_position_key_decimals"] == 6,
             "shared source position keys must remain six-decimal coordinates")
    overrides = quantization["overrides"]
    _require(isinstance(overrides, list) and len(overrides) == 17,
             "double-clipped arms require exactly seventeen audited lattice overrides")
    override_keys = set()
    for index, override in enumerate(overrides):
        _require(set(override) == {
            "joint", "source_position", "nearest_local", "selected_local",
        }, f"quantization override {index} field set changed")
        joint = override["joint"]
        _require(joint in expected["runtime_joints_with_geometry"],
                 f"quantization override {index} targets a joint without geometry")
        source_position = override["source_position"]
        nearest = override["nearest_local"]
        selected = override["selected_local"]
        _require(isinstance(source_position, list) and len(source_position) == 3 and
                 all(math.isfinite(float(value)) for value in source_position),
                 f"quantization override {index} has invalid source position")
        _require(all(isinstance(values, list) and len(values) == 3 and
                     all(isinstance(value, int) and -32768 <= value <= 32767
                         for value in values) for values in (nearest, selected)),
                 f"quantization override {index} has invalid s16 lattice coordinates")
        delta = [selected[axis] - nearest[axis] for axis in range(3)]
        _require(sum(abs(value) for value in delta) == 1,
                 f"quantization override {index} is not one adjacent-lattice step")
        key = (joint, tuple(round(float(value), 6) for value in source_position))
        _require(key not in override_keys, f"duplicate quantization override {key}")
        override_keys.add(key)
    _require({joint for joint, _position in override_keys} ==
             {3, 4, 5, 11, 12, 13},
             "lattice overrides must cover both complete articulated arm chains")

    source = geometry["source"]
    source_path = _repo_path(source["path"], "source mesh")
    _require(source_path.is_file(), f"missing contract source mesh: {source_path}")
    source_hash = _sha256(source_path.read_bytes())
    _require(source_hash == source.get("sha256"), "source SMD hash differs from contract")

    materials = geometry["materials"]
    _require([item.get("id") for item in materials] == list(range(len(materials))),
             "material IDs must be contiguous and ordered")
    source_dir = source_path.parent
    material_hashes = {}
    for material in materials:
        material_id = material["id"]
        label = f"material {material_id}"
        texture_path = source_dir / material["texture"]
        _require(texture_path.is_file(), f"missing {label} source texture")
        texture_data = texture_path.read_bytes()
        digest = _sha256(texture_data)
        _require(SHA256_RE.fullmatch(str(material.get("sha256", ""))) is not None,
                 f"{label} contract hash is not lowercase SHA-256")
        _require(digest == material["sha256"], f"{label} PNG hash differs from contract")
        _require(list(_png_size(texture_data, label)) == material["size"],
                 f"{label} PNG dimensions differ from contract")

        fmt = material["n64_format"]
        _require(fmt in {"CI4", "CI8"}, f"{label} has unsupported N64 format {fmt}")
        bits = int(fmt[2:])
        metadata_path = RUNTIME_TEXTURES / f"Texture_{material_id}.json"
        ci_path = RUNTIME_TEXTURES / f"Texture_{material_id}.ci"
        palette_path = RUNTIME_TEXTURES / f"Texture_{material_id}.palette.rgba16"
        rgba_path = RUNTIME_TEXTURES / f"Texture_{material_id}.rgba16"
        for generated in (metadata_path, ci_path, palette_path, rgba_path):
            _require(generated.is_file(), f"missing generated texture asset {generated}")
        metadata = json.loads(metadata_path.read_text(encoding="ascii"))
        _require(metadata == {"bits": bits, "colors": material["palette_colors"]},
                 f"{label} generated texture metadata differs from contract")
        width, height = material["size"]
        _require(len(ci_path.read_bytes()) == width * height * bits // 8,
                 f"{label} generated CI payload has wrong size")
        _require(len(palette_path.read_bytes()) == material["palette_colors"] * 2,
                 f"{label} generated palette has wrong size")
        _require(len(rgba_path.read_bytes()) == width * height * 2,
                 f"{label} generated RGBA16 payload has wrong size")
        material_hashes[material_id] = digest

    donor = donor_resource()
    donor_contract = contract["provenance"]["runtime_donor"]
    _require(donor_contract.get("resource_id") == runtime["character_resource_id"],
             "donor provenance resource ID differs from runtime ABI")
    _require(len(donor) == donor_contract.get("bytes"), "pinned donor byte size changed")
    _require(_sha256(donor) == donor_contract.get("sha256"), "pinned donor hash changed")
    _require(max(high, low) + descriptor_bytes <= len(donor),
             "descriptor table escapes pinned donor resource")

    for candidate in contract["provenance"].get("model_candidates", []):
        for field in ("character_sha256", "blend_sha256"):
            if field in candidate:
                _require(SHA256_RE.fullmatch(str(candidate[field])) is not None,
                         f"invalid provenance hash {candidate.get('label')}.{field}")

    outputs = contract["outputs"]
    _require(set(outputs) == {
        "character", "blender", "geometry_sha256", "ownership_sha256",
        "bind_local_sha256",
    }, "contract output field set changed")
    missing_frozen_fields = []
    output_files = {}
    for label in ("character", "blender"):
        item = outputs[label]
        _require(set(item) == {"path", "bytes", "sha256"},
                 f"{label} output field set changed")
        path = _repo_path(item["path"], f"{label} output")
        _require(path.is_file(), f"missing generated {label} output: {path}")
        payload = path.read_bytes()
        output_files[label] = {
            "path": path.relative_to(ROOT).as_posix(),
            "bytes": len(payload),
            "sha256": _sha256(payload),
        }
        if item["bytes"] is None or item["sha256"] is None:
            missing_frozen_fields.append(label)
        else:
            _require(isinstance(item["bytes"], int) and item["bytes"] == len(payload),
                     f"{label} output size differs from contract")
            _require(SHA256_RE.fullmatch(str(item["sha256"])) is not None,
                     f"{label} output hash is not lowercase SHA-256")
            _require(item["sha256"] == _sha256(payload),
                     f"{label} output hash differs from contract")
    for label in ("geometry_sha256", "ownership_sha256", "bind_local_sha256"):
        value = outputs[label]
        if value is None:
            missing_frozen_fields.append(label)
        else:
            _require(SHA256_RE.fullmatch(str(value)) is not None,
                     f"{label} is not lowercase SHA-256")
    if contract["status"] == "frozen":
        _require(not missing_frozen_fields,
                 f"frozen contract has unpinned outputs: {missing_frozen_fields}")
    phase_gates = audit_phase_gates(
        contract, missing_frozen_fields,
        evidence_refresh_path=evidence_refresh_path,
    )

    return {
        "contract_sha256": canonical_sha256(contract),
        "contract_definition_sha256": contract_definition_sha256(contract),
        "source_sha256": source_hash,
        "material_sha256": material_hashes,
        "donor_bytes": len(donor),
        "donor_sha256": _sha256(donor),
        "output_files": output_files,
        "unpinned_candidate_outputs": missing_frozen_fields,
        "phase_gates": phase_gates,
    }


def _surface_edges(triangles: list[Triangle]):
    edges = defaultdict(list)
    for triangle_index, triangle in enumerate(triangles):
        positions = tuple(_position(corner) for corner in triangle.corners)
        for start, end in ((0, 1), (1, 2), (2, 0)):
            edges[_edge(positions[start], positions[end])].append({
                "triangle_index": triangle_index,
                "triangle": triangle,
                "owner": triangle.owner,
                "material": triangle.material,
                "start_index": start,
                "end_index": end,
                "start": positions[start],
                "end": positions[end],
            })
    return edges


def _assert_one_cycle(edges, pair, expected_count):
    adjacency = defaultdict(set)
    for start, end in edges:
        adjacency[start].add(end)
        adjacency[end].add(start)
    _require(len(edges) == expected_count,
             f"boundary {pair} has {len(edges)} edges, expected {expected_count}")
    _require(len(adjacency) == expected_count,
             f"boundary {pair} does not have one vertex per cycle edge")
    bad_degrees = {vertex: len(neighbors) for vertex, neighbors in adjacency.items()
                   if len(neighbors) != 2}
    _require(not bad_degrees, f"boundary {pair} is not degree-2: {bad_degrees}")
    pending = [next(iter(adjacency))]
    visited = set()
    while pending:
        vertex = pending.pop()
        if vertex in visited:
            continue
        visited.add(vertex)
        pending.extend(adjacency[vertex] - visited)
    _require(len(visited) == len(adjacency), f"boundary {pair} has multiple components")


@lru_cache(maxsize=1)
def partition_audit() -> dict:
    """Audit triangle lineage, ownership, materials, loops, and cap closure."""
    triangles, stats = load_partition(SMD)
    geometry = CONTRACT["geometry"]
    expected = geometry["expected_counts"]
    surfaces = [triangle for triangle in triangles if not triangle.cap]
    caps = [triangle for triangle in triangles if triangle.cap]
    _require(len(surfaces) == expected["partitioned_surface_triangles"],
             "partitioned surface triangle count differs from contract")
    _require(len(caps) == expected["cap_triangles"], "cap triangle count differs from contract")
    _require(len(triangles) == expected["runtime_triangles"],
             "runtime triangle count differs from contract")
    _require(len(triangles) * 3 == expected["runtime_vertices"],
             "runtime Vtx count differs from contract")
    _require(stats["source_triangles"] == len(surfaces), "partition stats surface count is stale")
    _require(stats["cap_triangles"] == len(caps), "partition stats cap count is stale")
    _require(stats["total_triangles"] == len(triangles), "partition stats total is stale")

    geometry_joints = set(expected["runtime_joints_with_geometry"])
    _require(set(stats["populated_joints"]) == geometry_joints,
             "partition populated-joint set differs from contract")
    source_lineage = Counter()
    owner_counts = Counter()
    surface_owner_counts = Counter()
    cap_owner_counts = Counter()
    material_owners = defaultdict(set)
    minimum_cross_squared = math.inf
    for triangle_index, triangle in enumerate(triangles):
        _require(len(triangle.corners) == 3, f"triangle {triangle_index} is not triangular")
        _require(triangle.owner in geometry_joints,
                 f"triangle {triangle_index} has uncontracted owner {triangle.owner}")
        _require(all(int(corner[0]) == triangle.owner for corner in triangle.corners),
                 f"triangle {triangle_index} is not rigidly owned by one joint")
        _require(all(len(corner) == 9 for corner in triangle.corners),
                 f"triangle {triangle_index} corner record shape changed")
        _require(all(math.isfinite(float(value)) for corner in triangle.corners
                     for value in corner[1:]), f"triangle {triangle_index} contains non-finite data")
        positions = [corner[1:4] for corner in triangle.corners]
        ab = tuple(positions[1][axis] - positions[0][axis] for axis in range(3))
        ac = tuple(positions[2][axis] - positions[0][axis] for axis in range(3))
        cross = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        cross_squared = sum(value * value for value in cross)
        minimum_cross_squared = min(minimum_cross_squared, cross_squared)
        _require(cross_squared > 1e-18, f"triangle {triangle_index} has zero area")
        if triangle.cap:
            _require(triangle.source_index is None,
                     f"cap triangle {triangle_index} claims source lineage")
            cap_owner_counts[triangle.owner] += 1
        else:
            _require(isinstance(triangle.source_index, int),
                     f"surface triangle {triangle_index} lost source lineage")
            source_lineage[triangle.source_index] += 1
            surface_owner_counts[triangle.owner] += 1
        owner_counts[triangle.owner] += 1
        material_owners[triangle.material].add(triangle.owner)

    expected_lineage = set(range(expected["input_triangles"]))
    _require(set(source_lineage) == expected_lineage,
             "source lineage does not cover every input triangle exactly as a set")
    _require(stats["source_lineage"] == list(range(expected["input_triangles"])),
             "reported source lineage is incomplete or reordered")
    for field, actual in (
        ("surface_triangles_by_joint", surface_owner_counts),
        ("cap_triangles_by_joint", cap_owner_counts),
        ("runtime_triangles_by_joint", owner_counts),
    ):
        declared_counts = {int(joint): count
                           for joint, count in expected[field].items()}
        actual_counts = {joint: actual[joint] for joint in sorted(geometry_joints)}
        _require(actual_counts == declared_counts,
                 f"{field} differs from contract")

    material_contracts = geometry["materials"]
    material_ids = {material["id"] for material in material_contracts}
    _require(set(material_owners) == material_ids, "partition material ID set differs from contract")
    for material in material_contracts:
        actual = sorted(material_owners[material["id"]])
        _require(actual == material["runtime_joints"],
                 f"material {material['id']} owner set differs from contract: {actual}")

    surface_edge_map = _surface_edges(surfaces)
    cross_owner_edges = defaultdict(dict)
    for edge, incidence in surface_edge_map.items():
        owners = tuple(sorted({item["owner"] for item in incidence}))
        if len(owners) == 2:
            _require(len(incidence) == 2 and Counter(item["owner"] for item in incidence) ==
                     Counter({owners[0]: 1, owners[1]: 1}),
                     f"cross-owner edge {edge} has invalid surface incidence")
            cross_owner_edges[owners][edge] = incidence
        else:
            _require(len(owners) == 1, f"edge {edge} touches more than two owners")

    declared = {
        tuple(loop["joints"]): loop for loop in geometry["boundary_loops"]
    }
    _require(set(cross_owner_edges) == set(declared),
             "surface has undeclared or missing cross-owner boundaries")

    cap_assignment = {}
    closed_articulation_edges = 0
    for pair, loop in declared.items():
        edge_records = cross_owner_edges[pair]
        _assert_one_cycle(set(edge_records), pair, loop["edge_count"])
        vertices = sorted({vertex for edge in edge_records for vertex in edge})
        centroid = tuple(sum(vertex[axis] for vertex in vertices) / len(vertices)
                         for axis in range(3))
        _require(max(abs(centroid[axis] - loop["centroid_source"][axis])
                     for axis in range(3)) <= 1e-6,
                 f"boundary {pair} centroid differs from contract")
        rounded_center = tuple(round(value, 6) for value in loop["centroid_source"])

        for owner in pair:
            owner_caps = []
            for cap_index, cap in enumerate(caps):
                if cap.owner == owner and _position(cap.corners[2]) == rounded_center:
                    owner_caps.append((cap_index, cap))
                    cap_assignment.setdefault(cap_index, []).append(pair)
            _require(len(owner_caps) == loop["edge_count"],
                     f"boundary {pair} owner {owner} has wrong cap fan size")
            rim_counts = Counter()
            radial_counts = Counter()
            for _cap_index, cap in owner_caps:
                start, end, center = (_position(corner) for corner in cap.corners)
                rim = _edge(start, end)
                _require(rim in edge_records,
                         f"boundary {pair} owner {owner} cap uses a non-boundary rim")
                matching_surface = next(
                    item for item in edge_records[rim] if item["owner"] == owner
                )
                _require((start, end) ==
                         (matching_surface["end"], matching_surface["start"]),
                         f"boundary {pair} owner {owner} cap winding is not reversed")
                _require(cap.material == matching_surface["material"],
                         f"boundary {pair} owner {owner} cap did not inherit material")
                rim_counts[rim] += 1
                radial_counts[_edge(center, start)] += 1
                radial_counts[_edge(center, end)] += 1
            _require(set(rim_counts) == set(edge_records) and set(rim_counts.values()) == {1},
                     f"boundary {pair} owner {owner} cap rim incidence is not one")
            _require(set(radial_counts.values()) == {2},
                     f"boundary {pair} owner {owner} cap radial incidence is not two")
            for rim, incidence in edge_records.items():
                surface_owner_count = sum(item["owner"] == owner for item in incidence)
                _require(surface_owner_count + rim_counts[rim] == 2,
                         f"boundary {pair} owner {owner} rim is not closed at incidence two")
                closed_articulation_edges += 1

    _require(len(cap_assignment) == len(caps), "one or more caps are not assigned to a declared loop")
    _require(all(len(pairs) == 1 for pairs in cap_assignment.values()),
             "one or more caps ambiguously match multiple boundary loops")

    semantics = semantic_hashes(triangles)
    outputs = CONTRACT["outputs"]
    for field, actual in semantics.items():
        expected_hash = outputs.get(field)
        if expected_hash is not None:
            _require(actual == expected_hash, f"{field} differs from frozen contract")

    return {
        "triangles": triangles,
        "stats": stats,
        "surface_triangles": len(surfaces),
        "cap_triangles": len(caps),
        "runtime_triangles": len(triangles),
        "runtime_vertices": len(triangles) * 3,
        "owner_triangles": dict(sorted(owner_counts.items())),
        "surface_owner_triangles": {
            joint: surface_owner_counts[joint] for joint in sorted(geometry_joints)},
        "cap_owner_triangles": {
            joint: cap_owner_counts[joint] for joint in sorted(geometry_joints)},
        "source_lineage_multiplicity": dict(sorted(source_lineage.items())),
        "minimum_cross_squared": minimum_cross_squared,
        "boundary_count": len(declared),
        "closed_articulation_owner_edges": closed_articulation_edges,
        **semantics,
    }


def semantic_hashes(triangles: list[Triangle] | None = None) -> dict:
    """Return the canonical semantic hashes used by the frozen output block."""
    if triangles is None:
        triangles, _stats = load_partition(SMD)
    geometry_payload = [{
        "material": triangle.material,
        "cap": triangle.cap,
        "source_index": triangle.source_index,
        "corners": [list(corner[1:]) for corner in triangle.corners],
    } for triangle in triangles]
    ownership_payload = [{
        "owner": triangle.owner,
        "corner_owners": [int(corner[0]) for corner in triangle.corners],
    } for triangle in triangles]
    bind_payload = [list(values) for values in BIND_LOCAL]
    return {
        "geometry_sha256": canonical_sha256(geometry_payload),
        "ownership_sha256": canonical_sha256(ownership_payload),
        "bind_local_sha256": canonical_sha256(bind_payload),
    }


def walk_relocations(data: bytes | bytearray) -> tuple[int, ...]:
    """Walk and validate the complete 16-bit relocation linked list."""
    _require(len(data) < RELOCATION_SENTINEL,
             f"resource 0x{len(data):X} cannot be represented by relocation pointers")
    result = []
    seen = set()
    cursor = RELOCATION_HEAD
    while cursor != RELOCATION_SENTINEL:
        _require(cursor not in seen, f"relocation chain cycles at 0x{cursor:X}")
        _require(cursor % 4 == 0 and cursor + 4 <= len(data),
                 f"relocation field escapes resource at 0x{cursor:X}")
        seen.add(cursor)
        result.append(cursor)
        target = _pointer_target(data, cursor)
        _require(target != 0 and target % 4 == 0 and target < len(data),
                 f"relocation target escapes resource at field 0x{cursor:X}")
        cursor = int.from_bytes(data[cursor:cursor + 2], "big") * 4
    _require(result, "relocation chain is empty")
    _require(int.from_bytes(data[result[-1]:result[-1] + 2], "big") == 0xFFFF,
             "relocation chain does not terminate with the 0x3FFFC sentinel")
    return tuple(result)


def _descriptor_parents(words: list[int]) -> tuple[int | None, ...]:
    parents = []
    for joint, word in enumerate(words):
        depth = word & 0xFFF
        if depth == 0:
            parent = None
        else:
            candidates = [prior for prior in range(joint - 1, -1, -1)
                          if (words[prior] & 0xFFF) == depth - 1]
            _require(bool(candidates), f"descriptor joint {joint} has orphan depth {depth}")
            parent = candidates[0]
        parents.append(parent)
    return tuple(parents)


def audit_descriptors(data: bytes, relocations: set[int] | None = None) -> dict:
    descriptor = CONTRACT["runtime_abi"]["descriptor"]
    expected_words = descriptor["kind_depth_words"]
    expected_bind_bytes = tuple(struct.pack(">9f", *values) for values in BIND_LOCAL)
    results = {}
    for label, head in (("high", DESCRIPTOR_OFFSET), ("low", LOW_DESCRIPTOR_OFFSET)):
        _require(head + JOINT_COUNT * DESCRIPTOR_STRIDE <= len(data),
                 f"{label} descriptor table escapes resource")
        words = [_u32(data, head + joint * DESCRIPTOR_STRIDE)
                 for joint in range(JOINT_COUNT)]
        _require(words == expected_words, f"{label} kind/depth words differ from contract")
        _require(_descriptor_parents(words) == PARENTS,
                 f"{label} descriptor parents differ from contract")
        wrappers = []
        displays = []
        for joint in range(JOINT_COUNT):
            offset = head + joint * DESCRIPTOR_STRIDE
            actual_bind = data[offset + 8:offset + DESCRIPTOR_STRIDE]
            _require(actual_bind == expected_bind_bytes[joint],
                     f"{label} descriptor joint {joint} bind differs from contract")
            values = struct.unpack(">9f", actual_bind)
            _require(all(math.isfinite(value) for value in values),
                     f"{label} descriptor joint {joint} bind is non-finite")
            wrapper_field = offset + 4
            wrapper = _pointer_target(data, wrapper_field)
            wrappers.append(wrapper)
            if wrapper:
                _require(wrapper % 8 == 0 and wrapper + 8 <= len(data),
                         f"{label} joint {joint} wrapper escapes resource")
                if relocations is not None:
                    _require(wrapper_field in relocations,
                             f"{label} joint {joint} wrapper pointer is not relocated")
                    _require(wrapper + 4 in relocations,
                             f"{label} joint {joint} display pointer is not relocated")
                display = _pointer_target(data, wrapper + 4)
                _require(display % 8 == 0 and display + 8 <= len(data),
                         f"{label} joint {joint} display escapes resource")
                displays.append(display)
            else:
                _require(joint in {0, 31},
                         f"{label} joint {joint} unexpectedly has no display wrapper")
                displays.append(0)
        results[label] = {"words": words, "wrappers": wrappers, "displays": displays}

    _require(results["high"]["words"] == results["low"]["words"],
             "high/low kind/depth tables differ")
    geometry_joints = CONTRACT["geometry"]["expected_counts"]["runtime_joints_with_geometry"]
    for joint in geometry_joints:
        high_display = results["high"]["displays"][joint]
        low_display = results["low"]["displays"][joint]
        _require(high_display == low_display != 0,
                 f"geometry joint {joint} high/low descriptors do not share one display")

    world = _world_bind_matrices()
    for joint, expected_pivot in enumerate(
            item["pivot_runtime_world"] for item in CONTRACT["runtime_abi"]["joints"]):
        actual = tuple(world[joint][axis][3] for axis in range(3))
        _require(max(abs(actual[axis] - expected_pivot[axis]) for axis in range(3)) <= 1e-5,
                 f"joint {joint} world pivot differs from contract bind")
    return results


def _runtime_material_blobs():
    result = {}
    for material in MATERIALS:
        material_id = material["id"]
        result[material_id] = (
            (RUNTIME_TEXTURES / f"Texture_{material_id}.ci").read_bytes(),
            (RUNTIME_TEXTURES / f"Texture_{material_id}.palette.rgba16").read_bytes(),
        )
    return result


def _material_at_pointers(data: bytes, texture: int | None, palette: int | None,
                          blobs: dict[int, tuple[bytes, bytes]]) -> int:
    _require(texture is not None and palette is not None,
             "Vtx load occurred before both texture and palette were selected")
    matches = []
    for material, (indexes, colors) in blobs.items():
        if (data[texture:texture + len(indexes)] == indexes and
                data[palette:palette + len(colors)] == colors):
            matches.append(material)
    _require(len(matches) == 1,
             f"texture/palette pointers do not identify one material: {matches}")
    return matches[0]


def _parse_generated_display(data: bytes, start: int, relocations: set[int],
                              blobs: dict[int, tuple[bytes, bytes]]) -> dict:
    """Decode one generated display and return its exact Vtx load blocks."""
    cursor = start
    texture = None
    palette = None
    active_count = None
    active_references = []
    blocks = []
    stream = []
    command_count = 0

    def finish_vtx_block():
        nonlocal active_count, active_references
        if active_count is None:
            return
        _require(active_count % 3 == 0, "generated Vtx block is not triangle-aligned")
        _require(active_references == list(range(active_count)),
                 "generated triangle commands do not consume Vtx records once in order")
        active_count = None
        active_references = []

    while True:
        _require(cursor % 8 == 0 and cursor + 8 <= len(data),
                 f"display command escapes resource at 0x{cursor:X}")
        command = data[cursor:cursor + 8]
        opcode = command[0]
        _require(opcode in KNOWN_GENERATED_OPCODES,
                 f"unexpected generated display opcode 0x{opcode:02X} at 0x{cursor:X}")
        command_count += 1
        stream.append({
            "offset": cursor,
            "bytes": command,
            "word0": _u32(command, 0),
            "pointer_target": (
                _pointer_target(data, cursor + 4)
                if opcode in {0x01, 0xFD} else None
            ),
        })
        _require(command_count <= len(data) // 8, "generated display never terminates")
        if opcode == 0xDF:
            _require(command == b"\xDF\x00\x00\x00\x00\x00\x00\x00",
                     "generated display has malformed end command")
            finish_vtx_block()
            cursor += 8
            break
        if opcode == 0xFD:
            _require(cursor + 4 in relocations,
                     f"texture pointer at 0x{cursor + 4:X} is not relocated")
            target = _pointer_target(data, cursor + 4)
            _require(target < len(data), "texture command target escapes resource")
            word0 = _u32(data, cursor)
            if word0 == 0xFD100000:
                palette = target
            elif word0 == 0xFD500000:
                texture = target
            else:
                raise ModelABIAuditError(
                    f"unexpected generated texture command 0x{word0:08X}")
        elif opcode == 0x01:
            finish_vtx_block()
            _require(cursor + 4 in relocations,
                     f"Vtx pointer at 0x{cursor + 4:X} is not relocated")
            word0 = _u32(data, cursor)
            count = (word0 >> 12) & 0xFF
            _require(0 < count <= 30 and
                     (word0 & 0xFFFFFF) == ((count << 12) | (count << 1)),
                     f"malformed generated Vtx command at 0x{cursor:X}")
            target = _pointer_target(data, cursor + 4)
            _require(target % 8 == 0 and target + count * 16 <= len(data),
                     f"Vtx block at 0x{target:X} escapes resource")
            material = _material_at_pointers(data, texture, palette, blobs)
            records = data[target:target + count * 16]
            blocks.append({
                "command": cursor,
                "target": target,
                "count": count,
                "material": material,
                "records": records,
            })
            active_count = count
            active_references = []
        elif opcode in {0x05, 0x06}:
            _require(active_count is not None, "triangle command occurred before a Vtx load")
            groups = [command[1:4]]
            if opcode == 0x06:
                _require(command[4] == 0, "two-triangle command separator changed")
                groups.append(command[5:8])
            else:
                _require(command[4:] == bytes(4), "single-triangle command tail changed")
            for group in groups:
                _require(all(value % 2 == 0 for value in group),
                         "triangle index is not in doubled-byte format")
                indices = [value // 2 for value in group]
                _require(all(index < active_count for index in indices),
                         "triangle index escapes active Vtx block")
                active_references.extend(indices)
        cursor += 8
    return {
        "start": start,
        "end": cursor,
        "commands": command_count,
        "blocks": blocks,
        "stream": stream,
    }


def _material_state_tokens(material: int) -> list[dict]:
    """Derive one exact N64 texture-state sequence from the ABI contract."""
    material_contract = MATERIALS[material]
    bits = int(material_contract["n64_format"].removeprefix("CI"))
    colors = material_contract["palette_colors"]
    return [
        {"exact": bytes.fromhex("E8000000 00000000")},
        {"exact": bytes.fromhex("F5000100 05000000")},
        {"exact": bytes.fromhex("F5500000 07014050")},
        {"exact": struct.pack(
            ">II", 0xF5400400 if bits == 4 else 0xF5480800, 0x00094250)},
        {"pointer": "palette", "material": material, "word0": 0xFD100000},
        {"exact": bytes.fromhex("E6000000 00000000")},
        {"exact": struct.pack(">II", 0xF0000000,
                              0x05000000 | ((colors - 1) << 14))},
        {"exact": bytes.fromhex("E7000000 00000000")},
        {"exact": bytes.fromhex("D7000002 FFFFFFFF")},
        {"exact": bytes.fromhex("F2000000 0007C07C")},
        {"pointer": "texture", "material": material, "word0": 0xFD500000},
        {"exact": bytes.fromhex("E6000000 00000000")},
        {"exact": struct.pack(
            ">II", 0xF3000000, 0x070FF400 if bits == 4 else 0x071FF200)},
        {"exact": bytes.fromhex("E7000000 00000000")},
    ]


def _triangle_tokens(triangle_count: int) -> list[dict]:
    tokens = []
    for triangle in range(0, triangle_count, 2):
        first = tuple(value * 2 for value in range(
            triangle * 3, triangle * 3 + 3))
        if triangle + 1 < triangle_count:
            second = tuple(value * 2 for value in range(
                (triangle + 1) * 3, (triangle + 2) * 3))
            payload = bytes((0x06, *first, 0, *second))
        else:
            payload = bytes((0x05, *first, 0, 0, 0, 0))
        tokens.append({"exact": payload})
    return tokens


def _expected_display_stream(blocks: list[dict]) -> list[dict]:
    """Build the complete allowed command grammar independently of the builder."""
    tokens = [{"exact": command} for command in DISPLAY_PROLOGUE]
    active_material = None
    for block_index, block in enumerate(blocks):
        material = block["material"]
        if material != active_material:
            tokens.extend(_material_state_tokens(material))
            active_material = material
        count = block["count"]
        tokens.append({
            "pointer": "vertices",
            "block": block_index,
            "word0": 0x01000000 | (count << 12) | (count << 1),
        })
        tokens.extend(_triangle_tokens(count // 3))
    tokens.extend({"exact": command} for command in DISPLAY_EPILOGUE)
    return tokens


def _audit_display_stream(data: bytes, decoded: dict, expected_blocks: list[dict],
                          blobs: dict[int, tuple[bytes, bytes]], joint: int) -> None:
    """Require every generated display word, except relocated addresses, exactly."""
    actual = decoded["stream"]
    expected = _expected_display_stream(expected_blocks)
    _require(len(actual) == len(expected),
             f"joint {joint} display command count differs from the exact grammar")
    for command_index, (observed, wanted) in enumerate(zip(actual, expected)):
        label = f"joint {joint} command {command_index} at 0x{observed['offset']:X}"
        exact = wanted.get("exact")
        if exact is not None:
            _require(observed["bytes"] == exact,
                     f"{label} differs: {observed['bytes'].hex()} != {exact.hex()}")
            continue

        _require(observed["word0"] == wanted["word0"],
                 f"{label} pointer command word0 differs")
        target = observed["pointer_target"]
        _require(isinstance(target, int), f"{label} has no decoded pointer target")
        kind = wanted["pointer"]
        if kind == "vertices":
            block = expected_blocks[wanted["block"]]
            _require(
                decoded["blocks"][wanted["block"]]["target"] == target
                and decoded["blocks"][wanted["block"]]["records"] == block["records"],
                f"{label} does not target the expected Vtx block",
            )
            continue
        texture, palette = blobs[wanted["material"]]
        payload = palette if kind == "palette" else texture
        _require(target + len(payload) <= len(data)
                 and data[target:target + len(payload)] == payload,
                 f"{label} does not target material {wanted['material']} {kind} data")


def _expected_vtx_blocks(triangles: list[Triangle]):
    owned = defaultdict(lambda: defaultdict(list))
    for triangle in triangles:
        owned[triangle.owner][triangle.material].append(triangle)
    binds = _world_bind_matrices()
    result = {}
    for joint in sorted(owned):
        inverse = inverse_affine(binds[joint])
        blocks = []
        for material in range(len(MATERIALS)):
            material_triangles = owned[joint][material]
            for first in range(0, len(material_triangles), 10):
                group = material_triangles[first:first + 10]
                records = bytearray()
                for triangle in group:
                    for corner in triangle.corners:
                        packed, error = converted(corner, inverse, binds[joint])
                        _require(error <= 1.0,
                                 f"joint {joint} Vtx round-trip error exceeds one unit")
                        records.extend(packed)
                blocks.append({
                    "material": material,
                    "count": len(group) * 3,
                    "records": bytes(records),
                    "triangles": tuple(group),
                })
        result[joint] = blocks
    return result


def _integer_cross_squared(points) -> int:
    ab = tuple(points[1][axis] - points[0][axis] for axis in range(3))
    ac = tuple(points[2][axis] - points[0][axis] for axis in range(3))
    cross = (
        ab[1] * ac[2] - ab[2] * ac[1],
        ab[2] * ac[0] - ab[0] * ac[2],
        ab[0] * ac[1] - ab[1] * ac[0],
    )
    return sum(value * value for value in cross)


def _nearest_local_xyz(corner, inverse):
    _owner, x, y, z = corner[:4]
    source = source_to_runtime((x, y, z))
    local = transform(inverse, source)
    return tuple(max(-32768, min(32767, round(value))) for value in local)


def _audit_quantization_policy(triangles: list[Triangle], quantized_by_triangle: dict) -> dict:
    """Prove shared-position behavior and necessity/minimality of overrides."""
    geometry_joints = CONTRACT["geometry"]["expected_counts"]["runtime_joints_with_geometry"]
    binds = _world_bind_matrices()
    inverses = {joint: inverse_affine(binds[joint]) for joint in geometry_joints}
    selected_by_key = defaultdict(set)
    nearest_by_key = defaultdict(set)
    representative = {}
    for triangle in triangles:
        actual_positions = quantized_by_triangle[id(triangle)]
        for corner_index, corner in enumerate(triangle.corners):
            key = (triangle.owner, position_key(corner))
            selected_by_key[key].add(actual_positions[corner_index])
            nearest_by_key[key].add(_nearest_local_xyz(corner, inverses[triangle.owner]))
            representative.setdefault(key, corner)
            _require(quantized_xyz(corner, inverses[triangle.owner]) ==
                     actual_positions[corner_index],
                     f"binary Vtx does not use shared quantizer for {key}")

    _require(all(len(values) == 1 for values in selected_by_key.values()),
             "one owner/source position emitted multiple local lattice points")
    _require(all(len(values) == 1 for values in nearest_by_key.values()),
             "one shared source key has inconsistent independent nearest points")
    actual_changes = {
        key: (next(iter(nearest_by_key[key])), next(iter(values)))
        for key, values in selected_by_key.items()
        if next(iter(nearest_by_key[key])) != next(iter(values))
    }

    policy = CONTRACT["geometry"]["position_quantization"]
    declared = {
        (override["joint"], tuple(round(float(value),
                                  policy["source_position_key_decimals"])
                                  for value in override["source_position"])):
        (tuple(override["nearest_local"]), tuple(override["selected_local"]))
        for override in policy["overrides"]
    }
    _require(actual_changes == declared,
             f"actual quantization overrides differ from contract: {actual_changes}")

    for key, (nearest, selected) in declared.items():
        _require(key in representative, f"quantization override {key} is unused")
        owner, source_position = key
        inverse = inverses[owner]
        runtime_source = source_to_runtime(source_position)
        continuous_local = transform(inverse, runtime_source)
        independently_nearest = tuple(
            max(-32768, min(32767, round(value))) for value in continuous_local
        )
        _require(independently_nearest == nearest,
                 f"quantization override {key} pins a stale nearest point")
        adjacent = []
        for axis in range(3):
            for amount in (-1, 1):
                point = list(nearest)
                point[axis] += amount
                adjacent.append(tuple(point))
        errors = {
            point: sum((point[axis] - continuous_local[axis]) ** 2 for axis in range(3))
            for point in adjacent
        }
        minimum_error = min(errors.values())
        _require(abs(errors[selected] - minimum_error) <= 1e-12,
                 f"quantization override {key} is not the minimum-error adjacent point")

    def degenerate_count(position_lookup) -> int:
        count = 0
        for triangle in triangles:
            points = tuple(position_lookup(triangle, corner_index, corner)
                           for corner_index, corner in enumerate(triangle.corners))
            if len(set(points)) != 3 or _integer_cross_squared(points) == 0:
                count += 1
        return count

    baseline_degenerate = degenerate_count(
        lambda triangle, _corner_index, corner:
        _nearest_local_xyz(corner, inverses[triangle.owner])
    )
    _require(baseline_degenerate > 0,
             "quantization overrides no longer have a documented degeneracy to fix")
    selected_degenerate = degenerate_count(
        lambda triangle, corner_index, _corner:
        quantized_by_triangle[id(triangle)][corner_index]
    )
    _require(selected_degenerate == 0,
             "contract-selected quantization still emits degenerate triangles")
    reverted_degenerate = {}
    reverted_failure_modes = {}
    for key, (nearest, _selected) in declared.items():
        reverted_by_triangle = {
            id(triangle): tuple(
                nearest if (triangle.owner, position_key(corner)) == key
                else quantized_by_triangle[id(triangle)][corner_index]
                for corner_index, corner in enumerate(triangle.corners)
            )
            for triangle in triangles
        }
        reverted = degenerate_count(
            lambda triangle, corner_index, _corner:
            reverted_by_triangle[id(triangle)][corner_index]
        )
        topology_failure = False
        try:
            _audit_quantized_owner_closure(triangles, reverted_by_triangle)
        except ModelABIAuditError:
            topology_failure = True
        _require(reverted > 0 or topology_failure,
                 f"quantization override {key} is no longer necessary")
        reverted_degenerate[str(key)] = reverted
        reverted_failure_modes[str(key)] = {
            "degenerate_triangles": reverted,
            "quantized_loop_topology": topology_failure,
        }
    return {
        "shared_position_count": len(selected_by_key),
        "override_count": len(declared),
        "nearest_degenerate_triangles": baseline_degenerate,
        "selected_degenerate_triangles": selected_degenerate,
        "reverted_override_degenerate_triangles": reverted_degenerate,
        "reverted_override_failure_modes": reverted_failure_modes,
    }


def _audit_quantized_owner_closure(triangles: list[Triangle],
                                   quantized_by_triangle: dict) -> dict:
    """Re-prove every articulation fan after local s16 quantization."""
    surfaces = [triangle for triangle in triangles if not triangle.cap]
    caps = [triangle for triangle in triangles if triangle.cap]
    source_edges = _surface_edges(surfaces)
    cross_edges = defaultdict(dict)
    for source_edge, incidence in source_edges.items():
        owners = tuple(sorted({item["owner"] for item in incidence}))
        if len(owners) == 2:
            cross_edges[owners][source_edge] = incidence
    binds = _world_bind_matrices()
    maximum_seam_error = 0.0
    quantized_rim_count = 0
    for loop in CONTRACT["geometry"]["boundary_loops"]:
        pair = tuple(loop["joints"])
        pair_edges = cross_edges[pair]
        rounded_center = tuple(round(float(value), 6)
                               for value in loop["centroid_source"])
        world_by_source = defaultdict(dict)
        for owner in pair:
            quantized_surface = {}
            directed_surface = {}
            for source_edge, incidence in pair_edges.items():
                record = next(item for item in incidence if item["owner"] == owner)
                points = quantized_by_triangle[id(record["triangle"])]
                start = points[record["start_index"]]
                end = points[record["end_index"]]
                _require(start != end,
                         f"quantized boundary {pair} owner {owner} collapsed one rim edge")
                local_edge = _edge(start, end)
                _require(local_edge not in quantized_surface,
                         f"quantized boundary {pair} owner {owner} merged rim edges")
                quantized_surface[local_edge] = source_edge
                directed_surface[source_edge] = (start, end, local_edge)
                for source_vertex, local_vertex in (
                        (record["start"], start), (record["end"], end)):
                    world_by_source[source_vertex][owner] = transform(
                        binds[owner], local_vertex)
            _assert_one_cycle(set(quantized_surface),
                              ("quantized", *pair, owner), loop["edge_count"])

            owner_caps = [cap for cap in caps
                          if cap.owner == owner and
                          _position(cap.corners[2]) == rounded_center]
            _require(len(owner_caps) == loop["edge_count"],
                     f"quantized boundary {pair} owner {owner} cap count changed")
            rim_counts = Counter()
            radial_counts = Counter()
            for cap in owner_caps:
                local = quantized_by_triangle[id(cap)]
                rim = _edge(local[0], local[1])
                _require(rim in quantized_surface,
                         f"quantized boundary {pair} owner {owner} cap rim detached")
                source_edge = quantized_surface[rim]
                surface_start, surface_end, _surface_rim = directed_surface[source_edge]
                _require((local[0], local[1]) == (surface_end, surface_start),
                         f"quantized boundary {pair} owner {owner} winding changed")
                rim_counts[rim] += 1
                radial_counts[_edge(local[2], local[0])] += 1
                radial_counts[_edge(local[2], local[1])] += 1
            _require(set(rim_counts) == set(quantized_surface) and
                     set(rim_counts.values()) == {1},
                     f"quantized boundary {pair} owner {owner} rim incidence changed")
            _require(set(radial_counts.values()) == {2},
                     f"quantized boundary {pair} owner {owner} radial incidence changed")
            quantized_rim_count += len(rim_counts)

        for source_vertex, owners in world_by_source.items():
            _require(set(owners) == set(pair),
                     f"quantized seam {pair} vertex {source_vertex} lacks one owner")
            first, second = (owners[owner] for owner in pair)
            error = max(abs(first[axis] - second[axis]) for axis in range(3))
            maximum_seam_error = max(maximum_seam_error, error)
            _require(error <= 2.0,
                     f"quantized seam {pair} diverges by {error:.6f} runtime units")
    return {
        "quantized_owner_rim_edges": quantized_rim_count,
        "maximum_cross_owner_seam_error": maximum_seam_error,
    }


def audit_generated_displays(data: bytes, descriptors: dict,
                             relocations: set[int], triangles: list[Triangle]) -> dict:
    """Follow generated wrappers and compare every binary Vtx record exactly."""
    blobs = _runtime_material_blobs()
    expected = _expected_vtx_blocks(triangles)
    total_vertices = 0
    total_triangles = 0
    joint_summary = {}
    occupied_vtx_bytes = []
    quantized_by_triangle = {}
    minimum_quantized_cross_squared = math.inf
    for joint in CONTRACT["geometry"]["expected_counts"]["runtime_joints_with_geometry"]:
        high_display = descriptors["high"]["displays"][joint]
        low_display = descriptors["low"]["displays"][joint]
        _require(high_display == low_display, f"joint {joint} detail displays differ")
        joint_contract = CONTRACT["runtime_abi"]["joints"][joint]
        display = high_display
        if joint_contract.get("default_visibility") == "hidden":
            _require(data[display:display + 8] ==
                     b"\xDF\x00\x00\x00\x00\x00\x00\x00",
                     f"hidden joint {joint} does not point at an ended display")
            display += 8
        else:
            _require(data[display] != 0xDF,
                     f"visible geometry joint {joint} points at an ended display")
        decoded = _parse_generated_display(data, display, relocations, blobs)
        actual_blocks = decoded["blocks"]
        expected_blocks = expected[joint]
        _require(len(actual_blocks) == len(expected_blocks),
                 f"joint {joint} Vtx batch count differs from canonical partition")
        _audit_display_stream(data, decoded, expected_blocks, blobs, joint)
        for block_index, (actual, wanted) in enumerate(zip(actual_blocks, expected_blocks)):
            for field in ("material", "count", "records"):
                _require(actual[field] == wanted[field],
                         f"joint {joint} block {block_index} {field} differs from canonical mesh")
            for triangle_in_block, triangle in enumerate(wanted["triangles"]):
                record_start = triangle_in_block * 3 * 16
                positions = tuple(
                    struct.unpack_from(">hhh", actual["records"], record_start + corner * 16)
                    for corner in range(3)
                )
                lineage = (f"source {triangle.source_index}"
                           if triangle.source_index is not None else "cap")
                _require(len(set(positions)) == 3,
                         f"quantized {lineage} joint {joint} material {actual['material']} "
                         "has repeated local positions")
                cross_squared = _integer_cross_squared(positions)
                _require(cross_squared > 0,
                         f"quantized {lineage} joint {joint} material {actual['material']} "
                         "has zero area")
                minimum_quantized_cross_squared = min(
                    minimum_quantized_cross_squared, cross_squared)
                _require(id(triangle) not in quantized_by_triangle,
                         "one canonical triangle was emitted more than once")
                quantized_by_triangle[id(triangle)] = positions
            start = actual["target"]
            end = start + actual["count"] * 16
            occupied_vtx_bytes.append((start, end, joint, block_index))
            total_vertices += actual["count"]
            total_triangles += actual["count"] // 3
        joint_summary[joint] = {
            "display": display,
            "commands": decoded["commands"],
            "blocks": len(actual_blocks),
            "triangles": sum(block["count"] // 3 for block in actual_blocks),
        }

    ordered_ranges = sorted(occupied_vtx_bytes)
    for prior, current in zip(ordered_ranges, ordered_ranges[1:]):
        _require(prior[1] <= current[0],
                 f"generated Vtx regions overlap: {prior} and {current}")
    expected_counts = CONTRACT["geometry"]["expected_counts"]
    _require(total_vertices == expected_counts["runtime_vertices"],
             "binary display Vtx count differs from contract")
    _require(total_triangles == expected_counts["runtime_triangles"],
             "binary display triangle count differs from contract")
    _require(len(quantized_by_triangle) == len(triangles),
             "binary display omitted one or more canonical triangles")
    quantization = _audit_quantization_policy(triangles, quantized_by_triangle)
    closure = _audit_quantized_owner_closure(triangles, quantized_by_triangle)
    return {
        "runtime_vertices": total_vertices,
        "runtime_triangles": total_triangles,
        "minimum_quantized_cross_squared": minimum_quantized_cross_squared,
        "quantization": quantization,
        "quantized_closure": closure,
        "joints": joint_summary,
    }


@lru_cache(maxsize=1)
def generated_candidate() -> tuple[bytes, dict]:
    candidate, info = build()
    return bytes(candidate), info


def audit_candidate(
    *, second_build: bool = True, character_path: Path = CHARACTER,
) -> dict:
    """Validate deterministic generation, descriptors, displays, and pointers."""
    candidate, info = generated_candidate()
    character_path = character_path.resolve()
    _require(character_path.is_file(),
             f"missing generated character output: {character_path}")
    on_disk = character_path.read_bytes()
    _require(candidate == on_disk,
             f"audited character is not byte-identical to a fresh canonical build: "
             f"{character_path}")
    if second_build:
        repeated, repeated_info = build()
        _require(candidate == repeated, "two independent canonical builds differ byte-for-byte")
        _require(info["triangles"] == repeated_info["triangles"],
                 "two independent builds report different triangle ownership")

    relocations = walk_relocations(candidate)
    relocation_set = set(relocations)
    donor_fields = walk_relocations(donor_resource())
    _require(relocations[:len(donor_fields)] == donor_fields,
             "candidate relocation chain does not preserve the donor chain as a prefix")
    _require(info["relocations"] == len(relocations),
             "builder relocation count does not match decoded chain")
    descriptors = audit_descriptors(candidate, relocation_set)
    partition = partition_audit()
    displays = audit_generated_displays(
        candidate, descriptors, relocation_set, partition["triangles"]
    )
    expected_geometry_joints = CONTRACT["geometry"]["expected_counts"][
        "runtime_joints_with_geometry"
    ]
    _require(info["populated"] == expected_geometry_joints,
             "builder populated-joint summary differs from contract")
    _require(info["triangles"] == partition["owner_triangles"],
             "builder triangle ownership summary differs from audited partition")

    output = CONTRACT["outputs"]["character"]
    if output["bytes"] is not None:
        _require(output["bytes"] == len(candidate), "frozen character byte size changed")
    if output["sha256"] is not None:
        _require(output["sha256"] == _sha256(candidate), "frozen character hash changed")
    return {
        "bytes": len(candidate),
        "sha256": _sha256(candidate),
        "relocations": len(relocations),
        "donor_relocations": len(donor_fields),
        "descriptors": descriptors,
        "displays": displays,
        "deterministic_rebuilds": 2 if second_build else 1,
    }


def _validated_evidence_refresh_path(path: Path, contract: dict) -> Path:
    """Validate the one candidate static-report path allowed to self-refresh."""
    resolved = path.resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError as exc:
        raise ModelABIAuditError(
            f"refreshed evidence must stay inside the repository: {resolved}") from exc
    _require(resolved.suffix.lower() == ".json",
             "refreshed evidence must be a JSON report")
    _require(contract.get("status") == "candidate",
             "evidence refresh is only allowed before the ABI is frozen")
    references = []
    for phase in contract["phase_gates"]["phases"]:
        for gate in phase["gates"]:
            for item in gate["evidence"]:
                if item["kind"] not in STATIC_REPORT_KINDS:
                    continue
                if any(candidate.resolve() == resolved
                       for candidate in _evidence_paths(item["reference"])):
                    references.append((gate["id"], item["kind"]))
    _require(references,
             "refreshed evidence path is not cited by a static manifest gate")
    return resolved


def audit_all(
    *, second_build: bool = True, character_path: Path = CHARACTER,
    evidence_refresh_path: Path | None = None,
) -> dict:
    if evidence_refresh_path is not None:
        evidence_refresh_path = _validated_evidence_refresh_path(
            evidence_refresh_path, CONTRACT)
    assets = audit_contract_and_assets(
        evidence_refresh_path=evidence_refresh_path)
    partition = partition_audit()
    candidate = audit_candidate(
        second_build=second_build, character_path=character_path)
    return {
        "schema": GATE_EVIDENCE_SCHEMA,
        "passed": True,
        "evidence_kinds": sorted(STATIC_REPORT_KINDS),
        "covered_gates": list(STATIC_REPORT_GATES),
        "abi": CONTRACT["abi"],
        "status": CONTRACT["status"],
        "contract_definition_sha256": contract_definition_sha256(CONTRACT),
        "contract_file_sha256": _sha256(CONTRACT_PATH.read_bytes()),
        "contract": assets,
        "geometry": {key: value for key, value in partition.items()
                     if key not in {"triangles", "source_lineage_multiplicity"}},
        "character": {
            key: value for key, value in candidate.items()
            if key not in {"descriptors", "displays"}
        },
        "descriptor_tables": {
            "joint_count": JOINT_COUNT,
            "high_offset": DESCRIPTOR_OFFSET,
            "low_offset": LOW_DESCRIPTOR_OFFSET,
        },
        "display_mesh": {
            "runtime_triangles": candidate["displays"]["runtime_triangles"],
            "runtime_vertices": candidate["displays"]["runtime_vertices"],
            "joint_count": len(candidate["displays"]["joints"]),
            "minimum_quantized_cross_squared":
                candidate["displays"]["minimum_quantized_cross_squared"],
            "quantization": candidate["displays"]["quantization"],
            "quantized_closure": candidate["displays"]["quantized_closure"],
        },
    }


def _json_safe(value):
    """Convert tuple-keyed audit maps into deterministic JSON-compatible data."""
    if isinstance(value, dict):
        return {
            "/".join(str(item) for item in key) if isinstance(key, tuple) else str(key):
            _json_safe(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--single-build", action="store_true",
                        help="skip the second independent deterministic rebuild")
    parser.add_argument(
        "--character",
        type=Path,
        default=CHARACTER,
        help="character resource to decode and compare with a fresh contract build",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of a summary")
    parser.add_argument("--output-json", type=Path,
                        help="write the complete deterministic audit report to this path")
    parser.add_argument(
        "--refresh-evidence",
        action="store_true",
        help=(
            "regenerate the exact --output-json static report already cited by "
            "the candidate manifest, without trusting its previous contents"
        ),
    )
    args = parser.parse_args()
    _require(not args.refresh_evidence or args.output_json is not None,
             "--refresh-evidence requires --output-json")
    refresh_path = args.output_json if args.refresh_evidence else None
    report = audit_all(
        second_build=not args.single_build,
        character_path=args.character,
        evidence_refresh_path=refresh_path,
    )
    json_payload = json.dumps(_json_safe(report), indent=2, sort_keys=True) + "\n"
    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json_payload, encoding="utf-8")
        if args.refresh_evidence:
            _validate_static_report(args.output_json.resolve(), CONTRACT)
    if args.json:
        print(json_payload, end="")
    else:
        geometry = report["geometry"]
        character = report["character"]
        print(f"contract: {report['abi']} status={report['status']} ")
        print(f"geometry: {geometry['runtime_triangles']} triangles / "
              f"{geometry['runtime_vertices']} Vtx / {geometry['boundary_count']} closed loops")
        quantization = report["display_mesh"]["quantization"]
        print(f"quantization: {quantization['override_count']} shared overrides / "
              f"{quantization['selected_degenerate_triangles']} degenerate runtime triangles")
        print(f"character: {character['bytes']} bytes sha256={character['sha256']} "
              f"relocations={character['relocations']}")
        gates = report["contract"]["phase_gates"]
        counts = gates["status_counts"]
        print(f"phase gates: {counts['passed']} passed / {counts['pending']} pending / "
              f"{counts['failed']} failed; freeze_ready={gates['freeze_ready']}")
        unpinned = report["contract"]["unpinned_candidate_outputs"]
        if unpinned:
            print(f"candidate outputs not frozen yet: {', '.join(unpinned)}")
        print("GENGAR MODEL ABI V1 STATIC AUDIT PASSED")


if __name__ == "__main__":
    main()
