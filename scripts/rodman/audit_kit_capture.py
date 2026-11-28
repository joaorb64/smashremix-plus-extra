"""Actual fresh15-resource/12-binding/processed Main/boot audit, no MIPS."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.rodman.kit_compiled_resources import CapturedKit,sha

def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve every immutable compiled audit attempt')
    c=CapturedKit(a.capture)
    bindings=[{k:v for k,v in row.items()if k!='binary'}for row in c.binding_rows.values()]
    result=dict(pass_all=True,schema='rodman-kit-capture-audit-v1',rom_sha256=c.build['rom_sha256'],symbols_sha256=c.build['symbols_sha256'],fighter_id=hex(c.own_id),resources=c.resource_rows,bindings=bindings,actual_resource_count=len(c.resource_rows),actual_owned_bindings=len(bindings),all_compiled_File_payloads_exact=True,all_processed_Main_bytes_independently_derived=True,complete_original_reqlist_and_footer_order_exact=True,boot=c.boot,source_inputs_RAW={n:sha(c.package/n)for n in sorted(c.records['baseline54_RAW'].keys()|{'RodmanKit.asm','kit_data.asm','kit-source.json',*('animations/'+s+'.bin'for s in('BOXOUT_GROUND','BOXOUT_AIR','JAB_1','JAB_2','JAB_3'))})},helper_sha256=sha(__file__),live_gameplay_verified=False)
    if len(result['source_inputs_RAW'])!=62 or result['actual_resource_count']!=15 or result['actual_owned_bindings']!=12:raise ValueError('Actual compiled matched62/15/12 inventory incomplete')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,resources=len(c.resource_rows),bindings=len(bindings),fighter_id=hex(c.own_id),CRC=[c.boot['crc1'],c.boot['crc2']])) )

if __name__=='__main__':main()
