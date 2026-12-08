"""Data-only full-body transport audit of the failed strict mapping witness."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R

WITNESS=ROOT/'artifacts/bomberman/captured-local-basis-diagnosis-20261208-v1/local-basis-witness.json'
WITNESS_SHA='507a836d578869e85289e2ae32710f401aaf5ae1749887780802da1c4ab682bf'
CAPTURE=ROOT/'artifacts/bomberman/lower-grab-matched-build-20261208-v2/capture'
DECODE=ROOT/'artifacts/bomberman/lower-grab-native-mirror-paired-preview-20261208-v1/compiled-model-decode'
OUT=ROOT/'artifacts/bomberman/captured-local-basis-geometry-review-20261208-v1'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    if OUT.exists():
        raise ValueError('Fresh artifact directory required')
    own=Path(__file__).read_bytes()
    raw=WITNESS.read_bytes()
    if digest(raw)!=WITNESS_SHA:
        raise ValueError('Exact completed four-clock witness required')
    witness=json.loads(raw)
    companion_path=WITNESS.parent/'capture-body-study.json'
    companion_raw=companion_path.read_bytes()
    if digest(companion_raw)!=witness['companion_sha256']:
        raise ValueError('Companion differs')
    companion=json.loads(companion_raw)
    protection=companion['final_protection']
    if not(len(protection['checks'])==7 and all(v is True for v in protection['checks'].values())
        and not protection['errors'] and companion['source_saved'] is False):
        raise ValueError('Original subject protections failed')
    package=CAPTURE/'package'
    f=R.native_fighter(package)
    model=R.AnimatedModel(package,DECODE,f,0)
    sprites=R.AttachedSprites(package,f)
    points=[]
    triangles=0
    for pr in model.primitives:
        if pr.variant is not None:
            continue
        triangles+=len(pr.triangles)
        for ti,tri in enumerate(pr.triangles):
            for ci,vi in enumerate(tri):
                points.append(dict(owner=int(pr.owners[vi]),point=pr.points[vi].tolist(),
                    mesh=pr.name,triangle=ti,corner=ci))
    if triangles!=286 or len(points)!=858 or len(sprites.parts)!=3:
        raise ValueError('Actual reviewed default-body/sprite domain differs')
    sprite_domain=[]
    for owner,center,pieces in sprites.parts:
        if len(pieces)!=2:
            raise ValueError('Original sprite triangle domain differs')
        sprite_domain.append(dict(owner=owner,center=center.tolist(),
            maximum_camera_plane_corner_norm=max(float(np.linalg.norm(p))for piece in pieces for p in piece[0])))
    domain=dict(schema='bomberman-default-body-and-original-sprites-transport-domain-v1',
        body_triangles=triangles,body_corner_occurrences=len(points),body_points=points,sprites=sprite_domain)
    parents=companion['effective_exporter_parents']
    results=[]
    for pose in witness['poses']:
        desired={r['bone']:np.array(r['desired_native_local'])for r in pose['rows']}
        actual={r['bone']:np.array(r['actual_exported_local'])for r in pose['rows']}
        def worlds(local):
            result={};visiting=set()
            def get(n):
                if n in visiting: raise ValueError('Cyclic source parent graph')
                if n not in result:
                    visiting.add(n);p=parents[n]
                    result[n]=get(p)@local[n] if p is not None else local[n]
                    visiting.remove(n)
                return result[n]
            for n in local:get(n)
            return result
        dw,aw=worlds(desired),worlds(actual)
        local_metrics=[]
        for n in desired:
            delta=np.abs(actual[n]-desired[n]);parent=parents[n]
            magnitude=max(1.,float(np.abs(dw[n][:3,3]).max()),
                float(np.abs(dw[parent][:3,3]).max())if parent else 0.)
            ulp=float(np.spacing(np.float32(magnitude)))
            local_metrics.append(dict(bone=n,linear_max=float(delta[:3,:3].max()),
                translation_max=float(delta[:3,3].max()),world_coordinate_magnitude=magnitude,
                Float32_world_coordinate_ULP=ulp,
                translation_ULPs=float(delta[:3,3].max())/ulp,
                proposed_translation_budget=max(2e-5,8*ulp)))
        moved=[];bounds=[]
        for item in points:
            n=f"joint_{item['owner']:02d}";p=np.array([*item['point'],1.])
            error=float(np.linalg.norm((aw[n]@p-dw[n]@p)[:3]))
            delta=aw[n]-dw[n]
            bound=float(np.linalg.norm(delta[:3,:3],2)*np.linalg.norm(p[:3])+np.linalg.norm(delta[:3,3]))
            moved.append((error,item['mesh'],item['triangle'],item['corner']))
            bounds.append((bound,n))
        sprite_metrics=[]
        def scale_x(local,n):
            # Native/source matrix columns encode positive scale. This is a
            # conservative attachment transport diagnostic, not GPU billboarding.
            value=float(np.linalg.norm(local[n][:3,0]));p=parents[n]
            return value*(scale_x(local,p)if p else 1.)
        for item in sprite_domain:
            n=f"joint_{item['owner']:02d}";p=np.array([*item['center'],1.])
            anchor=float(np.linalg.norm((aw[n]@p-dw[n]@p)[:3]))
            sx=abs(scale_x(actual,n)-scale_x(desired,n))
            sprite_metrics.append(dict(owner=item['owner'],anchor_error=anchor,
                cumulative_scale_x_error=sx,
                any_camera_rotation_corner_transport_bound=anchor+sx*item['maximum_camera_plane_corner_norm']))
        results.append(dict(native_clock=pose['native_clock'],locals=local_metrics,
            maximum_actual_body_corner_transport=max(moved),maximum_body_operator_bound=max(bounds),
            sprites=sprite_metrics,
            linear_within_unchanged2e5=all(m['linear_max']<=2e-5 for m in local_metrics),
            proposed_ULP_translation_budget_satisfied=all(m['translation_max']<=m['proposed_translation_budget']for m in local_metrics),
            geometry_within_proposed_0_01=max(max(moved)[0],max(bounds)[0],
                max(m['any_camera_rotation_corner_transport_bound']for m in sprite_metrics))<=.01))
    tracked=[WITNESS,companion_path,package/'main.bin',package/'character.bin',package/'sprites.bin',
        DECODE/'model.gltf',DECODE/'model.bin']
    report=dict(schema='bomberman-captured-body-Float32-mapping-geometry-review-v1',
        measured=True,source_author_passed=False,old_strict2e5_passed=False,
        witness_sha256=WITNESS_SHA,inputs={str(p):digest(p.read_bytes())for p in tracked},
        helper_sha256=digest(own),domain=domain,poses=results,
        proposed_contract=dict(linear_coefficient_cap=2e-5,translation='max(2e-5,8*Float32ULP(max(1,parentWorldT,childWorldT)))',
            geometry_transport_cap_native_game_units=.01,
            interpretation='Explicit proposed numerical policy, not a universal error theorem for mathutils inversion; independent geometry transport is mandatory.'),
        boundaries=['Actual default native geometry and original3 sprite attachments only; no optional Jet/model parts.',
            'Same-vertex Float64 transport and operator-norm bounds, no render/GPU/contact acceptance.',
            'Desired and actual local chains include actual common prefix exactly once.',
            'Old strict negative is preserved; no source or native packet was changed.'])
    OUT.mkdir()
    with (OUT/'mapping-geometry.json').open('x',encoding='utf-8')as out:
        json.dump(report,out,indent=2,allow_nan=False);out.write('\n')
    if Path(__file__).read_bytes()!=own or WITNESS.read_bytes()!=raw or companion_path.read_bytes()!=companion_raw:
        raise ValueError('Analysis input changed')
    print(json.dumps(dict(report=str(OUT/'mapping-geometry.json'),
        sha256=digest((OUT/'mapping-geometry.json').read_bytes()),
        poses=[dict(clock=p['native_clock'],body=p['maximum_actual_body_corner_transport'],
            operator=p['maximum_body_operator_bound'],sprite=max(s['any_camera_rotation_corner_transport_bound']for s in p['sprites']),
            maxULPs=max((m['translation_ULPs'],m['bone'])for m in p['locals']))for p in results])))


if __name__=='__main__':
    main()
