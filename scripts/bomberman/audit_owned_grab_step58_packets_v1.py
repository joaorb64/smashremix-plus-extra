"""Private new2-only source/linear16 transport audit, no native credit."""
import json
import struct
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import model_files as MF
from scripts.bomberman.prepare import load_folder
from scripts.bomberman.grab_fractional_decoder_v1 import quarter_values
from scripts.bomberman import grab_step58_roles_v1 as ROLES


def worlds(f, values, sample=None):
    result = []
    for j in f.details['hi']['joints']:
        if sample is None:
            m = np.asarray(values[f'joint_{j.index:02d}'], dtype=float)
        else:
            v = JA.rest_values(j)
            for key, sequence in values.get(f'joint_{j.index:02d}', {}).items(): v[key] = sequence[sample]
            m = np.eye(4); m[:3, :3] = MF.rot_zyx(v['rx'], v['ry'], v['rz']) * [v['sx'], v['sy'], v['sz']]
            m[:3, 3] = [v['tx'], v['ty'], v['tz']]
        result.append(m if j.parent is None else result[j.parent] @ m)
    return result


def words(f, values, i):
    result = {}
    for j in f.details['hi']['joints']:
        v = JA.rest_values(j)
        v.update({k: seq[i] for k, seq in values.get(f'joint_{j.index:02d}', {}).items()})
        result[j.index] = {k: struct.pack('>f', float(v[k])).hex() for k in JA.EDITABLE}
    return result


def audit(stage, work, scene_sha, parent):
    f = load_folder(stage)
    if FT.joint_order(f, ROLES.FLAGS) != list(range(4, 29)) or len(f.details['hi']['joints']) != 25:
        raise ValueError('Actual grab25 flags/domain differs')
    source = json.loads((work/'step-quarter-local.json').read_bytes())
    if source['scene_sha256'] != scene_sha or len(source['rows']) != 162:
        raise ValueError('Actual fresh58 source162 quarters required')
    geo, _ = MF.decode_model(f, f.details['hi']['joints'], f.details['hi']['mobjs'],
        [(j.index, j.dl) for j in f.details['hi']['joints'] if j.dl is not None])
    if len(geo.tris) != 286: raise ValueError('Actual preserved286 native body required')
    points = {}
    for tri in geo.tris:
        for owner, point, *_ in tri.corners: points.setdefault(owner, set()).add(tuple(float(x) for x in point))
    points = {o: np.column_stack((list(v), np.ones(len(v)))).T for o, v in points.items()}
    report = dict(schema='bomberman-private58-new2-linear16-quarter-transport-v1', passed=False,
        flags=ROLES.FLAGS, native_game_domain=list(range(4, 29)), rows=[], animations={}, active_plateau=[], joins=[], protected_endpoints=[],
        native_or_AObj_or_heap_or_GPU_or_contact_accepted=False)
    poses = {}; qvalues = {}
    try:
        for slot, (parent_slot, _marker, ticks, _status) in ROLES.VARIANTS.items():
            raw = (stage/'animations'/ROLES.FILES[slot]).read_bytes()
            loaded = FT.load(f, raw, flags=ROLES.FLAGS)
            if loaded['note'] is not None or loaded['entries'] != 25 or loaded['frames'] != ticks + 1 or loaded['loop']:
                raise ValueError('New finite grab25 stream differs: ' + slot)
            values, proof = quarter_values(f, raw, ROLES.FLAGS, ticks); qvalues[slot] = values
            old = FT.load(f, parent['animations/' + parent_slot + '.bin'], flags=ROLES.FLAGS)
            records = [r for r in source['rows'] if r['slot'] == slot]
            if [r['clock'] for r in records] != [q / 4 for q in range(ticks * 4 + 1)]:
                raise ValueError('Complete ordered fresh source quarters required')
            poses[slot] = []
            for q, row in enumerate(records):
                a, b = worlds(f, row['source_local']), worlds(f, values, q)
                error = 0.; packed_floor = float('inf')
                for owner, vertices in points.items():
                    error = max(error, float(np.max(np.abs(((a[owner] - b[owner]) @ vertices)[:3]))))
                    packed_floor = min(packed_floor, float(np.min((b[owner] @ vertices)[1])))
                sprite_error = 0.; glove = None
                for sprite in row['source_sprite_vertices']:
                    owner = sprite['owner']; vertices = np.column_stack((sprite['points'], np.ones(len(sprite['points'])))).T
                    transported = b[owner] @ np.linalg.inv(a[owner]) @ vertices
                    sprite_error = max(sprite_error, float(np.max(np.abs(transported[:3] - vertices[:3]))))
                    if owner == 12: glove = np.mean(vertices[:3], axis=1)
                if glove is None: raise ValueError('Actual source right-glove vertices missing')
                heavy = float(np.max(np.abs(a[24][:3, 3] - b[24][:3, 3])))
                anchor = float(np.linalg.norm(a[24][:3, 3] - glove))
                full_anchor = slot == 'GRAB_PULL_STEP_RESEARCH_V1' or 8 <= row['clock'] <= 11
                observation = dict(slot=slot, clock=row['clock'], body286_transport_error=error,
                    actual_three_source_sprite_transport_error=sprite_error, heavy_origin_error=heavy,
                    source_heavy_to_actual_glove_distance=anchor, source_solid_min_y=row['actual_evaluated_solid_min_y'],
                    packed_solid_min_y=packed_floor, full_anchor_required=full_anchor)
                report['rows'].append(observation)
                if max(error, sprite_error, heavy) > 2 or min(row['actual_evaluated_solid_min_y'], packed_floor) < -2 or (full_anchor and anchor > 2):
                    raise ValueError('New2 quarter body/sprite/floor/heavy transport exceeds unchanged2-unit policy')
                poses[slot].append((a, b))
            for tick in range(ticks + 1):
                new_words, old_words = words(f, values, tick * 4), words(f, old['values'], tick)
                if any(new_words[j][k] != old_words[j][k] for j in new_words for k in ('sx', 'sy', 'sz')):
                    raise ValueError('New packet scale words differ from retained parent')
                if new_words[0] != old_words[0]: raise ValueError('New packet root0 words differ from retained parent')
            report['animations'][slot] = dict(bytes=len(raw), frames=loaded['frames'], entries=loaded['entries'],
                quarter_decoder=proof, decoded_scale_and_root0_words_preserved=True)
        slot = 'GRAB_STEP_RESEARCH_V1'
        for q in range(32, 45):
            local_exact = words(f, qvalues[slot], q) == words(f, qvalues[slot], 32)
            source_error = max(float(np.max(np.abs(a-b))) for a,b in zip(poses[slot][q][0], poses[slot][32][0]))
            position_error = max(float(np.max(np.abs(a[:3,3]-b[:3,3]))) for a,b in zip(poses[slot][q][1], poses[slot][32][1]))
            report['active_plateau'].append(dict(clock=q/4, all25_local_words_exact=local_exact,
                source_all25_matrix_error=source_error, packed_all25_position_error=position_error))
            if not local_exact or source_error > 2e-5 or position_error != 0:
                raise ValueError('Exact8..11 active source/decoded-word/position plateau differs')
        for left, right in (((slot, 8), (slot, 11)), ((slot, 8), ('GRAB_PULL_STEP_RESEARCH_V1', 0))):
            aa, ab = poses[left[0]][left[1]*4]; ba, bb = poses[right[0]][right[1]*4]
            source_error = max(float(np.max(np.abs(x-y))) for x,y in zip(aa,ba))
            packed_error = max(float(np.max(np.abs(((ab[o]-bb[o])@v)[:3]))) for o,v in points.items())
            heavy_error = float(np.max(np.abs(ab[24][:3,3]-bb[24][:3,3])))
            report['joins'].append(dict(left=left,right=right,source_all25_error=source_error,
                packed_body_error=packed_error,packed_heavy_error=heavy_error))
            if source_error > 2e-5 or max(packed_error,heavy_error) > 2:
                raise ValueError('New source/packed active-Pull join differs')
        for slot, tick in (('GRAB_STEP_RESEARCH_V1',0),('GRAB_STEP_RESEARCH_V1',28),('GRAB_PULL_STEP_RESEARCH_V1',12)):
            parent_slot = ROLES.VARIANTS[slot][0]
            old = FT.load(f,parent['animations/'+parent_slot+'.bin'],flags=ROLES.FLAGS)
            old_words,new_words = words(f,old['values'],tick),words(f,qvalues[slot],tick*4)
            old_world,new_world = worlds(f,old['values'],tick),poses[slot][tick*4][1]
            report['protected_endpoints'].append(dict(slot=slot,clock=tick,
                decoded_local_word_differences=[dict(joint=j,channel=k,old=old_words[j][k],new=new_words[j][k])
                    for j in old_words for k in JA.EDITABLE if old_words[j][k]!=new_words[j][k]],
                packed_body_difference_from_retained_parent=max(float(np.max(np.abs(((old_world[o]-new_world[o])@v)[:3])))for o,v in points.items()),
                packed_heavy_difference_from_retained_parent=float(np.max(np.abs(old_world[24][:3,3]-new_world[24][:3,3])))))
        report.update(passed=True, quarters=162, integer_poses=42, solid_triangles=286,
            source_sprite_owners=[6,8,12], max_body_or_sprite_error=max(max(r['body286_transport_error'],r['actual_three_source_sprite_transport_error']) for r in report['rows']))
        return report
    finally:
        (work.parent/'step58-quarter-audit.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
