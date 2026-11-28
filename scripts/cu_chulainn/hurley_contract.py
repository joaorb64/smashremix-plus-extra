"""Draft complete35-to42 hurley source/export contract; no installation.

Immutable source/visual/physical/route evidence is retained as actual RAW
records. The actual victim proof must be pinned after its run. Canonical-only
reexport and fresh compiled qualification remain separate gates.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.cu_chulainn.hurley_data import STUDY
from scripts.cu_chulainn.hurley_moves import move_data
from scripts.cu_chulainn.hurley_runtime import model_constants,runtime_source

SOURCE='d986d54b2b086a4ff002bfa98cd390f89a913fcc9a35367c2d7eaebde05f1e49'
AUTHOR='209c9a7b2d54e407a5af94add3affba2a35b25e9de2c4e4583592b40e8665cb2'
AUDIT='f026ef5a0dec62dd8aa7d1763d5b10787d7077a4ae4ac39c766b8010a2ddac9a'
REVIEW='e1577a79c5e3f203ba9ba64170746f2ec302279a0cd7cc523a19e654841d6d1c'
SOURCE_PROOF='820080409abaa85f32d59d8a18409fc2a3445b70956f9217d638d1dc4f241a05'
BASE35='f1b237ef226e0f63f9c01aaff8292d200eae5a3fc8f857478063a594e571ae44'
PHYSICAL='ec9cf17aa979023b44e46ed9019806c5f654a6267bdb95a3771fa74c4cd24e10'
ROUTES='7d71fa23e9b5d3c22723457c67e42ce36f5baeeafca4a6e6f0c0ba6f109e6eb0'
VICTIM='fd857737086aa84bde45a4cebda1839e9d296f88e495829652479206c9ebc01c'
CALLBACK_BINDING='4505dab7e9cfe9abe355a66467f0af044341efadf5a67614db0de5124aeb6b8f'
FIRST_MATCHED_PROOF='ef2975edc8a29fa0a58fdb1ec408817c609730a2feafa3ba96cc12cf0268dafa'
OVERLAYS={'cu_chulainn.blend','character.bin','animation_sources.json','main.asm','source-manifest.json','export-manifest.json'}
ADDITIONS={'hurley-source.json','CuHurley.asm','hurley_data.asm',*('animations/'+s+'.bin'for s in STUDY)}
ROOT=Path(__file__).resolve().parents[2]


def digest(data):return hashlib.sha256(data).hexdigest()
def sha(p):return digest(Path(p).read_bytes())
def encode(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')
def read(p):return json.loads(Path(p).read_bytes())
def inventory(p):return {x.relative_to(p).as_posix():sha(x)for x in sorted(Path(p).rglob('*'))if x.is_file()}


def source_records(proof):
    required=(('authoring_RAW',AUTHOR),('source_reexport_RAW',SOURCE_PROOF),('accepted_full_review_RAW',REVIEW))
    for key,wanted in required:
        if digest(proof[key].encode('utf-8'))!=wanted:raise ValueError('Actual immutable source/author/full-review RAW differs: '+key)
    author,export,review=(json.loads(proof[key])for key,_ in required)
    if (proof['source_sha256'],proof['strict_audit_sha256'],proof['physical_native_sha256'],proof['reflection_routes_sha256'])!=(SOURCE,AUDIT,PHYSICAL,ROUTES):raise ValueError('Actual reviewed source/strict524/physical804/reflection routes changed')
    if VICTIM is None or proof['victim_native_sha256']!=VICTIM:raise ValueError('Pin actually passed native victim evidence before staging')
    if CALLBACK_BINDING is None or proof['callback_binding_native_sha256']!=CALLBACK_BINDING:raise ValueError('Pin actually passed post-status callback binding before staging')
    if not author['pass_all']or not export['pass_all']or not review['accepted_to_prepare_native_integration']or (export['actual_source_Actions'],export['actual_native_clips'])!=(27,16):raise ValueError('Actual complete source27/16 and full movie review required')
    if digest(proof['weapon_fit_inputs_RAW'].encode('utf-8'))!=export['weapon_fit_inputs_sha256']:raise ValueError('Actual source-derived native head/shaft fitting input changed')
    before=proof['predecessor35_RAW']
    if len(before)!=35 or digest(encode(before))!=BASE35 or before!=author['baseline35_RAW']:raise ValueError('Exact original35 physical history required')
    for name,key in (('main.asm','predecessor_main_RAW'),('animation_sources.json','predecessor_bindings_RAW'),('source-manifest.json','predecessor_source_manifest_RAW'),('export-manifest.json','predecessor_export_manifest_RAW')):
        if digest(proof[key].encode('utf-8'))!=before[name]:raise ValueError('Original35 immutable text history differs: '+name)
    return author,export


def prepare(package,study,fit,physical,routes,victim,callback_binding):
    package,study,fit=map(Path,(package,study,fit));before=inventory(package)
    author=read(study/'authoring.json');export=read(fit/'source-reexport.json')
    if before!=author['baseline35_RAW']or len(before)!=35 or sha(author['candidate'])!=SOURCE:raise ValueError('Original35 and actual V6 saved source required')
    if sha(study/'audit-v1/source-native-hurley-audit.json')!=AUDIT or not read(study/'audit-v1/source-native-hurley-audit.json')['pass_all']:raise ValueError('Exact actually passed unchanged524 required')
    for p,wanted,counts in ((physical,PHYSICAL,('body_rows',804)),(routes,ROUTES,('dispatch_rows',48)),(victim,VICTIM,('rows',24)),(callback_binding,CALLBACK_BINDING,('rows',12))):
        if wanted is None or sha(p)!=wanted:raise ValueError('Actual passed prospective proof must be pinned')
        r=read(p)
        if not r['pass_all']or len(r[counts[0]])!=counts[1]:raise ValueError('Incomplete actual prospective native rows')
    if any(sha(fit/n)!=r['sha256']for n,r in export['files'].items()):raise ValueError('Actual source model/Main/projectile/all16 exports changed')
    proof=dict(schema='cu-original-hurley-four-clip-layer-v1',source_sha256=SOURCE,strict_audit_sha256=AUDIT,
        physical_native_sha256=PHYSICAL,reflection_routes_sha256=ROUTES,victim_native_sha256=VICTIM,callback_binding_native_sha256=CALLBACK_BINDING,
        # Preserve the immutable author's historical JSON key order as well
        # as its exact35 RAW values. Windows Path sorting differs from that
        # source inventory; do not rebase BASE35 to a new serialization.
        predecessor35_RAW=copy.deepcopy(author['baseline35_RAW']),overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),
        authoring_RAW=(study/'authoring.json').read_bytes().decode('utf-8'),source_reexport_RAW=(fit/'source-reexport.json').read_bytes().decode('utf-8'),
        accepted_full_review_RAW=(study/'root-full-visual-review-v1.json').read_bytes().decode('utf-8'),weapon_fit_inputs_RAW=(fit/'weapon-fit-inputs.json').read_bytes().decode('utf-8'),
        predecessor_main_RAW=(package/'main.asm').read_bytes().decode('utf-8'),predecessor_bindings_RAW=(package/'animation_sources.json').read_bytes().decode('utf-8'),
        predecessor_source_manifest_RAW=(package/'source-manifest.json').read_bytes().decode('utf-8'),predecessor_export_manifest_RAW=(package/'export-manifest.json').read_bytes().decode('utf-8'),
        new_compiled_qualification_pending=True,live_gameplay_verified=False)
    source_records(proof)
    return proof


def bindings(proof):
    _,export=source_records(proof);original=json.loads(proof['predecessor_bindings_RAW'])
    for slot,row in STUDY.items():original[slot]=dict(action=row['action'],loop=False,duration_ticks=row['duration'],markers=export['new_animation_reports'][slot]['markers'])
    return encode(original)


def main_bytes(proof):
    source_records(proof);old=proof['predecessor_main_RAW'].encode('utf-8')
    if old.count(b'dw CuSpecials.initial_script_')!=1:raise ValueError('Original Cu initializer table row is not unique')
    old=old.replace(b'dw CuSpecials.initial_script_',b'dw CuHurley.initial_script_')
    lines=['','// Original owned hurley heights and preserved-spear upward tilt.','include "./hurley_data.asm"','include "./CuHurley.asm"']
    for slot,row in STUDY.items():
        for action in row['native_actions']:
            code=f'0x{action:X}'
            lines+=['Character.edit_action_parameters(CUCHULAINN, '+code+', File.CUCHULAINN_ANIM_'+slot+', CuHurleyData.'+slot.lower()+', 0x0)']
    lines+=['Character.table_patch_start(on_action_changed, Character.id.CUCHULAINN, 4)','dw CuHurleyBinding.on_action_changed_','OS.patch_end()']
    return old+(b''if old.endswith(b'\n')else b'\n')+('\n'.join(lines)+'\n').encode('ascii')+binding_runtime_source()


def binding_runtime_source():
    """Only own existing post-status table entry; no shared action/code edit."""
    return b'''
// Native shared rows/staling remain untouched. The existing per-character
// post-status hook runs AFTER native callback stores, before constructor tick1.
scope CuHurleyBinding {
    scope on_action_changed_: {
        addiu sp,sp,-0x20
        sw ra,0x1C(sp)
        sw a0,0x18(sp)
        lw t0,8(a0)
        lli t1,Character.id.CUCHULAINN
        bne t0,t1,_end
        nop
        lw t0,0x24(a0)
        bne t0,a1,_end
        nop
        addiu t0,a1,-0xC1
        sltiu t0,t0,5
        beqz t0,_end
        nop
        lw t0,0x198(a0)
        bnez t0,_end
        nop
        lw t0,0x9D4(a0)
        li t1,0x800D94C4
        bne t0,t1,_end
        nop
        lw t0,0x9DC(a0)
        bnez t0,_end
        nop
        lw t0,0x9D8(a0)
        bnez t0,_end
        nop
        lw t0,0x9E0(a0)
        li t1,0x800D8CCC
        bne t0,t1,_end
        nop
        lw t0,0x9E4(a0)
        li t1,0x800DDF44
        bne t0,t1,_end
        nop
        lw a0,4(a0)
        beqz a0,_end
        nop
        jal CuHurley.model_
        nop
        lw t0,0x18(sp)
        bne v0,t0,_end
        nop
        li t1,CuHurley.main_
        sw t1,0x9D4(v0)
        _end:
        lw ra,0x1C(sp)
        jr ra
        addiu sp,sp,0x20
    }
}
'''


def generated_gameplay(proof,model,profile):
    _,export=source_records(proof);geometry=json.loads(proof['weapon_fit_inputs_RAW']);events,_=move_data(geometry)
    runtime=runtime_source(model_constants(model,profile,export['model']))
    if digest(runtime)!='11121359fe83019015b9990b2c24be2cf1b666de1063173d9a00554e0d060176'or digest(events)!='f1dbd0a62669cb1898a3c1533f0ebbbaa3bdc56d13e9435ed88400e950716883':raise ValueError('Actual prospectively tested runtime/events changed')
    return runtime,events


def source_manifest(proof):
    author,export=source_records(proof);manifest=json.loads(proof['predecessor_source_manifest_RAW'])
    manifest.update(schema='cu-reviewed-hurley-source27-export16-v1',blend_sha256=SOURCE,model_sha256=export['model']['sha256'],model_bytes=export['model']['bytes'],triangles=6984,
        source_Actions={**author['old23_actions'],**author['new4_actions']},hurley_prop=export['model'],predecessor35_history_sha256=BASE35,
        source_reexport_sha256=SOURCE_PROOF,physical_native_sha256=PHYSICAL,reflection_routes_sha256=ROUTES,victim_native_sha256=VICTIM,new_compiled_qualification_pending=True)
    for slot,row in export['new_animation_reports'].items():manifest['animations'][slot]=copy.deepcopy(row)
    return encode(manifest)


def export_manifest(package,proof):
    source_records(proof);manifest=json.loads(source_manifest(proof))
    manifest.update(schema='cu-reviewed-hurley-complete42-v1',files={name:dict(bytes=(Path(package)/name).stat().st_size,sha256=sha(Path(package)/name))for name in inventory(package)if name!='export-manifest.json'},
        canonical_physical_inputs=42,live_gameplay_verified=False)
    return encode(manifest)


def guard(package,require_first_proof=True):
    package=Path(package);raw=inventory(package);proof=read(package/'hurley-source.json');author,export=source_records(proof)
    if require_first_proof and (FIRST_MATCHED_PROOF is None or sha(package/'hurley-source.json')!=FIRST_MATCHED_PROOF):raise ValueError('Pin executed first matched42 source proof before installation')
    before=proof['predecessor35_RAW']
    if len(raw)!=42 or set(raw)!=set(before)|ADDITIONS or any(raw[n]!=h for n,h in before.items()if n not in OVERLAYS):raise ValueError('Complete42 and protected29 original physical files required')
    if raw['cu_chulainn.blend']!=SOURCE or any(raw[n]!=r['sha256']for n,r in export['files'].items()):raise ValueError('Actual saved27 source/all16 native exports/model/Main changed')
    expected={'animation_sources.json':bindings(proof),'main.asm':main_bytes(proof),'source-manifest.json':source_manifest(proof)}
    runtime,events=generated_gameplay(proof,(package/'character.bin').read_bytes(),read(package/'profile.json'))
    expected.update({'CuHurley.asm':runtime,'hurley_data.asm':events})
    if any((package/n).read_bytes()!=data for n,data in expected.items())or (package/'export-manifest.json').read_bytes()!=export_manifest(package,proof):raise ValueError('Actual deterministic bindings/runtime/events/manifests differ')
    return proof,raw
