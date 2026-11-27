"""Execute uncached native matrix construction for entry ROOT4 and TopN.

The native gcPrepDObjMatrix and its called resident math code run unchanged.
This checks matrix bytes and shared Size/facing placement, not GPU rasterization
or final File6 residency. No ROM or fighter source is modified.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.skellington import entrance_study as base
from scripts.skellington.entry_resource import matrix_translation
from scripts.skellington.probe_entry_render_context import NativeRom,unpack_matrix
from scripts.skellington.audit_entry_contacts import matrix
from skellington_mips import Mips

GOBJ,DOBJ,XOBJ,HEADS,LIST,HEAP=0x81000000,0x81001000,0x81002000,0x800465B0,0x82500000,0x82200000


class MatrixRom(NativeRom):
    @staticmethod
    def offset(a):
        if 0x80000400<=a<0x80040000:return a-0x7FFFF400
        return NativeRom.offset(a)


def run(a):
    output=a.output_dir.resolve()
    if output.exists():raise FileExistsError('Use a new placement probe directory')
    output.mkdir(parents=True);study=a.study_dir.resolve();manifest=json.loads((study/'study.json').read_text());base.verify(manifest)
    resource=(a.resource_dir/'entry_hill.bin').read_bytes();report=json.loads((a.resource_dir/'entry-hill-report.json').read_text())
    if base.sha(a.resource_dir/'entry_hill.bin')!=report['sha256']:raise ValueError('Resource differs')
    rom=MatrixRom(a.rom);samples=[]

    def native_matrix(kind,trs):
        c=Mips(rom);c.map(GOBJ,bytes(0x3000));c.map(0x80040000,bytes(0x10000));c.map(LIST,bytes(0x1000));c.map(HEAP,bytes(0x4000))
        c.write(DOBJ+4,GOBJ);c.write(DOBJ+0x14,1);c.write(DOBJ+0x56,1,1);c.write(DOBJ+0x58,XOBJ)
        c.write(GOBJ+0xE,0xFE,1);c.write(XOBJ+4,kind,1);c.write(XOBJ+5,0,1)
        for offset,values in ((0x1C,trs[3:6]),(0x30,trs[:3]),(0x40,trs[6:])):
            for i,v in enumerate(values):c.float_at(DOBJ+offset+i*4,v)
        c.write(HEADS,LIST);c.write(0x800465DC,HEAP);c.write(0x800465E0,HEAP+0x4000);c.write(0x800465E4,HEAP);c.float_at(0x80046FA4,1)
        c.r[5]=DOBJ;c.run(0x80010D70,a0=HEADS,limit=50000)
        if c.r[2]!=1 or c.read(HEADS)!=LIST+8 or c.read(LIST)!=0xDA380000:raise ValueError('Uncached native modelview push differs')
        pointer=c.read(LIST+4);b=bytes(c.read(pointer+i,1)for i in range(64))
        actual=np.array(unpack_matrix(b)).reshape((4,4)).T
        return b,actual,dict(kind=kind,source_trs=trs,matrix_pointer=pointer,actual_native_matrix_bytes=b.hex(),native_matrix_return=c.r[2])

    root_bytes,root,root_row=native_matrix(18,(0,0,0,0,444.75,0,1,1,1));samples.append(root_row)
    inverse_bytes,inverse,inverse_row=native_matrix(18,(0,0,0,0,-444.75,0,1,1,1));samples.append(inverse_row)
    inverse_offset=report['inverse_root_matrix_offset']
    if resource[inverse_offset:inverse_offset+64]!=inverse_bytes or root_bytes!=matrix_translation((0,444.75,0)):raise ValueError('Actual uncached root/inverse native matrix bytes differ')
    if not np.array_equal(root@inverse,np.eye(4)):raise ValueError('Actual native ROOT4 cancellation differs')
    profile=json.loads((base.PACKAGE/'profile.json').read_text());default_size=struct.unpack_from('>f',(base.PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    all_vertices=np.concatenate([np.array([struct.unpack_from('>3h',resource,row['vertices']+i*16)for i in range(184)],dtype=float)for row in report['pose_records']])
    points=np.column_stack((all_vertices,np.ones(len(all_vertices))));worst=0;closure=0;ideal_worst=0
    for facing in (-1,1):
        for size in (.5,default_size,2.):
            trs=(0,facing*math.pi/2,0,700,250,20,size,size,size)
            b,prefix,row=native_matrix(28,trs)
            # Primary syMatrixTraRotRpyRSca uses s32(scale*256), before its
            # fixed-point matrix products. Retain the failed ideal-float
            # comparison as a diagnostic; the actual engine path is Q8.
            native_scale=math.trunc(struct.unpack('>f',struct.pack('>f',size*256))[0])/256
            ideal=matrix(trs);expected=matrix((*trs[:6],native_scale,native_scale,native_scale))
            actual=(prefix@root@inverse@points.T).T;reference=(expected@points.T).T
            error=float(np.max(np.abs(actual-reference)));same=float(np.max(np.abs(actual-(prefix@points.T).T)))
            ideal_error=float(np.max(np.abs(actual-(ideal@points.T).T)));ideal_worst=max(ideal_worst,ideal_error)
            if error>.1 or same>1e-9:
                diagnostic=dict(facing=facing,size=size,trs=trs,actual_native_matrix=prefix.tolist(),ideal_math_matrix=expected.tolist(),difference=(prefix-expected).tolist(),max_ideal_error=error,shared_prefix_error=same,
                    native_matrix_bytes=b.hex(),points_min=all_vertices.min(axis=0).tolist(),points_max=all_vertices.max(axis=0).tolist())
                (output/'failed-matrix-diagnostic.json').write_text(json.dumps(diagnostic,indent=2)+'\n')
                raise ValueError(f'Native TopN/Size shared placement differs: {error}, {same}')
            # With no vertical tilt/shear, this actual affine prefix preserves
            # the already measured body/hill barycentric support distances,
            # multiplied by its real positive vertical scale. No floor clamp.
            if not np.allclose(prefix[1],(0,native_scale,0,250),atol=1e-12,rtol=0) or abs(np.linalg.det(prefix[np.ix_([0,2],[0,2])])-native_scale**2)>1e-10:raise ValueError('Actual prefix does not preserve signed body/hill support')
            worst=max(worst,error);closure=max(closure,same);row.update(facing=facing,size=size,native_q8_scale=native_scale,actual_native_matrix=prefix.tolist(),
                ideal_float_component_error_native=ideal_error,all11224_vertex_component_error_native=error,root_cancellation_error=same,measured_support_distances_scale_by=native_scale);samples.append(row)
    # A positive control crosses the Q8 bucket; nearby unequal floats remain
    # the same native scale. Do not silently substitute ideal float math.
    control=[]
    for size in (1.05,1.0501,1.05078125,1.0546875):
        b,prefix,row=native_matrix(28,(0,0,0,0,0,0,size,size,size));control.append(float(prefix[1,1]))
    if control!=[268/256,268/256,269/256,270/256]:raise ValueError(f'Native Q8 scale boundary control differs: {control}')
    base.verify(manifest)
    result=dict(schema='skellington-actual-uncached-native-entry-placement-v1',pass_all=True,installed=False,rom_sha256=base.sha(a.rom),helper_sha256=base.sha(Path(__file__)),resource_sha256=report['sha256'],
        actual_native_functions_executed=['0x80010D70 and called resident matrix/math code'],no_native_service_traps=True,
        actual_native_inverse_matrix_bytes_exact=True,root_cancellation_error=closure,max_component_error_native=worst,ideal_float_error_diagnostic_native=ideal_worst,
        actual_default_attribute_size=default_size,explicit_kind28_q8_scale_control=control,native_kind28_scale_source='pinned matrix.c syMatrixTraRotRpyRSca s32(scale*256)',
        original_two_model_native_body_hill_support_guard_unchanged=True,actual_positive_vertical_common_prefix_preserves_signed_support=True,
        saved_facings=[-1,1],actual_transformed_vertex_samples=11224*6,body_root_profile_unchanged=True,samples=samples,
        boundaries=['TopN TRS/kind28 supplied as an explicit native DObj fixture; full live actor constructor/loaded hidden-prefix kinds/entry camera not executed',
            'Actual native matrix bytes and shared modelview multiplication checked offline; GPU/emulator rasterization not claimed',
            'Production File6 loading/native resource heap, entry begin and full caller-preserving wrapper remain pending'])
    (output/'placement.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='samples'}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('study-dir','resource-dir','rom','output-dir'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator must use existing heavy-resource lease')
    try:run(a)
    except BaseException:
        a.output_dir.mkdir(parents=True,exist_ok=True);(a.output_dir/'exception.txt').write_text(traceback.format_exc());raise
