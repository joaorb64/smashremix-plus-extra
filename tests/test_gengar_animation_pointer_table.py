"""Regress the special-move crash caused by a truncated animation directory.

The model ABI has 32 bones, but it is not an animation-directory bound.
In the checked Smash 64 engine, 0x800C87F4 advances the animation pointer
array once per actual DObj until the tree is exhausted (0x800C8840 loads the
pointer, 0x800C8854 assigns it, 0x800C886C advances the array). Mewtwo's
0x10000000 action flag instantiates the additional grab/projectile part 0x20.

At reported EPC 0x800EC368, the branch delay-slot instruction at 0x800EC36C
reads an event halfword through DObj+0x70. The old 128-byte special directory
put its first event word, 0x57EE0000, in the slot read for that extra part.
These tests model relocation and actual DObj traversal independently of the
32-bone pose decoder; a correct-looking 32-bone animation is insufficient.
"""

from __future__ import annotations

import re
import struct
import unittest
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODEL_BONES = 32
GRAB_PART_INDEX = 0x20
WITH_GRAB_PART = GRAB_PART_INDEX + 1
ROOT_INITIAL_EVENT_WORD = 0x57EE0000
SPECIAL_ANIMATIONS = {
    "NSPG_BEGIN", "NSPG_CHARGE", "NSPG_SHOOT", "NSPA_BEGIN", "NSPA_CHARGE", "NSPA_SHOOT",
    "DSPG", "DSPA", "USPG_BEGIN", "USPG_END", "USPA_BEGIN", "USPA_END",
}


class AnimationPointerTableError(ValueError):
    pass


def engine_animation_event_pointers(data: bytes, actual_dobj_count: int) -> list[int | None]:
    """Relocate the resource and read one event pointer per actual runtime part.

    A null pointer is a valid unanimated DObj. A non-null directory entry must
    have been visited by resource relocation, not merely resemble an offset
    when masked by a pose decoder. Return resource-relative targets so the
    test does not depend on an allocator address.
    """
    relocated = {}
    word_index = 0
    while word_index != 0xFFFF:
        offset = word_index * 4
        if word_index in relocated:
            raise AnimationPointerTableError("resource relocation chain cycles")
        if offset + 4 > len(data):
            raise AnimationPointerTableError("relocation chain leaves the resource")
        word = struct.unpack_from(">I", data, offset)[0]
        target = (word & 0xFFFF) * 4
        if target >= len(data):
            raise AnimationPointerTableError("relocation target leaves the resource")
        relocated[word_index] = target
        word_index = word >> 16
    result = []
    for part in range(actual_dobj_count):
        offset = part * 4
        if offset + 4 > len(data):
            raise AnimationPointerTableError(f"runtime part {part} reads beyond the resource")
        raw = struct.unpack_from(">I", data, offset)[0]
        if raw == 0:
            result.append(None)
            continue
        if part not in relocated:
            raise AnimationPointerTableError(
                f"runtime part {part} consumes unrelocated pointer 0x{raw:08X}")
        result.append(relocated[part])
    # The pointer array is indexed by the live DObj traversal, independently
    # of which slots happen to contain zero in one particular event stream.
    first_event = min(relocated.values())
    if first_event < actual_dobj_count * 4:
        raise AnimationPointerTableError(
            f"event stream at {first_event} overlaps {actual_dobj_count}-part directory")
    return result


def root_only_animation(directory_slots: int, dynamic_track: bool = False) -> bytes:
    """Small engine-format fixture; no Blender or Gengar decoder is involved."""
    data = bytearray(directory_slots * 4)
    root_offset = len(data)
    # 0x57EE is opcode10 plus nine-component positional flags. The first
    # packed root component is zero, producing the observed faulting word.
    root = struct.pack(">H9hH", 0x57EE, 0, 0, 0, 0, 1520, 0, 4096, 4096, 4096, 0)
    root += bytes((-len(root)) % 4)
    data += root
    next_part = GRAB_PART_INDEX if dynamic_track else 0xFFFF
    struct.pack_into(">I", data, 0, (next_part << 16) | (root_offset // 4))
    if dynamic_track:
        if directory_slots <= GRAB_PART_INDEX:
            raise ValueError("fixture dynamic part requires its own directory slot")
        track_offset = len(data)
        struct.pack_into(">I", data, GRAB_PART_INDEX * 4, (0xFFFF << 16) | (track_offset // 4))
        data += struct.pack(">H3hH", 0x500E, 0, 0, 0, 0)
        data += bytes((-len(data)) % 4)
    return bytes(data)


class GengarAnimationPointerTableTests(unittest.TestCase):
    def test_export_serializer_reserves_auxiliary_null_slot_with_only_root_authored(self):
        from scripts.gengar_figatree_runtime import serialize_tracks

        sample = root_only_animation(WITH_GRAB_PART)[WITH_GRAB_PART * 4:]
        encoded = serialize_tracks({0: sample})
        pointers = engine_animation_event_pointers(encoded, WITH_GRAB_PART)
        self.assertEqual(pointers[0], 132)
        self.assertIsNone(pointers[GRAB_PART_INDEX])
        self.assertEqual(encoded[pointers[0]:], sample)

    def test_export_serializer_relocates_sparse_visible_tracks_after_full_directory(self):
        from scripts.gengar_figatree_runtime import serialize_tracks

        root = root_only_animation(WITH_GRAB_PART)[WITH_GRAB_PART * 4:]
        limb = struct.pack(">H3hH", 0x500E, 0, 0, 10, 0) + bytes(2)
        encoded = serialize_tracks({11: limb, 0: root, 3: limb})
        pointers = engine_animation_event_pointers(encoded, WITH_GRAB_PART)
        self.assertEqual([i for i,p in enumerate(pointers) if p is not None], [0,3,11])
        self.assertEqual(encoded[pointers[3]:pointers[11]], limb)
        self.assertEqual(encoded[pointers[11]:], limb)
        self.assertIsNone(pointers[GRAB_PART_INDEX])

    def test_export_serializer_rejects_authoring_the_reserved_auxiliary_as_a_model_bone(self):
        from scripts.gengar_figatree_runtime import serialize_tracks

        root = root_only_animation(WITH_GRAB_PART)[WITH_GRAB_PART * 4:]
        with self.assertRaises((ValueError, RuntimeError)):
            serialize_tracks({0:root, GRAB_PART_INDEX:root})

    def test_export_serializer_requires_the_relocation_chain_head(self):
        from scripts.gengar_figatree_runtime import serialize_tracks

        root = root_only_animation(WITH_GRAB_PART)[WITH_GRAB_PART * 4:]
        with self.assertRaisesRegex(ValueError,"root track"):
            serialize_tracks({3:root})

    def test_export_serializer_preserves_separately_supplied_native_auxiliary_track(self):
        from scripts.gengar_figatree_runtime import serialize_tracks

        root = root_only_animation(WITH_GRAB_PART)[WITH_GRAB_PART * 4:]
        native_aux = struct.pack(">H3hHHH3hH", 0x500E, 0, 0, 0,
                                 0x180F, 24, 10, 20, 30, 0, 0)
        native_aux += bytes((-len(native_aux)) % 4)
        encoded = serialize_tracks({0:root}, auxiliary_track=native_aux)
        pointers = engine_animation_event_pointers(encoded, WITH_GRAB_PART)
        self.assertEqual(pointers[0], 132)
        self.assertIsNotNone(pointers[GRAB_PART_INDEX])
        self.assertEqual(encoded[pointers[GRAB_PART_INDEX]:], native_aux)
        self.assertEqual(struct.unpack_from(">I", encoded, 0)[0] >> 16, GRAB_PART_INDEX)
        self.assertEqual(struct.unpack_from(">I", encoded, GRAB_PART_INDEX*4)[0] >> 16, 0xFFFF)

    def test_32_bone_pose_can_pass_while_extra_runtime_part_reads_faulting_command(self):
        broken = root_only_animation(MODEL_BONES)
        self.assertEqual(engine_animation_event_pointers(broken, MODEL_BONES)[0], 128)
        self.assertEqual(struct.unpack_from(">I", broken, GRAB_PART_INDEX * 4)[0],
                         ROOT_INITIAL_EVENT_WORD)
        with self.assertRaisesRegex(AnimationPointerTableError,
                                    r"runtime part 32 consumes unrelocated pointer 0x57EE0000"):
            engine_animation_event_pointers(broken, WITH_GRAB_PART)

    def test_reserved_null_slot_covers_dynamic_part_without_adding_a_model_bone(self):
        repaired = root_only_animation(WITH_GRAB_PART)
        pointers = engine_animation_event_pointers(repaired, WITH_GRAB_PART)
        self.assertEqual(len(pointers), 33)
        self.assertEqual(pointers[0], 132)
        self.assertIsNone(pointers[GRAB_PART_INDEX])
        self.assertEqual(engine_animation_event_pointers(repaired, MODEL_BONES)[0], 132)

    def test_dynamic_part_may_have_its_own_relocated_event_stream(self):
        pointers = engine_animation_event_pointers(
            root_only_animation(WITH_GRAB_PART, dynamic_track=True), WITH_GRAB_PART)
        self.assertEqual(pointers[0], 132)
        self.assertGreater(pointers[GRAB_PART_INDEX], pointers[0])

    def test_zero_first_event_word_does_not_disguise_an_overlapping_directory(self):
        broken = bytearray(root_only_animation(MODEL_BONES))
        struct.pack_into(">I", broken, MODEL_BONES * 4, 0)
        with self.assertRaisesRegex(AnimationPointerTableError, "overlaps 33-part directory"):
            engine_animation_event_pointers(bytes(broken), WITH_GRAB_PART)

    def test_installed_neutral_and_down_specials_cover_their_instantiated_grab_part(self):
        main = (ROOT / "extra_characters/Gengar/main.asm").read_text(encoding="utf-8")
        rows = re.findall(
            r"Character\.edit_action_parameters\(GENGAR,\s*0x([0-9A-Fa-f]+),\s*"
            r"File\.GENGAR_ANIM_([A-Z0-9_]+),\s*[^,\r\n]+,\s*(0x[0-9A-Fa-f]+)\)", main)
        expected = {"NSPG_BEGIN", "NSPG_CHARGE", "NSPG_SHOOT",
                    "NSPA_BEGIN", "NSPA_CHARGE", "NSPA_SHOOT", "DSPG", "DSPA"}
        selected = {name: (int(state, 16), int(flags, 16))
                    for state, name, flags in rows if name in expected}
        self.assertEqual(set(selected), expected)
        for name, (state, flags) in selected.items():
            with self.subTest(animation=name, action=f"0x{state:X}"):
                self.assertTrue(flags & 0x10000000,
                                "Do not remove the required projectile part to hide a bad directory")
                data = (ROOT / "extra_characters/Gengar/animations" / f"{name}.bin").read_bytes()
                pointers = engine_animation_event_pointers(data, WITH_GRAB_PART)
                self.assertEqual(len(pointers), WITH_GRAB_PART)
                self.assertGreaterEqual(pointers[0], WITH_GRAB_PART * 4)

    def test_installed_neutral_and_down_specials_preserve_native_attachment_bytes(self):
        directory = ROOT / "extra_characters/Gengar/animations"
        attachments = directory.parent / "assets/special_attachments"
        manifest = json.loads((attachments / "manifest.json").read_text(encoding="utf-8"))
        expected = {"NSPG_BEGIN":(18,False), "NSPG_CHARGE":(8,True), "NSPG_SHOOT":(24,False),
                    "NSPA_BEGIN":(18,False), "NSPA_CHARGE":(8,True), "NSPA_SHOOT":(24,False),
                    "DSPG":(40,False), "DSPA":(40,False)}
        self.assertEqual(set(manifest["actions"]), {f"GENGAR_{stem}_ABI_V1" for stem in expected})
        for stem, (duration, loop) in expected.items():
            with self.subTest(animation=stem):
                entry = manifest["actions"][f"GENGAR_{stem}_ABI_V1"]
                native = (attachments / entry["file"]).read_bytes()
                self.assertEqual(hashlib.sha256(native).hexdigest(), entry["sha256"])
                self.assertEqual((entry["duration"], entry["loop"]), (duration,loop))
                self.assertRegex(entry["source_sha256"], r"^[0-9a-f]{64}$")
                data = (directory / f"{stem}.bin").read_bytes()
                pointers = engine_animation_event_pointers(data, WITH_GRAB_PART)
                self.assertIsNotNone(pointers[GRAB_PART_INDEX],
                                     "Native projectile placement must not be replaced with a null track")
                self.assertEqual(data[pointers[GRAB_PART_INDEX]:], native)

    def test_special_action_flags_release_cached_limb_root_matrices(self):
        """Bit zero lets newly authored shoulder motion replace cached roots."""
        main = (ROOT / "extra_characters/Gengar/main.asm").read_text(encoding="utf-8")
        rows = re.findall(
            r"Character\.(?:edit_action_parameters|add_new_action_params)\(GENGAR,[^\r\n]*?"
            r"File\.GENGAR_ANIM_([A-Z0-9_]+),[^\r\n]*,\s*(0x[0-9A-Fa-f]+|[0-9]+)\)", main)
        flags = {name:int(value,0) for name,value in rows if name in SPECIAL_ANIMATIONS}
        self.assertEqual(set(flags),SPECIAL_ANIMATIONS)
        for name,value in flags.items():
            with self.subTest(animation=name):
                self.assertTrue(value & 1,"Authored special motion must release animation-locked root matrices")
                self.assertEqual(value,1 if name.startswith("USP") else 0x10000001)

    def test_specials_reset_released_roots_and_unkeyed_visible_descendants(self):
        """No prior donor pose may remain after the lock-release action flag."""
        from scripts.export_gengar_animations import ANIMATION_LOCK_JOINTS
        from scripts.gengar_figatree_runtime import decode_tracks
        from scripts.gengar_runtime_layout import BIND_LOCAL, VISIBLE_CHILD_JOINTS
        from scripts.gengar_transform_contract import pack_rotation

        required = set(ANIMATION_LOCK_JOINTS + VISIBLE_CHILD_JOINTS)
        book = json.loads((ROOT / "extra_characters/Gengar/ghost-pose-book.json").read_text())
        for name in sorted(SPECIAL_ANIMATIONS):
            with self.subTest(animation=name):
                data = (ROOT / "extra_characters/Gengar/animations" / f"{name}.bin").read_bytes()
                entry = book["clips"][name]
                tracks = decode_tracks(data, entry["flags"])
                self.assertEqual(set(tracks), set(range(MODEL_BONES)),
                                 "Every released joint must receive an explicit authored, bind-reset or retained helper track")
                authored = set(entry["authored_joints"])
                retained = set(entry["preserved_helper_joints"])
                neutral = (required | set(entry["reset_joints"])) - authored - retained
                for joint in sorted(neutral):
                    wanted = tuple(pack_rotation(value) for value in BIND_LOCAL[joint][3:6])
                    self.assertEqual(set(tracks[joint]),{wanted},
                                     f"{name} joint {joint} must have constant rotation-only bind samples")
                # Declaring a native helper is not permission to erase it.
                from scripts.build_gengar_ghost_animations import split_source, SOURCES
                before = split_source((SOURCES / f"{name}.bin").read_bytes(), entry["source_flags"])
                after = split_source(data, entry["flags"])
                for joint in retained:
                    self.assertEqual(after[joint+4],before[joint+4],f"{name} helper{joint} changed")

    def test_animation_appender_bank_contains_only_files(self):
        """Native attachment metadata lives outside the flat appender bank."""
        directory = ROOT / "extra_characters/Gengar/animations"
        self.assertEqual([p.name for p in directory.iterdir() if not p.is_file()],[])


if __name__ == "__main__":
    unittest.main()
