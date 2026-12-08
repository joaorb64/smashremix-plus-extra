"""Compiled6791 native alignment ABI and existing package callback contract."""
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).absolute().parents[2]
CAP=ROOT/'artifacts/bomberman/lower-grab-matched-build-20261208-v2/capture'
OUT=ROOT/'artifacts/bomberman/capture-wait-native-alignment-ABI-20261208-v1'


def main():
    if OUT.exists():raise ValueError('Fresh own static report required')
    sha=lambda b:hashlib.sha256(b).hexdigest()
    paths=[Path(__file__),CAP/'ssb64asm_extra.z64',CAP/'symbols.log',
        ROOT/'src/Character.asm',ROOT/'extra_toggles/css/InputBuffer.asm',
        ROOT/'extra_characters/Bomberman/main.asm',ROOT/'extra_characters/Bomberman/BombermanSprites.asm']
    raw={str(p):p.read_bytes()for p in paths}
    rom=raw[str(paths[1])];symbols=raw[str(paths[2])]
    if sha(rom)!='6791f59f996d974666e2474e4467f25ba770bd5e2adaa586ca25c552b2441313' or sha(symbols)!='88aa0dfa4ee4c9fffbdc3ca52f90a551ec13abf0dc41167b0f62f4dbb0fe2e86':
        raise ValueError('Exact actual compiled native subject required')
    def offset(pc):
        if 0x80400000<=pc<0x80800000:return pc-0x7D800000
        if 0x8013D930<=pc<0x80190000:return pc-0x800855C0
        if 0x800D6FE0<=pc<0x80116000:return pc-0x80084800
        raise ValueError('Unreviewed static mapping')
    def word(pc):return struct.unpack_from('>I',rom,offset(pc))[0]
    def rows(a,b):return [dict(PC=f'{pc:08X}',word=f'{word(pc):08X}')for pc in range(a,b,4)]
    def jal_target(pc):
        w=word(pc)
        if w>>26!=3:raise ValueError('Expected actual JAL')
        return ((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
    expected={0x8014A5F0:0x27BDFF98,0x8014A5F8:0xAFA5006C,0x8014A5FC:0xAFA60070,
        0x8014A600:0x8C830084,0x8014A60C:0x8C6E0844,0x8014A610:0x8DE80010,
        0x8014A620:0x8F190334,0x8014A62C:0x8D4508E8,0x8014A644:0x8FA50070,
        0x8014A650:0x8FA5006C,0x8014A6C0:0x8C860074,0x8014A6C8:0x27A50018,
        0x8014A6D4:0x24C60030,0x8014AA6C:0x240500AC,0x8014AA84:0xAFB80010,
        0x8014AA68:0x241800A0,0x800E7198:0xE5CA0034}
    if any(word(pc)!=w for pc,w in expected.items()):raise ValueError('Native ABI word differs')
    calls={0x8014A634:0x800C9A38,0x8014A640:0x800EDA0C,0x8014A69C:0x800ED3C0,
        0x8014A6D0:0x8014A5F0,0x8014AA88:0x800E6F24,0x800E7AA4:0x804982B0}
    if any(jal_target(pc)!=target for pc,target in calls.items()):raise ValueError('Native ABI call differs')
    syms={line.split()[1]:int(line.split()[0],16)for line in symbols.decode().splitlines()
        if len(line.split())>=2 and len(line.split()[0])==8}
    table=syms['Character.on_action_changed.table'];entry=word(table+77*4)
    if entry!=syms['Bomberman.action_changed_']:raise ValueError('Current character callback binding differs')
    report=dict(schema='bomberman-native-capture-alignment-helper-package-hook-ABI-v1',
        static_contract_passed=True,implementation_created=False,native_execution_or_fix_accepted=False,
        inputs_sha256={n:sha(b)for n,b in raw.items()},
        native_helper=dict(address='8014A5F0',a0='Actual victim fighter GObj',a1='Writable12-byte scratch Vec3f position output',
            a2='Actual victim TopN+0x30 rotate Vec3f output',stack_bytes=0x68,
            input_chain=['victimGObj+84 -> victimFP','victimFP+844 -> captorGObj','captorGObj+84 -> captorFP',
                'captorFP+9C8 -> attributes','attributes+334 -> capture-joint index',
                'captorFP+8E8+4*index -> capture DObj','victimGObj+74 -> TopN','TopN+10 -> neighbor prefix translation'],
            direct_calls=[hex(t)for t in list(calls.values())[:3]],
            writes='Native EDA0C writes supplied rotation output; native helper writes12-byte position output and internal stack. C9A38 transitive cache effects require actual write-ledger qualification.',
            position_commit='Helper itself never commits TopN position. Native CapturePhysics commits scratch X/Z atA6EC/A6F8; proposed hook must ignore scratchposition.'),
        callback=dict(table=f'{table:08X}',actual_fighter_id=77,current_entry=f'{entry:08X}',
            a0='FTStruct',a1='new action',a2='previous action',existing_effect='Exactly one BombermanSprites.ensure_(FP+4) per action change',
            hook_PC='800E7AA4',after_native_rotation_reset_PC='800E7198',
            posthook='800E7AAC jumps to existing InputBuffer.on_action_change, which consumes S1=FP; preserve all standard callee-saved registers and stack.'),
        bounded_proposal=dict(status='PROPOSED_NOT_IMPLEMENTED',
            trigger='Bomberman only; callback args new172/old171 and actualFP.status172',
            guards=['FP+4 GObj nonNULL and GObj+84==FP','Victim TopN and child10 nonNULL/owned by victim GObj',
                'Victim FP+844 captorGObj and captorGObj+84 nonNULL',
                'Captor FP+840 catchGObj reciprocally equals victimGObj',
                'Captor attrs9C8 nonNULL, unsigned joint index334<32, actual selectedDObj nonNULL/owned by captorGObj'],
            operation='Call native8014A5F0(victimGObj,private-stack-scratch12,TopN+30), ignore position result; then call existingSprites.ensure_ once. No CapturePhysics call.',
            forbidden=['No constant yaw/LR writes','No180degree motion compensation','No recursive fullphysics/status invocation','No sharedengine/CSS changes','No root/prefix position commit']),
        required_actual_controls=['Fresh same-subject native paired capture through171->172 must invoke package hook and realA5F0 untrapped.',
            'Write lineage must show7198 reset then nativeEDA0C restore before SetStatus returns; no post-return corrective host write.',
            'At pretransition17, transition18 and held20: actualowner capture matrix/native alignment agrees, LR unchanged, links and selected-2 motion retained.',
            'Inventory scratch/TopN angle/cache side effects; no extra movement/status/item/GObj allocation from alignment; existing3sprite lifecycle preserved.',
            'Unrelated Wait/capture-abort transitions never call alignment. NULL/mismatch guards receive separate negative/static coverage, never fabricated capture acceptance.',
            'Re-run exactpaired geometry/render under actual newnative operands; source posture/packedcodec clearance remains a separate gate.'],
        exhibits=dict(helper=rows(0x8014A5F0,0x8014A6B4),normal_caller=rows(0x8014A6B4,0x8014A72C),
            CaptureWait_entry=rows(0x8014AA58,0x8014AA90),character_hook=rows(0x804982B0,0x804982F4),
            current_package_callback=rows(entry,entry+16)))
    if any(Path(n).read_bytes()!=b for n,b in raw.items()):raise ValueError('Static audit input changed')
    OUT.mkdir();p=OUT/'alignment-ABI.json';p.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(path=str(p),sha256=sha(p.read_bytes()),static_contract_passed=True,implementation_created=False)))


if __name__=='__main__':main()
