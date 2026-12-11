"""Build Gengar's authored ghost pose bank without heavy render processes.

Original installed resources are preserved outside the flat import bank. Named
key poses define silhouette and timing; this module samples them, keeps native
structural/gameplay attachment streams, and emits matched FigaTree directories.
The coverage ledger distinguishes offline validation from unperformed runtime
acceptance. Down B uses the explicit package-owned lick contract; other move
commands and model topology remain unchanged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.gengar_action_contract import (PACKAGE, FT, directory, fighter, flags_for,
                                            model_slots, runtime_order, validate_directory)
from scripts.gengar_figatree_runtime import serialize_tracks
from scripts.gengar_ghost_motion import (NEUTRAL, CONSTRAINED_FAMILIES, FLUID_LEG_CLIPS,
                                        choreography, family_for, sample_keys)
from scripts.gengar_runtime_layout import BIND_LOCAL, MODEL_ROOT_TRANSFORM, SUPPORTED_ROTATION_RANGES
from scripts.gengar_transform_contract import BODY_BASELINE_PACKED_TRANSLATION, pack_rotation, pack_translation, pack_scale, matrix4
from scripts.repair_gengar_special_attachments import position_track, BODY_ANCHOR, main as repair_attachments
from smashremix_extra.constants import COMMAND_SIZES
from scripts.gengar_lick import DURATION as LICK_DURATION, moveset as lick_moveset

ANIMATIONS = PACKAGE / "animations"
SOURCES = PACKAGE / "assets/animation_sources"
LEDGER = PACKAGE / "animation-coverage.json"
POSE_BOOK = PACKAGE / "ghost-pose-book.json"
VISIBLE = (1,3,4,5,11,12,13,15,19,20,21,25,26,27)
HELPERS = tuple(j for j in range(1,32) if j not in VISIBLE and j != 2)
REST = dict(rx=0., ry=0., rz=0., tx=0., ty=0., tz=0., sx=1., sy=1., sz=1.)


def sha(data): return hashlib.sha256(data).hexdigest()


def installed_bindings():
    rows=[]
    text=(PACKAGE / "main.asm").read_text(encoding="utf-8")
    for line in text.splitlines():
        match=re.search(r"Character\.(edit_action_parameters|add_new_action_params|edit_menu_action_parameters)\(GENGAR,\s*(.+)\)",line)
        if not match: continue
        kind, arguments=match.groups()
        parts=[piece.strip() for piece in arguments.split(",")]
        offset=1 if kind=="add_new_action_params" else 0
        state, animation, moveset, raw_flags=parts[0],parts[1+offset],parts[2+offset],parts[3+offset]
        stem=animation.removeprefix("File.GENGAR_ANIM_") if animation.startswith("File.GENGAR_ANIM_") else None
        flags=int(raw_flags,0) if raw_flags!="-1" else 1
        rows.append(dict(kind=kind,state=state,animation=stem,moveset=moveset,flags=flags,
                         authored_flags=flags|1 if stem else flags))
    defeat=yaml.safe_load((PACKAGE/'config.yaml').read_text()).get('12cb',{})
    if defeat.get('anim','').startswith('File.GENGAR_ANIM_'):
        flags=int(str(defeat['flags']),0)
        rows.append(dict(kind='config.12cb',state='12cb.defeat',animation=defeat['anim'].removeprefix('File.GENGAR_ANIM_'),
                         moveset=defeat['moveset'],flags=flags,authored_flags=flags|1))
    return rows


def snapshot_sources():
    SOURCES.mkdir(parents=True,exist_ok=True)
    path=SOURCES / "manifest.json"
    if path.exists():
        manifest=json.loads(path.read_text())
        for stem,entry in manifest["files"].items():
            if sha((SOURCES / f"{stem}.bin").read_bytes())!=entry["sha256"]:
                raise ValueError(f"Preserved animation source changed: {stem}")
        return manifest
    files={}
    for source in sorted(ANIMATIONS.glob("*.bin")):
        data=source.read_bytes()
        shutil.copy2(source,SOURCES / source.name)
        files[source.stem]=dict(sha256=sha(data),bytes=len(data))
    manifest=dict(schema="gengar-preserved-animation-sources-v1",files=files,
                  note="Production source resources preserved before the authored ghost pass; never imported as the flat animation bank.")
    path.write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest


def source_flags(stem,data):
    if stem.startswith(("HOVER_DOUBLE_JUMP",)): return 0x40000001
    if stem.startswith(("HOVER_","IDLE_CUSTOM")): return 1
    if stem=="ARTICULATION_TEST": return 1
    return flags_for(stem,data,native=True)


def split_source(data,flags):
    pointers,relocated=directory(data)
    if any(field >= len(pointers)*4 for field in relocated):
        raise ValueError("Embedded relocation needs explicit remapping before track preservation")
    order=runtime_order(flags)
    by_joint={}
    for slot,game_joint in enumerate(order):
        start=pointers[slot]
        if start is None: continue
        end=min((p for p in pointers if p is not None and p>start),default=len(data))
        by_joint[game_joint]=data[start:end]
    return by_joint


def source_timeline(data,flags):
    pointers,links=directory(data)
    slot=next(i for i,pointer in enumerate(pointers) if pointer is not None)
    play=FT.play(data,links,pointers[slot],REST,max_frames=600)
    if play["frames"]<=1:
        for extra in model_slots(flags).values():
            if extra<len(pointers) and pointers[extra] is not None:
                other=FT.play(data,links,pointers[extra],REST,max_frames=600)
                if other["frames"]>play["frames"]: play=other
    return max(2,play["frames"]),play["loop"]


def moveset_file(moveset):
    if moveset == "Lick.MOVESET": return PACKAGE / "moveset/LICK.bin"
    if not moveset.startswith("Mewtwo."): return None
    label=moveset.split(".")[-1]
    text=(ROOT / "smashremix/src/Mewtwo/Mewtwo.asm").read_text()
    match=re.search(r"insert\s+"+re.escape(label)+r',\s*"([^"]+)"',text)
    if not match:
        match=re.search(r'^\s*'+re.escape(label)+r':[^\n]*?insert\s+"([^"]+)"',text,re.M)
    return ROOT/'smashremix/src/Mewtwo'/match[1] if match else None


def moveset_records(moveset):
    path=moveset_file(moveset)
    if path is None: return []
    data=path.read_bytes()
    position=0;frame=0;events=[]
    while position+4<=len(data):
        opcode=data[position]
        word=struct.unpack_from(">I",data,position)[0]
        if opcode==0x04: frame+=word&0xFFFF
        elif opcode==0x08: frame=word&0xFFFF
        elif opcode in (0x0C,0x0D,0x0E,0x0F,0x10):
            events.append(dict(frame=frame,kind='hitbox',engine_joint=(word>>13)&0x3FF))
        elif opcode==0x2C: events.append(dict(frame=frame,kind='hitbox_reuse'))
        # GFX command 0x98 and its joint-index bits share the 0x98..0x9B range.
        size=16 if 0x98<=opcode<=0x9B else (COMMAND_SIZES.get(f"{opcode:02X}") or 1)*4
        position+=size
    return events


def moveset_events(moveset):
    return sorted({event['frame'] for event in moveset_records(moveset)})


def encode_samples(samples,loop):
    """Frame-sampled varied channels; compact constant STEP+WAIT tracks."""
    size=len(samples[0]);flags={3:0x007,6:0x077,9:0x3F7}[size]
    values=lambda row: struct.pack(">"+"h"*size,*row)
    out=bytearray(struct.pack(">H",(10<<11)|(flags<<1))+values(samples[0]))
    if all(row==samples[0] for row in samples):
        if len(samples)>1: out+=struct.pack(">HH",(1<<11)|1,len(samples)-1)
    else:
        for row in samples[1:]:
            out+=struct.pack(">HH",(2<<11)|(flags<<1)|1,1)+values(row)
    if loop:
        out+=struct.pack(">Hh",13<<11,-(len(out)+2))
    out+=bytes(2)
    out+=bytes((-len(out))%4)
    return bytes(out)


def sampled_source(data,flags,joint,frames):
    pointers,links=directory(data)
    slot=model_slots(flags)[joint]
    pointer=pointers[slot]
    rest=dict(zip(("tx","ty","tz","rx","ry","rz","sx","sy","sz"),BIND_LOCAL[joint]))
    if pointer is None: return {key:[value]*(frames+1) for key,value in rest.items()}
    sample=FT.play(data,links,pointer,rest,max_frames=max(frames,600))["samples"]
    return {key:(row+[row[-1]]*(frames+1))[:frames+1] for key,row in sample.items()}


def wrap_degrees(value): return (value+180)%360-180


def art_pose(stem,frame,duration,art):
    """Adapt the supplied laugh and the emergence half of ShadowEmergence."""
    name="GENGAR_LAUGH" if stem=="TAUNT" else "GENGAR_SHADOW_EMERGE"
    source=art["actions"][name]
    start,end=source["source_range"]
    if name.endswith("EMERGE"): start=(start+end)/2
    time=start+(end-start)*frame/duration
    samples=source["samples"]
    a,b=samples[0],samples[-1]
    for x,y in zip(samples,samples[1:]):
        if x["source_frame"]<=time<=y["source_frame"]: a,b=x,y;break
    alpha=0 if a["source_frame"]==b["source_frame"] else (time-a["source_frame"])/(b["source_frame"]-a["source_frame"])
    def value(j,field): return tuple(x+(y-x)*alpha for x,y in zip(a["joints"][str(j)][field],b["joints"][str(j)][field]))
    body=value(1,"rotation_delta_degrees")
    height=24+value(1,"translation_delta")[1]
    shoulder_r=value(3,"rotation_delta_degrees")[2]
    shoulder_l=value(11,"rotation_delta_degrees")[2]
    if stem=="TAUNT":
        return NEUTRAL|dict(body=body,height=height,right=(shoulder_r,-14,11),left=(shoulder_l,17,-10))
    phase=frame/duration
    # The source's latter half rises from the shadow and overshoots. A uniform
    # reveal scale keeps that supplied gesture readable without telescoping limbs.
    return NEUTRAL|dict(body=body,height=height,scale=.06+.94*min(1,phase/.35),
                       right=(max(-7.5,shoulder_r),-12,12),left=(min(7.5,shoulder_l),14,-11))


def pose_for_frame(stem,family,keys,frame,duration,art):
    if family in ("entry","laugh"): return art_pose(stem,frame,duration,art)
    # A short trailing offset is faded at clip ends, so all event/end landmarks
    # remain exact while hands lag the body through the connecting motion.
    # Secondary lag vanishes at EVERY declared pose/event landmark, not only
    # the clip endpoints. This keeps the hands on their strike pose on time.
    before=max((time for time,_ in keys if time<=frame),default=0)
    after=min((time for time,_ in keys if time>=frame),default=duration)
    envelope=0 if before==after else math.sin(math.pi*(frame-before)/(after-before))**2
    delays=dict(body=0,height=0,forward=0,side=0,scale=0,right=1.5,left=2.5,legs=2,tongue=0,tongue_scale=0)
    sampled = {channel:sample_keys(keys,max(0,frame-delay*envelope),channel) for channel,delay in delays.items()}
    if family in ("glide", "brake", "turn", "takeoff", "flight_lift", "drift") or stem == "HOVER_LANDING":
        # The wrist must trail its OWN shoulder/forearm, not move as one rigid
        # arm tuple. Keep declared landmarks exact and leave combat untouched.
        for channel, offset in (("right", 0), ("left", .6)):
            sampled[channel] = tuple(sample_keys(keys,max(before,frame-(delay+offset)*envelope),channel)[index]
                                     for index,delay in enumerate((.8,2.,3.5)))
    if stem in FLUID_LEG_CLIPS:
        # Let knees and ankles settle behind the hips, instead of moving the
        # entire short leg as one rigid tuple. Offsets fade at each declared
        # key and clip boundary, so the existing joins remain exact.
        # Short three-frame lift gestures cannot accommodate a multi-frame
        # ankle delay: it would catch up in one tick at the landmark. Scale
        # every leg delay with the segment while retaining their ratios.
        lag_scale = min(1., (after-before)/20.)
        sampled["legs"] = tuple(
            sample_keys(keys,max(before,frame-delay*lag_scale*envelope),"legs")[index]
            for index,delay in enumerate((.7,1.8,3.2,1.1,2.2,3.6)))
    return sampled


def clip_samples(stem,duration,loop,family,keys,data,source_flag,art):
    samples={j:[] for j in range(32)}
    constrained=family in CONSTRAINED_FAMILIES
    original={j:sampled_source(data,source_flag,j,duration) for j in VISIBLE} if constrained else {}
    for frame in range(duration+1):
        p=pose_for_frame(stem,family,keys,frame,duration,art)
        angles={j:list(BIND_LOCAL[j][3:6]) for j in range(32)}
        body_degrees=list(p["body"])
        if constrained:
            for axis,name in enumerate(("rx","ry","rz")):
                base=math.degrees(original[1][name][frame]-BIND_LOCAL[1][axis+3])
                body_degrees[axis]+=max(-12,min(12,wrap_degrees(base)))
        for axis,value in enumerate(body_degrees): angles[1][axis]+=math.radians(value)
        for chain,ids in (("right",(3,4,5)),("left",(11,12,13))):
            for j,value in zip(ids,p[chain]):
                if constrained:
                    base=wrap_degrees(math.degrees(original[j]["rz"][frame]-BIND_LOCAL[j][5]))
                    low,high=SUPPORTED_ROTATION_RANGES[j]["z"]
                    value=max(low+.3,min(high-.3,base*.45+value))
                angles[j][2]+=math.radians(value)
        for j,value in zip((19,20,21,25,26,27),p["legs"]):
            if constrained:
                base=wrap_degrees(math.degrees(original[j]["rx"][frame]-BIND_LOCAL[j][3]))
                low,high=SUPPORTED_ROTATION_RANGES[j]["x"]
                value=max(low+.3,min(high-.3,base*.45+value))
            angles[j][0]+=math.radians(value)
        for axis,value in enumerate(p["tongue"]): angles[15][axis]+=math.radians(value)
        for j in range(32):
            if j==0:
                samples[j].append(tuple(MODEL_ROOT_TRANSFORM));continue
            packed=tuple(pack_rotation(value) for value in angles[j])
            if j==1:
                if constrained:
                    translation=tuple(pack_translation(original[j][name][frame]+(p["height"] if name=="ty" else 0))
                                      for name in ("tx","ty","tz"))
                else:
                    translation=tuple(BODY_BASELINE_PACKED_TRANSLATION[i]+pack_translation(value)
                                      for i,value in enumerate((p["side"],p["height"],p["forward"])))
                packed+=translation+(pack_scale(p["scale"]),)*3
            if j==15:
                # Reset even hidden tongues on EVERY action, including FAIR,
                # so hitstun/landing/neutral B cannot inherit lick elongation.
                packed+=tuple(pack_translation(v) for v in BIND_LOCAL[j][:3])
                packed+=tuple(pack_scale(v) for v in p["tongue_scale"])
            samples[j].append(packed)
    return samples


def assert_ranges(stem,samples):
    max_rotation_error=0
    for joint in VISIBLE:
        for row in samples[joint]:
            for axis,name in enumerate(("x","y","z")):
                delta=math.degrees(row[axis]/512-BIND_LOCAL[joint][axis+3])
                low,high=SUPPORTED_ROTATION_RANGES[joint][name]
                if not low-.12<=delta<=high+.12:
                    raise ValueError(f"{stem} joint{joint} {name}={delta:.3f} outside {low,high}")
    return max_rotation_error


def build_clip(stem,rows,source_data,art):
    data=source_data
    source_flag=source_flags(stem,data)
    by_joint=split_source(data,source_flag)
    flags_set={row["authored_flags"] for row in rows}
    if len({runtime_order(flags) for flags in flags_set})!=1:
        raise ValueError(f"{stem} is installed under incompatible runtime part trees")
    flags=min(flags_set)
    family=family_for(stem)
    duration,loop=source_timeline(data,source_flag)
    if stem.startswith("FLIGHT_LIFT_"): duration,loop=20,False
    if family=="lick": duration,loop=LICK_DURATION,False
    if family=="idle": duration,loop=90,True
    if family=="entry": duration,loop=120,False
    if stem in ("IDLE_CUSTOM_CSS","POSE_1P","1P_CPU_POSE"): duration,loop=120,True
    if family in ("glide","drift","teeter") and stem not in ("DASH","TEETER_START","PLAT_DROP"): loop=True
    if stem in ("CROUCH_IDLE","CLAP"): loop=True
    if family in ("entry","laugh","victory"): loop=False
    events=sorted(set(t for row in rows for t in moveset_events(row["moveset"])))
    event_records=[event|dict(moveset=row['moveset']) for row in rows for event in moveset_records(row['moveset'])]
    event_records=list({json.dumps(event,sort_keys=True):event for event in event_records}.values())
    move_files={str(path.relative_to(ROOT)):sha(path.read_bytes()) for row in rows if (path:=moveset_file(row['moveset'])) is not None}
    keys=[] if family in ("entry","laugh") else choreography(stem,duration,loop=loop,attack_events=events)
    samples=clip_samples(stem,duration,loop,family,keys,data,source_flag,art)
    assert_ranges(stem,samples)
    tracks={j:encode_samples(values,loop) for j,values in samples.items()}
    # Keep geometry-free gameplay attachments and required structural motion.
    # Every visible/locked root and descendant is nevertheless explicitly reset.
    for joint in HELPERS:
        if joint+4 in by_joint: tracks[joint]=by_joint[joint+4]
    structural={joint:track for joint,track in by_joint.items() if joint<4 and joint in runtime_order(flags)}
    if family in CONSTRAINED_FAMILIES and 4 in by_joint: tracks[0]=by_joint[4]
    auxiliary=by_joint.get(36) if 36 in runtime_order(flags) else None
    if family=='shadow_ball':
        # This extra DObj is not parented to the visual torso by the engine.
        # Recompute its local position after every new body pose, otherwise a
        # polished windup leaves the projectile/charge hitbox behind the hands.
        positions=[]
        for row in samples[1]:
            body=matrix4(tuple(v/4 for v in row[3:6]),tuple(v/512 for v in row[:3]),tuple(v/4096 for v in row[6:9]))
            positions.append(tuple(body[a][3]+sum(body[a][b]*BODY_ANCHOR[b] for b in range(3)) for a in range(3)))
        auxiliary=position_track(positions,loop)
    encoded=serialize_tracks(tracks,auxiliary,motion_flags=flags,structural_tracks=structural)
    validate_directory(encoded,flags)
    return encoded,dict(family=family,duration=duration,loop=loop,flags=flags,
        source_flags=source_flag,source_sha256=sha(data),sha256=sha(encoded),bytes=len(encoded),
        attack_events=events,key_poses=[dict(frame=time,pose=p) for time,p in keys],
        gameplay_event_records=event_records,moveset_source_sha256=move_files,
        authored_joints=list(VISIBLE),reset_joints=[2],
        preserved_helper_joints=[j for j in HELPERS if j+4 in by_joint],
        supplied_action="GENGAR_LAUGH" if family=="laugh" else "GENGAR_SHADOW_EMERGE" if family=="entry" else None,
        policy="constraint-preserving source translation/helper tracks with bounded authored accents" if family in CONSTRAINED_FAMILIES else "authored silhouette key poses with delayed secondary motion",
        validation=dict(pointer_directory="passed",rotation_ranges="passed",root_motion="preserved where required",runtime="pending"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ANIMATIONS)
    parser.add_argument("--quarantine-unused",action="store_true",help="move unreferenced original files outside the import bank after verifying their preserved source")
    args=parser.parse_args()
    manifest=snapshot_sources()
    if (PACKAGE/'moveset/LICK.bin').read_bytes()!=lick_moveset():
        raise ValueError('Regenerate moveset/LICK.bin with scripts/gengar_lick.py before exporting')
    art=json.loads((PACKAGE / "assets/animation-direction-sources.json").read_text())
    rows=installed_bindings()
    grouped={}
    for row in rows:
        if row["animation"]: grouped.setdefault(row["animation"],[]).append(row)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    clips={}
    for stem,bindings in sorted(grouped.items()):
        if stem=="ARTICULATION_TEST":
            raise ValueError("Rebind gameplay Taunt to TAUNT before authoring the full pass; keep the diagnostic only as provenance")
        source_stem="HOVER_JUMP" if stem.startswith("FLIGHT_LIFT_") else stem
        source_data=(SOURCES / f"{source_stem}.bin").read_bytes()
        encoded,entry=build_clip(stem,bindings,source_data,art)
        (args.output_dir / f"{stem}.bin").write_bytes(encoded)
        clips[stem]=entry
        print(f"{stem:<23} {entry['family']:<18} {entry['duration']:3}f {entry['bytes']:6} bytes")
    if args.output_dir.resolve()==ANIMATIONS.resolve():
        # Keep attachment resources and their provenance as a matched set.
        # Their payload must reproduce the generator's packed-pose anchor.
        repair_attachments()
        for stem,entry in clips.items():
            if sha((ANIMATIONS/f'{stem}.bin').read_bytes())!=entry['sha256']:
                raise ValueError(f'Post-author attachment repair changed model tracks or placement: {stem}')
    coverage=[]
    for row in rows:
        entry=row|dict(disposition="authored" if row["animation"] else "intentional non-animation binding",
                      offline="generated; validation pending" if row["animation"] else "reviewed",runtime="pending")
        if row["animation"]: entry["family"]=clips[row["animation"]]["family"]
        coverage.append(entry)
    pose_book=dict(schema="gengar-ghost-pose-book-v1",source_scene=art["source_scene"],source_scene_sha256=art["source_sha256"],
                   description="Authored action-specific silhouettes and timed gestures, with attachment-safe support adaptations.",clips=clips)
    POSE_BOOK.write_text(json.dumps(pose_book,indent=2)+"\n")
    ledger=dict(schema="gengar-animation-coverage-v1",binding_count=len(rows),clip_count=len(clips),
                all_bindings_reviewed=True,all_runtime_validated=False,bindings=coverage,
                unused_source_files=sorted(set(manifest["files"])-set(grouped)),
                retained_diagnostic="ARTICULATION_TEST.bin")
    LEDGER.write_text(json.dumps(ledger,indent=2)+"\n")
    action_path=PACKAGE / "animation-actions.json"
    action_manifest=json.loads(action_path.read_text())
    action_manifest["authored_files"]=sorted(clips)
    action_manifest["root_motion_sources"]={}
    action_manifest["ghost_pose_book"]="ghost-pose-book.json"
    action_manifest["coverage_ledger"]="animation-coverage.json"
    action_manifest["generator"]="scripts/build_gengar_ghost_animations.py"
    action_manifest["flight_lifts"]=[f"FLIGHT_LIFT_{i}" for i in range(1,6)]
    action_manifest["tongue"]="Visible during forward-air and Lick animation frames 6 through 25; every authored action explicitly resets scale, and action-change cleanup hides it before charge cleanup."
    action_path.write_text(json.dumps(action_manifest,indent=2)+"\n")
    if args.quarantine_unused:
        if args.output_dir.resolve()!=ANIMATIONS.resolve(): raise ValueError("Quarantine requires canonical output directory")
        target_dir=SOURCES / "unused-installed"
        target_dir.mkdir(exist_ok=True)
        for path in ANIMATIONS.glob("*.bin"):
            if path.stem in grouped or path.stem=="ARTICULATION_TEST": continue
            if path.parent.resolve()!=ANIMATIONS.resolve() or not target_dir.resolve().is_relative_to(PACKAGE.resolve()):
                raise ValueError("Quarantine paths escaped the Gengar package")
            expected=manifest["files"].get(path.stem)
            if expected is None or sha(path.read_bytes())!=expected["sha256"]:
                raise ValueError(f"Unreferenced file has unpreserved changes: {path.name}")
            target=target_dir / path.name
            if target.exists():
                if target.read_bytes()!=path.read_bytes(): raise ValueError("Quarantine destination differs")
                path.unlink()
            else: path.rename(target)
    print(f"Built {len(clips)} authored clips covering {len(rows)} installed bindings; runtime acceptance remains pending.")


if __name__=="__main__":
    if (PACKAGE/"owned_source.json").exists():
        raise SystemExit("Owned Gengar source: use scripts/gengar/export_owned_jump_startup_v1.py; legacy regeneration refused.")
    main()
