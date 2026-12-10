"""Explain the retained CSS native-Step failure from saved RAM/registers only.

No CPU/Blender/model reader is executed. The only ROM read is the20-byte native
Dash status row; complete subject identity is inherited from the matched saved
capture and its negative observer receipts, not requalified here.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).absolute().parents[2]


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--observation',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need=lambda x,m:None if x else (_ for _ in ()).throw(ValueError(m))
    need(not a.output.exists(),'Fresh output required')
    paths={k:a.observation/n for k,n in dict(display='native-display.json',
        observer='movement-steps/native-movement-steps.json',RAM='frame-1-1.ram').items()}
    raw={k:v.read_bytes() for k,v in paths.items()}
    display=json.loads(raw['display']);obs=json.loads(raw['observer'])
    build_raw=(a.capture/'build.json').read_bytes();build=json.loads(build_raw)
    need(not obs['passed'] and obs['observer_RAW_unchanged'],'Exact preserved negative required')
    need(display['rom_sha256']==obs['ROM_sha256']==build['rom_sha256'],'Subject receipts differ')
    need(display['fault_pc']=='0x80470c54' and not obs['cases'],'Exact first-case context counterexample required')
    ram=raw['RAM'];need(len(ram)==0x800000,'Whole saved native RDRAM required')
    def word(at):
        need(0x80000000<=at<=0x807FFFFC,'Saved-RAM operand outside RDRAM')
        return struct.unpack_from('>I',ram,at-0x80000000)[0]
    fp=obs['FP'];kind=word(fp+8);ft=word(0x80116E10+kind*4)
    with Path(build['captured_rom']).open('rb') as f:
        f.seek(0xA45D8+0xF*20);status=f.read(20)
    need(len(status)==20,'Missing actual Dash status row')
    motion=struct.unpack_from('>H',status)[0]>>6;params=word(ft+0x64)
    descriptor=[word(params+motion*12+i*4) for i in range(3)]
    cell=word(ft+0x2C);head=word(cell);event=head+descriptor[1]
    regs=[int(v,16) for v in display['registers']]
    instruction=obs['fetched_instructions']['0x80470c54']
    need(head==0 and event==regs[2]==0x8C and instruction==0x90470000,
         'Exact NULL-mainmotion plus relative-offset dataflow differs')
    report=dict(schema='blitz-CSS-mainmotion-context-gap-readonly-audit-v1',passed=True,
        native_step_gate_passed=False,native_or_source_or_gameplay_repaired=False,
        ROM_sha256=build['rom_sha256'],build_receipt_sha256=sha(build_raw),
        inputs={k:dict(path=str(paths[k]),sha256=sha(v)) for k,v in raw.items()},
        actual_preobserver_RAM=dict(FP=fp,fkind=kind,FTData=ft,pkind=word(fp+0x20),
            mainmotion_File_id=word(ft+4),mainmotion_pointer_cell=cell,mainmotion_head=head,
            main_file_pointer_cell=word(ft+0x28),main_file_head=word(word(ft+0x28)),
            model_pointer_cell=word(ft+0x34),model_head=word(word(ft+0x34))),
        actual_Dash_descriptor=dict(status_row_ROM_offset=0xA45D8+0xF*20,status_RAW=status.hex(),
            motion_index=motion,params_pointer=params,words=descriptor),
        native_fault=dict(PC=0x80470C54,instruction=instruction,decoded='lbu a3,0(v0)',
            v0=regs[2],return_address=regs[31],motion_script_state=regs[16],
            FP_plus_script_offset=regs[16]-fp,computed_event_pointer=event),
        primary={n:sha((ROOT/n).read_bytes()) for n in (
            'artifacts/achilles/research/native/ftmain.c',
            'artifacts/achilles/research/native/fttypes.h','src/Command.asm')},
        finding='CSS loaded Main/model and animation, but native mainmotion File bank235 remains absent; Dash inherits offset0x8C, so ordinary native command load dereferences0x8C.',
        next_context='Use genuine battle/FT file initialization; no host cell fill, Command trap, or battle overlay mapped over CSS actor heap.',
        limits=['Saved RAM precedes observer; registers/instruction are from terminal fault.',
                'Native Mainmotion pointer initialization must be earned by a matching future actor context, not this host audit.'])
    a.output.mkdir(parents=True)
    (a.output/'analysis.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    need(all(paths[k].read_bytes()==v for k,v in raw.items()),'Preserved negative evidence changed')
    print(json.dumps(dict(passed=True,mainmotion_File_id=word(ft+4),event_ptr=hex(event),
        receipt_sha256=sha((a.output/'analysis.json').read_bytes()))))


if __name__=='__main__':main()
