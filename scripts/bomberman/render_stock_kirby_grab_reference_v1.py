"""Actual stock Kirby->DK paired CPU views; no new frame or pose hypothesis.

Only Root runs this under the existing sole lease. Original selected geometry,
all local TRS and physical scales are read from the completed native control.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_step58_hold_frame_v1 as BASE
from scripts.bomberman import study_owned_grab_step58_head_away_v1 as CACHE

S, OWN, VIEW, ROUTE, D = BASE.S, BASE.OWN, BASE.VIEW, BASE.ROUTE, BASE.D
NATIVE = ROOT / 'artifacts/bomberman/stock-Kirby-DK-grab-reference-20261209-v2'
INPUTS = {
    'stock-Kirby-reference.json': '514e70ff0f8ba4cd1540174014be66701f1ecd34c0f9db4409cc69a7313db3d5',
    'lower-grab-control.json': 'c16f8451a3db48784e1f1f4bc9675a66d7670cf697495c1b25ef384d0d236b11',
    'actor.json': '313a00ccd263326cfbb51a1f83ab811f403c41d93044f8040a492757e4370567',
}
TICKS = (0, 3, 4, 5, 6, 7, 8)


def sha(raw): return hashlib.sha256(raw).hexdigest()
def vec(raw): return np.array(struct.unpack('>3f', bytes.fromhex(raw)))


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--capture', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root sole existing lease required')
    cap, out = OWN.chain(a.capture), OWN.chain(a.output, missing=True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own artifact output required')
    plan_raw = BASE.PLAN.read_bytes(); OWN.need(sha(plan_raw) == BASE.PLAN_SHA, 'Frozen compiled-model/readset plan required')
    plan = json.loads(plan_raw)
    watched = {ROOT/n:h for n,h in plan['input_sha256'].items()}
    watched.update({BASE.BASELINE/n:h for n,h in plan['required_cached_decode_readset'].items()})
    watched.update({ROOT/n:h for n,h in plan['helper_sha256'].items()})
    watched.update({NATIVE/n:h for n,h in INPUTS.items()})
    watched.update({BASE.PLAN:BASE.PLAN_SHA, Path(__file__):sha(Path(__file__).read_bytes())})
    watched.update({Path(BASE.__file__):'53638640620f26f7146c762d50c3b96d19193224e6153f0cf4d474a918809e75',
        Path(CACHE.__file__):'edd28b8cdf445215d1338be4e44900dffe622a722e7ff9cfa9eea9b17feee6c9',
        BASE.BASELINE/'grasp-pivot-design.json':'20875ee8cbd48fe76f19c3ea98bc616e169c8f75b762025b7391f4602746e7ae'})
    OWN.need(all(sha(f.read_bytes()) == h for f,h in watched.items()), 'Actual native/compiled-cache/helpers changed')
    for directory in (cap, NATIVE, BASE.BASELINE, ROOT/'extra_characters/Bomberman', *(f.parent for f in watched)):
        OWN.need(not(out == directory or out.is_relative_to(directory) or directory.is_relative_to(out)), 'Output overlaps protected inputs')
    reference, control, actor = (json.loads((NATIVE/n).read_bytes()) for n in INPUTS)
    OWN.need(reference['passed'] is True and reference['final_protection']['all_exact'] is True
             and control['passed'] is True and actor['passed'] is True, 'Complete original stock hold/abort required')
    OWN.need(reference['static_reference']['descriptor_count'] == 27
             and reference['static_reference']['compiled_catch']['game_joint'] == 30
             and reference['static_reference']['compiled_catch']['radius'] == 130., 'Original Kirby domain/event identity differs')
    subject = S.BASE.SUBJECT.read_subject(cap, expected_rom_sha256=plan['ROM_sha256'], expected_symbols_sha256=plan['symbols_sha256'])
    context = dict(control['subject']); stock_context = context.pop('stock_Kirby_reference')
    OWN.need(OWN.encode(context) == OWN.encode(dict(subject.report)) and
             OWN.encode(stock_context) == OWN.encode(reference['static_reference']), 'Exact current subject/stock reference join differs')
    watched.update({subject.rom_path:plan['ROM_sha256'], subject.symbols_path:plan['symbols_sha256']})
    baseline = json.loads((BASE.BASELINE/'grasp-pivot-design.json').read_bytes())
    meta = dict(owner=baseline['cases']['Kirby']['model_metadata']['target'],
                target=baseline['cases']['DK']['model_metadata']['target'])
    # Reuse each actual original target cache as a generic NativeRigidModel.
    # No Bomberman AnimatedModel/AttachedSprites are supplied to stock Kirby.
    models = {role:CACHE.meshes(BASE.BASELINE/case, subject, 'target', meta[role])
              for role,case in (('owner','Kirby'),('target','DK'))}
    rows = [r for r in control['paired_pose_snapshots'] if r['tick'] in TICKS]
    OWN.need([r['tick'] for r in rows] == list(TICKS), 'Exact precontact/Pull/three-held sample domain required')
    OWN.need(all([r['actors'][k]['kind'] for k in ('owner','target')] == [8,2] for r in rows), 'Wrong actual pair')
    counts, domain = S.domain(models, rows)
    graph, graph_info = ROUTE.observed_graph(); graph._owned_descriptor_counts = counts
    out.mkdir(); report = dict(schema='bomberman-stock-Kirby-DK-actual-native-paired-CPU-preview-v1', passed=False,
        stock_control_SHA256=INPUTS['lower-grab-control.json'], domain=domain, graph=graph_info,
        actual_local_TRS_scales_and_native_roots_unchanged=True, no_Counterfactual_or_source_pose=True,
        neutral_C0_CPU_geometry_not_RSP_GPU_or_gameplay=True, rows=[])
    try:
        prepared = []
        for row in rows:
            geometry, solids, worlds, poses = {}, {}, {}, {}
            for role,(body,sprites,fighter,metadata) in models.items():
                report['last_context'] = dict(tick=row['tick'], role=role, actual_kind=row['actors'][role]['kind'])
                pose, world, detail = ROUTE.observed_pose(graph, row['actors'][role], fighter)
                geometry[role], solids[role], _ownership = S.solid(body, pose, detail['selected_model_parts'])
                OWN.need(sprites is None, 'No custom attached sprites belong in this stock reference')
                worlds[role], poses[role] = world, pose
            owner, target = row['actors']['owner'], row['actors']['target']
            root = worlds['owner'][owner['TopN']][:3,3]
            points = {name:graph.marker(worlds['owner'], owner, game, np.zeros(3))
                      for name,game in (('FK30',30),('light17',17),('joint11',11))}
            snapshots = [x for x in control['capture_alignment_snapshots'] if x['tick'] == row['tick']]
            if snapshots:
                OWN.need(len(snapshots) == 1, 'Original Kirby reference has an unexpected nested native C9 frame')
                actual = D.affine(bytes.fromhex(snapshots[0]['matrix_after_actual_C9A38_RAW']))
                points['native30'] = actual[:3,3]
            record = dict(tick=row['tick'], phase=row['phase'],
                owner_TopN_scale=vec(owner['dobjs'][str(owner['TopN'])]['scale']).tolist(),
                target_TopN_scale=vec(target['dobjs'][str(target['TopN'])]['scale']).tolist(),
                owner_native_root=root.tolist(), logical_joint_origins_not_visible_palm_centres={k:v.tolist() for k,v in points.items()},
                solid_bounds={k:dict(min=t.min((0,1)).tolist(),max=t.max((0,1)).tolist(),triangles=len(t)) for k,t in solids.items()},
                stock_whole_body_vs_target_solid=S.SURFACE.surfaces(solids['owner'],solids['target']),
                source_or_Bomberman_contact_approval=False)
            report['rows'].append(record); prepared.append((row,geometry['owner']+geometry['target'],points))
        written = 0; bounds = {}
        for view,yaw in S.BASE.VIEWS.items():
            boxes = [VIEW.R.PV.bounds_of(g,yaw,0.) for _row,g,_points in prepared]
            bound = VIEW.R.square_bounds(np.min([x[0] for x in boxes],0),np.max([x[1] for x in boxes],0))
            bounds[view] = [x.tolist() for x in bound]; images=[]
            for row,geometry,points in prepared:
                image = VIEW.R.PV.render(geometry,yaw,640,bound)
                marks=[(n,p,(255,205,40) if n in ('FK30','native30') else (80,220,255)) for n,p in points.items()]
                image=graph.annotate(image,marks,yaw,bound,640,f'Stock Kirby t{row["tick"]} {view} ACTUAL / CPU not GPU')
                image.save(out/f'stock-Kirby-t{row["tick"]:02d}-{view}.png');images.append(image);written+=1
            VIEW.R.board(images,columns=3,width=448).save(out/f'all-seven-{view}.png')
        report.update(passed=True,actual_native_plates=written,boards=3,shared_view_bounds=bounds,
            limits=['Actual stock reference only; no source materialization, pose, facing, radius or result is substituted.',
                'Logical item/capture joint origins are annotated, not asserted to be visible palm/glove centres.',
                'Whole-body crossing metrics are diagnostics for the stock reference, not automatic acceptance or rejection of any new Hero hold.',
                'Observed compiled DL routes only; an unsupported selected part must fail rather than use default geometry.',
                'Neutral C0 CPU materials omit live material/expression events; no native draw, RSP/RDP, GPU or gameplay proof.'])
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        checks = {str(f):sha(f.read_bytes()) == h for f,h in watched.items()}
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        (out/'stock-native-pair-preview.json').write_bytes(OWN.encode(report))
        OWN.need(all(checks.values()), 'Frozen native/model/source/helper inputs changed')
    print(json.dumps(dict(passed=report['passed'],plates=report.get('actual_native_plates'),boards=report.get('boards'),source_or_contact_approval=False)))


if __name__ == '__main__': main()
