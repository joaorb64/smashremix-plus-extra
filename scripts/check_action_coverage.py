import os
import re
import argparse
from collections import defaultdict

# The bundled smashremix submodule, resolved relative to this file rather
# than a hardcoded "smashremix/src", since a caller may pull this script in
# from a different working directory (e.g. a content repo that has this
# repo as a submodule under some other name than "smashremix").
BUNDLED_SMASHREMIX_SRC = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "smashremix", "src")

unused_actions = [
    0x4, 0x6, 0xE, 0xC6, 0xC8
]

# Animation 0 (unlike -1, which keeps the parent's) writes a null animation:
# the character does not have the move, e.g. no angled tilts.
DISABLED_ANIMATION = "0"

# Values passed as the animation argument that are not a real animation asset
# (-1 = keep the parent's, 0 = no move). Two actions both left at one of these don't tell us
# anything about whether their *animations* are interchangeable, so they must
# be excluded when building the reuse map below or they'd cluster every
# unrelated action in the game together.
SENTINEL_ANIMATIONS = {"-1", "0"}


def strip_comment(line):
    """Drop a trailing "// ..." comment. Character files commonly keep
    commented-out example/placeholder Character.edit_action_parameters
    calls (often referencing an animation constant that was never actually
    created) as scaffolding for actions the author hasn't gotten to yet -
    without this, every regex scan below would treat that placeholder text
    as a real, active declaration."""
    return line.split("//", 1)[0]

optional_actions = [
    "LandingAirN",
    "LandingAirF",
    "LandingAirB",
    "LandingAirU",
    "LandingAirD",
    "FSmashHigh",
    "FSmashMidHigh",
    "FSmashLow",
    "FSmashMidLow",
    "FTiltLow",
    "FTiltMidLow",
    "FTiltHigh",
    "FTiltMidHigh",
    "Thrown3",
    "ThrownFoxB",
    "ThrownFoxFStart",
]

# Entry actions (facing right, facing left) are character-specific, so their
# ids follow config.yaml's base_character (decomp nFT<Char>StatusAppearR/L,
# Start variants for Captain and Ness).
ENTRY_ACTIONS = {
    "MARIO": (0xDD, 0xDE),
    "FOX": (0xDF, 0xE0),
    "DONKEY": (0xDC, 0xDD),
    "SAMUS": (0xDC, 0xDD),
    "LUIGI": (0xDD, 0xDE),
    "LINK": (0xE0, 0xE1),
    "YOSHI": (0xDC, 0xDD),
    "CAPTAIN": (0xE0, 0xE1),
    "KIRBY": (0xFA, 0xFB),
    "PIKACHU": (0xDC, 0xDD),
    "JIGGLYPUFF": (0xE4, 0xE5),
    "NESS": (0xDD, 0xDE),
}

# Menu ("demo") actions, index = FTDemoStatus - 0x10000 (decomp ftdef.h).
# 0x6-0x8 and 0xB-0xC only play in the opening movie (vanilla cast), so they
# are not reported.
MENU_ACTIONS = {
    0x0: "Idle",
    0x1: "Win1",
    0x2: "Win2",
    0x3: "Win3",
    0x4: "Win4 (CSS select)",
    0x5: "Lose (results clap)",
    0x9: "FigureDropped (1P continue/game over doll fall)",
    0xA: "FigureStand (1P continue doll stand up)",
    0xD: "IntroL (1P stage card, player pose)",
    0xE: "IntroR (1P stage card, CPU pose)",
}

# Two missing actions that other characters point at the same animation this
# many times are reported as one group: one new animation covers them all.
GROUP_MIN_SHARED = 5


def parse_actions_file(actions_file):
    actions = {}
    scope_pattern = re.compile(r"scope\s+(\w+)")
    action_pattern = re.compile(r"constant\s+(\w+)\((0x[0-9A-Fa-f]+)\)")
    current_scope = None

    with open(actions_file, 'r') as file:
        for line in file:
            scope_match = scope_pattern.search(line)
            if scope_match:
                current_scope = scope_match.group(1)
            elif current_scope == "Action":
                action_match = action_pattern.search(line)
                if action_match:
                    action_name, action_value = action_match.groups()
                    actions[action_name] = int(action_value, 16)

    for action_name, action_value in list(actions.items()):
        if action_value in unused_actions:
            del actions[action_name]

    return actions


def get_shared_animation_reuse_map(actions, min_shared=2):
    """Find pairs of actions that are frequently pointed at the exact same
    animation asset across characters. Each character's own file can only
    ever contribute a literal string match for its own animation names, so a
    count > 1 here means multiple, independent characters made the same
    choice to reuse one animation for both actions - a real signal that the
    two actions are usually interchangeable animation-wise.

    Returns {action: [(other_action, count), ...]} sorted by count desc.
    """
    value_to_name = {v: k for k, v in actions.items()}
    pattern = re.compile(
        r"\s*Character\.edit_action_parameters\(\s*[^,]+,\s*([A-Za-z0-9_.]+),\s*([^,]+),"
    )
    animation_to_actions = defaultdict(set)

    for src_dir in ["src", BUNDLED_SMASHREMIX_SRC]:
        if not os.path.isdir(src_dir):
            continue
        for root, _, files in os.walk(src_dir):
            for file in files:
                if not file.endswith(".asm"):
                    continue
                # Sandbag has no real animations of its own - it points
                # almost every action (Sleep, Stun, Dash, Run, ...) at the
                # same idle pose, which would otherwise look like a strong
                # cross-character signal that those actions are interchangeable.
                if file.lower() == "sandbag.asm" or file.endswith("_extra.asm"):
                    continue

                with open(os.path.join(root, file), encoding="utf-8") as f:
                    for line in f:
                        match = pattern.search(strip_comment(line))
                        if match:
                            raw_action, animation = map(
                                str.strip, match.groups())

                            if animation in SENTINEL_ANIMATIONS:
                                continue

                            if raw_action.startswith("Action."):
                                action_name = raw_action
                            else:
                                try:
                                    if raw_action.startswith("0x"):
                                        val = int(raw_action, 16)
                                    else:
                                        val = int(raw_action)
                                    resolved = value_to_name.get(val)
                                    action_name = f"Action.{resolved}" if resolved else f"Action.UNKNOWN_0x{val:X}"
                                except Exception:
                                    action_name = "Action.UNKNOWN"

                            # character-specific ids (entries, specials) mean
                            # something else in every character
                            if not action_name.startswith("Action.UNKNOWN"):
                                animation_to_actions[animation].add(action_name)

    co_usage_count = defaultdict(lambda: defaultdict(int))
    for actions_set in animation_to_actions.values():
        filtered = [a for a in actions_set if a.startswith("Action.")]
        for a in filtered:
            for b in filtered:
                if a != b:
                    co_usage_count[a][b] += 1

    action_shared_map = {}
    for action, related in co_usage_count.items():
        shared = [(other, count) for other, count in related.items()
                  if count >= min_shared]
        if shared:
            shared.sort(key=lambda pair: (-pair[1], pair[0]))
            action_shared_map[action] = shared

    return action_shared_map


def parse_character_file(character_file, actions):
    handled_actions = set()
    action_to_anim = {}
    character_vars = []
    # The animation argument counts as "handled" whether it's a real asset
    # (File.X), -1 (a character can legitimately configure an action's
    # moveset/hitbox data without giving it its own animation) or 0 (the move
    # is deliberately removed).
    pattern = re.compile(
        r"\s*Character\.edit_action_parameters\(\s*([^,]+),\s*([A-Za-z0-9_.]+),\s*(File\.[A-Z0-9_]+|0x0+|0|-1)\b"
    )
    menu_pattern = re.compile(
        r"\s*Character\.edit_menu_action_parameters\(\s*([^,]+),\s*([0-9A-Fa-fx]+),\s*([A-Za-z0-9_.]+|-1)"
    )
    value_to_name = {v: k for k, v in actions.items()}
    entries = entry_actions(character_file)
    value_to_name.update({v: k for k, v in entries.items()})
    local_ids = local_action_ids(character_file)
    menu = {}

    with open(character_file, 'r') as file:
        for line in file:
            menu_match = menu_pattern.search(strip_comment(line))
            if menu_match:
                try:
                    menu[int(menu_match.group(2), 0)] = menu_match.group(3)
                except ValueError:
                    pass
                continue
            match = pattern.search(strip_comment(line))
            if match:
                raw_character, raw_action, anim_full = match.groups()
                character_var = raw_character.strip()
                if anim_full.startswith("0x"):
                    anim_full = DISABLED_ANIMATION
                if character_var not in character_vars:
                    character_vars.append(character_var)

                if raw_action.startswith("Action."):
                    action_key = raw_action[7:]
                    if action_key not in actions and action_key in local_ids:
                        val = local_ids[action_key]
                        action_key = value_to_name.get(val, f"UNKNOWN_0x{val:X}")
                else:
                    try:
                        if raw_action.startswith("0x"):
                            val = int(raw_action, 16)
                        else:
                            val = int(raw_action)
                        action_key = value_to_name.get(
                            val, f"UNKNOWN_0x{val:X}")
                    except Exception:
                        action_key = "UNKNOWN"

                if action_key != "UNKNOWN":
                    handled_actions.add(action_key)
                    # a later -1 keeps the animation an earlier line set
                    if anim_full != "-1" or f"Action.{action_key}" not in action_to_anim:
                        action_to_anim[f"Action.{action_key}"] = anim_full

    return handled_actions, action_to_anim, character_vars, menu


def split_args(text):
    return [a.strip() for a in text.split(",")]


def parse_action_remaps(character_file):
    """{action name: animation} for the actions a character swaps for a new one
    through action_replace_map (e.g. CrouchIdle -> Snake.Action.CROUCH). The
    animation is None when the new action keeps the original's animation.

    A main.asm is read together with the .asm files next to it, which may
    declare the new actions."""
    files = [character_file]
    folder = os.path.dirname(os.path.abspath(character_file))
    if os.path.basename(character_file) == "main.asm":
        files = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".asm"))
    text = ""
    for path in files:
        with open(path, encoding="utf-8") as f:
            text += "".join(strip_comment(line).rstrip("\n") + "\n" for line in f)

    params = {}  # (character, params name) -> animation
    for match in re.finditer(r"Character\.add_new_action_params\(([^)\n]+)\)", text):
        args = split_args(match.group(1))
        if len(args) >= 4:
            params[(args[0], args[1])] = args[3]
    new_actions = {}  # (character, new action name) -> animation
    for match in re.finditer(r"Character\.add_new_action\(([^)\n]+)\)", text):
        args = split_args(match.group(1))
        if len(args) >= 4:
            anim = params.get((args[0], args[3].split(".")[-1]))
            new_actions[(args[0], args[1])] = None if anim == "-1" else anim

    remaps = {}
    for block in re.finditer(r"scope\s+action_replace_map\w*\s*:?\s*\{([^}]*\bdh\b[^}]*)\}", text):
        for original, character, new in re.findall(
                r"dh\s+Action\.(\w+)\s*;?\s*dh\s+(?:(\w+)\.)?Action\.(\w+)", block.group(1)):
            for key, anim in new_actions.items():
                if key[1] == new and (not character or key[0] == character.upper()):
                    remaps[original] = anim
                    break
    return remaps


def get_all_used_actions_in_src(actions):
    value_to_name = {v: k for k, v in actions.items()}
    pattern = re.compile(
        r"\s*Character\.edit_action_parameters\(\s*\w+,\s*([A-Za-z0-9_.]+),"
    )
    found = set()

    for src_dir in ["src", BUNDLED_SMASHREMIX_SRC]:
        if not os.path.isdir(src_dir):
            continue
        for root, _, files in os.walk(src_dir):
            for f in files:
                if not f.endswith(".asm"):
                    continue
                with open(os.path.join(root, f), encoding="utf-8") as fh:
                    for line in fh:
                        m = pattern.search(strip_comment(line))
                        if m:
                            raw = m.group(1)
                            if raw.startswith("Action."):
                                found.add(raw[7:])
                            else:
                                try:
                                    if raw.startswith("0x"):
                                        val = int(raw, 16)
                                    else:
                                        val = int(raw)
                                    name = value_to_name.get(val)
                                    if name:
                                        found.add(name)
                                except Exception:
                                    pass
    return found


def group_missing(missing, reuse_map, min_shared=GROUP_MIN_SHARED):
    """Connected groups of missing actions that other characters usually give
    one shared animation (e.g. CapturePulled + EggLayPulled, DamageElec1 + 2).
    Returns a list of sorted lists, only groups with 2+ actions."""
    parent = {a: a for a in missing}

    def find(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for a in missing:
        for other, count in reuse_map.get(f"Action.{a}", []):
            b = other[7:]
            if b in parent and count >= min_shared:
                parent[find(a)] = find(b)
    groups = defaultdict(list)
    for a in missing:
        groups[find(a)].append(a)
    return sorted(sorted(g) for g in groups.values() if len(g) > 1)


def entry_actions(character_file):
    """{"EntryR": id, "EntryL": id} from the config.yaml next to the character
    file, or {} when there is none."""
    config = os.path.join(os.path.dirname(os.path.abspath(character_file)), "config.yaml")
    if not os.path.isfile(config):
        return {}
    with open(config, encoding="utf-8") as f:
        match = re.search(r"^\s*base_character:\s*(\w+)", f.read(), re.M)
    ids = ENTRY_ACTIONS.get(match.group(1)) if match else None
    return dict(zip(("EntryR", "EntryL"), ids)) if ids else {}


def local_action_ids(character_file):
    """{name: id} of the character-specific actions a file names itself, e.g.
    constant Entry_R(0x0DD)."""
    with open(character_file, 'r') as file:
        text = "".join(strip_comment(line).rstrip("\n") + "\n" for line in file)
    return {name: int(value, 16)
            for name, value in re.findall(r"constant\s+(\w+)\((0x[0-9A-Fa-f]+)\)", text)
            if int(value, 16) >= 0xDC}


def menu_report(menu):
    """(missing, placeholders): reported menu actions with no entry, and the
    ones that just reuse the idle animation (a stand-in, not a real pose)."""
    idle = menu.get(0x0)
    missing = [i for i in MENU_ACTIONS if i not in menu]
    placeholders = [i for i in MENU_ACTIONS
                    if i != 0x0 and idle is not None and menu.get(i) == idle]
    return missing, placeholders


def analyze_coverage(actions_file, character_file, min_shared=2, max_suggestions=3,
                     compact=False, cache={}):
    if "actions" not in cache:
        actions = parse_actions_file(actions_file)
        cache["actions"] = actions
        cache["used"] = get_all_used_actions_in_src(actions)
        cache["reuse"] = get_shared_animation_reuse_map(actions, min_shared=min_shared)
    actions = cache["actions"]
    used_in_any_file = cache["used"]
    reuse_map = cache["reuse"]
    filtered_actions = {k: v for k,
                        v in actions.items() if k in used_in_any_file}

    handled_actions, action_to_anim, character_vars, menu = parse_character_file(
        character_file, actions)

    entries = entry_actions(character_file)
    filtered_actions.update(entries)
    action_ids = {**actions, **entries}

    # Action.Entry shares its parameter struct with Idle (as 0x6 does), so
    # covering Idle covers it.
    if "Idle" in handled_actions:
        filtered_actions.pop("Entry", None)

    # A remapped action plays the new action's animation, not its own entry.
    for action, anim in parse_action_remaps(character_file).items():
        if anim is not None:
            handled_actions.add(action)
            action_to_anim[f"Action.{action}"] = anim

    if len(character_vars) > 1:
        print(
            f"> WARNING: multiple character variables found in {character_file}: {character_vars}."
        )
        print(
            "> This file may be editing more than one character, which is likely incorrect."
        )

    character_var = character_vars[0] if character_vars else "character"

    # LandingAirX is only the fallback for an aerial whose LandingAir<direction>
    # entry has no animation (ftCommonAttackAirProcMap). With all five set it
    # never plays. -1 / no line count as not set: the parent's may be empty.
    if "LandingAirX" not in handled_actions and all(
            action_to_anim.get(f"Action.LandingAir{d}") not in (None, *SENTINEL_ANIMATIONS)
            for d in "NFBUD"):
        filtered_actions.pop("LandingAirX", None)

    required_missing = set()
    optional_missing = set()

    for action in filtered_actions:
        if action not in handled_actions:
            if action in optional_actions:
                optional_missing.add(action)
            else:
                required_missing.add(action)

    # Covered, but with no animation of its own: -1 keeps the base
    # character's animation, which plays on a different skeleton.
    inherited = sorted(a for a in handled_actions
                       if a in filtered_actions and action_to_anim.get(f"Action.{a}") == "-1")
    disabled = sorted(a for a in handled_actions
                      if a in filtered_actions and action_to_anim.get(f"Action.{a}") == DISABLED_ANIMATION)
    # Covered with the idle animation where other characters don't do that.
    idle_anim = action_to_anim.get("Action.Idle")
    idle_ok = {o for o, _ in reuse_map.get("Action.Idle", [])}
    idle_placeholders = sorted(
        a for a in handled_actions
        if a != "Idle" and a in filtered_actions and idle_anim not in (None, *SENTINEL_ANIMATIONS)
        and action_to_anim.get(f"Action.{a}") == idle_anim and f"Action.{a}" not in idle_ok)
    menu_missing, menu_placeholders = menu_report(menu)

    total_actions = len(filtered_actions)
    total_optional = len(
        [a for a in filtered_actions if a in optional_actions])
    total_required = total_actions - total_optional

    required_covered = total_required - len(required_missing)
    optional_covered = total_optional - len(optional_missing)
    overall_covered = required_covered + optional_covered

    def percent(n, d):
        return f"{n}/{d} ({round(n / d * 100, 2)}%)" if d > 0 else "0/0 (0%)"

    def find_suggestions(missing_action):
        """For a missing action, rank the character's own already-defined
        actions by how often other characters reuse the same animation for
        both, then return up to max_suggestions distinct animations."""
        missing_key = f"Action.{missing_action}"
        suggestions = []
        seen_anims = set()

        for source_action, count in reuse_map.get(missing_key, []):
            if source_action not in action_to_anim:
                continue
            anim = action_to_anim[source_action]
            if anim in seen_anims or anim in SENTINEL_ANIMATIONS:
                continue
            seen_anims.add(anim)
            suggestions.append((source_action, anim, count))
            if len(suggestions) >= max_suggestions:
                break

        return suggestions

    all_missing = required_missing | optional_missing
    suggestions_by_action = {
        missing: find_suggestions(missing) for missing in all_missing
    }
    suggestable_required = sum(
        1 for a in required_missing if suggestions_by_action[a])
    suggestable_optional = sum(
        1 for a in optional_missing if suggestions_by_action[a])

    if compact:
        name = os.path.basename(os.path.dirname(os.path.abspath(character_file)))
        if name in ("src", "") or not os.path.basename(character_file).startswith("main"):
            name = os.path.splitext(os.path.basename(character_file))[0]
        print(f"===== {name}: required {percent(required_covered, total_required)}")
        rest = set(required_missing)
        for g in group_missing(required_missing, reuse_map):
            print(f"  missing (one anim): {', '.join(g)}")
            rest -= set(g)
        if rest:
            print(f"  missing: {', '.join(sorted(rest))}")
        if inherited:
            print(f"  inherited (-1): {', '.join(inherited)}")
        if disabled:
            print(f"  disabled (0): {', '.join(disabled)}")
        if idle_placeholders:
            print(f"  idle placeholder: {', '.join(idle_placeholders)}")
        if menu_missing or menu_placeholders:
            m = [f"0x{i:X}" for i in menu_missing] + [f"0x{i:X}(idle)" for i in menu_placeholders]
            print(f"  menu: {', '.join(m)}")
        return

    print(f"> Total Actions: {total_actions}")
    print(
        f"> Required Covered Actions: {percent(required_covered, total_required)}")
    print(
        f"> Optional Covered Actions: {percent(optional_covered, total_optional)}")
    print(
        f"> Overall Covered Actions: {percent(overall_covered, total_actions)}")
    print(
        f"> Missing Required Actions: {len(required_missing)} ({suggestable_required} have a suggested reuse)")
    print(
        f"> Missing Optional Actions: {len(optional_missing)} ({suggestable_optional} have a suggested reuse)")

    def print_missing_section(title, missing_set):
        if missing_set:
            print(f"\n========== {title} ==========")
            for action in sorted(missing_set):
                flag = " *" if suggestions_by_action[action] else ""
                print(f"{action} (0x{action_ids[action]:02X}){flag}")
            if any(suggestions_by_action[a] for a in missing_set):
                print("(* has a suggested reuse below)")

    print_missing_section("Missing Required Actions", required_missing)
    print_missing_section("Missing Optional Actions", optional_missing)

    groups = group_missing(required_missing | optional_missing, reuse_map)
    if groups:
        print("\n========== Missing Actions Usually Sharing One Animation ==========")
        print(f"; other characters give these one animation (>= {GROUP_MIN_SHARED} times)")
        for g in groups:
            print(", ".join(g))

    if inherited:
        print("\n========== Covered With No Animation Of Its Own (-1) ==========")
        print("; these keep the base character's animation (a different skeleton)")
        for a in inherited:
            print(f"{a} (0x{action_ids[a]:02X})")

    if disabled:
        print("\n========== Disabled Moves (animation 0, counted as covered) ==========")
        for a in disabled:
            print(f"{a} (0x{action_ids[a]:02X})")

    if idle_placeholders:
        print("\n========== Idle Animation Placeholders ==========")
        for a in idle_placeholders:
            print(f"{a} (0x{action_ids[a]:02X})")

    if menu_missing or menu_placeholders:
        print("\n========== Menu Actions ==========")
        for i in menu_missing:
            print(f"missing 0x{i:X} {MENU_ACTIONS[i]}")
        for i in menu_placeholders:
            print(f"idle placeholder 0x{i:X} {MENU_ACTIONS[i]}")

    print("\n========== Suggested Reuses ==========")
    print(
        "; Animations the character already has, ranked by how many other characters\n"
        "; reuse that same animation for both the missing action and the source action.\n"
    )
    for missing in sorted(all_missing):
        missing_key = f"Action.{missing}"
        is_optional = missing in optional_missing
        suggestions = suggestions_by_action[missing]

        if suggestions:
            print(
                f"; {missing_key}{' (optional)' if is_optional else ''} - reuse candidates found")
            for source_action, anim, count in suggestions:
                times = "character" if count == 1 else "characters"
                print(
                    f"Character.edit_action_parameters({character_var}, {missing_key}, {anim}, -1, -1) "
                    f"; same animation as {source_action} in {count} other {times}"
                )
            print()

    total_missing = len(all_missing)
    total_suggestable = suggestable_required + suggestable_optional
    print(
        f"; {total_suggestable}/{total_missing} missing actions have a suggested animation reuse "
        f"({suggestable_required} required, {suggestable_optional} optional)."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Analyze character action coverage and suggest reuse."
    )
    parser.add_argument("actions_file", type=str,
                        help="Path to the actions file (e.g., Action.asm).")
    parser.add_argument("character_file", type=str, nargs="+",
                        help="Path to the character file(s) (e.g., Falco.asm). "
                             "Several files print one compact summary each.")
    parser.add_argument("--compact", action="store_true",
                        help="Short summary per character (default with several files).")
    parser.add_argument("--min-shared", type=int, default=2,
                        help="Minimum number of other characters that must reuse the "
                             "same animation for two actions before suggesting the "
                             "pairing (default: 2).")
    parser.add_argument("--max-suggestions", type=int, default=3,
                        help="Maximum number of reuse candidates to show per missing "
                             "action (default: 3).")
    args = parser.parse_args()

    compact = args.compact or len(args.character_file) > 1
    for character_file in args.character_file:
        analyze_coverage(args.actions_file, character_file,
                         min_shared=args.min_shared, max_suggestions=args.max_suggestions,
                         compact=compact)
