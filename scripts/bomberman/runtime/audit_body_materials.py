"""Run the five source-texture regressions on actual captured SSB resources.

The generic reader consumes bytes extracted from the compiled ROM, using that
ROM's resource relocation heads. Expected OBJ/MTL/profile/PNG inputs come from
the same capture. No installed package or generated PNG supplies native pixels.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import test_bomberman_model as body


def audit(capture):
    capture=Path(capture).resolve()
    rom=CompiledRom(capture/'ssb64asm_extra.z64');labels=symbols(capture/'symbols.log')
    build=json.loads((capture/'build.json').read_text())
    rom_sha=hashlib.sha256(rom.data).hexdigest()
    sym_sha=hashlib.sha256((capture/'symbols.log').read_bytes()).hexdigest()
    if rom_sha!=build['rom_sha256'] or sym_sha!=build['symbols_sha256']:
        raise ValueError('Captured identity mismatch')
    inputs_raw=(capture/'source-inputs.json').read_bytes()
    if hashlib.sha256(inputs_raw).hexdigest()!=build['source_inputs_sha256']:
        raise ValueError('Captured expected-source manifest identity mismatch')
    inputs=json.loads(inputs_raw)
    source_prefix='source/Bomberman (Hero 64)/'
    expected_inputs=['profile.json']+[source_prefix+n for n in (
        'Bomberman (T-Pose).obj','Bomberman (T-Pose).mtl','Face.png','Buckle.png','Shoes.png')]
    for name in expected_inputs:
        if hashlib.sha256((capture/'inputs'/name).read_bytes()).hexdigest()!=inputs[name]:
            raise ValueError('Captured expected source changed:'+name)
    table=SSBtbl.fromROM(N64(rom.data));ftdata=labels['Character.BOMBERMAN_character_struct']
    main_id,char_id=rom.word(ftdata),rom.word(ftdata+12)
    main_entry,char_entry=table[main_id],table[char_id]
    # SSBtbl normalizes the on-disk 0xFFFF resource head to None.
    if char_entry.res is not None or char_entry.idx:raise ValueError('Owned body has unexpected external resource links')
    main,char=bytes(main_entry.extract('data')),bytes(char_entry.extract('data'))
    # MF's generic pair reader interprets external Main fields as Character
    # offsets. Prove that assumption for all render-relevant compiled fields;
    # donor Main header and shield-pose fields are not body render pointers.
    external=list(body.MF.chain(main,main_entry.res))
    dependencies=[x[0]for x in struct.iter_unpack('>H',main_entry.idx)]
    if len(external)!=len(dependencies)or not external or body.MF.u16(main,external[-1])!=0xFFFF:
        raise ValueError('Native Main external chain is not closed and aligned to its dependency list')
    attr=rom.word(ftdata+0x60)
    allowed={0,4,8,attr+0x2D8}|{attr+0x2DC+4*i for i in range(8)}
    wrong=[(hex(field),hex(dep))for field,dep in zip(external,dependencies)if field not in allowed and dep!=char_id]
    if wrong:raise ValueError('Rendered Main pointer does not target owned Character:'+str(wrong))
    log=io.StringIO()
    with tempfile.TemporaryDirectory(prefix='bomberman-captured-body-')as temp:
        temp=Path(temp);mp,cp=temp/'main.bin',temp/'character.bin';mp.write_bytes(main);cp.write_bytes(char)
        def actual_pair(_folder):
            fighter=body.MF.load(mp,cp,main_entry.tbl,main_entry.res,char_entry.tbl)
            if fighter.attr!=attr:raise ValueError('Generic body reader disagrees with actual FTData attributes offset')
            return fighter
        # Reuse the exact regression methods. Only their native input adapter
        # changes; expected source identity remains the saved source contract.
        with patch.object(body,'PACKAGE',capture/'inputs'),patch.object(body,'SOURCE',capture/'inputs/source/Bomberman (Hero 64)'),patch.object(body,'load_native',actual_pair):
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(body.BombermanNativeBodyMaterials)
            result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    return dict(schema='bomberman-captured-body-materials-v1',capture=str(capture),
                rom_sha256=rom_sha,symbols_sha256=sym_sha,fighter_id=hex(rom.fighter_id(ftdata)),
                source_inputs_sha256=hashlib.sha256(inputs_raw).hexdigest(),expected_source_hashes_verified=expected_inputs,
                fixture_sha256=hashlib.sha256(Path(body.__file__).read_bytes()).hexdigest(),
                adapter_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                main_file_id=hex(main_id),character_file_id=hex(char_id),
                rendered_main_dependency_ids_verified=True,
                main_sha256=hashlib.sha256(main).hexdigest(),character_sha256=hashlib.sha256(char).hexdigest(),
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
                passed=result.wasSuccessful()and result.testsRun==5 and not result.skipped,log=log.getvalue(),
                actual_rom_resources_decoded=True,expected_source_inputs='captured inputs/source and inputs/profile.json',
                live_gameplay=False,limitations=['CPU display-list/material decode only; GPU draw submission not executed'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing heavy_resource.py lease for native model decoding')
    report=audit(args.capture);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in ('passed','fighter_id','tests_run','failures','errors','skipped')}))
    raise SystemExit(0 if report['passed']else 1)
