"""Actual neutral constructor/point audit of a separately emitted x2 candidate.

Full source corners are compared with the immutable original source. Original
graph, mode and lock semantics stay native. No draw/GPU/full578 claim.
"""
import argparse
from collections import Counter
from pathlib import Path
import os
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.native_snapshot_json_v2 import normalize_native_graph
from scripts.dragonite import diagnose_native_bind_v1 as W
from scripts.dragonite import prepare_native_bind_x2_v2 as E
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.dragonite.audit_prepost_model_v5 import contexts_for

ACTUAL_EMITTED_CANDIDATE_SHA256 = 'd17da1ebcc9c83e87879431a7808636074cd7634c31342df0cc0abbddeb267a2'
NATIVE_ALL_SOURCE_POSITIVE = None


def record(corner):
    owner,p,n,uv,rgba = corner
    return owner,struct.pack('>3hH2h3bB',*p,0,*np.rint(np.asarray(uv)*32).astype(int),*n,rgba[3]).hex()


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator sole existing resource helper required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--candidate-sha256',required=True)
    p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result = dict(schema='dragonite-neutral-x2-actual-native-all-source-audit-v1',pass_all=False,
        full_motion578_or_functional_or_GPU_positive=None,MakeFighter_or_Size_pipeline_executed=False)
    try:
        ready = D.read(a.readiness)
        D.need(all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
               all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()), 'Frozen native correction inputs/helpers changed')
        proof_path = a.candidate/'neutral-bind-candidate.json'
        D.need(ACTUAL_EMITTED_CANDIDATE_SHA256 is not None and a.candidate_sha256 == ACTUAL_EMITTED_CANDIDATE_SHA256 and
               D.sha(proof_path) == a.candidate_sha256,'Literal actual emitted candidate pin required')
        proof,old = D.read(proof_path),D.read(W.MODEL/'native-model.json')
        D.need(proof['emitted'] and proof['original_model_proof_sha256'] == D.sha(W.MODEL/'native-model.json') and
               proof['complete_character_bytes'] == 259920 <= D.CAP and
               D.sha(a.candidate/'main.bin') == proof['main_sha256'] and
               D.sha(a.candidate/'character.bin') == proof['character_sha256'] and
               D.sha(a.candidate/'main_reqlist.txt') == old['main_requests_sha256'] == proof['main_requests_sha256'],
               'Exact complete candidate/source/ordered dependencies required')
        original = MF.load(W.MODEL/'main.bin',W.MODEL/'character.bin',*old['main_heads'],old['character_head'])
        candidate = MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*proof['main_heads'],proof['character_head'])
        D.need(MF.f32(candidate.main,candidate.attr) == 1.25,'Explicit candidate defaultSize1.25 required')
        records,source_corners,scaled,diagnosis = E.prospective_records()
        pairs = {int(k):v for k,v in old['pair_tables'].items()}
        route = contexts_for(original,original.details['hi']['joints'],pairs,old['appended_source_base'])
        draws = [(r['owner'],r['DL'])for r in route if r['DL'] is not None]
        before,_ = MF.decode_model(original,original.details['hi']['joints'],{},draws,carry_state=True)
        after,_ = MF.decode_model(candidate,candidate.details['hi']['joints'],{},draws,carry_state=True)
        expected,actual = Counter(),Counter()
        for tri in before.tris:
            for c in tri.corners:
                owner,key = record(c);expected[(owner,records[(owner,key)].hex())] += 1
        for tri in after.tris:
            for c in tri.corners:
                actual[record(c)] += 1
        D.need(expected == actual and sum(actual.values()) == 7029 and len(after.tris) == 2343,
               'Independent actual decoder must contain every7029 proposed source corner with unchanged owner/ST/normal')
        requests = (a.candidate/'main_reqlist.txt').read_text().splitlines()
        D.need(requests.pop() == 'END OF REQ LIST','Actual ordered request sentinel required')
        original_graph = D.read(W.FAILURE)['active_actual_constructor_graph']
        cases = []
        for detail in (1,2):
            cpu,pools,unresolved = P.actual_constructor(P.NativeRom(W.ROM),candidate,requests,detail)
            observed,pointers = P.graph(cpu,pools)
            observed = normalize_native_graph(observed, expected_count=31)
            D.need(set(observed['nodes']) == set(original_graph['nodes']) and
                   observed['actual_DFS_order'] == original_graph['actual_DFS_order'],
                   'Own x2 candidate changes actual native allocation/parenting/hidden helper availability')
            for game,row in observed['nodes'].items():
                oldrow = original_graph['nodes'][game]
                D.need(all(row[k] == oldrow[k]for k in ('parent','child','next','prev','flags','FTParts_flags','native_transform_mode','XObjs','actual_modelpart_status')),
                       'Actual candidate mode/lock/graph contract changed')
                expected_values = W.words(oldrow['local_TRS_words']);expected_values[3:6] *= 2
                D.need(row['local_TRS_words'] == [struct.unpack('>I',struct.pack('>f',v))[0]for v in expected_values],
                       'Actual candidate changed a channel beyond explicit model-unit translation conversion')
            P.install_observer(cpu,pools,candidate,'default')
            for node in cpu.pointer_map.values():P.native_world(cpu,node)
            points = {}; maximum = 0.; worst = None; source_vertices = set(); owners = set()
            for row in source_corners:
                owner = row['owner'];q = tuple(row['candidate_local']);key = owner,q
                if key not in points:points[key] = P.native_point(cpu,pointers[owner+4],q)
                value = points[key];error = float(np.linalg.norm(value-row['source_native'])*1.25)
                if error > maximum:maximum=error;worst=dict(**row,actual_native_point=value.tolist(),actual_world_error=error)
                source_vertices.add(row['vertex']);owners.add(owner)
            D.need(len(source_vertices) == 785 and len(owners) == 24 and maximum <= 2.,
                   'Actual full785/1554/24-owner native combined Float32/LUT/int16 error exceeds unchanged2')
            D.need(not any(pc in cpu.traps for pc in (0x800ECDE4,0x800EDF24,0x800C7840,0x800C78B8)),
                   'Actual native point/angle/lookup/matrix result must not be supplied')
            worlds = {}
            for owner in owners:
                basis,origin = P.native_world(cpu,pointers[owner+4]);matrix = np.eye(4);matrix[:3,:3]=basis;matrix[:3,3]=origin
                worlds[owner] = matrix.tolist()
            cases.append(dict(detail=detail,actual_initial_graph=observed,source_vertices=785,source_faces=1554,
                original_source_corners=4662,native_unique_point_queries=len(points),weighted_owners=24,
                maximum_source_world_error=maximum,worst=worst,actual_native_world_basis_queries=worlds,
                actual_unresolved_guide_resources_not_substituted=unresolved))
        result.update(pass_all=True,cases=cases,actual_candidate_proof_sha256=a.candidate_sha256,
            helper_sha256=D.sha(__file__),world_bound=2.,explicit_Size_once=1.25,source_world_dimensions_preserved=True,
            source_pictures_UV_normals_owners_and_programs_unchanged=True,cache32_MIN9_unchanged=True,
            actual_neutral_native_point_executed=True,native_display_or_visibility_controls_executed=False,
            root_8CPUviews_positive=None)
        D.write(a.output/'native-neutral-x2-audit.json',result)
    except BaseException:
        result['exception'] = traceback.format_exc();D.write(a.output/'native-neutral-x2-audit.json',result)
        raise


if __name__ == '__main__':main()
