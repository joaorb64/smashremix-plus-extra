"""Eight fixed-camera views of source512/256 and actual native x2 high/low.

Every emitted position is queried through the real ordinary native point API.
No continuous-trig/Size2.5 fallback is available for emitted geometry. Software
lighting/rasterization remains an explicit proxy, not GPU or motion evidence.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import preview as PV
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.native_snapshot_json_v2 import normalize_native_graph
from scripts.dragonite import diagnose_native_bind_v2 as W
from scripts.dragonite import probe_prepost_constructor_v4 as P
from scripts.dragonite.preview_prepost_model_v5 import shading, coverage_rows, titled
from scripts.dragonite.audit_indexed_model_v1 import emitted_tile
from scripts.dragonite.audit_prepost_model_v5 import contexts_for

ACTUAL_NATIVE_WITNESS_SHA256 = 'e00ca15b71e49bb502e3fcc31eb78a1349f18161ba34d979b8431f7d1158e950'
ACTUAL_CANDIDATE_SHA256 = 'd17da1ebcc9c83e87879431a7808636074cd7634c31342df0cc0abbddeb267a2'
ACTUAL_NATIVE785_SHA256 = 'de2e9c421b5816d96e4a58f764bb6f99195fba8baed95cd269363562cd1b1c37'
ROOT_EIGHT_VIEWS_POSITIVE = None
FACTOR, SIZE = 2., 1.25
CAMERA_RECEIPT = ROOT/'artifacts/dragonite/indexed-prepost-model-v4/neutral-visuals-v5/neutral-visuals.json'
CAMERA_SHA256 = '1367bae62319f43f7c9b6f7d128fa3cd35f391248da302eb26c3676e37433946'
CAMERA_REVIEW = CAMERA_RECEIPT.parent/'root-eight-view-review-v1.json'
CAMERA_REVIEW_SHA256 = '057366d8b468ff2c3378c09cb79f22c60ea630e4eddf6df168b61a32e76f4418'


def source_rows(payload, image):
    # Explicit new-model-units conversion and Size once. This is the original
    # acquired/source geometry, not the old .blend's native custom attributes.
    positions = np.asarray(payload['source_positions_native'])*FACTOR*SIZE
    D.need(np.array_equal(positions,np.asarray(payload['source_positions_native'])*2.5),
           'Explicit unit conversion changed original source world dimensions')
    light = (PV.GAME_CC,np.ones(4),np.ones(4),True,np.ones(3),np.full(3,.5))
    return [(positions[f['vertices']],np.asarray(f['source_UV'])*[1.,-1.]+[0.,1.],image,None,
        dict(s='repeat',t='repeat'),False,(np.asarray(f['native_normals']),np.ones((3,4))),
        MF.G_CULL_BACK,light,0x30,None)for f in payload['faces']]


def native_rows(built, detail, plan, emission, audit_case):
    old = D.read(W.MODEL/'native-model.json')
    pairs = {int(k):v for k,v in old['pair_tables'].items()}
    joints = built.details['hi' if detail == 1 else 'lo']['joints']
    contexts = contexts_for(built,joints,pairs,old['appended_source_base'])
    geometry,_ = MF.decode_model(built,joints,{},[(r['owner'],r['DL'])for r in contexts if r['DL'] is not None],carry_state=True)
    D.need(len(joints) == 32 and len(geometry.tris) == 2343,'All actual32/2343 native source passes required')
    requests = (emission/'main_reqlist.txt').read_text().splitlines()
    D.need(requests.pop() == 'END OF REQ LIST','Actual ordered request sentinel required')
    cpu,pools,unresolved = P.actual_constructor(P.NativeRom(W.ROM),built,requests,detail)
    observed,pointers = P.graph(cpu,pools)
    observed = normalize_native_graph(observed, expected_count=31)
    D.need(observed == audit_case['actual_initial_graph'],'Actual same-candidate constructor graph/TRS/modes/locks differ from positive audit')
    P.install_observer(cpu,pools,built,'default')
    for node in cpu.pointer_map.values():P.native_world(cpu,node)
    materials,tile_formats = {},{}
    for key,material in geometry.materials.items():
        tile,spec,words = emitted_tile(built.char,material,plan)
        texture = MF.decode_texture(built.char,material['img'],*material['tile'],64,32,material['pal'])
        expected = np.asarray([MF.rgba16(int(v))for v in words.flat],np.uint8).reshape(32,64,4)
        D.need(np.array_equal(texture,expected),'Actual indexed/TLUT pixels differ from original exact words')
        light = shading(material)
        mode = material['state'].get((0xE2,0),(0xE200001C,0xC4112078))[1]
        D.need(material['tex_on'] and mode&0x30 == 0x30 and (mode>>16)&3 != 0,'Actual depth/render mode unsupported; no override')
        alpha = PV.combine(light[0],texture.astype(float)/255,np.ones(texture.shape[:2]+(3,)),light[1],light[2])[...,3]
        D.need(np.all((alpha == 0)|(alpha == 1)) and
            material['state'].get((0xE3,0x12)) == (0xE3001201,0) and
            material['state'].get((0xE2,0x1E)) == (0xE2001E01,1) and
            material['state'].get((0xF9,0)) == (0xF9000000,8),
            'Actual point filter/binary alpha threshold changed; no fallback')
        materials[key] = texture,light,material['geom']&0x600,mode&0x30
        tile_formats[tile] = spec['format']
    D.need(Counter(tile_formats.values()) == {'CI4':11,'CI8':33},'All44 original native tiles required')
    points,bases,corner_words = {},{},[]
    triangles = []
    for tri in geometry.tris:
        texture,light,cull,zmode = materials[tri.material]
        positions,normals,colors,uvs = [],[],[],[]
        for owner,position,normal,uv,color in tri.corners:
            key = owner,tuple(position)
            if key not in points:points[key] = P.native_point(cpu,pointers[owner+4],position)
            if owner not in bases:bases[owner] = P.native_world(cpu,pointers[owner+4])[0]
            positions.append(points[key]*SIZE)
            n = np.linalg.inv(bases[owner]).T@np.asarray(normal,float)
            D.need(np.linalg.norm(n)>0 and color[3] == 255,'Actual source normal/alpha unsupported')
            normals.append(n/np.linalg.norm(n))
            srgb = np.asarray(color[:3],float)/255
            colors.append([*np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4),1.])
            uvs.append((np.asarray(uv)-tri.tile_ul)/[64.,32.])
            corner_words.append((owner,tuple(position),tuple(normal),tuple(uv),tuple(color),tuple(points[key])))
        triangles.append((np.asarray(positions),np.asarray(uvs),texture,None,dict(s='clamp',t='clamp'),False,
            (np.asarray(normals),np.asarray(colors)),cull,light,zmode,None))
    D.need(len(bases) == 24 and not any(pc in cpu.traps for pc in (0x800ECDE4,0x800EDF24,0x800C7840,0x800C78B8)),
           'All24 real native matrices/points required without matrix/angle/lookup/point result traps')
    return triangles,dict(actual_TRI_passes=2343,actual_native_point_queries=len(points),actual_weighted_owners=24,
        actual_corner_plus_native_points_sha256=hashlib.sha256(repr(corner_words).encode()).hexdigest(),
        native_point_semantics_direct=True,continuous_descriptor_world_matrices_used_for_positions=False,
        actual_initial_graph=observed,unresolved_guide_resources_not_substituted=unresolved,
        normals='Inverse-transpose of actual native origin/unit-query basis; CPU lighting proxy, not RSP fixed-point/GPU proof')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1','Coordinator existing sole resource helper required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('candidate','native-audit','native-witness','readiness','output'):p.add_argument('--'+key,type=Path,required=True)
    for key in ('candidate-sha256','native-audit-sha256','native-witness-sha256'):p.add_argument('--'+key,required=True)
    a = p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    result = dict(schema='dragonite-x2-actual-native-eight-fixed-CPU-views-v1',pass_render=False,
        root_visually_accepted=False,GPU_live_full578_or_functional_positive=None,views=[],comparisons=[])
    try:
        ready = D.read(a.readiness)
        D.need(all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
               all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()),'Frozen preview helpers/inputs changed')
        for pin,passed,path in ((ACTUAL_NATIVE_WITNESS_SHA256,a.native_witness_sha256,a.native_witness),
            (ACTUAL_CANDIDATE_SHA256,a.candidate_sha256,a.candidate/'neutral-bind-candidate.json'),
            (ACTUAL_NATIVE785_SHA256,a.native_audit_sha256,a.native_audit)):
            D.need(pin is not None and pin == passed == D.sha(path),'Literal actual witness/candidate/native785 pins required, not prospective positives')
        witness,candidate,audit = D.read(a.native_witness),D.read(a.candidate/'neutral-bind-candidate.json'),D.read(a.native_audit)
        D.need(witness['native_executed'] and witness['native_runtime_witness_positive'] and candidate['emitted'] and
            candidate['native_witness_sha256'] == a.native_witness_sha256 and audit['pass_all'] and
            audit['actual_candidate_proof_sha256'] == a.candidate_sha256 and audit['explicit_Size_once'] == SIZE and
            len(audit['cases']) == 2 and all(c['source_vertices'] == 785 and c['source_faces'] == 1554 and
                c['weighted_owners'] == 24 and c['maximum_source_world_error'] <= 2 for c in audit['cases']),
            'Actual complete same-candidate high/low source2 audit required')
        D.need(D.sha(CAMERA_RECEIPT) == CAMERA_SHA256 and D.sha(CAMERA_REVIEW) == CAMERA_REVIEW_SHA256,
               'Original personally reviewed eight-view camera context required')
        camera = D.read(CAMERA_RECEIPT)
        fit,plan,inputs = D.prerequisites(ROOT/'artifacts/dragonite/native32-fit-v1',ROOT/'artifacts/dragonite/runtime-texture256-v1')
        payload = D.read(W.PAYLOAD)
        D.need(D.sha(W.PAYLOAD) == 'c83e912d67ff373e5674d87c9ddf3b73e59e2d6b74faf76b0e12221781cbf4e8' and
               len(payload['source_positions_native']) == 785 and len(payload['faces']) == 1554 and
               len(payload['vertices785_reference']['bones']) == 27,'Actual complete source785/1554/27 required')
        original_images = [Path(f)for f,h in fit['original_supplied_files'].items()if h == plan['source_texture_sha256']]
        D.need(len(original_images) == 1,'Unique original512 source image required')
        original = np.asarray(Image.open(original_images[0]).convert('RGBA'),np.uint8)
        runtime = np.asarray(Image.open(plan['candidate_image']).convert('RGBA'),np.uint8)
        D.need(original.shape == (512,512,4) and runtime.shape == (256,256,4),'Original512/reviewed256 dimensions changed')
        D.need(D.sha(a.candidate/'main.bin') == candidate['main_sha256'] and
               D.sha(a.candidate/'character.bin') == candidate['character_sha256'] and
               D.sha(a.candidate/'main_reqlist.txt') == candidate['main_requests_sha256'],'Actual candidate File bytes changed')
        built = MF.load(a.candidate/'main.bin',a.candidate/'character.bin',*candidate['main_heads'],candidate['character_head'])
        D.need(MF.f32(built.main,built.attr) == SIZE,'Actual candidate defaultSize must remain1.25')
        rows = dict(original512=source_rows(payload,original),source256=source_rows(payload,runtime))
        decoded = {}
        for detail,label in ((1,'hi'),(2,'lo')):
            rows[label],decoded[label] = native_rows(built,detail,plan,a.candidate,next(c for c in audit['cases']if c['detail'] == detail))
        for view,yaw in (('front',0.),('side',-np.pi/2)):
            framing = next(c['fixed_bounds']for c in camera['comparisons']if c['view'] == view)
            low,high = map(np.asarray,framing)
            raw,masks = {},{}
            for label,triangles in rows.items():
                image = PV.render(triangles,yaw,512,(low,high))
                mask = np.asarray(PV.render(coverage_rows(triangles),yaw,512,(low,high)))[:,:,0] == 255
                ys,xs = np.nonzero(mask)
                D.need(len(xs)>0,'Native/source coverage must remain visible')
                margin = int(min(xs.min(),ys.min(),image.width-1-xs.max(),image.height-1-ys.max()))
                D.need(margin>=16,'Actual native/source clips original fixed camera')
                path = a.output/(label+'-'+view+'.png');titled(image,label+' / '+view).save(path)
                if label in ('original512','source256'):
                    old = next(r for r in camera['views']if r['subject'] == label and r['view'] == view)
                    D.need(D.sha(path) == old['sha256'],'Source-only reference pixels/camera changed under explicit unit conversion')
                result['views'].append(dict(subject=label,view=view,path=str(path),sha256=D.sha(path),actual_coverage_pixels=len(xs),framing_margin_pixels=margin))
                raw[label],masks[label] = image,mask
            reverse = PV.render(list(reversed(rows['hi'])),yaw,512,(low,high))
            order_diff = ImageChops.difference(raw['hi'],reverse)
            source_diff = ImageChops.difference(raw['source256'],raw['hi'])
            hi_lo = ImageChops.difference(raw['hi'],raw['lo'])
            od,sd = np.asarray(order_diff),np.asarray(source_diff)
            comparison = dict(view=view,fixed_bounds=framing,original_camera_bounds_exact=True,
                source256_vs_hi_missing_CPU_coverage=int(np.sum(masks['source256']&~masks['hi'])),
                source256_vs_hi_extra_CPU_coverage=int(np.sum(masks['hi']&~masks['source256'])),
                source256_vs_hi_RGB_RMS=float(np.sqrt(np.mean(sd.astype(float)**2))),source256_vs_hi_max_RGB_difference=int(sd.max()),
                reverse_pass_order_changed_CPU_pixels=int(np.any(od,axis=2).sum()),reverse_pass_order_max_RGB_difference=int(od.max()),
                high_low_CPU_pixels_exact=hi_lo.getbbox() is None)
            panels = [titled(raw[k],k+' / '+view)for k in ('original512','source256','hi','lo')]
            panels += [titled(source_diff.point(lambda x:min(4*x,255)),'source256-hi RGB difference x4'),
                       titled(order_diff.point(lambda x:min(4*x,255)),'reversed-pass CPU difference x4')]
            board = a.output/('comparison-'+view+'.png');PV.hstack(panels).save(board)
            comparison.update(board=str(board),board_sha256=D.sha(board));result['comparisons'].append(comparison)
        D.need(len(result['views']) == 8 and all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
               all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()),'All8 views and unchanged frozen inputs required')
        result.update(pass_render=True,helper_sha256=D.sha(__file__),actual_candidate_sha256=a.candidate_sha256,
            actual_native785_sha256=a.native_audit_sha256,actual_witness_sha256=a.native_witness_sha256,
            original_camera_receipt_sha256=CAMERA_SHA256,actual_native_high_low=decoded,
            model_unit_factor=FACTOR,explicit_Size_once=SIZE,source_world_dimensions_unchanged=True,
            source4_reference_PNGs_RAW_exact=True,filter_alpha_depth_cull_original=True,
            boundary='Actual ordinary native point positions and quantized native bases; software normals/lighting/rasterization/coverage/depth ties are approximate. No native draw/RSP fixed-point/GPU/motion578/functional acceptance.')
        D.write(a.output/'neutral-native-eight-views.json',result)
    except BaseException:
        result['exception'] = traceback.format_exc();D.write(a.output/'neutral-native-eight-views.json',result)
        raise


if __name__ == '__main__':main()
