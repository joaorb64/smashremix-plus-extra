"""Authored key-pose vocabulary for Gengar's ghost animation pass.

Values are purposeful silhouette poses in runtime-local degrees, not donor
rotation damping. Body, arms, wrists and legs are sampled with small delays so
the torso leads. The export layer preserves gameplay root/attachment motion.
"""
from __future__ import annotations

from copy import deepcopy
import math


NEUTRAL = {
    "body": (0., 0., -1.), "height": 24., "forward": 0., "side": 0., "scale": 1.,
    "right": (8., -8., 6.), "left": (-10., 11., -5.),
    "legs": (-5., -18., 12., 5., 18., -12.), "tongue": (0., 0., 0.),
    "tongue_scale": (1., 1., 1.),
}


def pose(**changes):
    result = deepcopy(NEUTRAL)
    result.update(changes)
    return result


def key(time, **changes):
    return float(time), pose(**changes)


def kite(*, pitch=28, spread=54, sweep=17, curl=-16, height=28, yaw=0, bank=0):
    """A forward-leading ghost, with broad shoulders and trailing hands.

    Runtime Y is up and +Z is forward: positive torso X tips the head forward.
    Shoulder Z mirrors between arms; both elbow Z hinges sweep backward with
    positive angles. Keep those distinct conventions explicit here.
    """
    return dict(body=(pitch, yaw, bank), height=height,
                right=(spread, sweep, curl), left=(-spread + 2, sweep + 14, curl - 6),
                legs=(-5, -22, 12, 5, 22, -12))


def family_for(stem):
    if stem.startswith("FLIGHT_LIFT_"): return "flight_lift"
    if stem.startswith("NSP"): return "shadow_ball"
    if stem.startswith("DSP"): return "lick"
    if stem.startswith("USP"): return "teleport"
    if stem.startswith("ENTRY_"): return "entry"
    if stem == "TAUNT": return "laugh"
    if stem.startswith("VICTORY_"): return "victory"
    if stem in ("CLAP", "POSE_1P", "1P_CPU_POSE", "CONTINUE_FALL", "CONTINUE_UP", "IDLE_CUSTOM_CSS"): return "menu"
    if stem.startswith(("CLF_",)): return "ledge"
    if stem.startswith(("ITM_", "L_ITM_", "H_ITM_", "HEAVY_ITM_", "HAMMER_")): return "item"
    if stem.startswith(("THROWN_", "CAPTURE_")): return "capture"
    if stem.startswith("THROW_") or stem in ("CATCH", "CATCH_PULL"): return "grab_throw"
    if stem.startswith(("DMG_",)) or stem in ("TUMBLE", "CEILING_BONK", "STUN"): return "damage"
    if stem.startswith(("DOWN_", "TECH", "ROLL_")): return "ground_recovery"
    if stem.startswith("SHIELD_"): return "shield"
    if stem.startswith(("JAB_", "FTILT", "FSMASH", "ATTACK_AIR_")) or stem in ("UTILT", "DTILT", "USMASH", "DSMASH", "DASH_ATTACK"): return "attack"
    if stem.startswith("LANDING_AIR_"): return "attack_landing"
    if "LANDING" in stem: return "landing"
    if stem.startswith("CROUCH_"): return "crouch"
    if stem.startswith("TEETER"): return "teeter"
    if stem in ("RUN_BRAKE", "WALK_END"): return "brake"
    if stem.startswith("TURN"): return "turn"
    if stem.startswith(("WALK_", "RUN", "DASH", "HOVER_RUN")): return "glide"
    if stem.startswith(("JUMP_", "HOVER_JUMP", "HOVER_DOUBLE_JUMP")): return "takeoff"
    if stem.startswith(("FALL", "HOVER_FALL")) or stem == "PLAT_DROP": return "drift"
    if stem in ("IDLE", "IDLE_CUSTOM", "HOVER_IDLE"): return "idle"
    if stem in ("ENTER_PIPE", "EXIT_PIPE", "EXIT_PIPE_WALK"): return "stage_interaction"
    if stem == "UNKNOWN_053": return "ground_recovery"
    raise ValueError(f"No reviewed ghost-motion family for {stem}")


CONSTRAINED_FAMILIES = {"ledge", "item", "capture", "stage_interaction"}
FLUID_LEG_CLIPS = frozenset((
    "DASH", "WALK_1", "WALK_2", "WALK_3", "RUN", "RUN_BRAKE", "WALK_END",
    "TURN", "TURN_RUN", "HOVER_JUMP", "HOVER_FALL", "FALL_SPECIAL",
    "PLAT_DROP", "HOVER_LANDING", *(f"FLIGHT_LIFT_{i}" for i in range(1, 6)),
))


def _choreography(stem, duration, *, loop=False, attack_events=()):
    """Return frame-keyed poses with an explicit family-specific gesture."""
    family = family_for(stem)
    end = max(2, int(duration))
    n = lambda t: t * end
    base = key(0)
    finish = key(end)
    if family == "idle":
        if stem=='IDLE_CUSTOM':
            return [base,key(n(.25),body=(-3,15,-3),height=28,right=(24,-18,13),left=(-7,12,-4)),
                    key(n(.55),body=(2,-12,2),height=23,right=(11,-8,4),left=(-27,23,-13)),
                    key(n(.8),body=(-1,4,-1),height=26,right=(14,-11,7),left=(-14,14,-7)),finish]
        return [base, key(n(.22), body=(-2, 4, -2), height=27, right=(11,-11,9), left=(-7,14,-8)),
                key(n(.55), body=(1,-4,1), height=22, right=(7,-6,3), left=(-13,8,-3)),
                key(n(.78), body=(-1,1,0), height=25, right=(10,-9,5), left=(-8,12,-7)), finish]
    if family == "glide":
        speed = 1 if stem == "WALK_1" else 2 if stem == "WALK_2" else 3
        pitch = (18, 24, 29)[speed - 1]
        spread = (38, 46, 54)[speed - 1]
        cruise = kite(pitch=pitch, spread=spread, sweep=12, curl=-12, height=25+speed)
        if stem == "DASH":
            return [base, key(5, **kite(pitch=32, spread=58, sweep=19, curl=-19, height=30, bank=-3)),
                    key(n(.65), **kite(pitch=28, spread=49, sweep=7, curl=-5, height=28, bank=3)),
                    key(end, **cruise)]
        return [key(0, **cruise),
                key(n(.28), **kite(pitch=pitch+3, spread=spread+4, sweep=19, curl=-19,
                                  height=28+speed, yaw=3, bank=-3)),
                key(n(.65), **kite(pitch=pitch-3, spread=spread-4, sweep=5, curl=-3,
                                  height=24+speed, yaw=-3, bank=3)),
                key(end, **cruise)]
    if family == "brake":
        return [key(0, **kite(pitch=27, spread=52, height=28)),
                key(n(.27),body=(-9,-5,4),height=25,right=(57,2,-8),left=(-54,12,-15)),
                key(n(.65),body=(4,2,-2),height=27,right=(29,-9,8),left=(-33,17,-11)), finish]
    if family == "turn":
        if stem == "TURN_RUN":
            return [key(0, **kite(pitch=27, spread=52)),
                    key(n(.3), **kite(pitch=22, spread=57, sweep=7, curl=-5, yaw=-24, bank=6)),
                    key(n(.68), **kite(pitch=30, spread=48, sweep=19, curl=-19, yaw=12, bank=-4)),
                    key(end, **kite(pitch=28, spread=54))]
        return [base, key(n(.3),body=(12,-22,4),right=(38,8,-7),left=(-24,27,-20)),
                key(n(.68),body=(8,12,-3),right=(20,16,-13),left=(-43,14,-9)),finish]
    if family == "takeoff":
        return [base, key(4, **kite(pitch=20, spread=43, sweep=8, curl=-6, height=24, bank=-2)),
                key(n(.32), **kite(pitch=31, spread=58, sweep=19, curl=-19, height=32, bank=3)),
                key(n(.65), **kite(pitch=25, spread=47, sweep=5, curl=-3, height=28, bank=-3)),
                key(end, **kite(pitch=26, spread=52, sweep=14, curl=-13, height=26))]
    if family == "flight_lift":
        lift = int(stem[-1]); sign = 1 if lift % 2 else -1
        # Stay in a flight silhouette between presses. A new lift gathers the
        # hands and lets them stream back, rather than resetting to upright.
        return [key(0, **kite(pitch=24, spread=48, sweep=9, curl=-7, height=24, yaw=sign*3, bank=-sign*2)),
                key(3, **kite(pitch=33-lift, spread=59-lift, sweep=19, curl=-19,
                             height=29, yaw=sign*5, bank=sign*4)),
                key(8, **kite(pitch=28, spread=49, sweep=5, curl=-3,
                             height=31-lift, yaw=sign*2, bank=-sign*3)),
                key(14, **kite(pitch=25, spread=56-lift, sweep=18, curl=-17, height=25, bank=sign*2)),
                key(end, **kite(pitch=24 if lift==5 else 26, spread=51 if lift==5 else 52,
                               sweep=14, curl=-13, height=24))]
    if family == "drift":
        falling = stem == "FALL_SPECIAL"
        pitch, spread = (20, 45) if falling else (26, 52)
        drift = kite(pitch=pitch, spread=spread, sweep=14, curl=-13, height=24)
        return [key(0, **drift),
                key(n(.30), **kite(pitch=pitch+4, spread=spread+5, sweep=19, curl=-19,
                                  height=28, yaw=4, bank=-4)),
                key(n(.68), **kite(pitch=pitch-3, spread=spread-5, sweep=4, curl=-2,
                                  height=22, yaw=-4, bank=4)),
                key(end, **drift)]
    if family in ("landing", "attack_landing"):
        if stem == "HOVER_LANDING":
            return [key(0, **kite(pitch=24, spread=50, height=26)),
                    key(n(.3),body=(16,0,2),height=16,right=(42,8,-5),left=(-38,20,-13)),
                    key(n(.7),body=(3,0,-1),height=26,right=(22,-8,7),left=(-25,15,-9)),finish]
        return [key(0,body=(5,0,-1),height=26),key(n(.27),body=(12,0,2),height=15,scale=.98,
                    right=(26,-23,12),left=(-23,20,-10),legs=(5,-37,18,-5,37,-18)),
                key(n(.65),body=(-3,0,-1),height=26),finish]
    if family == "crouch":
        crouch = pose(body=(12,0,1),height=8,right=(22,-28,12),left=(-27,25,-10),legs=(12,-48,20,-12,48,-20))
        if stem.endswith("BEGIN"): return [base,(n(.7),crouch),(end,crouch)]
        if stem.endswith("END"): return [(0,crouch),key(n(.7),body=(-3,0,-1),height=27),finish]
        return [(0,crouch),(n(.5),crouch|{"height":10,"body":(10,3,-1)}),(end,crouch)]
    if family == "teeter":
        return [base,key(n(.25),body=(-5,-10,8),height=27,right=(42,-20,17),left=(-12,9,-2)),
                key(n(.6),body=(5,7,-6),height=23,right=(14,-13,7),left=(-37,27,-14)),finish]
    if family == "shadow_ball":
        cast = dict(body=(-4,0,-1),height=27,right=(27,-25,18),left=(-30,23,-15),legs=(-5,-22,12,5,22,-12))
        if "CHARGE" in stem:
            return [key(0,**cast),key(n(.5),**(cast|{"height":29,"body":(-6,2,1),"right":(29,-27,22),"left":(-32,25,-19)})),key(end,**cast)]
        if "BEGIN" in stem: return [base,key(n(.6),body=(5,-3,1),height=21,right=(18,-29,16),left=(-20,28,-15)),key(end,**cast)]
        return [key(0,**cast),key(min(6,end-2),body=(-8,-6,-2),height=25,right=(22,-32,20),left=(-26,29,-17)),
                key(min(8,end-1),body=(12,10,2),height=27,forward=9,right=(51,8,24),left=(-38,4,-20)),
                key(min(12,end),body=(-9,-3,-3),height=29,right=(33,-8,17),left=(-26,12,-12)),finish]
    if family == "lick":
        # The torso gathers back, then leads the tongue. Opposing tongue X
        # keeps the extended strike almost horizontal in runtime Y-up space.
        # All scale values stay positive; hide the short end poses in render.
        return [base,
                key(6,body=(-9,-3,-2),height=27,right=(29,-26,16),left=(-31,24,-15),
                    tongue=(9,3,2),tongue_scale=(1,1,.125)),
                key(10,body=(-5,0,-1),height=28,right=(37,-18,14),left=(-39,21,-16),
                    tongue=(5,0,1),tongue_scale=(1,1,.25)),
                key(12,body=(12,0,0),height=26,forward=10,right=(55,12,20),left=(-53,19,-18),
                    tongue=(-12,0,0),tongue_scale=(1,1,1.45)),
                key(14,body=(16,0,0),height=25,forward=14,right=(57,17,17),left=(-55,26,-19),
                    tongue=(-16,0,0),tongue_scale=(1,1,1.6)),
                key(19,body=(13,0,0),height=26,forward=10,right=(49,9,9),left=(-51,22,-15),
                    tongue=(-13,0,0),tongue_scale=(1,1,1.5)),
                key(25,body=(-4,2,1),height=29,right=(30,-21,15),left=(-32,26,-16),
                    tongue=(4,-2,-1),tongue_scale=(1,1,.125)),
                key(29,body=(-3,2,-1),height=28,right=(20,-15,10),left=(-23,20,-12)),finish]
    if family == "teleport":
        if "BEGIN" in stem:
            return [base,key(n(.55),body=(-10,-10,-4),height=29,right=(40,-23,20),left=(-38,21,-17)),
                    key(end,body=(-7,0,2),height=31,scale=.92,right=(46,-20,23),left=(-45,20,-20))]
        return [key(0,body=(8,0,3),height=20,scale=.96,right=(43,-18,18),left=(-40,17,-16)),
                key(n(.28),body=(-4,4,-2),height=33,scale=1.02,right=(30,-13,14),left=(-32,13,-12)),finish]
    if family == "attack":
        return attack_keys(stem,end,attack_events)
    if family == "grab_throw":
        if stem == "CATCH":
            contact=next((t for t in attack_events if 1<=t<end-1),n(.48))
            return [base,key(n(.28),body=(4,-8,-2),height=21,right=(17,-29,15),left=(-21,29,-14)),
                    key(contact,body=(9,12,2),height=25,forward=12,right=(42,12,22),left=(-43,-10,-20)),finish]
        if stem == "CATCH_PULL":
            return [key(0,body=(9,8,2),right=(38,8,18),left=(-36,-6,-17)),
                    key(n(.65),body=(-6,-8,-2),height=29,right=(20,-31,12),left=(-24,29,-12)),finish]
        sign = -1 if stem.endswith("B") else 1
        return [base,key(n(.24),body=(-8,-sign*22,-2),height=21,right=(22,-29,13),left=(-26,27,-12)),
                key(n(.48),body=(12,sign*34,5*sign),height=31,forward=8*sign,right=(47,12,24),left=(-40,-9,-19)),finish]
    if family == "shield":
        compact = pose(body=(8,0,1),height=18,right=(34,-31,14),left=(-38,30,-13),legs=(9,-43,19,-9,43,-19))
        if stem.endswith("OFF"): return [(0,compact),key(n(.45),body=(-4,3,-2),height=27),finish]
        return [base,(n(.42),compact),(end,compact)]
    if family == "ground_recovery":
        side = -1 if stem.endswith(("_B","_U")) or "BACK" in stem else 1
        if "ROLL" in stem or "TECH" in stem or "FWRD" in stem or "BACK" in stem:
            return [base,key(n(.2),body=(15,-side*28,-side*10),height=9,right=(33,-29,15),left=(-29,29,-13),legs=(12,-55,23,-12,55,-23)),
                    key(n(.52),body=(-18,side*34,side*11),height=17,right=(40,-13,20),left=(-37,14,-19)),finish]
        return [key(0,body=(22,side*18,side*12),height=3,right=(26,-16,10),left=(-35,18,-12),legs=(17,-43,19,-17,43,-19)),
                key(n(.4),body=(-9,-side*7,-4),height=12,right=(38,-21,18),left=(-28,21,-14)),
                key(n(.75),body=(-4,3,-2),height=29),finish]
    if family == "damage":
        severity = int(stem[-1]) if stem[-1:].isdigit() else 3
        high = "HIGH" in stem or "TOP" in stem
        pitch = (-1 if high else 1)*(10+severity*5)
        hurt = pose(body=(pitch,-8,7+severity*2),height=23,right=(14,-28,12),left=(-39,12,-16),legs=(8,-29,12,-8,35,-16))
        if stem in ("TUMBLE","STUN","DMG_ELEC") or "FLY" in stem or "AIR" in stem:
            return [(0,hurt),(n(.28),hurt|{"body":(pitch-4,9,-10),"right":(35,-14,19),"left":(-17,28,-9)}),
                    (n(.65),hurt|{"body":(pitch+3,-5,9),"height":26}),(end,hurt)]
        return [(0,hurt),(n(.25),hurt|{"height":21,"body":(pitch+2,-12,11)}),finish]
    if family in CONSTRAINED_FAMILIES:
        # These accents are added to projected source poses by the exporter.
        return [key(0,body=(0,0,0),height=0,right=(0,0,0),left=(0,0,0),legs=(0,0,0,0,0,0)),
                key(n(.35),body=(2,0,-2),height=1.5,right=(0,0,3),left=(0,0,-2),legs=(0,0,0,0,0,0)),
                key(n(.7),body=(-1,0,2),height=-1,right=(0,0,-2),left=(0,0,3),legs=(0,0,0,0,0,0)),
                key(end,body=(0,0,0),height=0,right=(0,0,0),left=(0,0,0),legs=(0,0,0,0,0,0))]
    if family == "victory":
        if stem.endswith("1"):
            return [base,key(n(.25),body=(-8,-12,-4),height=32,right=(42,-23,20),left=(-17,14,-8)),
                    key(n(.52),body=(5,15,3),height=23,right=(22,-12,11),left=(-39,28,-17)),
                    key(end,body=(-3,10,-2),height=27,right=(34,-17,18),left=(-21,15,-10))]
        if stem.endswith("2"):
            return [key(0,height=4,scale=.7,body=(12,0,0)),key(n(.4),body=(-10,-16,-3),height=38,scale=1.02,right=(48,-16,22),left=(-44,15,-20)),
                    key(end,body=(-3,-8,2),height=26,right=(25,-24,15),left=(-33,26,-13))]
        return [base,key(n(.28),body=(-5,25,-5),height=30,right=(45,-6,26),left=(-28,26,-10)),
                key(n(.63),body=(6,-20,4),height=24,right=(20,-23,10),left=(-46,4,-25)),
                key(end,body=(-4,12,-2),height=27,right=(39,-19,22),left=(-30,21,-16))]
    if family == "menu":
        if stem == "CLAP":
            return [key(0,body=(0,0,-1),right=(31,-34,18),left=(-32,33,-16)),
                    key(n(.5),body=(-2,0,1),height=27,right=(42,-9,6),left=(-43,10,-5)),
                    key(end,body=(0,0,-1),right=(31,-34,18),left=(-32,33,-16))]
        if stem == "CONTINUE_FALL":
            return [key(0,body=(4,0,-2),height=28),key(n(.55),body=(24,-12,13),height=10,right=(16,-27,8),left=(-31,18,-13)),
                    key(end,body=(18,-9,9),height=7,right=(19,-21,9),left=(-29,17,-11))]
        if stem == "CONTINUE_UP":
            return [key(0,body=(18,-9,9),height=7),key(n(.55),body=(-9,10,-4),height=33,right=(40,-14,20),left=(-36,17,-17)),finish]
        return choreography("HOVER_IDLE",end,loop=True)
    raise ValueError(f"No choreography for {stem}/{family}")


def attack_keys(stem,end,events):
    first = next((t for t in events if 2 <= t < end-2), max(4,round(end*.3)))
    wind = max(1, first-4)
    recoil = min(end-1,first+max(3,round(end*.14)))
    high = "HIGH" in stem or stem in ("UTILT","USMASH","ATTACK_AIR_U")
    low = "LOW" in stem or stem in ("DTILT","ATTACK_AIR_D")
    heavy = "SMASH" in stem
    leftward = stem == "ATTACK_AIR_B"
    shoulder = 51 if heavy else 39 if high else 17 if low else 35
    strike = pose(body=(-17 if high else 19 if low else 9, -25 if leftward else 17, -4 if leftward else 3),
        height=34 if high else 16 if low else 27,forward=-10 if leftward else 10,
        right=(shoulder,10 if not low else -22,24 if not low else -8),
        left=(-43 if leftward or stem in ("USMASH","DSMASH","ATTACK_AIR_N") else -20,16,-17),
        legs=(-9,-36 if "AIR" in stem else -22,15,9,36 if "AIR" in stem else 22,-15))
    if stem == "ATTACK_AIR_F": strike["tongue"] = (-12,3,0)
    if stem == "ATTACK_AIR_N": strike.update(body=(-8,32,5),right=(45,-12,21),left=(-43,14,-19))
    if stem == "JAB_2_LOOP":
        # The native command stream pulses at 2,10,18,26,34,42, including
        # reused hitboxes. Alternate the hands through those exact beats.
        keys=[key(0)]
        for i,time in enumerate(t for t in events if 0< t<end-2):
            keys.append(key(max(0,time-1),body=(-4,-10 if i%2 else 10,-2),height=24,
                            right=(18,-25,13),left=(-20,24,-12)))
            keys.append((time,strike|{"body":(5,-14 if i%2 else 14,2),"height":26,
                                      "right":(23,-17,13) if i%2 else (43,11,23),
                                      "left":(-44,-9,-21) if i%2 else (-22,19,-12)}))
            keys.append(key(min(end,time+3),body=(-3,0,-1),height=25))
        return sorted(keys+[key(end)],key=lambda k:k[0])
    if stem.startswith("JAB_2"):
        return [key(0,body=(3,-6,-2),right=(17,-25,14),left=(-28,18,-12)),
                (first,strike),key(recoil,body=(5,-13,-3),height=25,right=(18,-19,8),left=(-39,5,-21)),key(end)]
    keys = [key(0),key(wind,body=(-5,-15,-3),height=21,right=(12,-30,17),left=(-17,24,-12)),
            (first,strike),key(recoil,body=(-7,-4,-3),height=29,right=(28,-15,14),left=(-25,19,-10)),key(end)]
    if stem == "DSMASH" and len(events)>1:
        second=next((t for t in events if t>first+3 and t<end-2), None)
        if second:
            keys.insert(-1,(second,strike|{"body":(10,-40,-5),"right":(27,-17,15),"left":(-51,-8,-24)}))
    return sorted(keys,key=lambda k:k[0])


def choreography(stem, duration, *, loop=False, attack_events=()):
    """Add bounded leg follow-through to the existing ghost silhouettes.

    Feet keep their tucked flight identity. Only these nineteen visual clips
    receive new hip/knee/ankle arcs; their torso, arms, timing and endpoints are
    retained, including shared jumpsquat/combat LANDING and all attack poses.
    """
    keys = _choreography(stem, duration, loop=loop, attack_events=attack_events)
    if stem not in FLUID_LEG_CLIPS:
        return keys
    family = family_for(stem)
    output = []
    for index, (frame, original) in enumerate(keys):
        if index in (0, len(keys) - 1):
            output.append((frame, original))
            continue
        phase = frame / max(1, duration)
        if family in ("glide", "drift") and stem != "DASH":
            # Opposing tuck/release is a slow floating response, not a run
            # cycle. Both knees remain bent and neither foot plants.
            flex = 4 if index == 1 else -2
            sway = 5 * math.sin(phase * 2 * math.pi)
        elif family == "flight_lift":
            flex = (8, 2, 4)[min(index - 1, 2)]
            sign = 1 if int(stem[-1]) % 2 else -1
            sway = sign * (3, -2, 2)[min(index - 1, 2)]
        elif family == "takeoff":
            flex = (5, 10, 3)[min(index - 1, 2)]
            sway = (-2, 3, -2)[min(index - 1, 2)]
        elif family == "turn":
            flex, sway = ((5, -5) if index == 1 else (2, 4))
        elif family == "landing":
            flex, sway = ((10, 1) if index == 1 else (2, -1))
        else:  # DASH windup, RUN_BRAKE and WALK_END
            flex, sway = ((7, -3) if index == 1 else (2, 2))
        delta = (-.25 * flex + .8 * sway, -flex + sway, .5 * flex - .6 * sway,
                  .25 * flex + .8 * sway,  flex + sway, -.5 * flex - .6 * sway)
        output.append((frame, original | {
            "legs": tuple(value + offset for value, offset in zip(original["legs"], delta))
        }))
    return output


def sample_keys(keys, frame, channel):
    """Smoothly ease between authored keys, leaving attack-event times exact."""
    previous = keys[0]
    for following in keys[1:]:
        if frame <= following[0]:
            span = following[0]-previous[0]
            t = 1. if span <= 0 else max(0.,min(1.,(frame-previous[0])/span))
            t = t*t*(3-2*t)
            a,b=previous[1][channel],following[1][channel]
            if isinstance(a,(tuple,list)): return tuple(x+(y-x)*t for x,y in zip(a,b))
            return a+(b-a)*t
        previous=following
    return keys[-1][1][channel]
