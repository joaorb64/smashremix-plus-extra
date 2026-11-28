"""Exact failed-first/native retry evidence, without running any native code."""
import ast,copy,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ORIGINAL_NATIVE='6eeb07f9939d5afefc1342b0337c5190518f8d8ea275f3c44b21478cc060ba54'
ORIGINAL_STDERR='65b6528069428e9e516af14f677f645e63fdbe2e3a32e02a44806b3f61a56c2c'
ORIGINAL_TEST='29ca9ce40f2cb133eb701c8e98d1366f455d9919d641d3a0a787d78fef1552f5'
ORIGINAL_CHARACTER='b54667d9496c97c2695132f2e897585290b08e7105e755100829075587acff1a'
CAPTURED_CHARACTER='6b514a0264b36080d7c6a05c71af3da481b9b5ddfdab7616471ee19ea6691b76'
CHANGED_METHODS={'test_02_actual_player_parser_queue_and_neutral_composition','test_03_actual_contact_clouds_once_Size_both_facings_and_reset'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def norm(i):return i.replace('__main__.','test_rodman_kit_runtime.',1)if i.startswith('__main__.')else i
def retained_prefix(path,rom,symbols):
    path=Path(path)
    if sha(path)!=ORIGINAL_NATIVE:raise ValueError('Exact original failed native receipt required, never a resumed CPU')
    p=read(path)
    if p['rom_sha256']!=rom or p['symbols_sha256']!=symbols or p['pass_all']or(p['actual_cases'],p['actual_skips'],p['actual_errors'],p['actual_failures'])!=(6,0,0,2)or p['helper_sha256']!=ORIGINAL_TEST:raise ValueError('Exact six-case first failure/captured ROM provenance differs')
    rows=p['rows']['__main__.FreshCompiledKitTests.test_02_actual_player_parser_queue_and_neutral_composition']
    expected=[('JAB_1',t,'JAB_2'if t==18 else'JAB_1')for t in range(1,19)]+[('JAB_2',t,'JAB_3'if t==22 else'JAB_2')for t in range(1,23)]+[('JAB_3',t,'IDLE'if t==30 else'JAB_3')for t in range(1,31)]
    if len(rows)!=73 or[(r['old'],r['tick'],r['new'])for r in rows[:70]]!=expected or any(r['facing']!=-1 or r['native25_TRS_error']>1e-4 for r in rows[:70])or rows[70:]!=[dict(facing=-1,action=190,press=t,next_action=a)for t,a in((8,10),(9,191),(17,191))]:raise ValueError('Only exact completed first-facing chain70 + independent boundary8/9/17 may be retained')
    return dict(original_failed_proof_sha256=ORIGINAL_NATIVE,retained_stateful_chain_updates=70,retained_independent_boundaries=3,rows=rows,CPU_memory_resumed=False,retained_not_added_to_new_executed_rows=True)
def unchanged_four_methods(original,current):
    original,current=Path(original),Path(current)
    if sha(original)!=ORIGINAL_TEST:raise ValueError('Exact executed first six-case helper required')
    def masked(path):
        t=ast.parse(path.read_text(encoding='utf-8-sig'))
        for n in ast.walk(t):
            if isinstance(n,ast.FunctionDef)and n.name in CHANGED_METHODS:n.body=[ast.Pass()]
        return ast.dump(t,include_attributes=False)
    if masked(original)!=masked(current):raise ValueError('Any code outside the two corrected methods changed; cannot retain four passed cases')
    return True
def exact_generated_character(before,after):
    before,after=Path(before),Path(after)
    if sha(before)!=ORIGINAL_CHARACTER or sha(after)!=CAPTURED_CHARACTER:raise ValueError('Only exact standard appender SUBZERO→RODMAN selected row transition is approved')
    a,b=before.read_bytes().splitlines(keepends=True),after.read_bytes().splitlines(keepends=True)
    if len(a)!=len(b):raise ValueError('Shared Character line count differs')
    changed=[i for i,(x,y)in enumerate(zip(a,b))if x!=y]
    if len(changed)!=1:raise ValueError('Only one generated Character row may differ')
    i=changed[0]
    if b'define_character(SUBZERO,'not in a[i]or b'define_character(RODMAN,'not in b[i]or a[:i]+a[i+1:]!=b[:i]+b[i+1:]:raise ValueError('All bytes outside the one selected character row must remain exact')
    # This is a generator transformation, not only a name substitution:
    # every current File token must select the printed own character.
    if b'File.SUBZERO_'in b[i]or b'File.RODMAN_MAIN'not in b[i]or b'File.RODMAN_CHARACTER'not in b[i]:raise ValueError('Generated row must name actual own Main/model Files')
    return dict(before_sha256=ORIGINAL_CHARACTER,after_sha256=CAPTURED_CHARACTER,generated_row_line=i+1,all_other_bytes_exact=True,all43_unchanged_claimed=False)
