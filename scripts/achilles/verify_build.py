"""Verify captured Achilles resources and native boot prerequisites offline."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from SSB import N64,SSBtbl
from scripts.blitz.boot_check import audit


def verify(folder):
    folder=Path(folder).resolve()
    build=json.loads((folder/'build.json').read_text())
    rom,symbols=Path(build['rom']),Path(build['symbols'])
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    assert digest(rom)==build['rom_sha256']
    assert digest(symbols)==build['symbols_sha256']
    assert digest(folder/'File.asm')==build['file_definitions_sha256']
    log=(folder/'output.log').read_text()
    assert 'Added Character: ACHILLES' in log and 'ACHILLES ID: '+build['fighter_id'] in log
    for failure in ('edit_action aborted','NOT ENOUGH ACTION SLOTS','UNSUPPORTED STALING ID'):
        assert failure not in log,failure
    ids={n:int(v,16) for n,v in re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text())}
    manifest=json.loads((folder/'package/source-manifest.json').read_text())
    expected={'ACHILLES_MAIN','ACHILLES_CHARACTER'}|{'ACHILLES_ANIM_'+s for s in manifest['animations']}
    assert set(ids)==expected,(set(ids),expected)
    table=SSBtbl.fromROM(N64(rom.read_bytes()));records=[]
    for name,rid in ids.items():
        local=name.removeprefix('ACHILLES_')
        path=folder/'package'/('animations/'+local[5:]+'.bin' if local.startswith('ANIM_') else local.lower()+'.bin')
        actual=bytes(table[rid].extract('data'))
        assert actual==path.read_bytes(),name
        records.append(dict(name=name,resource_id=hex(rid),bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest()))
    # The signature pass preserves every native source-model byte. Check the
    # captured source identity, rather than masking potential body differences.
    model=folder/'package/character.bin'
    assert digest(model)==manifest['generated_files']['character.bin']
    assert manifest['original_baseline_model_exact'] is True
    proof=audit(rom,symbols)
    proof.update(character='Achilles',fighter_id=build['fighter_id'],resources=records,
                 source_model_exact=True,live_gameplay_verified=False)
    (folder/'verification.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof


if __name__=='__main__':
    result=verify(sys.argv[1])
    print(json.dumps({k:result[k] for k in ('character','fighter_id','rom_sha256','crc1','crc2','offline_boot_checks_passed')},indent=2))
