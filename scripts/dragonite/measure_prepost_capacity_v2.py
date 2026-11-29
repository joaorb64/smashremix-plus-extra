"""Root-only allocation ledger for failed V3 versus shared state-only material DLs.

Reconstructs blobs in memory, never writes a model/Main or appends relocations.
Measurement is not emission, cache, native, visual, motion or GPU acceptance.
"""
import argparse
from collections import Counter
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import gbi_writer as GW
import import_fighter as IF
import materials as MAT
import model_files as MF
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.emit_indexed_model_v1 import Tiles, source_object
from scripts.dragonite.donor_prologue_v1 import actual_prologue

READY = '0949789168df50c08bc1b73db6def3040ccfcaf9ea46edcc079df85f4709b6b1'
FAILED = 'a2635e0b0e7394af2ee9b7b7938c9b31760c5c02ee7d87a5f4772de9875b09bb'
SIZES = '824c288c9d96cfbe9ad17d837cba53b8f2395f16c6cbfc6f30533c5c2669d2d9'
LEDGER_V1 = '6f5cd4aaced01f18a7348d78d50fa3444989ac8ce498135d8f601824a65059f6'
# No VTX/TRI/matrix/stack/segment calls; only material/texture device state.
STATE_OPS = {0xD7, 0xD9, 0xE2, 0xE3, 0xE6, 0xE7, 0xE8,
             0xF0, 0xF2, 0xF3, 0xF5, 0xF9, 0xFA, 0xFB, 0xFC, 0xFD}
EMISSION_POSITIVE = CACHE_POSITIVE = NATIVE_POSITIVE = None


class LedgerBlob(GW.Blob):
    def __init__(self, base):
        super().__init__(base)
        self.kind = None
        self.vertex_payload_ids = set()
        self.entries = []

    def add(self, data, align=8):
        before = self.here()
        kind = self.kind or ('pooled_VTX_batches' if id(data) in self.vertex_payload_ids else 'context_programs')
        at = super().add(data, align)
        self.entries.append(dict(kind=kind, offset=at, bytes=len(data), alignment_bytes=at-before))
        return at


class LedgerWriter(GW.DLWriter):
    def finish(self):
        # Execute the unchanged writer's real global batch/DL pooling.
        self.blob.vertex_payload_ids = {id(data) for _, data in self.vtx_loads}
        try:
            return super().finish()
        finally:
            self.blob.vertex_payload_ids.clear()


def reconstruct(native, fit, tiles, plan, passes, prologue, shared_state, shared_prologue=False):
    base = (len(native.char)+7)&~7
    blob = LedgerBlob(base)
    stored, state_lists, setup_counts, program_commands = {}, {}, Counter(), Counter()
    def allocate(data, kind, align=8):
        blob.kind = kind
        try: return blob.add(data, align)
        finally: blob.kind = None
    def store(data, kind):
        if data not in stored: stored[data] = allocate(data, 'indexed_'+kind)
        return stored[data]
    def material_bytes(material):
        tile = tiles.get(material)
        D.need(tile.cutout and not tile.uses_mobj() and not tile.special(), 'Unchanged inline indexed mask material required')
        code = GW.g(0xE7000000)+b''.join(GW.g(*c) for c in tile.state_commands())
        block, fix = tile.block(0)
        pointers = [(len(code)+off, store(tile.inline_data(kind),kind)) for off,kind in fix]
        return code+block, pointers
    def setup(dw, material):
        setup_counts[material] += 1
        if not shared_state:
            code, pointers = material_bytes(material)
            dw.raw(code, pointers)
        else:
            if material not in state_lists:
                code, pointers = material_bytes(material)
                D.need(len(code)%8 == 0 and all(code[i] in STATE_OPS for i in range(0,len(code),8)),
                    'Shared candidate contains a non-state/matrix/cache/unknown command')
                D.need(all(code[off] == 0xFD and off%8 == 0 for off,target in pointers),
                    'Shared state relocations must be actual indexed image/palette loads only')
                at = allocate(code+GW.g(0xDF000000), 'shared_material_state_programs')
                for off,target in pointers: blob.ptr(at+off+4,target)
                state_lists[material] = dict(offset=at, bytes=len(code)+8, commands=len(code)//8,
                    relocated_image_palette_fields=[at+off+4 for off,target in pointers])
            dw.raw(GW.g(0xDE000000), [(0,state_lists[material]['offset'])])
        dw.alpha_compare = True
    shared_header = allocate(prologue+GW.g(0xDF000000),'shared_real_prologue_state_program') if shared_prologue else None
    live, cache, seen = {}, {}, []
    peak = episodes = context_count = 0
    for index,event in enumerate(plan['events']):
        owner = fit['joints'][index//2]['parent'] if index%2 == 0 else index//2
        D.need(event['context']==index and event['owner']==owner and len(live)==event['retained_before'],
            'Actual source32 context/lifetime differs')
        dw = LedgerWriter(blob,GW.g(0xDE000000) if shared_prologue else prologue); dw.wedges = {}; dw.alpha_compare = False
        if shared_prologue: dw.fixups.append((0,0,shared_header))
        runs = []
        for row in event['draw']:
            material,corners = passes[row['pass_id']]
            D.need(material==row['material'], 'Ordered source material differs')
            triangle = []
            for (joint,data),slot in zip(corners,row['corner_slots']):
                if isinstance(slot,str):
                    D.need(slot=='current_owner_scratch0..8' and joint==owner, 'Scratch owner changed')
                    key=(joint,data);dw.wedges[key]=bytes.fromhex(data);triangle.append(key)
                else:
                    D.need(9<=slot<32 and slot in live and cache[slot]==(joint,data), 'Retained owner/bytes changed')
                    triangle.append(('slot',slot))
            if runs and runs[-1][0]==material:runs[-1][1].append(triangle)
            else:runs.append([material,[triangle]])
            seen.append(row['pass_id'])
        for material,triangles in runs: GW.emit_tris(dw,{material:triangles},setup,limit=9)
        for slot in list(live):
            if live[slot]==index:del live[slot]
        for load in event['loads']:
            D.need(load['owner']==owner and load['slot'] not in live, 'Retained load schedule differs')
            dw.vtx([bytes.fromhex(load['native_VTX_hex'])],load['slot'])
            cache[load['slot']]=(owner,load['native_VTX_hex']);live[load['slot']]=load['last_use_context'];episodes+=1
        peak=max(peak,len(live))
        D.need(len(live)==event['retained_after_load']<=23, 'Cache32/MIN9 changed')
        if dw.alpha_compare:dw.raw(GW.g(0xE7000000)+b''.join(GW.g(*c) for c in MAT.ALPHA_COMPARE_OFF))
        if event['draw'] or event['loads']:
            D.need(owner is not None, 'Root-pre source matrix invented')
            dw.finish();context_count+=1
            for code in dw.cmds:
                D.need(len(code)%8==0, 'GBI command alignment changed')
                program_commands.update(code[i] for i in range(0,len(code),8))
    D.need(Counter(seen)==Counter(range(2343)) and not live and peak==22 and episodes==270,
        'Full2343 passes/270 load/peak22 schedule changed')
    for _ in range(32):allocate(bytes(8),'node_pointer_pairs')
    descriptor = bytearray()
    for row in fit['joints']:
        depth=0;parent=row['parent']
        while parent is not None:depth+=1;parent=fit['joints'][parent]['parent']
        v=row['bind_local_values'];descriptor.extend(struct.pack('>II9f',depth,0,
            *[v[k]for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz')]))
    descriptor.extend(struct.pack('>I',MF.DOBJDESC_END));allocate(descriptor,'source32_descriptors')
    allocate(bytes(128),'genuine_COMMON_auxiliary_arrays');allocate(bytes(128),'genuine_COMMON_auxiliary_arrays')
    totals=Counter();counts=Counter()
    for entry in blob.entries:
        totals[entry['kind']]+=entry['bytes'];totals['alignment_padding']+=entry['alignment_bytes'];counts[entry['kind']]+=1
    D.need(sum(totals.values())==len(blob.b), 'Allocation ledger does not close')
    return dict(blob_bytes=len(blob.b),total_character_bytes=base+len(blob.b),native_cap=D.CAP,
        within_unchanged_cap=base+len(blob.b)<=D.CAP,capacity_headroom=D.CAP-base-len(blob.b),
        category_bytes=dict(totals),category_allocations=dict(counts),allocations=blob.entries,
        material_setup_runs=sum(setup_counts.values()),per_material_setup_runs=dict(setup_counts),
        shared_material_programs=state_lists,top_level_command_opcode_counts={hex(k):v for k,v in program_commands.items()},
        global_VTX_pooling_unchanged=True,unique_pooled_VTX_batches=sum(k[0]=='vtx'for k in blob.shared),
        shared_real_prologue_state_program=shared_header,real_prologue_bytes=len(prologue),
        shared_prologue_return_has_no_VTX_TRI_matrix_cache_or_nested_calls=shared_prologue,
        source_passes=2343,ordered_corners=7029,actual_context_programs=context_count,
        retained_loads=episodes,peak_retained=peak,cache32=32,MIN_FREE_SLOTS=9,
        model_or_Main_or_relocation_output_written=False)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required for reconstruction')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    args.output=args.output.resolve();args.output.mkdir(parents=True,exist_ok=False)
    result=dict(schema='dragonite-prepost-V3-typed-inner-DL-capacity-ledger-v2',measurement_completed=False,
        emitted_or_native_cache_or_visual_accepted=False)
    try:
        ready_path=ROOT/'artifacts/dragonite/prepost-model-ready-v3/readiness.json';ready=D.read(ready_path)
        D.need(D.sha(ready_path)==READY and all(D.sha(ROOT/p)==h for p,h in ready['helper_sha256'].items()) and
            all(D.sha(p)==h for p,h in ready['actual_input_RAW_sha256'].items()),'Frozen55 producer/source bytes changed')
        failed_path=ROOT/'artifacts/dragonite/indexed-prepost-model-v3/native-model.json'
        sizes_path=failed_path.with_name('preappend-sizes.json')
        D.need(D.sha(failed_path)==FAILED and D.sha(sizes_path)==SIZES and not D.read(failed_path)['pass_emission'],
            'Exact actual V3 capacity failure required')
        old_ledger_path=ROOT/'artifacts/dragonite/prepost-capacity-ledger-v1/allocation-ledger.json'
        D.need(D.sha(old_ledger_path)==LEDGER_V1 and D.read(old_ledger_path)['measurement_completed'],
            'Actual completed V1 reconstruction and failed shared44 result required')
        fit,tile_plan,inputs=D.prerequisites(ROOT/'artifacts/dragonite/native32-fit-v1',ROOT/'artifacts/dragonite/runtime-texture256-v1')
        payload=D.read(ROOT/'artifacts/dragonite/model-source-v1/source-geometry.json')
        plan=D.read(ROOT/'artifacts/dragonite/cache-reload-research-v1/prepost-plan.json')
        donor=ROOT/'artifacts/godzilla/native-gbowser-v1';manifest=D.read(donor/'manifest.json');files=manifest['fighter_files']
        native=MF.load(donor/files['main'],donor/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
        obj=source_object(payload,tile_plan);tiles=Tiles(tile_plan)
        inverse=[np.linalg.inv(j['bind_world_native'])for j in fit['joints']];passes=[]
        for material,vertices in obj['tris']:
            corners=[]
            for vertex in vertices:
                owner=int(obj['joint'][vertex]);point=(inverse[owner]@np.r_[obj['pos'][vertex],1.])[:3]
                normal=inverse[owner][:3,:3]@obj['nrm'][vertex];normal/=np.linalg.norm(normal)
                corners.append((owner,GW.vertex(point,normal,obj['uv'][vertex]*[64,32]).hex()))
            passes.append((material,corners))
        prologue=next((p for p in (IF.prologue_of(native,j.dl)for j in native.details['hi']['joints']if j.dl is not None)if len(p)>=16),b'')
        prologue=b''.join(prologue[i:i+8]for i in range(0,len(prologue),8)if struct.unpack_from('>I',prologue,i)[0]!=0xE200001C)
        original=reconstruct(native,fit,tiles,plan,passes,prologue,False)
        D.need(original['blob_bytes']==D.read(sizes_path)['actual_blob_bytes']==676928 and
            original['total_character_bytes']==740992,'Ledger did not reproduce actual V3 byte count exactly')
        result['failed_V3_reconstruction']=original;D.write(args.output/'allocation-ledger.json',result)
        shared=reconstruct(native,fit,tiles,plan,passes,prologue,True)
        D.need(len(shared['shared_material_programs'])==44 and shared['global_VTX_pooling_unchanged'],
            'All44 bounded state-only programs and existing VTX pooling required')
        D.need(shared['total_character_bytes']==456496 and not shared['within_unchanged_cap'],
            'Actual original shared44 infeasible size must remain exact')
        real_header,header_contract=actual_prologue(native)
        typed_inline=reconstruct(native,fit,tiles,plan,passes,real_header,True)
        typed_shared=reconstruct(native,fit,tiles,plan,passes,real_header,True,True)
        D.need(typed_inline['real_prologue_bytes']==64 and typed_shared['real_prologue_bytes']==64 and
            len(typed_shared['shared_material_programs'])==44 and
            typed_shared['category_bytes']['shared_real_prologue_state_program']==72,
            'Actual typed64 header and separate returning72-byte state-only list required')
        inputs.update(ready['actual_input_RAW_sha256']);inputs[str(ready_path)]=READY
        inputs[str(old_ledger_path)]=LEDGER_V1
        inputs[str(failed_path)]=FAILED;inputs[str(sizes_path)]=SIZES
        D.need(all(D.sha(p)==h for p,h in inputs.items()),'Read-only measurement changed an input')
        result.update(measurement_completed=True,shared44_state_only_reconstruction=shared,
            typed64_inline_header_shared44_reconstruction=typed_inline,
            typed64_shared_RETURN_header_shared44_reconstruction=typed_shared,actual_typed_header_contract=header_contract,
            preserved_actual_V1_ledger_sha256=LEDGER_V1,
            actual_failed_V3_sha256=FAILED,actual_failed_sizes_sha256=SIZES,
            helper_sha256=D.sha(__file__),actual_input_RAW_sha256=inputs,
            state_only_whitelist=[hex(op)for op in sorted(STATE_OPS)],
            no_nested_state_calls_or_VTX_TRI_matrix_cache_or_segment_commands=True,
            future_emitter_and_bounded_nested_decode_audit_required=True,
            native_constructor_preload_visibility_motion578_GPU_still_pending=True)
        D.write(args.output/'allocation-ledger.json',result)
    except BaseException:
        result['measurement_completed']=False;result['exception']=traceback.format_exc()
        (args.output/'exception.txt').write_text(result['exception'],encoding='utf-8')
        D.write(args.output/'allocation-ledger.json',result);raise


if __name__=='__main__':main()
