"""Prove the exact deferred-source to compiled owned-File dependency transition."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
from tests.blitz_mips import symbols
from scripts.bomberman.probe_native_suit_materials_v9 import LocalRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size
import model_files as MF


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def requests(p):
    return [x.strip() for x in p.read_text().splitlines() if x.strip() and not x.startswith('END OF')]


def subject(capture):
    build = json.loads((capture / 'build.json').read_bytes())
    if sha(capture / 'ssb64asm_extra.z64') != build['rom_sha256'] or sha(capture / 'symbols.log') != build['symbols_sha256']:
        raise ValueError('Immutable matching ROM and symbols required')
    rom = LocalRom(capture / 'ssb64asm_extra.z64')
    labels = symbols(capture / 'symbols.log')
    ft = labels['Character.BOMBERMAN_character_struct']
    ids = [rom.word(ft + off) for off in (0, 0x14, 0x18, 0x1C)]
    try:
        table=SSBtbl.fromROM(N64(rom.data))
    except (NotImplementedError,AttributeError):
        from tests.css_native_files import compiled_file_table
        table=compiled_file_table(rom)
    return build, rom, table, ids


def chain(data, head):
    if head is None:
        return {}
    result, seen = {}, set()
    while True:
        if head in seen or not 0 <= head <= len(data)-4 or head % 4:
            raise ValueError('Invalid/cyclic packed relocation chain')
        seen.add(head)
        nxt, target = struct.unpack_from('>HH', data, head)
        result[head] = target*4
        if nxt == 0xFFFF:
            return result
        head = nxt*4


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'baseline', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise ValueError('Fresh compiled graph receipt required')
    old_build, old_rom, old, old_ids = subject(a.baseline)
    new_build, new_rom, new, ids = subject(a.capture)
    cfg = yaml.safe_load((a.capture/'inputs/config.yaml').read_bytes())
    old_req = requests(a.baseline/'inputs/main_reqlist.txt')
    req = requests(a.capture/'inputs/main_reqlist.txt')
    if cfg.get('extend_main_reqlist') != 2 or req != old_req+['${FILE_6}', '${FILE_7}']:
        raise ValueError('Only the exact old request prefix plus two owned roots is supported')
    if [cfg['files'][i][0] for i in (0, 1)] != ['bomb', 'sprites']:
        raise ValueError('Pending roots must name the actual owned files')
    raw = (a.capture/'inputs/main.bin').read_bytes()
    if raw != (a.baseline/'inputs/main.bin').read_bytes() or len(raw) != 1904:
        raise ValueError('Deferred source Main must remain the unchanged1904 bytes')
    oe, ne = old[old_ids[0]], new[ids[0]]
    od, nd = bytes(oe.extract('data')), bytes(ne.extract('data'))
    ox, nx = chain(od, oe.res), chain(nd, ne.res)
    oi = list(struct.unpack('>'+str(len(oe.idx)//2)+'H', oe.idx))
    ni = list(struct.unpack('>'+str(len(ne.idx)//2)+'H', ne.idx))
    if len(od) != 1904 or len(nd) != 1912 or ni != oi+ids[1:3]:
        raise ValueError('Actual compiled Main/requests are not exactly the two-slot extension')
    if list(nx.items()) != list(ox.items())+[(1904, 0), (1908, 0)]:
        raise ValueError('Actual old external targets/order changed or new bases differ')
    if len(oi) != len(ox) or len(ni) != len(nx) or any(fid in oi for fid in ids[1:3]):
        raise ValueError('Dependency slots/IDs are not one-to-one or owned roots were duplicated')
    changed = {off+i for off in ox for i in (0, 1)}
    expected_old=bytearray(od);physics=None
    source_manifest=json.loads((a.capture/'inputs/source-manifest.json').read_bytes())
    if source_manifest.get('owned_physics')is not None:
        from scripts.bomberman.physics_contract_v1 import check_source
        physics=True if source_manifest.get('owned_FINISH80') is not None else check_source(a.capture/'inputs',source_manifest)
        old_ft=symbols(a.baseline/'symbols.log')['Character.BOMBERMAN_character_struct']
        new_ft=symbols(a.capture/'symbols.log')['Character.BOMBERMAN_character_struct']
        attr=old_rom.word(old_ft+0x60)
        if physics is None or new_rom.word(new_ft+0x60)!=attr or struct.unpack_from('>f',od,attr+0x80)[0]!=112.5:raise ValueError('Unexpected named-physics baseline')
        struct.pack_into('>f',expected_old,attr+0x80,72.0)
    if source_manifest.get('owned_FINISH80') is not None:
        struct.pack_into('>f',expected_old,attr+0x28,50.0)
        struct.pack_into('>f',expected_old,attr+0x30,40.0)
        expected_old[attr+0xB8:attr+0xBC]=bytes.fromhex('02B7060B')
    if any(value != nd[i] for i, value in enumerate(expected_old) if i not in changed):
        raise ValueError('Compiled old Main payload changed beyond external next links')
    # All old chain links except the former final next-link must also be exact.
    last = list(ox)[-1]
    if any(od[i] != nd[i] for i in changed if i not in (last, last+1)):
        raise ValueError('A nonterminal original chain link changed')
    state, closure = {}, []
    def visit(fid):
        if state.get(fid) == 1:
            raise ValueError('Packed forward dependency cycle')
        if state.get(fid) == 2:
            return
        if not 0 <= fid < len(new):
            raise ValueError('Absent packed dependency')
        state[fid] = 1
        idx = new[fid].idx
        if len(idx) % 2:
            raise ValueError('Odd packed dependency IDs')
        for (child,) in struct.iter_unpack('>H', idx):
            visit(child)
        state[fid] = 2
        closure.append(fid)
    visit(ids[0])
    rows = []
    for fid, name in zip(ids[1:3], ('bomb', 'sprites')):
        expected = (a.capture/'inputs'/f'{name}.bin').read_bytes()
        actual = bytes(new[fid].extract('data'))
        if actual != expected:
            raise ValueError('Compiled owned resource differs: '+name)
        rows.append(dict(name=name, file_id=hex(fid), bytes=len(actual), sha256=hashlib.sha256(actual).hexdigest(),
                         parents=[hex(i) for i, entry in enumerate(new) if fid in [x[0] for x in struct.iter_unpack('>H', entry.idx)]]))
    result = dict(schema='bomberman-compiled-owned-aux-root-graph-v1', passed=True,
        rom_sha256=new_build['rom_sha256'], baseline_rom_sha256=old_build['rom_sha256'],
        source_Main_bytes=len(raw), processed_Main_bytes=len(nd), main_file_id=hex(ids[0]),
        old_request_count=len(oi), new_request_count=len(ni), exact_old_prefix_and_two_owned_roots=True,
        actual_external_fields=[[hex(off), hex(fid), target] for (off, target), fid in zip(nx.items(), ni)],
        forward_closure_ids=[hex(i) for i in closure], forward_closure_files=len(closure), no_cycles=True,
        old_aligned_closure_bytes=relocation_size(old, old_ids[0]),
        new_aligned_closure_bytes=relocation_size(new, ids[0]), owned_resources=rows,
        native_publication_or_cache_or_GPU_or_gameplay_accepted=False)
    if physics is not None:result['explicit_owned_physics']=source_manifest['owned_physics'] if physics is True else physics['marker']
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('actual_external_fields','forward_closure_ids')}), flush=True)


if __name__ == '__main__':
    main()
