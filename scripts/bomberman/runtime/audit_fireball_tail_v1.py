"""Independently compare serialized R7 tails against the qualified R6 phase3."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts/ssb64_model'))
import model_files as MF


def commands(raw, pointers, start):
    rows, vertices = [], {}
    for pc in range(start, min(len(raw)-7, start+4096), 8):
        a, b = struct.unpack_from('>II', raw, pc)
        op = a >> 24
        if op not in (1, 5, 6, 0xD7, 0xD9, 0xDF, 0xE2, 0xE3, 0xE7, 0xFA, 0xFC):
            raise ValueError('Unexpected or unsupported pointer-bearing tail command')
        if op == 0xE3 and (a,b) != (0xE3001001,0):
            raise ValueError('Only the original exact non-pointer TLUT exit reset is supported')
        if op == 1:
            target = pointers[pc+4]
            count = a >> 12 & 255
            if target & 7 or not 1 <= count <= 30 or target+count*16 > 22848:
                raise ValueError('Shared complete VTX span must remain in original R6')
            vertices[pc+4] = target
            b = target
        rows.append((a, b))
        if op == 0xDF:
            if (a,b) != (0xDF000000,0):
                raise ValueError('Actual tail ENDDL differs')
            field_set = {field for field in pointers if start <= field < pc+8}
            if field_set != set(vertices):
                raise ValueError('Actual tail VTX commands and relocation sites are not bijective')
            return rows, vertices, pc+8-start
    raise ValueError('Actual tail command budget or termination differs')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'candidate', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh tail audit required')
    old, new = [(path/'bomb.bin').read_bytes() for path in (a.baseline,a.candidate)]
    before, after = [json.loads((path/'resource.json').read_bytes()) for path in (a.baseline,a.candidate)]
    if before['sha256']!='b22d0855492d10e5c250117a1c5daed73b6bba9a3f909f1f472c1612c1638b11' or hashlib.sha256(old).hexdigest() != before['sha256'] or hashlib.sha256(new).hexdigest() != after['sha256'] or len(old)!=22848 or len(new)!=24976 or len(new)-9504!=15472:
        raise ValueError('Exact original and candidate identity/unchanged budget required')
    op, np = MF.chain(old,0x40), MF.chain(new,0x40)
    changed = [i for i,(x,y) in enumerate(zip(old,new)) if x!=y]
    if not set(changed) <= {max(op),max(op)+1} or any(np.get(field)!=target for field,target in op.items()):
        raise ValueError('Original R6 prefix/pointer targets changed')
    reference, fields, length = commands(old,op,before['phases'][3]['display_list_offset'])
    if length!=1064:
        raise ValueError('Exact original tail command span required')
    alpha_sites = [i for i,(w0,w1) in enumerate(reference) if w0>>24==0xFA]
    expected_fields = dict(op)
    for phase, values in ((4,(15,8)),(5,(4,2))):
        start = after['phases'][phase]['display_list_offset']
        actual, added, span = commands(new,np,start)
        expected = list(reference)
        for index, alpha in zip(alpha_sites[:2], values):
            expected[index] = expected[index][0], 0xFFFFFF00|alpha
        if start%8 or span!=length or actual!=expected:
            raise ValueError('Normalized tail differs beyond the two declared primitive alpha bytes')
        if added != {start+field-before['phases'][3]['display_list_offset']:target for field,target in fields.items()}:
            raise ValueError('Shared tail VTX references differ')
        expected_fields.update(added)
    if np!=expected_fields:
        raise ValueError('Extended full relocation chain differs from exact expected field-target set')
    report = dict(passed=True, baseline_sha256=before['sha256'], candidate_sha256=after['sha256'],
        R6_prefix_changed_only_chain_tail=changed, all_old_targets_exact=True,
        added_DL_bytes=2128, added_vertex_bytes=0, total_bytes=24976, effect_increment=15472, remaining_effect_budget=912,
        pointer_site_VTX_bijection=True, normalized_command_words_except_4_alpha_bytes_exact=True,
        two_tail_alpha_bytes=[[15,8],[4,2]], native_runtime_or_GPU_accepted=False)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    main()
