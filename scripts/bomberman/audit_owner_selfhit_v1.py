"""Replay the raw contact ledger and native owner-clearance chain independently."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.audit_contact_receipts_v1 import audit
from scripts.bomberman.probe_native_bomb_contact_v5 import InitRom
from tests.blitz_mips import symbols


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','receipt','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise ValueError('Fresh independent audit required')
    build=json.loads((a.capture/'build.json').read_bytes());r=json.loads(a.receipt.read_bytes())
    assert sha(a.capture/'ssb64asm_extra.z64')==build['rom_sha256']==r['rom_sha256']
    labels=symbols(a.capture/'symbols.log');rom=InitRom(a.capture/'ssb64asm_extra.z64')
    base=audit(r,'contact',expected_rom=build['rom_sha256'])
    c=r['contact_observations'];birth=r['native_owner_birth'];own=r['native_owner_self_hit']
    owner=own['original_owner'];factory=birth['factory'];release=birth['release_input'];before=birth['after_release_wrapper'];clear=own['clearance']
    assert owner==birth['owner'] and (owner['gobj'],owner['FP'])==(c['gobj'],c['fp'])
    assert owner['kind']==rom.fighter_id(labels['Character.BOMBERMAN_character_struct']) and owner['pkind']==0
    assert factory['parent']==owner['gobj'] and factory['descriptor']==birth['descriptor_from_symbols']==labels['Bomberman.BombermanBomb.item_info_array']
    assert factory['returned'] and factory['result']==release['result']==c['own_gobj'] and c['own_gobj']!=owner['gobj']
    assert release['returned'] and release['mode']==1 and release['kinetics']==0
    assert int(release['entry'],16)==labels['Bomberman.BombermanBomb.release_']
    origin=struct.unpack('>3f',bytes.fromhex(release['owner_position']));lr=release['LR']
    assert lr in (-1,1)
    assert factory['position']==struct.pack('>3f',origin[0]+85*lr,origin[1]+40,origin[2]).hex()
    assert factory['velocity']==struct.pack('>3f',0,-8,0).hex()
    assert before==dict(owner=owner['gobj'],team=owner['team'],port=owner['port'],creator_FP=owner['FP'],flags=0)
    assert clear['before']==before and clear['returned'] and int(clear['api'],16)==0x8017279C
    assert clear['IT']==c['own_ip'] and clear['gobj']==c['own_gobj']
    assert [rom.word(0x8017279C+i*4) for i in range(8)]==[0x8C820084,0x24190004,0x904F02CF,0xAC400008,0xA0590014,0x35F80080,0x03E00008,0xA05802CF]
    assert clear['after']==dict(owner=0,team=4,port=before['port'],creator_FP=owner['FP'],flags=128)
    chain=base['chain']
    assert clear['event_serial_after']<chain['geometry']<chain['candidate']
    assert r['native_scheduler_lifecycle']['callback_counts']['Item-main']>=198
    assert r['native_scheduler_lifecycle']['final_free_slots']==r['native_post_GR_Item_baseline']['free_slots']
    # Full raw inventories and each callback's ownership checks are retained in
    # the native receipt; this replay does not synthesize missing process rows.
    audio=r.get('native_Hero_audio_binding')
    if json.loads((a.capture/'inputs/source-manifest.json').read_bytes()).get('owned_audio'):
        binding=json.loads((a.capture/'audio-readback.json').read_bytes())
        assert audio['passed'] and audio['binding_sha256']==sha(a.capture/'audio-readback.json')
        assert audio['call']['sound']==int(binding['generated_FGM_id'],16)
        assert audio['call']['caller']==binding['one_shot_call'][0]['pc'] and audio['call']['tick']==clear['tick']
    report=dict(schema='bomberman-independent-owner-selfhit-ledger-v1',passed=True,rom_sha256=build['rom_sha256'],
        receipt_sha256=sha(a.receipt),base_damage_ledger=base,source_relative_vectors_exact=True,
        original_owner_and_creator_pointer_pair_exact=True,native_clear_before_true_geometry=True,
        independent_compiled_clear_API_bytes_exact=True,Hero_queued_binding_accepted=audio is not None,
        native_process_and_pool_restoration_harness_premises_retained=True,
        new_stock_generation_or_controller_or_GPU_or_RSP_playback_accepted=False)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
