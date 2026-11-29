"""Typed native16 observer and distinct native32 LINEAR candidate support.

No shared reader/writer changes. Source clouds stay authoritative. Native32
selection changes only bit8's parser choice, not the actual high flag tree.
"""
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import matanim as MA
import model_files as MF
from scripts.blitz_humanoid.animation import CHANNELS,FACTORS
from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import source_bind_transport_x2_v2 as B
from scripts.dragonite import native_model_data_v1 as D
from scripts.godzilla import motion_samples as Q

FAILED_EXPORT_SHA='532894c632331aed5c5f937ae058f3098b1a7fd7025b68f8285ce02d7136c20a'
SOURCE578_SHA='08f672d6759e4815d48b96db758cc2ecad81a91184d23ab84ceea3949fbaff07'
SOURCE_ROOT_SHA='437d7e011c54361bd2e377d3ca75852605064397bb01482aa886ce685ef360d4'
TYPED16_WITNESS_SHA='e8dccec19709a700e12e75dcfcf66dfedde96395dae0d11b998f82a402c32930'
TYPED16_ROOT_REVIEW_SHA='a8dbed06e9f1dc894323a39d767034992fb97fcb734fc51f3f546c7c99deca67'
FLOAT32_EXPORT_POSITIVE=None
NATIVE9_HI_POSITIVE=NATIVE9_LO_POSITIVE=NATIVE578_POSITIVE=None
CAP=0x3FFFC


def typed16_worlds(fit,tracks,tick):
    """Packed samples / per-channel factor; absent channels retain native rest."""
    order=S.traversal(fit);by_joint={joint:slot for slot,joint in enumerate(order)};world=[]
    for row in fit['joints']:
        i,parent=row['index'],row['parent'];values={k:float(np.float32(v))for k,v in row['bind_local_values'].items()};slot=by_joint.get(i)
        if slot in tracks:
            for key,raw,factor in zip(CHANNELS,tracks[slot].sample(tick),FACTORS):
                if raw is not None:values[key]=float(raw)/factor
        local=S.matrix(values);world.append(local if parent is None else world[parent]@local)
    return np.asarray(world)


def worlds_from_raw(fit,values_by_joint):
    world=[]
    for row in fit['joints']:
        i,parent=row['index'],row['parent'];values={k:float(np.float32(v))for k,v in row['bind_local_values'].items()}
        values.update(values_by_joint.get(i,{}));local=S.matrix(values)
        world.append(local if parent is None else world[parent]@local)
    return np.asarray(world)


def float_samples(binary,fit,duration,step=.25):
    array,pointers=FT.pointer_array(binary,0);order=S.traversal(fit)
    D.need(len(array)==len(order)==30 and array[0]==120 and len(binary)<=CAP,'Exact real30 array/native File cap required')
    count=round(2*duration/step)+1;out={};loops={}
    for slot,start in enumerate(array):
        if start is None:continue
        rows,loop=Q.sample32(binary,pointers,start,count,step=step)
        integer,_=MF.simulate_anim(binary,pointers,start,2*duration+1)
        D.need(len(rows)==count and len(integer)==2*duration+1 and all(rows[round(i/step)]==v for i,v in enumerate(integer)),
            'Independent existing native32 reader integer parity failed')
        D.need(loop==round(duration/step),'Native32 SetAnim clock period differs')
        D.need(all(rows[i]==rows[round(duration/step)+i]for i in range(round(duration/step)+1)),
            'Native32 scalar values do not repeat over two complete periods')
        out[order[slot]]=rows;loops[slot]=loop
    result=[]
    for index in range(count):
        result.append(worlds_from_raw(fit,{joint:{JA.NAMES[k]:v for k,v in rows[index].items()}for joint,rows in out.items()}))
    return np.asarray(result),dict(array=array,loop_samples=loops,all_native32_integer_reader_parity=True,
        two_complete_scalar_periods_exact=True,frames_per_period=duration,step=step)


def encode_float32(fit,targets,duration):
    """Same integer target TRS and selective rules; existing float32 MA writer."""
    D.need(targets.shape==(duration+1,32,4,4) and np.isfinite(targets).all(),'Exact separately archived integer target frames required')
    rest=[dict(r['bind_local_values'])for r in fit['joints']];previous=[dict(v)for v in rest]
    values=[{k:[]for k in JA.EDITABLE}for _ in rest];reconstruction=0.
    for world in targets:
        for row in fit['joints']:
            i,parent=row['index'],row['parent'];local=world[i]if parent is None else np.linalg.inv(world[parent])@world[i]
            value=JA.decompose(local,previous[i]);previous[i]=value
            reconstruction=max(reconstruction,float(np.abs(JA.matrix(value)-local).max()))
            for k in JA.EDITABLE:
                D.need(np.isfinite(value[k]) and abs(value[k])<3e38,'Native Float32 scalar range exceeded')
                values[i][k].append(float(value[k]))
    D.need(reconstruction<=2e-5,'Actual native target local TRS reconstruction exceeds unchanged2e-5')
    order=S.traversal(fit);scripts=[];null=[];reports=[]
    for slot,i in enumerate(order):
        row=fit['joints'][i]
        if row['original_carrier_index']in(5,14,27):scripts.append(None);null.append(i);continue
        if i==0:
            D.need(max(np.abs(world[i]-np.asarray(row['bind_world_native'])).max()for world in targets)<=2e-5,
                'Unweighted source root is not constant native rest; no root-motion replacement')
            selected={k:[rest[i][k]]*(duration+1)for k in JA.EDITABLE}
        else:selected={k:seq for k,seq in values[i].items()if max(abs(v-rest[i][k])for v in seq)>JA.tol(k,rest[i][k])}
        if not selected:scripts.append(None);null.append(i);continue
        keys={k:[(t,float(v),'LINEAR',0.,0.)for t,v in enumerate(seq)]for k,seq in selected.items()}
        script,fix=MA.encode(keys,duration,True,names=JA.NAMES)
        # MA's generic Jump loops values without resetting the native clock.
        # The actual fighter16 LOOP resets it; typed32 SetAnim14 does so too.
        D.need(script[-8:-4]==struct.pack('>I',1<<25) and fix==[(len(script)-4,0)],
            'Existing writer terminal must be exactly one loop pointer to initial STEP')
        patched=script[:-8]+struct.pack('>I',14<<25)+script[-4:]
        scripts.append((patched,fix));reports.append(dict(slot=slot,joint=i,channels=list(selected),bytes=len(patched),
            terminal_only_Jump1_to_SetAnim14=True,all_nonterminal_bytes_unchanged=patched[:-8]==script[:-8]))
    binary=FT.write_file(scripts);binary+=bytes((-len(binary))%4)
    D.need(len(binary)<=CAP,'Complete native32 animation exceeds unchanged File cap')
    ptrs=MF.chain(binary,0)
    D.need(all(f%4==t%4==0 and 0<=f<=len(binary)-4 and 0<=t<len(binary) and max(f,t)//4<65535 for f,t in ptrs.items()),
        'Actual32-bit loop/internal relocation bounds exceeded')
    return binary,dict(pointer_count=30,native_frame_order=order,static_NULL_runtime_frames=null,
        duration_ticks=duration,loop=True,native_flags=8,source_fps=60,
        original_native_helper_local_contract_unchanged=True,maximum_local_TRS_reconstruction_model_difference=reconstruction,
        writer='Existing matanim.encode LINEAR Float32 + figatree.write_file; exact terminal14 clock reset only',
        scripts=reports,codec_format_is_distinct_from_preserved_native16=True,
        source_bind_transport='actual_source_world @ inverse(actual_Blender_bind) @ native_profile_bind')


def require_source(path,study,source_review):
    D.need(D.sha(path)==SOURCE578_SHA and B.ACTUAL_CORRECTED_SOURCE578_SHA256==SOURCE578_SHA,
        'Actual completed source578 must be pinned independently of codec')
    author,fit,source,data=B.require_samples(path,study)
    review=D.read(source_review)
    D.need(D.sha(source_review)==SOURCE_ROOT_SHA and review['schema']=='dragonite-root-actual-source-bind578-review-v1' and
        review['pass_source578'] and review['actual_source578_sha256']==SOURCE578_SHA and
        review['all578_positions_normals_frames_rest_owners_soles_and_times_bit_exact_failed_reference'],
        'Actual source578 root review required')
    return author,fit,source,data
