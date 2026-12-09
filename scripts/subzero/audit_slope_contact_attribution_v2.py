"""Read matching Sub/Captain contour operands and measured boot geometry.

This executes no native CPU, exporter, Blender, build or rendering. Same-frame
stock-shoe transport is an explicitly host-only affine diagnostic, not a stock
actor replay or a reconstructed native matrix capture.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import legs
from tests.blitz_mips import symbols
from scripts.subzero import ground_compact_public_contract_v1 as P
from scripts.subzero.compiled_ground_compact_private_v1 import table_metadata
from scripts.subzero.ground_movement_man_v6 import ManRom

NATIVE = 'c899d9bb349304e54481e956495c90217ef3578276131816dae13622ceba8959'
RUNWAY = '7f698447332cf56c52937e0965e76378c0cf98c8b256318c1c6325e8522f7c7f'
ACTIONS = {'IDLE':10,'DASH':15,'RUN':16,'RUN_BRAKE':17}
TICKS = (2,6,22,32,42,52,79)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def raw_sha(raw):
    return hashlib.sha256(raw).hexdigest()


def in_memory_fighter(main,model,mi,me,ci):
    fighter = MF.Fighter(main,model,MF.chain(main,mi),MF.chain(main,me),
        MF.chain(model,ci),MF.attributes_offset(main))
    common = fighter.ptr_main(fighter.attr+MF.A_COMMONPARTS)
    if common is None or common[0] != 'main':
        raise ValueError('Actual main commonparts container required')
    for number,detail in enumerate(('hi','lo')):
        descriptor = fighter.ptr_main(common[1]+16*number)
        if descriptor is None or descriptor[0] != 'char':
            raise ValueError('Actual model-backed descriptor required')
        fighter.details[detail] = dict(joints=MF.read_skeleton(model,fighter.char_int,descriptor[1]))
    return fighter


def joint_words(joint):
    return struct.pack('>9f',*joint.r,*joint.t,*joint.s).hex()


def body_chain(fighter,root):
    joints = fighter.details['hi']['joints']
    row = []
    current = root-4
    while True:
        joint = joints[current]
        row.append(dict(source_joint=current,game_joint=current+4,parent=joint.parent,
            local_TRS_BEfloat32=joint_words(joint),translation=joint.t.tolist()))
        children = [j.index for j in joints if j.parent == current]
        if not children:
            break
        if len(children) != 1 or len(row) > 8:
            raise ValueError('Declared leg must be one finite child chain')
        current = children[0]
    return row


def stream(raw,head,start):
    fields = MF.chain(raw,head)
    offset,rows = start,[]
    for _ in range(32):
        word = struct.unpack_from('>I',raw,offset)[0]
        opcode = word>>26
        if opcode not in (0,1,2,14,36,37,38,47):
            raise ValueError('Unreviewed event opcode in scoped stock stream')
        size = 16 if opcode==38 else 8 if opcode==36 else 4
        row = dict(offset=offset,opcode=opcode,bytes=size,raw_hex=raw[offset:offset+size].hex())
        if opcode==47:
            row['contour_flags'] = word&7
        if opcode==36:
            row['internal_target'] = fields[offset+4]
        rows.append(row)
        if opcode in (0,37):
            return rows
        offset += size
    raise ValueError('Stock event scope does not terminate or pause within32 commands')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('capture','package','native','runway','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    args = ap.parse_args()
    output = P.fresh_output(args.output,[args.capture,args.package,args.native,args.runway])
    if sha(args.native)!=NATIVE or sha(args.runway)!=RUNWAY:
        raise ValueError('Exact completed native/root-floor subjects required')
    native = P.C.read(args.native)
    public = P.guard(args.package)
    parity = P.require_public_compile(args.capture,args.package)
    if native['passed'] is not True or native['public104_RAW']!=public['RAW']:
        raise ValueError('Current matched public104 native subject required')
    protected = dict(native['protected_readset_RAW'])
    for path in (args.native,args.runway,Path(__file__),
            ROOT/'artifacts/bomberman/research/native/fttypes.h',
            ROOT/'artifacts/bomberman/research/native/ftdef.h',
            ROOT/'artifacts/bomberman/research/native/ftparam.c',
            ROOT/'artifacts/bomberman/research/native/ftmain.c',
            ROOT/'artifacts/bomberman/runtime-draft/native/mpcommon.c'):
        protected[str(path.resolve())] = sha(path)
    build = P.C.read(args.capture/'build.json')
    rom = ManRom(Path(build['captured_rom']))
    _,_,table = table_metadata(rom,build)
    labels = symbols(Path(build['captured_symbols']))
    sub_data = labels['Character.SUBZERO_character_struct']
    captain_data = rom.word(0x80116E10+7*4)
    # The matching primary FTKind enum names Captain as7; profile donor is EC/14C.
    if (rom.word(captain_data),rom.word(captain_data+12))!=(236,332):
        raise ValueError('Actual stock Captain donor resources differ')
    main_entry,model_entry = table[236],table[332]
    stock_main,stock_model = [bytes(e.extract('data')) for e in (main_entry,model_entry)]
    donor = P.C.read(args.capture/'inputs/profile.json')['donor']
    if (raw_sha(stock_main)!=donor['main']['sha256']
            or raw_sha(stock_model)!=donor['character']['sha256']):
        raise ValueError('Whole actual stock donor bytes differ from selected rig authority')
    stock = in_memory_fighter(stock_main,stock_model,main_entry.tbl,main_entry.res,model_entry.tbl)
    sub = MF.load(args.capture/'processed/main.bin',args.capture/'processed/character.bin',
        main_int_head=donor['main']['table_head'],main_ext_head=donor['main']['resource_head'],
        char_int_head=donor['character']['table_head'])
    if (len(stock.details['hi']['joints'])<25 or len(sub.details['hi']['joints'])<25
            or any((a.parent,a.depth,joint_words(a))!=(b.parent,b.depth,joint_words(b))
                for a,b in zip(stock.details['hi']['joints'][:25],sub.details['hi']['joints'][:25]))):
        raise ValueError('All25 selected body bind transforms must match actual Captain')
    attributes = {name:legs.read(f) for name,f in (('Sub',sub),('Captain',stock))}
    if attributes['Sub']!=attributes['Captain']:
        raise ValueError('Actual contour operand equality differs')
    selected_attributes = {}
    for name,f in (('Sub',sub),('Captain',stock)):
        selected_attributes[name] = {key:MF.f32(f.main,f.attr+off) for key,off in
            (('size',0),('traction',0x24),('dash_speed',0x28),('dash_decel',0x2C),('run_speed',0x30),('dash_to_run',0x70))}
    if selected_attributes['Sub']!=selected_attributes['Captain']:
        raise ValueError('Matching native size/movement operands differ')
    motion_ids = [rom.word(at+4) for at in (sub_data,captain_data)]
    if motion_ids!=[235,235]:
        raise ValueError('Shared actual mainmotion resource differs')
    motion = bytes(table[235].extract('data'))
    bindings = {}
    for name,at in (('Sub',sub_data),('Captain',captain_data)):
        array = rom.word(at+0x64)
        bindings[name] = {}
        for slot,action in ACTIONS.items():
            index = rom.word(0x80128DD8+20*action)>>22
            fid,command,flags = [rom.word(array+12*index+4*k) for k in range(3)]
            bindings[name][slot] = dict(action=action,index=index,file=fid,command=command,
                flags=flags,events=stream(motion,table[235].tbl,command))
    if any(bindings['Sub'][s]['command']!=bindings['Captain'][s]['command'] for s in ACTIONS):
        raise ValueError('Shared contour event offsets differ')
    words = {0x800DE1B0:0x8E2A02FC,0x800DE1B4:0x8E270300,
        0x800DE24C:0x8E2D0304,0x800DE250:0x8E270308,
        0x800EBC3C:0x8DCF0010,0x800EBC4C:0x8DE40010,
        0x800EBD20:0x8C900010,0x800EBD24:0x8E020010,0x800EBD28:0xC44A001C}
    if any(rom.word(at)!=word for at,word in words.items()):
        raise ValueError('Matched contour attribute/child.child consumer differs')
    joints = stock.details['hi']['joints']
    geometry,_ = MF.decode_model(stock,joints,{},[(j.index,j.dl) for j in joints])
    clouds = {j:sorted({tuple(c[1]) for t in geometry.tris if t.joint==j for c in t.corners}) for j in (19,24)}
    runway = P.C.read(args.runway)
    floor = next(f['points'] for g in runway['stage']['collision_groups'] for f in g['floors'] if f['line']==1)
    def gap(point):
        a,b = next((a,b) for a,b in zip(floor,floor[1:]) if a[0]<=point[0]<=b[0])
        dx,dy = b[0]-a[0],b[1]-a[1]
        return ((point[1]-a[1])*dx-(point[0]-a[0])*dy)/math.hypot(dx,dy)
    rows = []
    for context in native['contexts']:
        for tick in TICKS:
            frame = context['frames'][tick]
            for joint in (19,24):
                points = frame['feet'][str(joint)]
                local = np.asarray([p['local_xyz'] for p in points])
                measured = np.asarray([p['world_xyz'] for p in points])
                design = np.column_stack((local,np.ones(len(local))))
                matrix,_,rank,_ = np.linalg.lstsq(design,measured,rcond=None)
                if len(local)!=11 or rank!=4:
                    raise ValueError('All11 independent local/world boot constraints required')
                residual = np.max(np.abs(design@matrix-measured),axis=0)
                ulp = np.max(np.spacing(np.abs(measured).astype(np.float32)).astype(float),axis=0)
                comparison = np.column_stack((clouds[joint],np.ones(len(clouds[joint]))))@matrix
                expected = min(p['signed_floor_height'] for p in points)
                if abs(min(map(gap,measured))-expected)>1e-8:
                    raise ValueError('Same source floor calculation differs from recorded native diagnostics')
                rows.append(dict(facing=context['facing'],iteration=tick,status=frame['status'],clock=frame['clock'],
                    source_joint=joint,least_squares_input_points=11,rank=int(rank),
                    recovered_affine_4x3=matrix.tolist(),observed_readback_error_by_axis=residual.tolist(),
                    observed_error_over_max_input_coordinate_ULP=(residual/ulp).tolist(),
                    selected_boot_minimum_signed_gap=expected,
                    stock_boot_same_frame_host_prediction_minimum_signed_gap=float(min(map(gap,comparison))),
                    native_stock_actor_or_matrix_capture_accepted=False))
    result = dict(schema='subzero-slope-contact-static-attribution-v2',passed=True,
        native_full_sha256=NATIVE,public_compile=parity,public104_RAW=public['RAW'],
        stock_Captain=dict(kind=7,FTData=captain_data,main_file=236,model_file=332,
            main_sha256=raw_sha(stock_main),model_sha256=raw_sha(stock_model)),
        all25_body_bind_parent_depth_TRS_exact=True,contour_attributes=attributes,
        size_and_movement_attributes=selected_attributes,
        leg_chains={side:body_chain(sub,attributes['Sub'][key]) for side,key in (('right','r_id'),('left','l_id'))},
        shin_probe_ratios={side:float(attributes['Sub'][key]/np.linalg.norm(sub.details['hi']['joints'][ankle].t))
            for side,key,ankle in (('right','r_len',23),('left','l_len',18))},
        shared_mainmotion_file235_sha256=raw_sha(motion),bindings=bindings,
        compiled_consumer_words={hex(at):hex(word) for at,word in words.items()},
        primary_semantics='800EBC0C probes configured(length,0,0) in target.child.child;800EBD08 solves using that probe and current child.child translate.x. DDF74 adds floorY(probeX)-rootY to the animated probe; it does not orient a finite shoe sole to the floor.',
        stock_boot_geometry={str(j):dict(triangles=sum(t.joint==j for t in geometry.tris),unique_packed_vertices=clouds[j]) for j in (19,24)},
        same_recorded_frame_geometry_comparison=rows,
        configuration_mismatch_identified=False,
        stock_boot_host_prediction_below_selected_in_all28_rows=all(r['stock_boot_same_frame_host_prediction_minimum_signed_gap']<r['selected_boot_minimum_signed_gap'] for r in rows),
        interpretation='Matching stock rig, operands and contour commands reject a Sub-specific ID/length mismatch. The larger stock boots extend farther below the same measured Sub boot frames in this host-only geometry comparison. This is consistent with single-probe contour limitations, but does not establish normal stock-native runtime behavior.',
        actual_native_contour_entries_or_TRS_writes_observed=False,
        new_native_CPU_Blender_export_build_render_source_physics_or_GPU_accepted=False)
    for module in list(sys.modules.values()):
        name = getattr(module,'__file__',None)
        if name:
            path = Path(name).resolve()
            if path.suffix=='.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                protected[str(path)] = sha(path)
    result['protected_readset_RAW'] = protected
    result['all_readsets_unchanged'] = all(sha(Path(p))==h for p,h in protected.items())
    result['all_readsets_unchanged'] &= P.guard(args.package)['RAW']==public['RAW']
    if not result['all_readsets_unchanged']:
        raise ValueError('A source/native/helper readset changed')
    output.parent.mkdir(parents=True,exist_ok=True)
    payload = P.C.encode(result)
    with output.open('xb') as stream_out:
        stream_out.write(payload)
    print(json.dumps(dict(passed=True,report=str(output),sha256=sha(output),
        configuration_mismatch=False,host_geometry_rows=len(rows),native_executed=False)))


if __name__=='__main__':
    main()
