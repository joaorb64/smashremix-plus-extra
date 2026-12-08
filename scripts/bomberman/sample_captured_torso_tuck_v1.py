"""Read saved54 at all13 quarter clocks and held suffix; no save/export."""
import argparse
import ast
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import sys
import textwrap
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import bpy
import numpy as np
from mathutils import Matrix
from scripts.bomberman import study_captured_torso_tuck_v1 as H

AUTHOR_SHA='4f14ffc45d18ec510e18fc289af9d08ac9dd5a6ab21ec171232cf8ecdd8d799e'
HELPER_SHA='27068b4b434c831dd0190133138ec49b3c1fd9a8b52321e12897fe7b4e8aa13c'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source-package','study','output'):p.add_argument('--'+n,type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    H.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root lease required')
    source,study,out=H.path(args.source_package),H.path(args.study),H.path(args.output,True)
    H.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own sample directory required')
    for protected in (source,study):
        H.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Output overlaps input')
    author_path=study/'capture-body-study.json';author_raw=author_path.read_bytes()
    H.need(H.sha(author_raw)==AUTHOR_SHA,'Exact actual saved54 receipt required')
    author=json.loads(author_raw)
    H.need(author['passed'] is True and author['source_saved'] is True and author['source_Actions']==54
        and author['schema']=='bomberman-original53-captured-torso90-neck15-source-study-v1',
        'Completed actual source54 required')
    H.need(len(author['final_protection']['checks'])==9 and all(author['final_protection']['checks'].values())
        and not author['final_protection']['errors'],'Actual author protections required')
    H.need(author['offsets_constant_all4_clocks'] is True and author['no_ramp_or_whole_body15_stacking'] is True
        and author['action']=='BOMBERMAN_CAPTURE_TORSO90_NECK15_V1','Actual fixed-composition source Action required')
    H.need(H.sha(H.path(H.__file__).read_bytes())==HELPER_SHA,'Exact saved54 author helper required')
    before=H.V2.snapshot(source,275)
    H.need({n:H.sha(b)for n,b in before.items()}==author['source275_RAW'],'Original275 source differs')
    scene=H.path(author['candidate']);scene_raw=scene.read_bytes()
    H.need(H.sha(scene_raw)==author['candidate_sha256'],'Saved54 scene differs')
    helper_paths=[H.path(ROOT/n)for n in H.HELPERS]+[H.path(__file__)]
    helpers={str(p):H.sha(p.read_bytes())for p in helper_paths}
    out.mkdir(exist_ok=False,parents=True)
    report=dict(schema='bomberman-captured-torso-tuck-source54-quarter-and-held-samples-v1',passed=False,
        author_sha256=AUTHOR_SHA,scene_sha256=author['candidate_sha256'],source_saved=False,
        native_or_packet_or_GPU_accepted=False,helpers=helpers,samples=[],held_suffix=[],native_four_clock_reference=[])
    try:
        bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=H._GameSpace.make(H.REFERENCE)
        H.need(gs is not None and gs.arm==rig,'Saved source rig required')
        def actions_exact():
            return len(bpy.data.actions)==54 and all(H.A.digest(H.A.record(bpy.data.actions[n]))==v
                for n,v in author['original53_Action_records'].items())and H.A.digest(H.A.record(
                    bpy.data.actions[author['action']]))==author['action_record_sha256']
        H.need(actions_exact(),'Original53/newAction records differ')
        H.restore_control_pose(gs,author['original_control_pose_context'])
        H.need(H.A.digest(H.I.asset_records(rig))==author['assets_sha256'],'Saved source assets differ')
        f=H.MF.load(source/'main.bin',source/'character.bin',0x420,0,8)
        packet=before['animations/COMPAT_079.bin']
        H.need(H.sha(packet)==H.PACKET_SHA,'Actual native capture packet differs')
        decoded=H.FT.load(f,packet,flags=H.FLAGS)
        H.need(decoded['frames']==4 and not decoded.get('note'),'Actual four-clock native reference required')
        for frame in range(4):
            local={}
            for j in f.details['hi']['joints']:
                name=f'joint_{j.index:02d}';v=H.JA.rest_values(j)
                v.update({k:seq[frame]for k,seq in decoded['values'].get(name,{}).items()})
                local[name]=H.I.matrix(H.local_matrix(v))
            for name in ('TransN','XRotN','YRotN'):
                v=dict(tx=0.,ty=0.,tz=0.,rx=0.,ry=0.,rz=0.,sx=1.,sy=1.,sz=1.)
                v.update({k:seq[frame]for k,seq in decoded['values'].get(name,{}).items()})
                local[name]=H.I.matrix(H.local_matrix(v))
            report['native_four_clock_reference'].append(dict(clock=frame,native_local=local))
        report['native_reference_packet_sha256']=H.PACKET_SHA
        # Isolate the actual exporter method; only its integer-only frame setter
        # is extended to Blender's supported frame+subframe API. No shared patch.
        method=ast.parse(textwrap.dedent(inspect.getsource(H._GameSpace.sample)))
        old=ast.dump(ast.parse('bpy.context.scene.frame_set(fr)',mode='eval').body,include_attributes=False)
        changed=[]
        class FractionalFrame(ast.NodeTransformer):
            def visit_Call(self,node):
                if ast.dump(node,include_attributes=False)==old:
                    changed.append(node.lineno)
                    return ast.copy_location(ast.parse('bpy.context.scene.frame_set(math.floor(fr),subframe=float(fr-math.floor(fr)))',mode='eval').body,node)
                return self.generic_visit(node)
        method=ast.fix_missing_locations(FractionalFrame().visit(method))
        H.need(len(changed)==1,'Exact one frame/subframe conversion required')
        namespace=dict(H._GameSpace.sample.__globals__,math=math)
        exec(compile(method,'<private exact GS.sample fractional-frame adapter>','exec'),namespace)
        sample_at=namespace['sample']
        report['fractional_adapter']='Only frame_set(fr) -> frame_set(floor(fr),subframe=fr-floor(fr)); actual exporter matrix/scale program unchanged'
        gs.use(bpy.data.actions[author['action']])
        def sample(t):
            local={n:H.I.matrix(Matrix(m.tolist()))for n,m in sample_at(gs,t).items()}
            H.need(all(np.isfinite(m).all()for m in local.values()),'Nonfinite source quarter pose')
            return dict(clock=t,source_local=local,
                actual_source_pose_scale_triples={n:list(rig.pose.bones[n].scale)for n in gs.bones})
        for i in range(13):
            row=sample(i/4)
            if i%4==0:
                H.need(row['source_local']==author['saved_source_samples'][i//4]['source_local'],
                    'Saved integer readback differs from the actual passed author')
            report['samples'].append(row)
        ending=report['samples'][-1]['source_local']
        for t in (4,5,8):
            row=sample(t);H.need(row['source_local']==ending,'Held source suffix differs from final pose')
            report['held_suffix'].append(row)
        H.restore_control_pose(gs,author['original_control_pose_context'])
        H.need(actions_exact() and H.A.digest(H.I.asset_records(rig))==author['assets_sha256'],
            'Read-only quarter sampling changed Action/assets')
        report.update(passed=True,all13_quarters_finite=True,all4_integer_readbacks_exact=True,
            held_suffix_exact=True,source_fractional_observations_only=True)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks=dict(original275_RAW_exact=H.V2.snapshot(source,275)==before,
            saved54_scene_exact=scene.read_bytes()==scene_raw,actual_author_receipt_exact=author_path.read_bytes()==author_raw,
            helper_bytes_exact=helpers=={str(p):H.sha(p.read_bytes())for p in helper_paths})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()))
        report['passed']=report['passed']and all(checks.values())
        with (out/'source-samples.json').open('x',encoding='utf-8')as f:
            json.dump(report,f,indent=2,allow_nan=False);f.write('\n')
        H.need(all(checks.values()),'Read-only sample input protection failed')
    print(json.dumps(dict(passed=report['passed'],quarter_samples=13,held_suffix_clocks=[4,5,8])))


if __name__=='__main__':main()
