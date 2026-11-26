"""Guarded assembly/re-export of the reviewed classic matched source set.

This character-owned path changes only measured rest transforms, transported
motion resources, source-derived body coverage and held/throw synchronization.
Native IDs/hierarchy/setup/attachments, authored curves and gameplay stay fixed.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.signature_data import artifact_digest
PACKAGE=ROOT/'extra_characters/DrMundo'


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validated_profile(native,package=PACKAGE):
    profile=json.loads((package/'profile.json').read_text())
    if profile==native:return profile
    record=json.loads((package/'classic-integration.json').read_text());original=package/'native-original-profile.json'
    if record['original_profile_sha256']!=digest(original) or json.loads(original.read_text())!=native:
        raise ValueError('Classic original native profile is not the current donor contract')
    check=copy.deepcopy(profile)
    for a,b in zip(check['joints'],native['joints']):a['bind_local']=copy.deepcopy(b['bind_local'])
    if check!=native or digest(package/'profile.json')!=record['profile_sha256']:
        raise ValueError('Classic native ABI changed outside reviewed rest calibration')
    return profile


def patch_main(stage,profile,record):
    original=(stage/'main.bin').read_bytes()
    if hashlib.sha256(original).hexdigest()!=record['base_export_main_sha256']:raise ValueError('Classic base export changed; review required before applying native patches')
    data=bytearray(original);attrs=profile['engine']['attribute_offset'];external=chain(data,profile['donor']['main']['resource_head'])
    requests=(stage/'main_reqlist.txt').read_text().splitlines();requests=[r for r in requests if r and r!='END OF REQ LIST']
    if len(external)!=len(requests):raise ValueError('Classic main dependency count differs')
    for index,destination in enumerate(record['shield_main_targets']):
        field=attrs+0x2d8+index*4
        if field not in external or destination%4:raise ValueError('Shield pointer not a valid native external relocation')
        struct.pack_into('>H',data,field+2,destination//4);requests[external.index(field)]='${SHIELD_POSE}'
    for box in record['body_hurtboxes']:
        field=attrs+0x104+box['index']*36
        if list(struct.unpack_from('>3i',data,field))!=[box['engine_joint'],box['placement'],box['grabbable']]:
            raise ValueError('Source body coverage changed native box ABI')
        struct.pack_into('>6f',data,field+12,*box['offset'],*box['full_width'])
    (stage/'main.bin').write_bytes(data);(stage/'main_reqlist.txt').write_text('\n'.join(requests+['END OF REQ LIST'])+'\n')
    if sum(r=='${SHIELD_POSE}' for r in requests)!=9:raise ValueError('All nine shield lookup/sectors must bind the owned resource')


def finalize(stage,profile_path,record,carry):
    profile=json.loads(profile_path.read_text());manifest=json.loads((stage/'source-manifest.json').read_text())
    if manifest.get('source_variant')!='classic-11.11' or digest(profile_path)!=record['profile_sha256']:
        raise ValueError('Classic bundle scene/profile mismatch')
    patch_main(stage,profile,record)
    for name in record['carried_files']:
        if digest(carry/name)!=record['carried_files'][name]:raise ValueError('Classic carried matched resource changed: '+name)
        destination=stage/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(carry/name,destination)
    shutil.copyfile(profile_path,stage/'profile.json')
    (stage/'classic-integration.json').write_text(json.dumps(record,indent=2)+'\n')
    names=set(manifest['generated_files'])|set(record['carried_files'])|{'profile.json','classic-integration.json'}
    manifest.update(schema='drmundo-classic-matched-source-v3',profile_sha256=digest(stage/'profile.json'),main_sha256=digest(stage/'main.bin'),
        classic_rest_calibration=True,native_engine_abi_preserved=True,original_editable_actions_preserved=True,
        full_inherited_retarget_assets=159,owned_shield_lookup_and_sectors=True,source_body_hurtboxes=11,
        source_profile_original_sha256=record['original_profile_sha256'],classic_integration_sha256=digest(stage/'classic-integration.json'))
    manifest['generated_files']={name:artifact_digest(name,(stage/name).read_bytes()) for name in sorted(names)}
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (stage/'report.json').write_text(json.dumps(dict(**manifest,files={name:dict(bytes=(stage/name).stat().st_size,sha256=digest(stage/name))
        for name in (*sorted(names),'source-manifest.json')}),indent=2)+'\n')
    return tuple((*sorted(names),'source-manifest.json'))


def refresh_classic_stage(stage,package=PACKAGE):
    record=json.loads((package/'classic-integration.json').read_text())
    return finalize(stage,package/'profile.json',record,package)


def assemble(a):
    if a.output_dir.exists() or not a.output_dir.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):raise ValueError('Use a fresh ignored matched bundle stage')
    old=json.loads(a.original_profile.read_text());new=json.loads(a.profile.read_text());check=copy.deepcopy(new)
    for p,q in zip(check['joints'],old['joints']):p['bind_local']=copy.deepcopy(q['bind_local'])
    if check!=old:raise ValueError('Native engine ABI changed outside rest calibration')
    bank=json.loads((a.bank/'retarget-report.json').read_text());shield=json.loads((a.shield/'shield-retarget.json').read_text());coverage=json.loads((a.coverage/'body-coverage.json').read_text())
    profile_sha=digest(a.profile)
    if any(r['profile_sha256']!=profile_sha for r in (bank,shield,coverage)):raise ValueError('Mixed calibrated profile resources')
    visual=json.loads((a.visual_stage/'source-manifest.json').read_text())
    if coverage['original_main_sha256']!=digest(a.visual_stage/'main.bin') or len(bank['assets'])!=159:raise ValueError('Incomplete classic native set')
    a.output_dir.mkdir(parents=True);carry=a.output_dir/'carried';carry.mkdir()
    files={}
    def add(source,name):
        dest=carry/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);files[name]=digest(dest)
    for stem in bank['assets']:add(a.bank/'animations'/f'{stem}.bin','animations/'+stem+'.bin')
    for src,name in ((a.bank/'inherited_bank.asm','inherited_bank.asm'),(a.bank/'retarget-report.json','native-bank-report.json'),
                     (a.shield/'shield_pose.bin','shield_pose.bin'),(a.shield/'shield-retarget.json','shield-retarget.json'),
                     (a.coverage/'body-coverage.json','body-coverage.json'),(a.original_profile,'native-original-profile.json')):add(src,name)
    for name in ('portrait.png','portrait_flash.png','stock_icon_0.png','identity-source.json'):add(a.identity/name,name)
    rest=json.loads((a.profile.parent/'rest-proposal.json').read_text())
    rest.update(status='reviewed_classic_visual_with_complete_native_bank_transport',
        full_inherited_retarget_assets=159,source_motion_resources=152,menu_only_resources=7,
        original_scene_recoverable_from_git=True,live_gameplay_verified=False)
    rest['remaining_inherited_scope'].update(full_retarget_installed=False,
        note='Matched bundle assembled; capture/build and manual gameplay acceptance are recorded separately')
    (carry/'rest-calibration.json').write_text(json.dumps(rest,indent=2)+'\n');files['rest-calibration.json']=digest(carry/'rest-calibration.json')
    text=(PACKAGE/'main.asm').read_text()
    if 'include "./inherited_bank.asm"' not in text:text=text.replace('include "./moves_data.asm"','include "./inherited_bank.asm"\ninclude "./moves_data.asm"')
    if 'include "./cleaver_visual.asm"' not in text:text=text.replace('include "./DrMundoSpecials.asm"','include "./cleaver_visual.asm"\ninclude "./DrMundoSpecials.asm"')
    (carry/'main.asm').write_text(text);files['main.asm']=digest(carry/'main.asm')
    specials=(PACKAGE/'DrMundoSpecials.asm').read_text();needle='        sw r0, 0x20(sp)\n        sw r0, 0x24(sp)\n        sw r0, 0x28(sp)'
    replacement='\n'.join(f'        li t0, DrMundoCleaverVisual.LOCAL_{axis}_BITS\n        sw t0, 0x{offset:X}(sp)' for axis,offset in zip('XYZ',(0x20,0x24,0x28)))
    if needle not in specials:raise ValueError('Unexpected existing native muzzle implementation')
    (carry/'DrMundoSpecials.asm').write_text(specials.replace(needle,replacement,1));files['DrMundoSpecials.asm']=digest(carry/'DrMundoSpecials.asm')
    config=(PACKAGE/'config.yaml').read_text();config=config.replace('shield_pose: "0x14E"',f'shield_pose: ["{shield["table_head"]:04X}", "3FFFC"]')
    config=config.replace('# Dr.Mundo: actual Riot model first-pass rigid fit, native gameplay baseline.',
        '# Classic11.11 Riot source; calibrated26 ABI and matched motion/menu/shield resources.')
    if yaml.safe_load(config)['shield_pose']!=[f'{shield["table_head"]:04X}','3FFFC']:raise ValueError('Custom shield config dispatch absent')
    (carry/'config.yaml').write_text(config);files['config.yaml']=digest(carry/'config.yaml')
    lock=json.loads((ROOT/'scripts/drmundo/classic-source-lock.json').read_text())
    sources=dict(schema='drmundo-model-sources-v2',source_game='League of Legends',asset_creator='Riot Games',
        source_distribution='CommunityDragon extracted game assets, pinned patch11.11 classic pre-rework',
        source_lock='scripts/drmundo/classic-source-lock.json',mesh='drmundo.skn',mesh_sha256=lock['files']['drmundo.skn']['sha256'],
        diffuse_sources=['drmundo_base_tx_cm.png'],source_files=lock['files'],back_syringe_removed=True,
        native_fit='Source-calibrated26body rest transforms; native IDs/hierarchy/setup/attachments/helper ABI retained; full159-bank retarget',
        processing='All3017 non-syringe source triangles retained via exact UV/anatomy clipping; separately recorded ring-derived caps/overlap; no source body decimation',
        is_procedural_character_proxy=False,source_skeleton_acquired=False,previous_modern_source=json.loads((PACKAGE/'model_sources.json').read_text()))
    (carry/'model_sources.json').write_text(json.dumps(sources,indent=2)+'\n');files['model_sources.json']=digest(carry/'model_sources.json')
    animations=json.loads((PACKAGE/'animation_sources.json').read_text());animations['schema']='drmundo-animation-sources-v2'
    animations['gameplay']['mode']='Owned original editable idle/throws/dosage intent/timings preserved on calibrated native26 ABI;159 inherited Falcon motion/menu resources retargeted to the same rest; original inherited acting/callbacks remain'
    animations['inherited_retarget']=dict(assets=159,motion_resources=152,menu_only_resources=7,report='native-bank-report.json',hidden_control_blobs_preserved=True)
    (carry/'animation_sources.json').write_text(json.dumps(animations,indent=2)+'\n');files['animation_sources.json']=digest(carry/'animation_sources.json')
    record=dict(schema='drmundo-classic-integration-v1',profile_sha256=profile_sha,original_profile_sha256=digest(a.original_profile),
        base_export_main_sha256=digest(a.visual_stage/'main.bin'),shield_main_targets=shield['new_main_guard_pointer_targets'],
        body_hurtboxes=coverage['boxes'],carried_files=files,geometry_default_size_policy='Bake existingFTAttributes.size once into WP geometry/bounds; local hand muzzle remains unscaled; native WP scale1',
        native_ids_hierarchy_setup_attachments_preserved=True,original_editable_action_curves_and_timing_preserved=True,
        original_modern_source_recoverable_from_git=True,live_gameplay_verified=False)
    package=a.output_dir/'package';shutil.copytree(a.visual_stage,package)
    expected=finalize(package,a.profile,record,carry)
    print(json.dumps(dict(stage=str(package),files=len(expected),profile_sha256=profile_sha,main_sha256=digest(package/'main.bin'),installed=False)))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('visual-stage','original-profile','profile','bank','shield','coverage','identity','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    assemble(ap.parse_args())
