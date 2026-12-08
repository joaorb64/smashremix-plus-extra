"""Paired CPU contact inspection from completed, passive V4 native snapshots.

Run only through the coordinator's existing resource lease. This does not run a
CPU, sample an Action, update a cache, or reproduce native display submission.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import export_model as EX
from scripts.bomberman import render_preview as R
from scripts.bomberman import lower_grab_compiled_subject_v2 as SUBJECT
from scripts.bomberman import hurt_audio_contract_v2 as V2

SCHEMA = 'bomberman-observed-paired-native-graph-cpu-contact-preview-v1'
VIEWS = {'front': 0., 'side': math.pi / 2, 'three-quarter': math.pi / 4}
TICKS = (0, 5, 6, 7, 17, 18, 20)
HELPERS = (__file__, 'scripts/bomberman/render_preview.py',
    'scripts/bomberman/lower_grab_compiled_subject_v2.py',
    'scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/ssb64_model/model_files.py', 'scripts/ssb64_model/export_model.py',
    'scripts/ssb64_model/preview.py')


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def path(value, missing=False):
    p = Path(value)
    return V2.chain(p if p.is_absolute() else Path.cwd() / p, missing=missing)


def inventory(folder, maximum=2048):
    return {name: sha(raw) for name, raw in V2.snapshot(folder, maximum).items()}


def vector(raw):
    value = np.array(struct.unpack('>3f', bytes.fromhex(raw)), dtype=float)
    need(np.isfinite(value).all(), 'Nonfinite captured TRS')
    return value


def graph_pose(actor, fighter):
    """Column-vector T*Rz*Ry*Rx*S, actual parent chain and TopN exactly once.

    Unused absent descriptor slots receive internal identity placeholders only;
    callers must reject any geometry/sprite/marker that would use one.
    """
    slots = actor['joint_slots32']
    need(len(slots) == 32 and slots[0] == actor['TopN'], 'Actual slot0/TopN identity required')
    objects = actor['dobjs']
    nodes = {int(key): value for key, value in objects.items()}
    need(len(nodes) <= 64 and actor['TopN'] in nodes, 'Bounded captured graph required')
    locals_, scales, parent = {}, {}, {}
    for at, row in nodes.items():
        raw = bytes.fromhex(row['header88'])
        need(len(raw) == 0x88 and row['address'] == at
             and struct.unpack_from('>I', raw, 4)[0] == actor['gobj'], 'Captured DObj ownership differs')
        read = lambda off: struct.unpack_from('>I', raw, off)[0]
        need(read(0x14) == row['parent14'] and read(0x10) == row['child10']
             and read(0x50) == row['directDL50'] and read(0x54) == row['flags54']
             and read(0x80) == row['MObj80'] and read(0x84) == row['Parts'],
             'Captured raw/header field disagreement')
        need(raw[0x1C:0x28].hex() == row['translate']
             and raw[0x30:0x3C].hex() == row['rotate']
             and raw[0x40:0x4C].hex() == row['scale'], 'Captured TRS field disagreement')
        t, r, s = (vector(row[name]) for name in ('translate', 'rotate', 'scale'))
        need(np.all(np.abs(s) > 1e-12), 'Collapsed captured scale unsupported in this inspection')
        matrix = np.eye(4)
        matrix[:3, :3] = R.MF.rot_zyx(*r) * s
        matrix[:3, 3] = t
        locals_[at], scales[at], parent[at] = matrix, s[0], row['parent14']
    need(parent[actor['TopN']] == 1, 'Observed TopN parent sentinel differs')
    worlds, cumulative_x, visiting = {}, {}, set()
    def visit(at):
        need(at in nodes and at not in visiting, 'Missing/cyclic observed ancestor')
        if at in worlds:
            return worlds[at]
        visiting.add(at)
        p = parent[at]
        if at == actor['TopN']:
            world, sx = locals_[at], scales[at]
        else:
            need(p not in (0, 1), 'Unexpected second observed root')
            world, sx = visit(p) @ locals_[at], cumulative_x[p] * scales[at]
        worlds[at], cumulative_x[at] = world, sx
        visiting.remove(at)
        return world
    for at in nodes:
        visit(at)
    body, xscale, missing, route = [], [], [], []
    base = actor['model_base']
    need(isinstance(base, int) and base > 0 and actor['model_base_File_status_candidates'] == [base],
         'Unique actual model File publication is required')
    joints = fighter.details['hi']['joints']
    need(len(joints) == 25, 'Exact actual 25-descriptor model required')
    for joint in joints:
        game, at = joint.index + 4, slots[joint.index + 4]
        if not at:
            need(joint.dl is None, 'Absent native slot owns default geometry')
            body.append(np.eye(4)); xscale.append(1.); missing.append(joint.index)
            continue
        need(at in worlds, 'Indexed native DObj missing from captured graph')
        if joint.parent is not None:
            need(parent[at] == slots[joint.parent + 4], 'Observed body ancestry differs from actual model')
        expected = 0 if joint.dl is None else base + joint.dl
        need(nodes[at]['directDL50'] == expected, 'Unsupported current alternate/direct DL route at game' + str(game))
        # Do not infer native hidden-bit traversal behavior or force visibility.
        need(nodes[at]['flags54'] == 0, 'Nonzero captured DObj flags require separate native draw interpretation')
        body.append(worlds[at]); xscale.append(cumulative_x[at])
        route.append(dict(game=game, DObj=at, directDL=expected))
    info = dict(slot0=slots[0], slot2=slots[2], slot4=slots[4],
        slot2_equals_TopN_child10=slots[2] == nodes[actor['TopN']]['child10'],
        absent_unused_descriptor_indices=missing, default_routes=route,
        actual_TopN_TRS={k:nodes[actor['TopN']][k] for k in ('translate','rotate','scale')},
        actual_TopN_scale_applied_once=True, extra_Main_Size_or_source_prefix_applied=False)
    return (np.array(body), np.array(xscale)), worlds, info


def marker(worlds, actor, game, local):
    at = actor['joint_slots32'][game]
    need(at and at in worlds, 'Required observed marker joint is absent: ' + str(game))
    return (worlds[at] @ np.r_[local, 1.])[:3]


def shifted(tris, origin):
    return [(tri[0] - origin, *tri[1:]) for tri in tris]


def annotate(image, points, yaw, bounds, size, title):
    image = image.convert('RGB')
    draw = ImageDraw.Draw(image)
    lo, hi = bounds
    scale = (size - 16) / max(hi[0] - lo[0], hi[1] - lo[1])
    for name, point, color in points:
        projected = point @ R.PV.rotation(yaw, 0.).T
        x, y = (projected[0] - lo[0]) * scale + 8, (hi[1] - projected[1]) * scale + 8
        draw.ellipse((x-3, y-3, x+3, y+3), fill=color, outline='white')
        draw.text((x+5, y), name, fill=color)
    plate = Image.new('RGB', (image.width, image.height + 34), (20,20,20))
    plate.paste(image, (0,34))
    d = ImageDraw.Draw(plate)
    d.text((5,3), title, fill='white')
    d.text((5,18), 'Derived CPU / neutral C0 face0 / NOT GPU', fill=(255,210,80))
    return plate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('capture','predecessor-source','study','packets','snapshots','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('expected-rom-sha256','expected-symbols-sha256','snapshot-sha256'):
        parser.add_argument('--'+name, required=True)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole coordinator lease required')
    capture, predecessor, study, packets, snapshots, out = (
        path(args.capture), path(args.predecessor_source), path(args.study), path(args.packets),
        path(args.snapshots), path(args.output, True))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own artifact output required')
    for protected in (capture, predecessor, study, packets, snapshots.parent, ROOT/'extra_characters/Bomberman'):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)), 'Output overlaps input')
    raw = snapshots.read_bytes()
    need(len(raw) <= 64*1024*1024 and sha(raw) == args.snapshot_sha256, 'Exact bounded completed V4 receipt required')
    receipt = json.loads(raw)
    need(receipt['schema'] == 'bomberman-matched277-private-R30-native-control-v4'
         and receipt['passed'] is True and receipt['status'] == 'POSITIVE_NATIVE_R30_CAPTURE_HOLD_ABORT',
         'Completed positive native V4 required; partial snapshots are not accepted')
    subject = SUBJECT.read_subject(capture, predecessor_source=predecessor, study=study, packets=packets,
        expected_rom_sha256=args.expected_rom_sha256, expected_symbols_sha256=args.expected_symbols_sha256)
    need(receipt['subject'] == dict(subject.report), 'Snapshot/compiled subject differs')
    actor_raw = path(snapshots.parent/'actor.json').read_bytes()
    need(sha(actor_raw) == receipt['actor_sha256'] and json.loads(actor_raw)['passed'] is True,
         'Matching complete native actor receipt required')
    rows = receipt['paired_pose_snapshots']
    need(tuple(row['tick'] for row in rows) == TICKS, 'Exact seven coherent post-GC snapshots required')
    package = path(capture/'package')
    protected_folders = (capture/'inputs', package, predecessor)
    protected = {str(p):inventory(p) for p in protected_folders}
    build = json.loads(path(capture/'build.json').read_bytes())
    helper_paths = {path(ROOT/name) for name in (*build['helpers'], *HELPERS,
        'scripts/bomberman/probe_native_lower_grab_control_v4.py')}
    helper_hashes = {str(p):sha(p.read_bytes()) for p in helper_paths}
    need(receipt['adapter']['helper_sha256'] == helper_hashes[str(path(ROOT/'scripts/bomberman/probe_native_lower_grab_control_v4.py'))],
         'Actual snapshot producer bytes differ')
    watched = {snapshots:sha(raw), path(snapshots.parent/'actor.json'):sha(actor_raw),
        subject.rom_path:args.expected_rom_sha256, subject.symbols_path:args.expected_symbols_sha256}
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema=SCHEMA, passed=False, visual_contact_accepted=False, installed=False,
        native_GPU_or_live_gameplay_accepted=False, snapshot_sha256=sha(raw),
        rom_sha256=args.expected_rom_sha256, symbols_sha256=args.expected_symbols_sha256,
        helper_sha256=helper_hashes, actor_snapshot_count=len(rows), frames=[],
        limits=['CPU Float64 T*Rz*Ry*Rx*S of captured local channels; not RSP/native draw matrices.',
            'Actual TopN scale is applied exactly once. No source animation, physics or placement is synthesized.',
            'Neutral C0/face0 decoder materials; actual per-MObj runtime material state is not captured.',
            'Attached billboard geometry is reconstructed from the exact resource and observed attachment graph.',
            'Billboard orientation follows the diagnostic camera; native sprite GObj transforms are not captured.',
            'Markers are joint/local-point proxies; they are not visible mesh contact or GPU validation.'])
    try:
        main_id, model_id = subject.report['Main_file_id'], subject.report['model_file_id']
        main_entry, model_entry = subject.table[main_id], subject.table[model_id]
        need(not model_entry.idx, 'External model dependencies need an explicit current decoder mapping')
        main_bytes, model_bytes = (bytes(e.extract('data')) for e in (main_entry,model_entry))
        need(main_bytes == (package/'main.bin').read_bytes() and model_bytes == (package/'character.bin').read_bytes(),
             'Decode must use the actual processed/compiled pair, not raw source Main/model')
        head = lambda x: x if x is not None else 0x3FFFC
        fighter = R.MF.load(package/'main.bin',package/'character.bin',
            head(main_entry.tbl),head(main_entry.res),head(model_entry.tbl))
        decode = out/'compiled-model-decode'
        EX.Exporter(fighter, str(decode), 1).run()
        model, sprites = R.AnimatedModel(package,decode,fighter,0), R.AttachedSprites(package,fighter)
        used = {int(i) for pr in model.primitives if pr.variant is None for i in pr.owners}
        used.update(joint for joint, _center, _pieces in sprites.parts)
        reference_identity = None
        prepared = []
        origin = None
        for row in rows:
            need(row['completed_native_GC_update'] is True and row['examined_FP_joint_slots'] == 32
                 and row['native_RAM_or_result_modified'] is False and row['native_call_added'] is False,
                 'Coherent passive snapshot contract differs')
            identities, actors, infos = {}, {}, {}
            for role in ('owner','target'):
                actor = row['actors'][role]
                identities[role] = [actor[k] for k in ('gobj','FP','kind','playernum','TopN')]
                need(actor['kind'] == subject.report['fighter_id'] and actor['model_file_id'] == model_id,
                     'This bounded renderer requires the actual Bomberman mirror pair')
                pose, worlds, info = graph_pose(actor, fighter)
                need(not used.intersection(info['absent_unused_descriptor_indices']), 'Geometry depends on an absent observed slot')
                if origin is None:
                    origin = worlds[actor['TopN']][:3,3].copy()
                hand = marker(worlds,actor,16,[3.,2.,1.])
                heavy = marker(worlds,actor,28,[0.,0.,0.]) if actor['joint_slots32'][28] else None
                actors[role] = (pose, worlds, hand, heavy)
                infos[role] = dict(**info, status=actor['status'], motion=actor['motion'],
                    clock_word=actor['clock_word'], hand16_local3_2_1_world=hand.tolist(),
                    capture_joint28_world=heavy.tolist() if heavy is not None else None)
            need(identities['owner'][:2] != identities['target'][:2], 'Distinct native participants required')
            reference_identity = reference_identity or identities
            need(identities == reference_identity, 'Participant generation changed between snapshots')
            meshes = {role:model.geometry(data[0],0,{}) for role,data in actors.items()}
            prepared.append((row,actors,meshes,infos))
        view_data, bounds = {}, {}
        for view,yaw in VIEWS.items():
            frames = []
            for row,actors,meshes,infos in prepared:
                triangles = []
                for role,data in actors.items():
                    triangles += meshes[role] + sprites.geometry(data[0],yaw)
                frames.append(shifted(triangles,origin))
            lowhigh = [R.PV.bounds_of(tris,yaw,0.) for tris in frames]
            bounds[view] = R.square_bounds(np.min([b[0] for b in lowhigh],axis=0),np.max([b[1] for b in lowhigh],axis=0))
            view_data[view] = frames
        for index,(row,actors,meshes,infos) in enumerate(prepared):
            entry = dict(tick=row['tick'], phase=row['phase'], actors=infos, views={})
            points = [('OH',actors['owner'][2]-origin,(255,70,70)),
                      ('TH',actors['target'][2]-origin,(60,180,255))]
            if actors['owner'][3] is not None:
                points.append(('OA',actors['owner'][3]-origin,(255,210,30)))
            for view,yaw in VIEWS.items():
                image = R.PV.render(view_data[view][index],yaw,512,bounds[view])
                image = annotate(image,points,yaw,bounds[view],512,f't{row["tick"]} {view} {row["phase"]}')
                filename = f't{row["tick"]:02d}-{view}.png'
                image.save(out/filename)
                entry['views'][view] = filename
            entry['body_triangle_counts'] = {role:len(tris) for role,tris in meshes.items()}
            report['frames'].append(entry)
        for view in VIEWS:
            images = [Image.open(out/f['views'][view]).convert('RGB') for f in report['frames']]
            R.board(images,columns=4,width=384).save(out/f'all-seven-{view}.png')
        report.update(passed=True, fixed_origin_world=origin.tolist(),
            fixed_camera_bounds={v:[a.tolist() for a in b] for v,b in bounds.items()},
            Main_file=dict(file_id=main_id,sha256=sha(main_bytes),bytes=len(main_bytes),internal_head=main_entry.tbl,external_head=main_entry.res),
            model_file=dict(file_id=model_id,sha256=sha(model_bytes),bytes=len(model_bytes),internal_head=model_entry.tbl,external_head=model_entry.res),
            decode_payloads=inventory(decode), marker_legend={'OH':'owner hand16 local(3,2,1)',
                'TH':'target hand16 local(3,2,1)','OA':'owner capture joint28 origin'})
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        checks = {str(p):inventory(p)==before for p,before in protected.items()}
        checks.update({str(p):sha(p.read_bytes())==digest for p,digest in watched.items()})
        checks.update({str(p):sha(Path(p).read_bytes())==digest for p,digest in helper_hashes.items()})
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        (out/'paired-preview.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        need(all(checks.values()), 'Input/helper protection failed')
    print(json.dumps(dict(passed=report['passed'],frames=len(report['frames']),output=str(out))))


if __name__ == '__main__':
    main()
