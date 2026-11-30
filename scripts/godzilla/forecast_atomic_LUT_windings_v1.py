"""Finite GROUND0 Euler winding measurement from saved actual native caches.

No CPU, packet, Main, source, model, scale or cache writes. The two new leg
roles are a separately declared possible animation-domain change, not adoption.
"""
import argparse
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
from scripts.godzilla import atomic_coherent_data_v1 as D

EXPLICIT = (2,3,4,7,8,11,12,15)
NEW_NULL = (18,23)
NODES = EXPLICIT+NEW_NULL
PROTECTED = (0,1,5,14,17,22,27)
PAIR_SHA = 'd588884d3ff0b41642e7e7beccf7aa9762cac855fb851a0cf828c81df50c1320'
ATTR_SHA = '66d6dd9d90121758a344ca786299bfe55153788f8409ed94dda98db3e520540b'
DELTA = 0x80084620
LOOKUP_RANGES = ((0x800C7840,0x800C793C),(0x800D4CA0,0x800D5CA0),(0x800D5E60,0x800D5E6C))
LOOKUP_SHA = ('07f08ffa300527d379bbafb67d1c25f21fcec0d4389495bae4af601c91b0db20',
              '926011ac7b1ae378cc87bd4cfee36388cbc9338106744efb41b394f096c893c0',
              '62ae1a0eaf5a0f3664673982dd80fc57797172d6fd9be7f90fee69bd8faaaebf')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def words(values):return np.asarray(values,dtype=np.float32).view(np.uint32).tolist()


class PrimaryLookup:
    def __init__(self, rom):
        for (lo, hi), expected in zip(LOOKUP_RANGES, LOOKUP_SHA):
            D.need(hashlib.sha256(rom[lo-DELTA:hi-DELTA]).hexdigest() == expected,
                   'Original ovl0 lookup text/table/literals changed')
        self.table = np.asarray(struct.unpack_from('>1024f', rom, 0x800D4CA0-DELTA), dtype=np.float32)
        self.factor, self.quarter, self.cosfactor = struct.unpack_from('>3f', rom, 0x800D5E60-DELTA)

    def value(self, angle, cosine=False):
        a = np.float32(angle)
        if cosine:
            a = np.float32(a + self.quarter)
        index = math.trunc(float(np.float32(a * np.float32(self.cosfactor if cosine else self.factor)))) & 0xFFF
        entry = 0x3FF-(index & 0x3FF) if index & 0x400 else index & 0x3FF
        value = np.float32(-self.table[entry] if index & 0x800 else self.table[entry])
        return value, dict(index4096=index, table_index1024=entry, value=float(value))


def local_matrix(values, lookup=None):
    """Primary gmCollisionTransformMatrixAll, explicit Float32 operations."""
    v = np.asarray(values, dtype=np.float32)
    if lookup:
        s = [lookup.value(a)[0] for a in v[:3]]
        c = [lookup.value(a, True)[0] for a in v[:3]]
    else:
        s, c = np.sin(v), np.cos(v)
    sx, sy, sz = s[:3]; cx, cy, cz = c[:3]
    m = np.eye(4, dtype=np.float32)
    m[:3, :3] = [[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz],
                   [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz],
                   [-sy, sx*cy, cx*cy]]
    for col in range(3):
        if v[6+col] != 1:
            m[:3, col] *= v[6+col]
    m[:3, 3] = v[3:6]
    return m.astype(float)



def chains(graph, owners):
    result = {}
    for body in sorted(set(map(int,owners))):
        game,chain = body+4,[]
        while True:
            D.need(game not in chain and str(game) in graph,'Actual complete acyclic Godzilla parent chain')
            chain.append(game)
            parent = graph[str(game)]['parent']
            if parent == 'GObj-root':
                D.need(game == 0,'Actual TopN terminal required')
                break
            D.need(type(parent) is int,'No inferred source/reference parent')
            game = parent
        result[body] = chain
    return result


def cloud(local, chain_map, owners, points):
    """Primary D3C0 per-ancestor arithmetic, derived only; no CPU entry credit."""
    out = np.empty((len(points),3),dtype=np.float32)
    for body,chain in chain_map.items():
        selected = np.flatnonzero(owners == body)
        if not len(selected):continue
        value = np.asarray(points[selected],dtype=np.float32)
        for game in chain:
            m = np.asarray(local[game],dtype=np.float32)
            old = value
            value = np.column_stack([np.add(m[c,3],np.add(np.add(
                np.multiply(m[c,0],old[:,0],dtype=np.float32),
                np.multiply(m[c,1],old[:,1],dtype=np.float32),dtype=np.float32),
                np.multiply(m[c,2],old[:,2],dtype=np.float32),dtype=np.float32),dtype=np.float32)
                for c in range(3)])
        out[selected] = value
    return out


def continuous(values, graph, owners, points):
    local,world = {},{}
    for game,v in values.items():
        m = np.eye(4);m[:3,:3] = MF.rot_zyx(*v[:3])*v[6:9];m[:3,3] = v[3:6]
        local[game] = m
    def at(game):
        if game not in world:
            parent = graph[str(game)]['parent']
            world[game] = local[game] if parent == 'GObj-root' else at(parent)@local[game]
        return world[game]
    output = np.empty((len(points),3))
    for body in sorted(set(map(int,owners))):
        k = np.flatnonzero(owners == body);m = at(body+4)
        output[k] = points[k]@m[:3,:3].T+m[:3,3]
    return output


def run(ready, output, save):
    for table in ('helper_sha256','actual_input_RAW_sha256'):
        for name,digest in ready[table].items():D.need(sha(ROOT/name)==digest,'Exact winding subject changed: '+name)
    subjects = ready['actual_subjects']
    def subject(name):
        item=subjects[name];D.need(isinstance(item,dict)and sha(ROOT/item['path'])==item['sha256'],
                                 'Actual winding authority held or changed: '+name)
        return ROOT/item['path']
    pair_path,root_path = subject('pair'),subject('root')
    D.need(sha(pair_path)==PAIR_SHA and sha(subject('attribution'))==ATTR_SHA,'Actual completed pair/attribution')
    pair,root = read(pair_path),read(root_path)
    D.need(pair['measurements_completed'] and not pair['pass_bounded_native_pair'] and
           [r['detail']for r in pair['cases']]==[1,2] and pair['actual_point_entries']==5948 and
           root['schema']=='godzilla-root-native-pair-GROUND0-winding-review-v1' and
           root['actual_native_pair_sha256']==PAIR_SHA and root['actual_saved_attribution_sha256']==ATTR_SHA and
           root['accepted_for_sourceGROUND0_bounded_Euler_winding_measurement_only'] and
           not root['candidate_native_packet_Main_model_source_Size_or_full578_accepted'],
           'Root authorizes only finite sourceGROUND0 numerical representation measurement')
    with np.load(subject('pair_npz'),allow_pickle=False)as z:
        packed_actual=z['detail1_packed_model'].astype(np.float32);float_actual=z['detail1_floating_model'].astype(np.float32)
        owners=z['detail1_owners'].copy();indices=z['detail1_packed_source_vertex_indices'].copy();source=z['detail1_source_world'].copy()
        for key in ('packed_model','floating_model','owners','packed_source_vertex_indices','source_world'):
            D.need(np.array_equal(z['detail1_'+key],z['detail2_'+key]),'Both actual detail clouds must agree exactly')
    with np.load(subject('corner_npz'),allow_pickle=False)as z:
        D.need(np.array_equal(owners,z['owners'])and np.array_equal(indices,z['source_vertex_indices']),
               'Actual stored-model/source corner identity')
        q=z['original_packed_local'].copy();points=z['original_float_local'].copy()
    with np.load(subject('transport_npz'),allow_pickle=False)as z:
        D.need(np.array_equal(source,z['source_world'][0]),'Exact authored sourceGROUND0 world reference')
        target=z['native_target_world'][0].copy()
    D.need(owners.shape==(1800,)and points.shape==q.shape==(1800,3)and source.shape==(1094,3)and
           len(set(owners))==20 and set(indices)==set(range(1094))and target.shape==(28,4,4),
           'Complete1094/1800/20 owner source0 domain; no selected point extrapolation')
    graph=pair['cases'][0]['state_after_points']['graph'];D.need(graph['is_use_animlocks_bit']is False and
        graph['motion_flags']==8 and set(graph['nodes'])=={str(x)for x in[0,*range(4,9),*range(10,31),32,33,34,35]},
        'Exact actual Godzilla graph/domain, never borrowed T graph acceptance')
    graph=graph['nodes'];chain_map=chains(graph,owners);used={g for c in chain_map.values()for g in c}
    values={int(g):np.asarray(row['local_TRS_words'],dtype=np.uint32).view(np.float32).copy()for g,row in graph.items()}
    lookup=PrimaryLookup(subject('ROM').read_bytes())
    calibrated={};cache_controls=[]
    for game in sorted(used):
        node=graph[str(game)];D.need(node['native_transform_mode']in(1,3)and node['native_transform_aux_word']==0,
                                  'Only actual populated native local-cache words can calibrate')
        actual=np.asarray(node['native_local_matrix_words'],dtype=np.uint32).view(np.float32).reshape(4,4)[:,:3].T
        predicted=local_matrix(values[game],lookup)[:3,:].astype(np.float32)
        D.need(np.array_equal(actual.view(np.uint32),predicted.view(np.uint32)),
               'Every used primary-LUT local cache must match captured words before winding')
        matrix=np.eye(4,dtype=np.float32);matrix[:3,:]=actual;calibrated[game]=matrix
        cache_controls.append(dict(game=game,body=game-4,original_mode=node['native_transform_mode'],all12_words_exact=True))
    unique_points=np.empty((1094,3));unique_owners=np.empty(1094,int)
    for corner,vertex in enumerate(indices):unique_points[vertex]=points[corner];unique_owners[vertex]=owners[corner]
    baseline_p=cloud(calibrated,chain_map,owners,q)
    baseline_f=cloud(calibrated,chain_map,unique_owners,unique_points)
    D.need(np.array_equal(baseline_p.view(np.uint32),packed_actual.view(np.uint32))and
           np.array_equal(baseline_f.view(np.uint32),float_actual.view(np.uint32)),
           'Exact saved native whole-cloud replay required; no guessed matrix/point reference')
    anatomy=D.anatomy();foot=np.isin(indices,anatomy['foot_indices']);D.need(foot.any(),'Actual selected source foot IDs')
    expected=source[indices];base_continuous=2.5*continuous(values,graph,owners,points)
    payload=read(subject('payload'));D.need(len(payload['joints'])==28,'Actual own28 source/profile mapping')
    for body in NEW_NULL:
        node=graph[str(body+4)];D.need(not node['is_have_anim']and not node['AObjs']and node['script_cursor']==0 and
            body not in PROTECTED and body not in EXPLICIT,'Explicit original NULL versus new possible program domain')
    choices=tuple(itertools.product((-1,0,1),repeat=3));memo={};records=[]
    current={body:(0,0,0)for body in NODES}
    def evaluate(windings):
        key=tuple(windings[b]for b in NODES)
        if key in memo:return memo[key]
        D.need(len(memo)<540,'Hard bounded540 whole-source0 evaluations')
        candidate={g:v.copy()for g,v in values.items()}
        for body,winding in windings.items():
            for axis,k in enumerate(winding):
                if k:candidate[body+4][axis]=np.float32(float(values[body+4][axis])+k*math.tau)
        for game,v in candidate.items():
            D.need(words(v[3:])==words(values[game][3:]),'Translation/scale words are immutable')
            if game-4 not in NODES:D.need(words(v)==words(values[game]),'Protected/static/NULL/helper/root words changed')
        local_errors=np.zeros(3)
        for game,v in candidate.items():
            body=game-4
            if not 0<=body<28:continue
            parent=payload['joints'][body]['parent'];desired=target[body]if parent is None else np.linalg.inv(target[parent])@target[body]
            wanted=JA.decompose(desired)
            local_errors=np.maximum(local_errors,[np.abs(MF.rot_zyx(*v[:3])-MF.rot_zyx(*(wanted[k]for k in JA.ROT))).max(),
                np.abs(v[3:6]-desired[:3,3]).max(),np.abs(v[6:]-[wanted[k]for k in ('sx','sy','sz')]).max()])
        native={g:local_matrix(candidate[g],lookup)for g in used}
        packed=2.5*cloud(native,chain_map,owners,q).astype(float)
        floating=2.5*cloud(native,chain_map,owners,points).astype(float)
        cont=2.5*continuous(candidate,graph,owners,points)
        cont_p=2.5*continuous(candidate,graph,owners,q)
        total=float(np.linalg.norm(packed-expected,axis=1).max());motion=float(np.linalg.norm(floating-expected,axis=1).max())
        support=float(np.linalg.norm(packed[foot]-expected[foot],axis=1).max());floor=float(packed[:,1].min())
        ct=float(np.linalg.norm(cont_p-expected,axis=1).max());cm=float(np.linalg.norm(cont-expected,axis=1).max())
        valid=bool(local_errors[0]<=.0021 and local_errors[1]<=.131 and local_errors[2]<=.00014 and ct<=2 and cm<=2 and cont_p[:,1].min()>=-2)
        changed=sum(abs(k)for w in key for k in w)
        quality=(max(total,motion,support,max(0.,-floor)),total,motion,support,changed,key)if valid else(math.inf,math.inf,math.inf,math.inf,changed,key)
        row=dict(evaluation=len(memo)+1,windings={str(b):list(windings[b])for b in NODES},TOTAL=total,motion=motion,
            source_support_error=support,floor=floor,continuous_TOTAL=ct,continuous_motion=cm,
            continuous_phase_equivalence_world_delta=float(np.linalg.norm(cont-base_continuous,axis=1).max()),
            original_local_R_T_S=local_errors.tolist(),original_local_and_continuous_source_bounds_pass=valid,
            selected_source0_native_prediction_pass=valid and total<=2 and motion<=2 and support<=2 and floor>=-2,
            sum_absolute_winding_changes=changed)
        memo[key]=(quality,row);records.append(row);return memo[key]
    baseline=evaluate(current);steps=[];visits=0
    for sweep in range(2):
        for body in NODES:
            ranked=[]
            for choice in choices:
                visits+=1;trial=dict(current);trial[body]=choice;quality,row=evaluate(trial);ranked.append((quality,choice,row))
            quality,choice,row=min(ranked,key=lambda item:item[0]);current[body]=choice
            steps.append(dict(sweep=sweep+1,body=body,game=body+4,chosen=list(choice),evaluation=row['evaluation'],
                              TOTAL=row['TOTAL'],motion=row['motion'],support=row['source_support_error']))
            save(dict(measurement_completed=False,candidate_evaluations=len(memo),candidate_visits=visits,steps=steps))
    quality,best=evaluate(current);D.need(visits==540 and len(memo)<=540,'Exactly two deterministic finite coordinate sweeps only')
    candidate={g:v.copy()for g,v in values.items()};ledger=[]
    for body,winding in current.items():
        for axis,k in enumerate(winding):
            if k:
                candidate[body+4][axis]=np.float32(float(values[body+4][axis])+k*math.tau)
                ledger.append(dict(body=body,game=body+4,channel=('rx','ry','rz')[axis],winding=k,
                    original_word=hex(words(values[body+4])[axis]),hypothetical_word=hex(words(candidate[body+4])[axis]),
                    original_NULL_role=body in NEW_NULL))
    native={g:local_matrix(candidate[g],lookup)for g in used};packed=2.5*cloud(native,chain_map,owners,q).astype(float)
    floating=2.5*cloud(native,chain_map,owners,points).astype(float);owner_rows=[]
    for body in sorted(set(map(int,owners))):
        k=np.flatnonzero(owners==body);owner_rows.append(dict(body=body,game=body+4,corners=len(k),
            actual_baseline_TOTAL=float(np.linalg.norm(2.5*packed_actual[k].astype(float)-expected[k],axis=1).max()),
            hypothetical_TOTAL=float(np.linalg.norm(packed[k]-expected[k],axis=1).max()),
            hypothetical_motion=float(np.linalg.norm(floating[k]-expected[k],axis=1).max())))
    subtrees=[]
    for body in NEW_NULL:
        selected=np.flatnonzero([body+4 in chain_map[int(b)]for b in owners]);subtrees.append(dict(body=body,game=body+4,
            source_corners=len(selected),TOTAL=float(np.linalg.norm(packed[selected]-expected[selected],axis=1).max()),
            motion=float(np.linalg.norm(floating[selected]-expected[selected],axis=1).max()),
            old_script_was_NULL=True,new_constant_orientation_program_would_be_required=any(current[body])))
    np.savez_compressed(output/'source0-winding-forecast.npz',hypothetical_packed_world=packed,
        hypothetical_float_world=floating,source_world=expected,owners=owners,source_vertex_indices=indices)
    for table in ('helper_sha256','actual_input_RAW_sha256'):
        for name,digest in ready[table].items():D.need(sha(ROOT/name)==digest,'Winding job changed immutable input: '+name)
    return dict(schema='godzilla-sourceGROUND0-finite-LUT-Euler-winding-feasibility-v1',measurement_completed=True,
        actual_native_pair_sha256=PAIR_SHA,actual_saved_attribution_sha256=ATTR_SHA,actual_root_sha256=sha(root_path),
        baseline=baseline[1],chosen=best,candidate_visits=visits,distinct_evaluations=len(memo),maximum_evaluations=540,
        nodes_in_declared_order=list(NODES),two_coordinate_sweeps=steps,all_evaluations=records,changed_angle_field_ledger=ledger,
        per_owner=owner_rows,leg_subtrees=subtrees,original27_used_cache12_words_exact=cache_controls,
        saved_original_mesh_point_output_words_exact=True,actual_new_native_CPU_calls=0,
        original_static_NULL_feet_protected_helpers_root_nonangle_words_exact=True,
        root_NULL_domain_changes_are_explicit_uninstalled_hypotheses=True,
        candidate_packet_native_Main_model_source_Size_full578_or_GPU_positive=None,
        full_family_optimum_or_impossibility_claim=False,scope='GROUND0 only; finite phase-equivalent Float32 representation forecast, not encoded/native acceptance')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--readiness-sha256',required=True)
    parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and sha(args.readiness)==args.readiness_sha256,'Exact coordinator sole lease/readiness')
    output=args.output_dir.resolve();D.need(not output.exists()and ROOT/'artifacts'in output.parents,'Fresh numerical-only output')
    output.mkdir(parents=True);started=time.monotonic();result=dict(measurement_completed=False);progress={}
    def save(row):
        row.update(elapsed_seconds=time.monotonic()-started)
        progress.clear();progress.update(row)
        (output/'source0-winding-feasibility.json').write_text(json.dumps(row,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:result=run(read(args.readiness),output,save)
    except BaseException:result={**progress,'exception':traceback.format_exc()};raise
    finally:save(result)


if __name__=='__main__':main()
