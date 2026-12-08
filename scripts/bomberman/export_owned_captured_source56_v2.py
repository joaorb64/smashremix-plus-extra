"""Closed routine export: actual owned56, all199 packets and required280 RAW.

V2 excludes the authenticated owned profile from base-generated outputs.
Fresh native support is reconstructed inside this output. The source contract
stores historical qualification identities, but routine execution opens none of
their artifact paths. This producer never installs or assembles a ROM.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import prepare_owned_export_support_v1 as SUPPORT
from scripts.bomberman import qualify_owned_export_support_v2 as SUPPORT_READSET
from scripts.bomberman import export_captured_tuck_matched_v2 as HISTORICAL_CODE
from scripts.bomberman import export_lower_grab_matched_v1 as LAYERS

SUPPORT_PROJECTION_SHA='4bec26bfc16a1db73d54b457c1104a3cf6a9b3feb9560b8a443e5ab9fbb059e9'
HELPERS=tuple(dict.fromkeys((*HISTORICAL_CODE.HELPERS,*SUPPORT.HELPERS,
    'scripts/bomberman/owned_captured_source56_v1.py',
    'scripts/bomberman/prepare_owned_captured_source56_v1.py',
    'scripts/bomberman/qualify_owned_export_support_v2.py',
    'scripts/bomberman/extract_owned_captured_source56_v1.py',
    'scripts/bomberman/export_owned_captured_base_v1.py',
    'scripts/bomberman/export_owned_captured_source56_v1.py',
    'scripts/bomberman/export_owned_captured_source56_v2.py',
    'scripts/ssb64_model/blend_to_gltf.py',
    'scripts/ssb64_model/jointattrs.py')))


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Use the existing sole heavy-resource lease')
    source,out=OWN.chain(a.source_package),OWN.chain(a.output,True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman')
        and not out.is_relative_to(source)and not source.is_relative_to(out),'Fresh disjoint artifact output required')
    checked=OWN.guard(source);before=dict(checked['files'])
    rom=OWN.chain(ROOT/'smashremix/roms/original.z64');rom_raw=rom.read_bytes()
    OWN.need(OWN.sha(rom_raw)==OWN.ORIGINAL_ROM_SHA,'Exact locked original SSB64 ROM required')
    helpers={n:OWN.sha(OWN.chain(ROOT/n).read_bytes())for n in HELPERS}
    delay=OWN.chain(ROOT/'src/InputDelay.asm');delay_raw=delay.read_bytes()
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-closed-owned56-required280-export-v2',passed=False,installed=False,
        source_package=str(source),required_core_files=280,physical_source_files=len(before),
        source_required280_RAW={n:OWN.sha(b)for n,b in checked['core_files'].items()},helpers=helpers,
        original_ROM_sha256=OWN.ORIGINAL_ROM_SHA,phase='fresh-output-local-native-support',
        historical_artifact_or_backup_prerequisite=False,audible_or_GPU_or_gameplay_acceptance=False)
    support_raw=None
    try:
        generated=SUPPORT.generate(out/'support',False)
        OWN.need(generated['passed']is True and generated['original_ROM_sha256']==OWN.ORIGINAL_ROM_SHA,
            'Fresh actual output-local support failed')
        projection=SUPPORT_READSET.fingerprints(out/'support')
        OWN.need(len(projection)==77 and OWN.sha(OWN.canonical(projection))==SUPPORT_PROJECTION_SHA,
            'Actual fresh native support differs from qualified required77 read set')
        support_raw={n:SUPPORT.inventory(out/'support'/n)for n in SUPPORT.OLD}
        report['fresh_required77_support_SHA256']=projection
        report['phase']='fresh-owned56-model-and-all199-packets'
        argv=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export_owned_captured_base_v1.py'),
            '--source-package',str(source),'--support',str(out/'support'),
            '--output',str(out/'fresh-base'),'--bomb-profile','hero']
        with(out/'base.stdout.log').open('xb')as stdout,(out/'base.stderr.log').open('xb')as stderr:
            result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
        OWN.need(result.returncode==0,'Fresh actual56 base failed; retain base logs')
        receipt_path=out/'fresh-base/export.json';execution=json.loads(receipt_path.read_bytes())
        stage=OWN.chain(execution['stage'])
        OWN.need(stage==OWN.chain(out/'fresh-base/Bomberman')and execution['installed']is False
            and execution['source_mode']=='captured_tuck56'and execution['own_clips']==56
            and execution['files']==228,'Actual complete56 fresh228 base receipt differs')
        audit_path=out/'fresh-base/source-packed-audit.json';audit=json.loads(audit_path.read_bytes())
        contacts_path=out/'fresh-base/pose-contacts.json';contacts=json.loads(contacts_path.read_bytes())
        OWN.need(audit['passed']is True and audit['own_animations']==56 and contacts['passed']is True,
            'Actual fresh all56 integer and unchanged contact-domain checks required')
        context_path=out/'fresh-base/work/source56-sampling-context.json';context=json.loads(context_path.read_bytes())
        OWN.need(context['sampling_order']==checked['profile']['sampling_order']
            and context['retained55_order_exact']is True and context['captured_last']is True
            and all(x['exact']is True for x in context['control_checks'])
            and context['fullcontrol_RAW']==checked['profile']['complete_original_control_context'],
            'Fresh old55 sampling order/capturedLAST/full original control restoration differs')
        base_manifest=json.loads((stage/'source-manifest.json').read_bytes())
        layer={*(f'audio_source/{n}'for n in LAYERS.AUDIO.INPUTS),
            f'sounds/{LAYERS.AUDIO.SOUND}.aifc',LAYERS.PHYSICS.PROFILE,*LAYERS.HURT.NEW_FILES}
        OWN.need(set(base_manifest['files'])==set(checked['manifest']['files'])-layer-{OWN.PROFILE},
            'Actual fresh228 generated-file domain differs')
        actual={n:OWN.chain(stage/n).read_bytes()for n in base_manifest['files']}
        for n,h in base_manifest['files'].items():OWN.need(OWN.sha(actual[n])==h,'Fresh base manifest payload differs: '+n)
        allowed={'config.yaml','BombermanSpecial.asm'}
        differences=[dict(path=n,expected=OWN.sha(before[n]),actual=OWN.sha(raw))
            for n,raw in actual.items()if n not in allowed and raw!=before[n]]
        (out/'fresh-payload-differences.json').write_bytes(OWN.encode(dict(differences=differences)))
        OWN.need(not differences,'Fresh actual56 model/Main/199 packets or generated metadata differ')
        files=dict(before);files.update(actual)
        files['config.yaml']=LAYERS.replay_configuration(actual['config.yaml'],before)
        template=OWN.chain(ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes()
        OWN.need(actual['BombermanSpecial.asm']==template,'Fresh native special runtime template differs')
        files['BombermanSpecial.asm']=LAYERS.AUDIO.runtime(template)
        for name in layer:files[name]=before[name]
        files['source-manifest.json']=before['source-manifest.json']
        OWN.need(files==before,'Fresh full owned source composition differs RAW')
        final=OWN.materialize(files,out/'Bomberman');final_checked=OWN.guard(final)
        OWN.need(dict(final_checked['core_files'])==dict(checked['core_files']),'All actual280 required outputs must match RAW')
        report.update(passed=True,phase='complete',stage=str(final),
            physical_output_files=len(files),required280_RAW_exact=True,managed237_RAW_exact=True,
            actual56_Actions_extracted=True,actual199_packets_fresh_RAW_exact=True,
            protected198_packets_and_model_Main_fresh_RAW_exact=True,
            actual_finite_CUB_replayed_RAW_exact=True,optional_backup_preserved=OWN.BACKUP in files,
            fresh_base_export_sha256=OWN.sha(receipt_path.read_bytes()),
            source_packed_integer_audit_sha256=OWN.sha(audit_path.read_bytes()),
            unchanged_contact_domain_audit_sha256=OWN.sha(contacts_path.read_bytes()),
            actual56_control_context_sha256=OWN.sha(context_path.read_bytes()),
            compiled_parity_or_canonical_adoption_qualified=False)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        active=sys.exc_info()[1];checks={};errors=[]
        for name,check in (
            ('owned_source_all_actual_files_RAW_exact',lambda:OWN.source_files(source)==before),
            ('locked_original_ROM_RAW_exact',lambda:rom.read_bytes()==rom_raw),
            ('all_declared_helpers_RAW_exact',lambda:helpers=={n:OWN.sha(OWN.chain(ROOT/n).read_bytes())for n in HELPERS}),
            ('canonical_InputDelay_RAW_exact',lambda:delay.read_bytes()==delay_raw),
            ('fresh_support_RAW_exact',lambda:support_raw is None or support_raw=={n:SUPPORT.inventory(out/'support'/n)for n in SUPPORT.OLD})):
            try:checks[name]=bool(check())
            except BaseException as error:checks[name]=False;errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact']
        with(out/'export.json').open('xb')as stream:stream.write(OWN.encode(report))
        if active is None:OWN.need(report['passed'],'Owned export final source/helper protections failed')
    print(OWN.encode(dict(passed=True,installed=False,required280_RAW_exact=True,stage=report['stage'])).decode())


if __name__=='__main__':main()
