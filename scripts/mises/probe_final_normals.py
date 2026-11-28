"""Own-ROM final matched7: six planted normals and actual crouch DTilt, all879.

Actual source25/body1267/DTilt145 gate this same-capture final879. It
does not bind new resources or execute proposed attack hitboxes/gameplay.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from scripts.mises.source_contract import PACKAGE,sha
from scripts.mises.attack_data import ATTACKS
from scripts.mises.audit_packed_motion import matrix
from scripts.rodman.kit_native_fixture import KitRom,KitMips,O,FP,TOP,ATTR,NODES,body_pose,install_body,fault_context

ROM_SHA='b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
QUIET=0x81600000


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator sole existing lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('normals-study','dtilt-study','source-study','body-study','rom','output-dir'):
        p.add_argument('--'+name,type=Path,required=True)
    for name in ('normal-report-sha256','dtilt-report-sha256','source-sha256','body-report-sha256'):
        p.add_argument('--'+name,required=True)
    a=p.parse_args();output=a.output_dir.resolve();output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-own-native-final7-matched879-quarter-codec-v1',pass_codec_playback=False,
        pass_all_physical_guards=False,installed=False,clips={},rows=[],prospective_new_resources=True,
        actual_native_execution_count_quarters=879,retained_Idle_to_Idle_DTilt_excluded=True)
    c=None
    def save():(output/'native-quarter-playback.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        normal_path=a.normals_study/'source-packed-quarter.json';proof=json.loads(normal_path.read_text())
        dt_path=a.dtilt_study/'source-packed-quarter.json';dt=json.loads(dt_path.read_text())
        author_path=a.source_study/'authoring.json';author=json.loads(author_path.read_text())
        body_path=a.body_study/'body-hurtboxes.json';body=json.loads(body_path.read_text())
        if (sha(normal_path)!=a.normal_report_sha256 or not proof['fitting_completed']or not proof['pass_codec_geometry']or
                len(proof['quarter_poses'])!=879 or sha(dt_path)!=a.dtilt_report_sha256 or not dt['pass_all_original_physical_guards']or
                len(dt['quarter_poses'])!=145 or not author['saved_readback_passed']or author['total_editable_Actions']!=25 or
                sha(Path(author['candidate']))!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or
                dt['candidate_sha256']!=a.source_sha256 or proof['candidate_sha256']!=author['original24_source_sha256']or
                sha(body_path)!=a.body_report_sha256 or not body['pass_all']or body['actual_pose_rows']!=1267 or
                body['candidate_main_sha256']!=dt['actual_body_main_sha256']):
            raise ValueError('Actual saved25/planted879/owned1267/matched145 prerequisite hashes and passes required')
        if sha(a.rom)!=ROM_SHA:raise ValueError('Actual unchanged own Mises qualified engine required')
        baseline=proof['canonical27_RAW']
        if len(baseline)!=27 or any(sha(PACKAGE/n)!=h for n,h in baseline.items())or baseline!=dt['canonical27_RAW']:
            raise ValueError('Protected physical27 changed')
        profile=json.loads((PACKAGE/'profile.json').read_text());main=(a.body_study/'main.bin').read_bytes();model=(PACKAGE/'character.bin').read_bytes()
        if sha(PACKAGE/'profile.json')!=proof['canonical_profile_sha256']or sha(a.body_study/'main.bin')!=body['candidate_main_sha256']:
            raise ValueError('Actual own profile/body Main changed')
        start=profile['engine']['attribute_offset'];attributes=main[start:start+profile['engine']['attribute_size']]
        size=struct.unpack_from('>f',attributes)[0]
        if size!=proof['actual_Size']or size!=dt['actual_Size']:raise ValueError('Actual default Size changed')
        rom=KitRom(a.rom);offset=profile['descriptor']['high_offset']
        case=SimpleNamespace(rom=rom,profile=profile,descriptor=model[offset:offset+27*44])
        result.update(normal_fit_sha256=sha(normal_path),dtilt_fit_sha256=sha(dt_path),
            candidate_source25_sha256=a.source_sha256,actual_body1267_sha256=sha(body_path),
            actual_body_Main_sha256=body['candidate_main_sha256'])
        for slot,spec in ATTACKS.items():
            selected,study,source_slot=(dt,a.dtilt_study,'DTILT_CROUCH')if slot=='DTILT'else(proof,a.normals_study,slot)
            record=selected['clips'][source_slot];packet=study/'animations'/(source_slot+'.bin');surface_path=study/(source_slot+'-actual-quarter-surfaces.npz')
            if sha(packet)!=record['sha256']or sha(surface_path)!=record['surface_npz_sha256']:raise ValueError('Actual fitted bytes/surface archive changed')
            surface=np.load(surface_path,allow_pickle=False);count=spec['duration']*4+1
            owners,points=surface['owners'],surface['packed_local_points']
            if owners.min()<0 or owners.max()>=25 or surface['source_points'].shape!=(count,723,3):raise ValueError('Actual all723 ordinary25 source vertices required')
            c=KitMips(rom);c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(QUIET,bytes(4))
            c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+0x9C8,ATTR)
            c.write(FP+0x44,1);c.write(FP+0x8E8,TOP);c.write(FP+0x78,TOP+0x1C);c.write(TOP+0x84,0x8100E000)
            c.traps[0x800EB648]=lambda state:None
            install_body(case,c,packet.read_bytes(),0xB8,0xB8,QUIET,1)
            c.float_at(TOP+0x78,.25);c.float_at(FP+0xFC,.25)
            for j in range(25):c.float_at(NODES+j*0x100+0x78,.25)
            observed=[];maximum=0.;maximum_trs=0.;final=None
            for q in range(count+1):
                if q:c.run(0x800E07D4,a0=O,limit=160000)
                values=np.asarray(body_pose(c));expected=surface['local_native_values'][min(q,count-1),:25]
                trs=float(np.abs(values-expected).max());maximum_trs=max(maximum_trs,trs)
                if trs>1e-4:raise ValueError('Actual native quarter channels differ: '+str((slot,q/4,trs)))
                if q<count and q%4==0 and not np.array_equal(values,expected):raise ValueError('Actual native integer pose channels are not bit exact')
                worlds=[]
                for joint,v in zip(profile['joints'][:25],values):
                    local=matrix(v);worlds.append(local if joint['parent']is None else worlds[joint['parent']]@local)
                m=np.asarray(worlds)[owners];cloud=size*(np.einsum('nij,nj->ni',m[:,:3,:3],points)+m[:,:3,3])
                error=float(np.linalg.norm(surface['source_points'][min(q,count-1)]-cloud,axis=1).max())
                if error>2:raise ValueError('Actual native all723 source/packed surface exceeds unchanged2: '+str((slot,q/4,error)))
                maximum=max(maximum,error);observed.append(values)
                if q==count-1:final=values.copy()
                if q==count and not np.array_equal(values,final):raise ValueError('Native finite END extrapolated after terminal pose')
                if q<count:result['rows'].append(dict(slot=slot,frame=q/4,native25_TRS_error=trs,actual_native_source723_maximum_error=error))
            archive=output/(slot+'-observed-native25.npz');np.savez_compressed(archive,local_native_values=np.array(observed))
            result['clips'][slot]=dict(source_slot=source_slot,source_fit_sha256=sha(dt_path)if slot=='DTILT'else sha(normal_path),
                quarter_poses=count,packet_sha256=sha(packet),actual_native_anim_speed=.25,
                maximum_native25_TRS_error=maximum_trs,maximum_actual_native_source_error=maximum,
                all_original_integer_channels_exact=True,finite_end_hold_exact=True,observed_native25_sha256=sha(archive))
            save()
        if len(result['rows'])!=879 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('All879/preserved canonical27 required')
        result.update(pass_codec_playback=True,matched_final7_sources=dict(planted879=sha(normal_path),crouchDTilt145=sha(dt_path)),rom_sha256=sha(a.rom),
            helper_sha256=sha(__file__),fixture_sha256=sha(ROOT/'scripts/rodman/kit_native_fixture.py'),
            boundaries=['Native reset/load/ordinary25 player/16bit STEP RATE CUB_BLOCK END execute from own captured ROM',
                'DObj/AObj/local diagnostic resources/FTParts GPU cache are fixture services; no new compiled File/GPU claim',
                'Quiet events intentionally isolate codec; no proposed attack/contact callback or live gameplay proof',
                'Matched final seven exclude the retained old DTilt; actual body1267/new145 source physical guards remain separate from contact/input/heap/GPU acceptance'])
        save()
        # This is a labeled subset of the same real879 execution, never a second run.
        dt_rows=[dict(row,slot='DTILT_CROUCH')for row in result['rows']if row['slot']=='DTILT']
        if len(dt_rows)!=145:raise ValueError('Actual final879 must include every matched DTilt quarter')
        subset=dict(schema='mises-own-native-CrouchWait-DTilt-CUBIC-all145-quarter-codec-v1',pass_codec_playback=True,
            pass_all_physical_guards=False,installed=False,clips={'DTILT_CROUCH':result['clips']['DTILT']},rows=dt_rows,
            full_source_study_sha256=sha(dt_path),actual_execution_origin='subset_of_same_actual_final879_no_replay',
            actual_final879_report_sha256=sha(output/'native-quarter-playback.json'),rom_sha256=sha(a.rom),helper_sha256=sha(__file__))
        (output/'native-dtilt145-subset.json').write_text(json.dumps(subset,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(dict(pass_codec_playback=True,quarters=879,vertices=723,matched_DTilt145_included=True)))
    except BaseException:
        result['exception']=traceback.format_exc()
        if c is not None:result['fault_context']=fault_context(c,'actual seven-clip CUBIC quarter playback')
        save();raise


if __name__=='__main__':main()
