"""Export Boris's taunt events, ordinary fists and voice as one package."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
import struct
import wave

from smashremix_extra.audio import vadpcm


TAUNT_MARKERS = ("FISTS_UP", "VOICE_START", "VOICE_PEAK", "VOICE_END", "FISTS_DOWN")
VOICE_FILE = "sounds/i_am_invincible.wav"
ENCODED_VOICE_FILE = "sounds/i_am_invincible.aifc"


def action_schedule(markers, animation_report):
    """Map authored markers through the exact crop/resampling used by export."""
    start, end = animation_report["source_start"], animation_report["source_end"]
    duration = animation_report["duration_ticks"]
    if (any(type(v) not in (int, float) or not math.isfinite(v) for v in (start, end))
            or end <= start or type(duration) is not int or not 1 <= duration <= 65535
            or animation_report["loop"] is not False):
        raise ValueError("Taunt requires a finite positive one-shot timeline")
    found = {}
    for name, frame in markers:
        if name not in TAUNT_MARKERS:
            continue
        if name in found:
            raise ValueError(f"Duplicate taunt marker {name}")
        if type(frame) not in (int, float) or not math.isfinite(frame):
            raise ValueError(f"Taunt marker {name} must be finite")
        tick = (frame - start) * duration / (end - start)
        if not math.isfinite(tick):
            raise ValueError(f"Taunt marker {name} must map to a finite tick")
        rounded = round(tick)
        if abs(tick - rounded) > 1e-5 or not 0 <= rounded < duration:
            raise ValueError(f"Taunt marker {name} must map to an integer tick before the endpoint")
        found[name] = rounded
    if set(found) != set(TAUNT_MARKERS):
        raise ValueError(f"Missing taunt markers: {sorted(set(TAUNT_MARKERS) - set(found))}")
    # The voice may lead the fists-up pose by a few ticks; the spoken line
    # must still order and complete before the fists come down.
    if not (0 < found["VOICE_START"] < found["VOICE_PEAK"] < found["VOICE_END"]
            < found["FISTS_DOWN"] < duration
            and 0 < found["FISTS_UP"] < found["FISTS_DOWN"]):
        raise ValueError("Taunt markers must order voice start/peak/end before fists down")
    return {**found, "TAUNT_DURATION": duration}


def encode_voice(path: Path):
    """Use the existing encoder; fail before installation on bad/stale audio."""
    path = Path(path)
    with wave.open(str(path), "rb") as source:
        channels, width, rate, count = (source.getnchannels(), source.getsampwidth(),
                                        source.getframerate(), source.getnframes())
        if channels != 1 or width != 2 or rate not in (16000, 32000) or count <= 0:
            raise ValueError("Taunt voice requires nonempty mono 16-bit PCM at 16000 or 32000 Hz")
        raw = source.readframes(count)
    if len(raw) != count * 2:
        raise ValueError("Taunt voice WAV contains truncated PCM data")
    samples = struct.unpack(f"<{count}h", raw)
    if not any(samples):
        raise ValueError("Taunt voice WAV is silent")
    encoded = vadpcm.encode(samples, rate)
    decoded, decoded_rate = vadpcm.decode_aifc(encoded)
    encoded_count = struct.unpack_from(">I", encoded, 0x16)[0]
    if decoded_rate != rate or not count <= len(decoded) <= count + 16:
        raise ValueError("Taunt encoded voice differs in rate or duration")
    return encoded, {
        "source": VOICE_FILE, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "channels": channels, "sample_rate": rate, "samples": count,
        "duration_seconds": count / rate, "encoded_samples": encoded_count,
        "encoded_duration_seconds": encoded_count / rate,
        "encoded_bytes": len(encoded), "encoded_sha256": hashlib.sha256(encoded).hexdigest(),
    }


def build_taunt_data(markers, animation_report, model_report, voice_report):
    schedule = action_schedule(markers, animation_report)
    rate, samples = voice_report["sample_rate"], voice_report["encoded_samples"]
    if type(rate) is not int or rate not in (16000, 32000) or type(samples) is not int or samples <= 0:
        raise ValueError("Taunt requires the encoded voice's valid sample count and rate")
    # Include codec block padding in the actual voice window, not just the WAV.
    if samples * 60 > (schedule["VOICE_END"] - schedule["VOICE_START"]) * rate:
        raise ValueError("Taunt voice exceeds VOICE_START to VOICE_END; extend the speaking pose")
    hands = {}
    for side, joint, struct_offset in (("LEFT", 6, 0x910), ("RIGHT", 12, 0x928)):
        offset = model_report.get("display_offsets", {}).get(joint)
        if (type(offset) is not int or offset % 8 or
                not 0 < offset < model_report["model_bytes"] <= 0x3FFFC):
            raise ValueError(f"Taunt requires the ordinary {side.lower()} hand display")
        hands[f"{side}_HAND_DISPLAY"] = offset
        hands[f"{side}_HAND_STRUCT_OFFSET"] = struct_offset
    lines = ["// Generated together with Boris's model, taunt and voice. Do not edit.",
             "scope BorisTauntData {"]
    lines.extend(f"    constant {name}({value})" for name, value in schedule.items())
    lines.extend(f"    constant {name}(0x{value:08X})" for name, value in hands.items())
    lines.extend(("}", ""))
    return "\n".join(lines).encode("ascii"), {"schedule": schedule, "hands": hands, "voice": voice_report}
