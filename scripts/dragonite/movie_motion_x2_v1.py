"""Actual complete source/native movie inputs, with no predicted-pose path."""
from pathlib import Path
import json
import numpy as np

from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import motion_x2_support as X

ROOT=Path(__file__).resolve().parents[2]
ACTUAL_SOURCE578_SHA256=None
ACTUAL_NATIVE578_HI_SHA256=None
ACTUAL_NATIVE578_LO_SHA256=None
ACTUAL_ROOT_QUARTER_REVIEW_SHA256=None
ACTUAL_ROOT_FULL_MOVIE_VISUAL_REVIEW_SHA256=None


def rows_expected():
    return [(slot,q/4)for slot,clip in X.CLIPS.items()for q in range(4*clip['duration']+1)]


def native_vertex_map(owners,local,cloud):
    mapping={}
    D.need(len(owners)==len(local)==cloud.shape[1],'Recorded native point mapping cardinality differs')
    for vertex,(owner,point)in enumerate(zip(owners,local)):
        key=int(owner),tuple(map(int,point))
        if key in mapping:
            D.need(np.array_equal(cloud[:,mapping[key]],cloud[:,vertex]),
                   'Ambiguous native owner/local key maps to different actual world points')
        else:mapping[key]=vertex
    return mapping


def require_inputs(args):
    X.require_frozen(args.readiness)
    paths=((args.source_samples,ACTUAL_SOURCE578_SHA256),(args.native_hi,ACTUAL_NATIVE578_HI_SHA256),
        (args.native_lo,ACTUAL_NATIVE578_LO_SHA256),(args.root_review,ACTUAL_ROOT_QUARTER_REVIEW_SHA256))
    D.need(all(pin is not None and D.sha(path)==pin for path,pin in paths),
           'Literal actual source578/fullnative578 hi+lo/root quarter review pins required; native9 is insufficient')
    source,hi,lo=[D.read(path)for path,_ in paths[:3]]
    author=D.read(args.study/'authoring.json');candidate=D.read(args.candidate/'neutral-bind-candidate.json')
    D.need(source['pass_all'] and source['actual_quarters']==578 and source.get('actual_evaluated_source_corner_normals578_4662') is True and
        source['actual_source_sha256']==author['candidate_sha256'] and source['actual_author_sha256']==D.sha(args.study/'authoring.json') and
        author['pass_all'] and D.sha(author['candidate'])==author['candidate_sha256'],
        'Actual same saved-source578/evaluated normals/material output required, not oldV1 or a synthesized source')
    expected=rows_expected()
    D.need([(r['slot'],r['tick'])for r in source['rows']]==expected,'Complete unique source578 quarter identities/order required')
    for proof,detail in ((hi,1),(lo,2)):
        D.need(proof['pass_requested_scope'] and proof['full578_passed'] and proof['requested_quarters']==578 and proof['detail']==detail and
            proof['actual_source578_sha256']==ACTUAL_SOURCE578_SHA256 and proof['actual_source_sha256']==author['candidate_sha256'] and
            proof['actual_author_sha256']==D.sha(args.study/'authoring.json') and
            proof['actual_candidate_sha256']==D.sha(args.candidate/'neutral-bind-candidate.json') and
            proof.get('actual_native_point_input_owner_local_map_saved') is True and proof.get('source_row_identity_map_saved') is True and
            [(r['slot'],r['tick'])for r in proof['rows']]==expected and len(proof['loops'])==2 and not proof['violations'],
            'Actual complete high/low native578 with recorded inputs/row map required; no smoke or partial promotion')
    D.need(D.sha(args.candidate/'main.bin')==candidate['main_sha256']==author['matched_Main_sha256'] and
        D.sha(args.candidate/'character.bin')==candidate['character_sha256']==author['matched_character_sha256'] and
        D.sha(args.candidate/'native-profile.json')==candidate['profile_sha256']==author['matched_profile_sha256'],
        'Actual matched source/export/model/Main/profile bytes changed')
    def cloud(proof,path,name,key):
        p=path.parent/name;D.need(D.sha(p)==proof[key],'Actual producer cloud hash changed')
        with np.load(p,allow_pickle=False) as archive:return {name:archive[name]for name in archive.files}
    src=cloud(source,args.source_samples,'actual-source578-clouds.npz','source_clouds_sha256')
    high=cloud(hi,args.native_hi,'actual-native-motion-clouds.npz','actual_native_clouds_sha256')
    low=cloud(lo,args.native_lo,'actual-native-motion-clouds.npz','actual_native_clouds_sha256')
    D.need(src['source_native'].shape==(578,785,3) and src['source_native'].dtype==np.float64 and
        src['source_native_normals'].shape==(578,4662,3) and src['source_native_normals'].dtype==np.float64 and
        np.isfinite(src['source_native']).all() and np.isfinite(src['source_native_normals']).all(),
        'Actual lossless full source positions/normals required')
    for name,shape in [('native_packed',(578,785,3)),('actual_native_point_basis_worlds',(578,32,4,4)),
        ('actual_native_weighted_frame_presence',(578,32)),('source_runtime_owners',(785,)),('source_vertex_native_local',(785,3)),
        ('sample_source_slot_id',(578,)),('sample_source_tick',(578,))]:
        D.need(high[name].shape==low[name].shape==shape and np.array_equal(high[name],low[name]),
               'Eight-movie shared native stream requires complete bit-identical high/low clouds/bases/maps; no silent LOD projection')
    D.need(np.isfinite(high['native_packed']).all() and np.isfinite(high['actual_native_point_basis_worlds']).all() and
        np.array_equal(src['owners'],high['source_runtime_owners']) and np.array_equal(src['slot_id'],high['sample_source_slot_id']) and
        np.array_equal(src['tick'],high['sample_source_tick']),'Actual source/native owner and quarter identities differ')
    weighted=set(map(int,src['owners']))
    D.need(len(weighted)==24 and all(set(np.flatnonzero(r))==weighted for r in high['actual_native_weighted_frame_presence']),
           'Every actual24 weighted native basis must be present; no missing-frame or continuous fallback')
    mapping=native_vertex_map(high['source_runtime_owners'],high['source_vertex_native_local'],high['native_packed'])
    protected={str(path.resolve()):D.sha(path)for path,_ in paths}
    for p in [args.study/'authoring.json',Path(author['candidate']),args.candidate/'neutral-bind-candidate.json',
        args.candidate/'main.bin',args.candidate/'character.bin',args.candidate/'main_reqlist.txt',args.candidate/'native-profile.json',
        args.source_samples.parent/'actual-source578-clouds.npz',args.native_hi.parent/'actual-native-motion-clouds.npz',
        args.native_lo.parent/'actual-native-motion-clouds.npz']:
        protected[str(p.resolve())]=D.sha(p)
    return dict(source=source,hi=hi,lo=lo,author=author,candidate=candidate,source_cloud=src,native_cloud=high,
        native_vertex_map=mapping,protected=protected,expected_rows=expected)


def source_material(capture,plan):
    D.need(capture['active_UV']=='OriginalDiffuseUV' and len(capture['materials'])==1 and
        capture['polygon_material_indices']==[0]*1554,'Actual original source single-material/UV binding required')
    material=capture['materials'][0];nodes=material['nodes']
    D.need(material['use_nodes'] and sorted(n['type']for n in nodes)==['BSDF_PRINCIPLED','OUTPUT_MATERIAL','TEX_IMAGE'],
           'Actual source shader path unsupported; do not replace material nodes')
    texture=next(n for n in nodes if n['type']=='TEX_IMAGE');shader=next(n for n in nodes if n['type']=='BSDF_PRINCIPLED')
    D.need(texture['image']['size']==[256,256] and texture['image']['packed_sha256']==plan['candidate_image_sha256'] and
        texture['interpolation']=='Closest' and texture['extension']=='REPEAT' and shader['roughness']==1. and shader['metallic']==0.,
        'Actual selected source256 image/filter/material differs from the bounded movie route')
    links={tuple(r)for r in material['links']}
    D.need(links=={('TEX_IMAGE','Color','BSDF_PRINCIPLED','Base Color'),('TEX_IMAGE','Alpha','BSDF_PRINCIPLED','Alpha'),
        ('BSDF_PRINCIPLED','BSDF','OUTPUT_MATERIAL','Surface')},'Actual source diffuse/alpha shader links changed')
    return material
