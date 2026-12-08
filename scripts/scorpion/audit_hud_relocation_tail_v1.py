"""Prove the specific HUD-added relocation link without normalizing other bytes."""
import hashlib,json,struct
from pathlib import Path

def need(ok,message):
    if not ok:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()

def chain(data,head):
    result={};at=head
    while True:
        need(type(at) is int and at%4==0 and 0<=at<=len(data)-4 and at not in result,
             'invalid/cyclic internal relocation chain')
        word=struct.unpack_from('>I',data,at)[0]
        target=(word&65535)*4
        need(target<len(data),'internal target outside File')
        result[at]=dict(word=hex(word),target=target,next_word=word>>16)
        if word>>16==65535:return result
        at=(word>>16)*4

def run(root):
    root=Path(root);capture=root/'artifacts/scorpion/native-display-diagnosis-20261208-v7'
    footprint=root/'artifacts/scorpion/submitted-material-footprint-20261208-v1/report.json'
    source_path=root/'extra_characters/Scorpion/character.bin'
    processed_path=root/'artifacts/scorpion/model-role-correspondence-20261208-v1/reconstruction-run/processed-hud/character.bin'
    inputs=[capture/'native-display.json',footprint,source_path,processed_path]
    before={str(p):sha(p.read_bytes()) for p in inputs}
    native=json.loads(inputs[0].read_bytes());foot=json.loads(footprint.read_bytes())
    source,processed=source_path.read_bytes(),processed_path.read_bytes()
    base=int(foot['HUD']['model_base'],16)
    at=198176;site=at+4
    a,b=struct.unpack_from('>II',source,at);pa,pb=struct.unpack_from('>II',processed,at)
    need(a==pa and (b&65535)==(pb&65535),'command/target changed beyond relocation link')
    oldchain,newchain=chain(source,4),chain(processed,4)
    need(site in oldchain and site in newchain,'specific word is not an internal relocation site')
    need(oldchain[site]['next_word']==65535,'source site is not old relocation tail')
    newnext=newchain[site]['next_word']*4
    need(newnext>=len(source),'processed next link is not in appended HUD data')
    target=(b&65535)*4;expected=base+target
    rows=[]
    for row in native['rows']:
        p=Path(row['GBI_provenance']['path']);data=p.read_bytes()
        need(sha(data)==row['GBI_provenance']['sha256'],'trace SHA mismatch');before[str(p)]=sha(data)
        trace=json.loads(data);commands=trace['native_material_capture']['commands']
        found=[c for c in commands if c['pc']==base+at]
        need(len(found)==1 and found[0]['w0']==a and found[0]['w1']==expected,
             'native GBI command does not resolve original pointer target')
        owner=[j for j,pcs in trace['native_material_capture']['own_inline_command_pcs'].items() if base+at in pcs]
        need(owner==['foot.R'],'unexpected command owner')
        record=dict(case=[row['selected'],row['context']],joint=owner[0],pc=hex(base+at),
                    w0=hex(a),native_w1=hex(found[0]['w1']),expected_target=hex(expected))
        if a>>24==1:
            count=(a>>12)&255
            vertices=[v for v in trace['vertex_loads'] if v['pc']==base+at]
            need(len(vertices)==1 and vertices[0]['address']==expected and vertices[0]['count']==count,
                 'native vertex-load pointer/count mismatch')
            raw=bytes.fromhex(vertices[0]['raw_hex'])
            need(sha(raw)==vertices[0]['sha256'] and raw==source[target:target+count*16]
                 and raw==processed[target:target+count*16],'native VTX payload changed')
            record.update(vertex_count=count,full_native_raw_VTX_equal=True)
        else:raise ValueError('specific command needs new opcode-specific proof')
        rows.append(record)
    for p,h in before.items():need(sha(Path(p).read_bytes())==h,'input changed')
    return dict(schema='scorpion-HUD-specific-relocation-tail-v1',
        source_w0=hex(a),source_w1=hex(b),processed_w0=hex(pa),processed_w1=hex(pb),
        opcode=hex(a>>24),pointer_site=site,source_internal_head_byte=4,
        source_chain_fields=len(oldchain),processed_chain_fields=len(newchain),
        source_link=oldchain[site],processed_link=newchain[site],new_next_byte=newnext,
        source_pointer_target=target,model_base=hex(base),native_rows=rows,
        raw_DL_commands_equal=False,specific_native_command_and_VTX_semantics_unchanged=True,
        HUD_summary=dict(
          details={d:dict(triangles=v['triangles'],
            all_full_corner_tuples_equal=all(x['full_corner_tuples_equal'] for x in v['parts'].values()),
            all_raw_VTX_loads_equal=all(x['raw_VTX_loads_equal'] for x in v['parts'].values()),
            differing_raw_DL_parts=[j for j,x in v['parts'].items() if not x['raw_DL_commands_equal']])
            for d,v in foot['HUD']['details'].items()},
          own_loads=len(foot['HUD']['owned_loads']),
          inside_model_loads=sum(x['model_offset'] is not None for x in foot['HUD']['owned_loads']),
          HUD_overlap_loads=[x for x in foot['HUD']['owned_loads'] if x['HUD_changed_byte_overlap']],
          slice_mismatch_loads=[x for x in foot['HUD']['owned_loads'] if x['captured_bytes_equal_processed_slice'] is False]),
        readset_RAW=before,scope=dict(saved_data_only=True,native_or_RSP_or_GPU_execution=False))
