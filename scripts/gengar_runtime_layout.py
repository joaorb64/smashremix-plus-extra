#!/usr/bin/env python3
"""Single source of truth for Gengar's immutable Mewtwo runtime layout."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "extra_characters/Gengar"
CHARACTER = PACKAGE / "character.bin"
SMD = PACKAGE / "Gengar_Stadium2_Assets/gengar.smd"
RUNTIME_BLEND = PACKAGE / "Gengar_Stadium2_Assets/gengar_runtime.blend"
RUNTIME_TEXTURES = PACKAGE / "assets/runtime_textures"
ANIMATIONS = PACKAGE / "animations"

CHARACTER_FILE_ID = 0xB7C
DESCRIPTOR_OFFSET = 0x42D0
LOW_DESCRIPTOR_OFFSET = 0x88C8
JOINT_COUNT = 32
SCALE = 8.25
LEG_LENGTH_SCALE = 1.30
RIG_NAME = "GengarRuntimeRig"
MODEL_ROOT_TRANSFORM = (0, 0, 0, 0, 1520, 0, 4096, 4096, 4096)
# Deprecated CLI spelling retained for compatibility. These are packed native
# idle values, not runtime-space translation coordinates.
DEFAULT_BODY_TRANSLATION = (58, -372, 151)

PARENTS = (
    None, 0, 1, 2, 3, 4, 5, 2, 7, 8, 9, 2, 11, 12, 13, 1,
    15, 16, 17, 1, 19, 20, 21, 22, 23, 1, 25, 26, 27, 28, 29, 0,
)

JOINT_NAMES = {
    0: "model_root", 1: "body", 2: "chest",
    3: "arm_r_socket", 4: "arm_r", 5: "hand_r", 6: "hand_r_tip",
    7: "head", 8: "face_anchor", 9: "jaw", 10: "face_detail",
    11: "arm_l_socket", 12: "arm_l", 13: "hand_l", 14: "hand_l_tip",
    15: "tongue_base", 16: "tongue_mid", 17: "tongue_tip", 18: "tongue_end",
    19: "upper_leg_l", 20: "lower_leg_l", 21: "foot_l", 22: "toe_l",
    23: "toe_l_tip", 24: "foot_l_end", 25: "upper_leg_r", 26: "lower_leg_r",
    27: "foot_r", 28: "toe_r", 29: "toe_r_tip", 30: "foot_r_end",
    31: "item_heavy",
}

# Stadium source regions -> immutable Mewtwo runtime controls. Geometry is
# rigid per triangle. Complete lengthened legs stay on the proven hip controls;
# native descendants 20/21 and 26/27 remain structural because live testing
# showed their DObj transforms are not safe Gengar display controls.
SOURCE_TO_RUNTIME = {
    **{source: 1 for source in (1, 2, 3, 4, 20, 21, 36)},
    **{source: 3 for source in range(30, 36)},
    **{source: 11 for source in range(24, 30)},
    **{source: 15 for source in range(15, 20)},
    **{source: 19 for source in range(10, 15)},
    **{source: 25 for source in range(5, 10)},
}

EXPECTED_SOURCE_TRIANGLES = 680
EXPECTED_CUT_EDGES = {
    (1, 3): 8, (1, 11): 8,
    (1, 19): 14, (1, 25): 12,
    (3, 4): 10, (4, 5): 7,
    (11, 12): 10, (12, 13): 7,
    (19, 20): 14, (20, 21): 21,
    (25, 26): 14, (26, 27): 22,
}

# Runtime visual control -> Stadium bind pivot. Cut-loop centroids override
# the entries below for populated joints at each anatomical interface.
RUNTIME_PIVOT_SOURCE = {
    1: 1, 2: 1,
    3: 30, 4: 31, 5: 33, 6: 35,
    7: 20, 8: 21, 9: 21, 10: 36,
    11: 24, 12: 25, 13: 27, 14: 29,
    15: 15, 16: 16, 17: 17, 18: 18,
    19: 10, 20: 11, 21: 12, 22: 12, 23: 13, 24: 14,
    25: 5, 26: 6, 27: 7, 28: 7, 29: 8, 30: 9,
}

DISPLAY_PARTS = {
    "body": {"joint": 1, "default": "visible"},
    "upper_arm_r": {"joint": 3, "default": "visible"},
    "forearm_r": {"joint": 4, "default": "visible"},
    "hand_r": {"joint": 5, "default": "visible"},
    "upper_arm_l": {"joint": 11, "default": "visible"},
    "forearm_l": {"joint": 12, "default": "visible"},
    "hand_l": {"joint": 13, "default": "visible"},
    "tongue": {"joint": 15, "default": "hidden", "states": ("hidden", "visible")},
    "upper_leg_l": {"joint": 19, "default": "visible"},
    "lower_leg_l": {"joint": 20, "default": "visible"},
    "foot_l": {"joint": 21, "default": "visible"},
    "upper_leg_r": {"joint": 25, "default": "visible"},
    "lower_leg_r": {"joint": 26, "default": "visible"},
    "foot_r": {"joint": 27, "default": "visible"},
}

# Any Blender-exported action carries explicit neutral tracks for these child
# displays. Runtime testing showed that relying on an omitted FigaTree entry
# can leave an articulated child in an inherited donor orientation.
VISIBLE_CHILD_JOINTS = (4, 5, 12, 13, 20, 21, 26, 27)


def bone_name(joint: int) -> str:
    return f"j{joint:02d}_{JOINT_NAMES[joint]}"
