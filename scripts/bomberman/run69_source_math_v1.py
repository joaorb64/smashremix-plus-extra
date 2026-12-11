"""Owned69 only: exact qualified sampling/world functions, no historical reads."""

import ast,inspect,math,textwrap

import numpy as np

import model_files as MF, jointanim as JA

BASIS_SHA="855901a6b82ba0d4f48981e3dd34e43fecddea5f8b360e08e7af11ac5874d1eb"

def need(x,m):
    if not x:raise ValueError(m)

def fractional_tree(source):
    tree = ast.parse(textwrap.dedent(source))
    before = ast.parse('bpy.context.scene.frame_set(fr)', mode='eval').body
    hits = []
    need(len(tree.body) == 1 and isinstance(tree.body[0], ast.FunctionDef) and (tree.body[0].name == 'sample'), 'Exact isolated GS.sample method required')

    class Frame(ast.NodeTransformer):

        def visit_Call(self, node):
            if ast.dump(node, include_attributes=False) == ast.dump(before, include_attributes=False):
                hits.append(node.lineno)
                return ast.copy_location(ast.parse('bpy.context.scene.frame_set(math.floor(fr),subframe=float(fr-math.floor(fr)))', mode='eval').body, node)
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(Frame().visit(tree))
    need(len(hits) == 1, 'Exact one frame/subframe conversion required')
    return (tree, len(hits))

def fractional_sample(original, report):
    tree, count = fractional_tree(inspect.getsource(original))
    ns = dict(original.__globals__, math=math)
    exec(compile(tree, '<RUN69 V2 exact established fractional GS.sample>', 'exec'), ns)
    sample_at = ns['sample']
    report['fractional_adapter'] = dict(replacement='frame_set(fr) -> frame_set(floor(fr),subframe=float(fr-floor(fr)))', calls_changed=count, all_other_sample_method_AST_exact=True, integer_reference='Original frozen GS.sample exact matrices at every integer call')
    report['sampling_witnesses'] = []

    def sample(self, fr):
        frame = math.floor(fr)
        subframe = float(fr - frame)
        scene = original.__globals__['bpy'].context.scene
        row = dict(requested=float(fr), expected_frame=frame, expected_subframe=subframe, action=self.ad.action.name, passed=False)
        report['sampling_witnesses'].append(row)
        result = sample_at(self, fr)
        row.update(actual_frame=scene.frame_current, actual_subframe=scene.frame_subframe)
        need(row['actual_frame'] == frame and row['actual_subframe'] == subframe, 'Actual evaluated Blender frame/subframe differs from requested quarter')
        if subframe == 0.0:
            reference = original(self, frame)
            row.update(integer_original_frame=scene.frame_current, integer_original_subframe=scene.frame_subframe, integer_original_matrices_exact=set(reference) == set(result) and all((bool((reference[n] == result[n]).all()) for n in result)))
            need(scene.frame_current == frame and scene.frame_subframe == 0.0 and row['integer_original_matrices_exact'], 'Fractional adapter changed actual integer sampling')
        row['passed'] = True
        return result
    return sample

def verify_stream(gs,f,profile,tools,writer,role):
    """Closed69 routine screen from this saved source, never cached points."""
    import bpy,figatree as FT
    from blend_gamespace import sample_action
    need(not gs.ad.drivers and not gs.ad.nla_tracks,'Exact source must have no hidden rig driver/NLA evaluation')
    original=type(gs).sample;restore=gs.keep();probe={};actual={};values={};raw={}
    try:
        type(gs).sample=source_sampler(original,probe)
        for tag,name in(('OLD','BOMBERMAN_RUN'),('NEW',profile['new_Action'])):
            action=bpy.data.actions[name]
            for c in curve_rows(action):need(not c.mute and not getattr(c.group,'mute',False)and not c.modifiers and not c.sampled_points and c.driver is None,'Immutable RUN evaluation state differs')
            frames,v,_=sample_action(gs,action);need(frames==33,'Both original/new RUN are exact32-tick loops');values[tag]=v;raw[tag]=writer(f,1,v,True)
            gs.use(action);actual[tag]={}
            for i in range(129):
                t=i/4;L=gs.sample(t);need(role.sha(role.canonical({n:v.tolist()for n,v in L.items()}))==profile['source129_local_matrix_SHA256'][tag][str(t)],'Every exact saved source matrix identity must replay');actual[tag][t]=L
        need(role.sha(raw['OLD'])==profile['old_RUN_SHA256']and role.sha(raw['NEW'])==role.RUN_SHA,'Original and new RUN normal-writer packets differ')
        old=bpy.data.actions['BOMBERMAN_RUN'];new=bpy.data.actions[profile['new_Action']]
        TS=lambda a:[c for c in tools['record'](a)['curves']if c[0].endswith('.location')or c[0].endswith('.scale')]
        ev=lambda a:[c for c in evaluation_record(a)if c['path'].endswith('.location')or c['path'].endswith('.scale')]
        need(TS(old)==TS(new)and ev(old)==ev(new),'All source TS keys/handles/evaluation changed')
        changed={2,4,5,6,10,11,12};lower={0,1,*range(14,25)}
        for n,v in values['OLD'].items():
            j=int(n[-2:])if n.startswith('joint_')else None
            for k,seq in v.items():
                if j not in changed or k[0]in('t','s'):need(max(abs(a-b)for a,b in zip(seq,values['NEW'][n][k]))<=2e-5,'Original undeclared channel/TS bound changed')
        decoded={tag:FT.load(f,b,flags=1)for tag,b in raw.items()}
        need(all(d['frames']==33 and d['loop']and d['note']is None for d in decoded.values()),'Both exact33-state native loops required')
        for j in lower:need(decoded['OLD']['values'].get(f'joint_{j:02d}')==decoded['NEW']['values'].get(f'joint_{j:02d}'),'All serialized lower/gait channels must remain exact')
        geo,_=MF.decode_model(f,f.details['hi']['joints'],f.details['hi']['mobjs'],[(j.index,j.dl)for j in f.details['hi']['joints']if j.dl is not None]);need(len(geo.tris)==286,'Entire actual current286-triangle model required')
        allowed={(x[0],x[1],x[2],x[3],tuple(x[4]))for x in profile['immutable_boot_debt_keys']};need(len(allowed)==58,'Exact58 inherited boot keys');seen=set();quality=[]
        for i in range(129):
            t=i/4;sw={tag:chain_world(f,L[t])for tag,L in actual.items()};nw={tag:packed_world(f,d['values'],t)for tag,d in decoded.items()};maximum=0.;bootdelta=0.;floor=float('inf')
            for ti,tri in enumerate(geo.tris):
                for ci,c in enumerate(tri.corners):
                    owner=int(c[0]);p=np.asarray([*c[1],1.]);eo=((sw['OLD'][owner]-nw['OLD'][owner])@p)[:3];en=((sw['NEW'][owner]-nw['NEW'][owner])@p)[:3];error=float(abs(en).max());maximum=max(maximum,error)
                    if owner in(18,23):
                        need(np.array_equal(sw['OLD'][owner]@p,sw['NEW'][owner]@p)and np.array_equal(nw['OLD'][owner]@p,nw['NEW'][owner]@p),'Every live boot source/decoded corner must remain exact');bootdelta=max(bootdelta,float(abs((sw['NEW'][owner]-sw['OLD'][owner])@p).max()));floor=min(floor,float((nw['NEW'][owner]@p)[1]))
                    if error>2:
                        key=(t,ti,ci,owner,tuple(float(x)for x in c[1]));need(t%1!=0 and owner in(18,23)and key in allowed and np.array_equal(eo,en),'New over2 point/owner or changed inherited error forbidden');seen.add(key)
            need(bootdelta<=2e-5 and abs(floor)<=2,'Original boot/floor bounds remain unchanged');quality.append(dict(tick=t,maximum_source_packed_error=maximum,packed_lowest_boot=floor))
        need(seen==allowed,'Every inherited boot key must match without omission/addition')
        need(max(float(abs(a-b).max())for a,b in zip(chain_world(f,actual['NEW'][0.]),chain_world(f,actual['NEW'][32.])))<=1e-5,'Source loop closure changed')
        need(all(x['passed']for x in probe['sampling_witnesses']),'Every actual frame/subframe must match')
        return dict(passed=True,original_RUN_fresh_RAW_exact=True,new_RUN_fresh_RAW_exact=True,all129_old_new_source_matrices_exact=True,all129_geometry_rows=quality,exact58_live_baseline_keys=True,all_lower_native_channels_exact=True,TS2e_5_integer2_changed_geometry2_floor2_loop1e_5=True,global_fractional2_accepted=False)
    finally:type(gs).sample=original;restore()

def basis_locals(gs):
    import numpy as np
    expected = {f'joint_{i:02d}' for i in range(25)} | {'TransN', 'XRotN', 'YRotN'}
    need(set(gs.bones) == expected and (not gs.added_parent), 'Exact existing28-bone rig, no added/fallback hierarchy')
    A = np.asarray(gs.A, dtype=np.float64)
    Ai = np.asarray(gs.Ai, dtype=np.float64)
    out = {}
    proof = {}
    for name in gs.bones:
        bone = gs.arm.pose.bones[name]
        data = gs.arm.data.bones[name]
        p = bone.parent.name if bone.parent else None
        need(data.inherit_scale == 'FULL' and data.use_inherit_rotation and data.use_local_location and all((c.mute for c in bone.constraints)), 'Actual FULL/local-location/inherit-rotation and muted constraints required')
        need(tuple(bone.scale) == (1.0, 1.0, 1.0) and bone.rotation_mode == 'QUATERNION', 'This exact RUN comparison requires actual unit scales/quaternion controls')
        R = np.asarray(data.matrix_local, dtype=np.float64)
        M = np.asarray(bone.matrix_basis, dtype=np.float64)
        C = np.asarray(gs.corr[name], dtype=np.float64)
        need(np.array_equal(C[:, 3], [0.0, 0.0, 0.0, 1.0]) and np.array_equal(C[3, :], [0.0, 0.0, 0.0, 1.0]), 'Actual correction must be pure affine orientation')
        if p is None:
            L = Ai @ R @ M @ np.linalg.inv(C) @ A
        else:
            need(p in gs.corr and p in expected, 'No non-game parent or glTF fallback may be inferred')
            Rp = np.asarray(gs.arm.data.bones[p].matrix_local, dtype=np.float64)
            Cp = np.asarray(gs.corr[p], dtype=np.float64)
            need(np.array_equal(Cp[:, 3], [0.0, 0.0, 0.0, 1.0]) and np.array_equal(Cp[3, :], [0.0, 0.0, 0.0, 1.0]), 'Actual parent correction must be pure affine orientation')
            L = Ai @ Cp @ np.linalg.inv(Rp) @ R @ M @ np.linalg.inv(C) @ A
        need(np.isfinite(L).all(), 'Nonfinite direct rig-local matrix')
        out[name] = L
        proof[name] = dict(parent=p, inherit_scale=data.inherit_scale, inherit_rotation=data.use_inherit_rotation, local_location=data.use_local_location, all_constraints_muted=all((c.mute for c in bone.constraints)), location=list(bone.location), scale=list(bone.scale), matrix_basis=[list(r) for r in bone.matrix_basis], rest_world=[list(r) for r in data.matrix_local], correction=[list(r) for r in gs.corr[name]])
    return (out, proof)

def curve_rows(action):
    return list(action.fcurves) if action.is_action_legacy else [c for l in action.layers for s in l.strips for bag in s.channelbags for c in bag.fcurves]

def evaluation_record(action):
    """Explicit evaluation state in addition to the inherited key serializer."""
    rows = []
    for c in curve_rows(action):
        rows.append(dict(path=c.data_path, index=c.array_index, mute=c.mute, lock=c.lock, group=c.group.name if c.group else None, group_mute=getattr(c.group, 'mute', False), auto_smoothing=getattr(c, 'auto_smoothing', None), sampled=[list(p.co) for p in c.sampled_points], modifiers=[dict(type=m.type, mute=m.mute, active=m.active) for m in c.modifiers], driver_type=c.driver.type if c.driver else None))
    return rows

def chain_world(f, local):
    result = []
    for j in f.details['hi']['joints']:
        L = np.asarray(local['joint_' + str(j.index).zfill(2)], dtype=np.float64)
        result.append(L if j.parent is None else result[j.parent] @ L)
    return result

def packed_world(f, values, t):
    local = {}
    for j in f.details['hi']['joints']:
        rest = JA.rest_values(j)
        v = {}
        for k, r in rest.items():
            seq = values.get('joint_' + str(j.index).zfill(2), {}).get(k)
            if seq is None:
                v[k] = r
                continue
            a = min(int(math.floor(t)), len(seq) - 1)
            b = min(a + 1, len(seq) - 1)
            v[k] = (1 - (t - a)) * seq[a] + (t - a) * seq[b]
        M = np.eye(4)
        M[:3, :3] = MF.rot_zyx(v['rx'], v['ry'], v['rz']) * [v['sx'], v['sy'], v['sz']]
        M[:3, 3] = [v[k] for k in ('tx', 'ty', 'tz')]
        local['joint_' + str(j.index).zfill(2)] = M
    return chain_world(f, local)

def source_sampler(original, report):
    legacy = fractional_sample(original, report)
    report['basis_source_samples'] = []
    report['source_matrix_adapter'] = dict(full_matrix_actual_rest_relative_and_evaluated_basis=True, legacy_clock_witnesses_do_not_claim_returned_basis_matrices_bit_identical_to_legacy=True, no_scalar_channel_substitution=True, all28_FULL_unit_scale_constraints_and_corrections_checked=True, qualified_basis_helper_SHA=BASIS_SHA)

    def sample(gs, t):
        legacy_value = legacy(gs, t)
        value, proof = basis_locals(gs)
        report['basis_source_samples'].append(dict(tick=float(t), action=gs.ad.action.name, source_local={n: v.tolist() for n, v in value.items()}, legacy_to_basis_local_max=max((float(abs(value[n] - legacy_value[n]).max()) for n in value))))
        return value
    return sample
