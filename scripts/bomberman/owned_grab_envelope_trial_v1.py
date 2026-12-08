"""Private R46 research from the genuine current owned280 source.

Preserves all poses, model,199 packets, push width and capture code. Only the
literal catch radius changes. This distinct281-core subject is never passed
to the public280 whole-source guard or to an old275 guard.
"""
import argparse
import base64
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as PARENT
from scripts.bomberman import compile_owned_captured_source56_v1 as BASE_BUILD
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as IO

SCHEMA='bomberman-private-owned280-parent-R46-envelope-source-v1'
PROFILE='grab_envelope_source/profile.json'
RADIUS=46
EVENT='Bomberman.BombermanGrabsData.grab_native_v1'
PARENT_BUILD_SHA='72a1212ba8e82fe4b5a5e018b06612fcc034c80de3fe31108887dca7b50a9dbc'
OLD=b'Moveset.HITBOX(16,0,0,3,2,1,30,1,1,0,0,0,0,0,0,100,281,0,1)'
NEW=b'Moveset.HITBOX(16,0,0,3,2,1,46,1,1,0,0,0,0,0,0,100,281,0,1)'
CHANGED=frozenset(('grabs_data.asm','source-manifest.json'))
sha,need,chain,encode=PARENT.sha,PARENT.need,PARENT.chain,PARENT.encode


def radius_only(raw):
    need(raw.count(OLD)==1 and NEW not in raw,'Exactly one current source-owned R30 catch event required')
    return raw.replace(OLD,NEW)


def proposal(parent_files):
    """Named R46 layer over actual authenticated parent files, not projected roles."""
    need(PROFILE not in parent_files,'Parent already contains an experimental envelope')
    core={n:sha(b)for n,b in parent_files.items()if n!=PARENT.BACKUP}
    need(len(core)==280 and len([n for n in core if n.startswith('animations/')])==199,
        'Actual complete owned280/all199 parent required')
    profile=dict(schema=SCHEMA,parent_source_schema=PARENT.SCHEMA,parent_required280_RAW=core,
        parent_actual_files_RAW={n:sha(b)for n,b in parent_files.items()},parent_compiled_build_sha256=PARENT_BUILD_SHA,
        parent_ROM_sha256=PARENT.QUALIFIED_ROM_SHA,parent_symbols_sha256=PARENT.QUALIFIED_SYMBOLS_SHA,
        action=166,motion_slot='GRAB_LOWER_REACH_STUDY_V1',event_label=EVENT,
        search_window=dict(start=8,end_exclusive=11),joint=16,center=[3,2,1],
        cosmetic_source_glove_radius=30,gameplay_catch_radius=RADIUS,
        derivation='ceil of measured frozen DK proxy requirement45.3223; research only',
        original_grabs_RAW_base64=base64.b64encode(parent_files['grabs_data.asm']).decode('ascii'),
        original_manifest_RAW_base64=base64.b64encode(parent_files['source-manifest.json']).decode('ascii'),
        all56_Actions_model_199_packets_physics_capture_alignment_audio_unchanged=True,
        native_or_visual_qualified=False,canonical_adoption_selected=False,public_export_qualified=False)
    files=dict(parent_files);files['grabs_data.asm']=radius_only(files['grabs_data.asm']);files[PROFILE]=encode(profile)
    manifest=json.loads(parent_files['source-manifest.json'])
    manifest['files']['grabs_data.asm']=sha(files['grabs_data.asm']);manifest['files'][PROFILE]=sha(files[PROFILE])
    manifest['private_owned_grab_envelope_trial']=dict(schema=SCHEMA,profile=PROFILE,profile_sha256=sha(files[PROFILE]),
        parent_required_core=280,trial_required_core=281,gameplay_radius=RADIUS,source_glove_radius=30,
        public_owned280_whole_source_guard_applicable=False,native_or_visual_qualified=False,adoption_selected=False)
    files['source-manifest.json']=encode(manifest)
    need(set(files)==set(parent_files)|{PROFILE}and {n for n in parent_files if files[n]!=parent_files[n]}==CHANGED,
        'Private trial exceeded exact radius/profile/manifest domain')
    need(all(files[n]==b for n,b in parent_files.items()if n not in CHANGED),'Protected parent payload changed')
    return files,profile


def guard(candidate,parent_source):
    parent=PARENT.guard(chain(parent_source));expected,profile=proposal(dict(parent['files']))
    actual=PARENT.SAFE.snapshot(chain(candidate),282)
    need(actual==expected,'Distinct private R46 source differs from complete owned280 plus exact layer')
    return dict(files=actual,parent_files=dict(parent['files']),profile=profile,
        required_core_files=281,physical_files=len(actual))


def parent_capture(capture,parent_files):
    cap=chain(capture);raw=(cap/'build.json').read_bytes();r=json.loads(raw)
    need(sha(raw)==PARENT_BUILD_SHA and r['schema']==BASE_BUILD.SCHEMA and r['passed']is True
        and r['phase']=='complete-closed280-parity'and r['whole_ROM_and_symbols_RAW_exact']is True
        and r['final_protection']['all_exact']is True,'Exact actual positive current-owned280 build required')
    need({n:sha(b)for n,b in parent_files.items()}==r['source_inputs_RAW']
        and dict(PARENT.guard(cap/'inputs')['files'])==parent_files,'Actual owned parent compiled source differs')
    need(sha((cap/'ssb64asm_extra.z64').read_bytes())==PARENT.QUALIFIED_ROM_SHA
        and sha((cap/'symbols.log').read_bytes())==PARENT.QUALIFIED_SYMBOLS_SHA,'Actual qualified parent ROM/symbols differ')
    need(set(r['helpers'])==set(BASE_BUILD.HELPERS)
        and all(sha(chain(ROOT/n).read_bytes())==h for n,h in r['helpers'].items()),'Parent compiler helper context changed')
    return raw,r


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--parent-capture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();source,cap,out=chain(a.source_package),chain(a.parent_capture),chain(a.output,True)
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own private output required')
    for path in(source,cap):need(not(out==path or out.is_relative_to(path)or path.is_relative_to(out)),'Trial output overlaps source/capture')
    checked=PARENT.guard(source);before=dict(checked['files']);build_raw,build=parent_capture(cap,before)
    files,profile=proposal(before);helper=Path(__file__).read_bytes()
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-private-owned280-R46-source-preparation-v1',passed=False,installed=False,
        source_package=str(source),parent_capture=str(cap),parent_build_sha256=sha(build_raw),
        parent_actual_files_RAW={n:sha(b)for n,b in before.items()},helpers={
            'scripts/bomberman/owned_grab_envelope_trial_v1.py':sha(helper),
            'scripts/bomberman/owned_captured_source56_v1.py':sha(Path(PARENT.__file__).read_bytes())},
        phase='materialize-distinct-private-trial',canonical_adoption_selected=False,native_or_visual_qualified=False)
    try:
        IO.copy_bytes(before,out/'parent-owned280');PARENT.guard(out/'parent-owned280')
        IO.copy_bytes(files,out/'Bomberman');private=guard(out/'Bomberman',out/'parent-owned280')
        report.update(passed=True,phase='complete-private-source',stage=str(out/'Bomberman'),
            actual_trial_RAW={n:sha(b)for n,b in private['files'].items()},required_core_files=281,
            physical_files=len(files),all199_and_model_poses_unchanged=True,exact_three_path_delta=True)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks=dict(parent_source_all_files_RAW_exact=PARENT.source_files(source)==before,
            parent_build_RAW_exact=(cap/'build.json').read_bytes()==build_raw,
            helper_RAW_exact=Path(__file__).read_bytes()==helper)
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()))
        report['passed']=report['passed']and all(checks.values())
        with(out/'prepare.json').open('xb')as stream:stream.write(encode(report))
        need(all(checks.values()),'Private trial preparation protection failed')
    print(encode(dict(passed=True,stage=report['stage'],radius=RADIUS,native_executed=False)).decode())


if __name__=='__main__':main()
