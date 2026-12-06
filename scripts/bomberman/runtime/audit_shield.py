"""Audit packed shield centers, seams and radius against native body vertices.

Reads the staged/installed Main, Character and shield-pose file directly. The
authoring fit formula and profile shield_fit expectations are not consulted.
This bounds decoded data; native guard code, stage physics and GPU are unrun.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np
import yaml

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import shieldpose as SP


def sha(raw):return hashlib.sha256(raw).hexdigest()


def closed_chain(raw,head):
    seen=set();result={}
    while head!=0x3FFFC:
        if head in seen or head%4 or not 0<=head<=len(raw)-4:
            raise ValueError('Invalid native relocation chain at '+hex(head))
        seen.add(head);nxt,target=struct.unpack_from('>HH',raw,head)
        if not 0<=target*4<len(raw):raise ValueError('Native relocation target outside file')
        result[head]=target*4;head=nxt*4
    return result


def matrix(v):
    M=np.eye(4)
    M[:3,:3]=MF.rot_zyx(v[0],v[1],v[2])*[v[7],v[8],v[9]]
    M[:3,3]=[v[4],v[5],v[6]]
    return M


def audit(package):
    package=Path(package).resolve();cfg=yaml.safe_load((package/'config.yaml').read_text())
    mi,me=[int(str(v),16)for v in cfg['offsets']['main']]
    ci,ce=[int(str(v),16)for v in cfg['offsets']['character']]
    si,se=[int(str(v),16)for v in cfg['shield_pose']]
    if ce!=0x3FFFC or se!=0x3FFFC:raise ValueError('Shield audit requires the owned self-contained body/pose files')
    main=(package/'main.bin').read_bytes();char=(package/'character.bin').read_bytes()
    raw=(package/'shield_pose.bin').read_bytes();relocs=closed_chain(raw,si)
    # Main external fields target other files; validate its field chain without
    # incorrectly requiring their target offsets to fit inside Main itself.
    externals=[];seen=set();at=me
    while at!=0x3FFFC:
        if at in seen or at%4 or not 0<=at<=len(main)-4:raise ValueError('Invalid Main external chain')
        seen.add(at);externals.append(at);at=MF.u16(main,at)*4
    reqs=[line.split()[0]for line in (package/'main_reqlist.txt').read_text().splitlines()
          if line.strip()and not line.startswith('END OF')]
    if len(reqs)!=len(externals):raise ValueError('Main external chain/reqlist count mismatch')
    dependencies=dict(zip(externals,reqs))
    f=MF.load(package/'main.bin',package/'character.bin',mi,me,ci)
    joints=f.details['hi']['joints']
    if len(joints)!=25:raise ValueError('Shield audit expects the reviewed native25 body')
    fields=[f.attr+SP.A_LOOKUP]+[f.attr+SP.A_SECTORS+4*k for k in range(8)]
    pointers=[]
    for field in fields:
        if dependencies.get(field)!='${SHIELD_POSE}':
            raise ValueError('Main shield pointer does not name the owned shield resource:'+hex(field))
        target=f.main_ext[field]
        if not 0<=target<len(raw):raise ValueError('Main shield pointer outside actual owned pose file')
        pointers.append(dict(main_field=hex(field),pose_offset=hex(target),dependency=dependencies[field]))
    sp=SP.load(f,raw,si);tree=SP.guard_tree(f);expected_order=SP.walk(tree,2)
    if sp['order']!=expected_order or len(sp['lookup'])!=len(expected_order):
        raise ValueError('Shield lookup count does not match the actual guard tree')
    terminator=sp['lookup_off']+len(sp['lookup'])*MF.DOBJDESC_SIZE
    if terminator+4>len(raw)or MF.u32(raw,terminator)!=MF.DOBJDESC_END:
        raise ValueError('Shield lookup has no native DObjDesc end marker')
    for sector in sp['sectors']:
        if sector['field']+len(expected_order)*4>len(raw):raise ValueError('Truncated shield sector pointer array')
        for i,script in enumerate(sector['scripts']):
            field=sector['field']+4*i
            if script is None and MF.u32(raw,field)!=0:raise ValueError('Shield script pointer is not relocated')
            if script is not None and relocs.get(field)!=script:raise ValueError('Shield script pointer chain mismatch')
    if sp['names'].count('XRotN')!=1 or sp['names'].count('YRotN')!=1:
        raise ValueError('Native guard tree needs one XRotN and one YRotN')
    xi,yi=sp['names'].index('XRotN'),sp['names'].index('YRotN')
    parents={child:parent for parent,children in tree.items()for child in children}
    def world_centers(values):
        by_game={};ordered=[]
        for game,v in zip(sp['order'],values):
            local=matrix(v);parent=parents.get(game)
            by_game[game]=by_game[parent]@local if parent in by_game else local
            ordered.append(by_game[game])
        return ordered
    neutral_values=[SP.values_of(row)for row in sp['lookup']]
    neutral_matrices=world_centers(neutral_values);neutral=neutral_matrices[yi][:3,3]
    timeline=SP.timeline(sp)
    if any(len(row)!=361 for row in timeline):raise ValueError('Native shield timeline is not exactly361 directional samples')
    centers=np.array([world_centers([row[t]for row in timeline])[yi][:3,3]for t in range(361)])
    root_error=max(float(np.max(np.abs(matrix(neutral_values[xi])-np.eye(4)))),
                   max(float(np.max(np.abs(matrix(v)-np.eye(4))))for v in timeline[xi]))
    geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    points=np.array([(joints[c[0]].world@np.r_[c[1],1])[:3]for tri in geo.tris for c in tri.corners])
    if not len(points)or not np.isfinite(points).all():raise ValueError('Native body has invalid decoded vertices')
    low,high=points.min(axis=0),points.max(axis=0);extent=high-low
    radius=struct.unpack_from('>f',main,f.attr+SP.A_SHIELD_SIZE)[0]
    required=float(np.max(np.linalg.norm(points-neutral,axis=1)))
    upper=float(np.max(extent))
    spans=np.ptp(centers,axis=0);fail=[]
    if not np.isfinite(neutral).all()or not np.all((neutral>=low)&(neutral<=high)):
        fail.append('neutral YRotN center outside actual native body bounds')
    if not np.isfinite(centers).all()or not(spans[1]>1e-3 and spans[2]>1e-3):
        fail.append('directional YRotN samples need nonzero Y and Z span')
    if root_error>1e-6:fail.append('XRotN must remain identity at neutral and all361 samples')
    if not np.isfinite(radius)or radius<=0 or radius+1e-4<required:
        fail.append('native Main shield radius does not cover actual neutral body vertices')
    if not np.isfinite(radius)or radius>upper:
        fail.append('native Main shield radius exceeds the longest body dimension')
    seams=[]
    for k in range(8):
        t_error=r_error=s_error=0.
        for i in range(len(expected_order)):
            a=sp['poses'][k][i][45];b=sp['poses'][(k+1)%8][i][0]
            t_error=max(t_error,max(abs(a[j]-b[j])for j in (4,5,6)))
            r_error=max(r_error,float(np.max(np.abs(MF.rot_zyx(a[0],a[1],a[2])-MF.rot_zyx(b[0],b[1],b[2])))))
            s_error=max(s_error,max(abs(a[j]-b[j])for j in (7,8,9)))
        passed=t_error<=.5 and r_error<=.005 and s_error<=.005
        if not passed:fail.append('shield sector seam:'+str(k))
        seams.append(dict(sector=k,next_sector=(k+1)%8,translation_error=t_error,rotation_matrix_error=r_error,scale_error=s_error,passed=passed))
    return dict(schema='bomberman-packed-shield-audit-v1',package=str(package),passed=not fail,failures=fail,
                main_sha256=sha(main),character_sha256=sha(char),shield_pose_sha256=sha(raw),
                fixture_sha256=sha(Path(__file__).read_bytes()),native_joints=len(joints),static_triangles=len(geo.tris),
                body_bounds=dict(min=low.tolist(),max=high.tolist(),extent=extent.tolist()),
                neutral_center=neutral.tolist(),main_radius=radius,required_neutral_vertex_radius=required,
                maximum_allowed_radius=upper,coverage_margin=radius-required,
                directional_samples=361,directional_centers=centers.tolist(),directional_span=spans.tolist(),
                directional_bounds=dict(min=centers.min(axis=0).tolist(),max=centers.max(axis=0).tolist()),
                XRotN_maximum_identity_error=root_error,seams=seams,guard_order=sp['order'],
                native_internal_head=hex(si),relocation_fields=len(relocs),main_shield_pointers=pointers,
                live_gameplay=False,limits=['generic CPU shield/body decode; native guard MIPS and GPU not executed',
                                           'radius covers neutral static body; source billboard sprites and Jet variants not included',
                                           'directional centers and seams checked; stage IK, shield damage/shrink and opponent hits unrun'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();report=audit(args.package);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in ('passed','neutral_center','main_radius','required_neutral_vertex_radius','directional_span','failures')}))
    raise SystemExit(0 if report['passed']else 1)
