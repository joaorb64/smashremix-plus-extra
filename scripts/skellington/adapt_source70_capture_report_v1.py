"""Create current export-report metadata for the passed private107 capture.

No export, Blender, ROM reader or native execution. Current63 animation/model/
shield reports come from the exact completed saved70 authoring receipt. Only
the RAW-identical hill entry retains its own older source metadata. The parent
LIN report is labelled historical and supplies no new mixed-motion records.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington_humanoid.bindings import OUTPUTS,SLOTS

AUTHOR_SHA = 'b84332ee19a7524341ee1b30853d890f6dd19dc28e93e35cdd304b4bda9e62c1'
PARENT_REPORT_SHA = '0df911e5a095d86410674825b079ba7bb8ebccfac0e14969753b8608cc02532d'


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--source-study',type=Path,required=True)
    a = p.parse_args()
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    cap = C.safe(a.capture)
    out = C.safe(cap/'export-report.json')
    C.need(not out.exists(),'Fresh current export-report required; never replace an old report')
    ctx = C.require_study(a.source_study,AUTHOR_SHA)
    author_path,parent_path = C.safe(cap/'source-author.json'),C.safe(cap/'parent-export-report.json')
    C.need(C.sha(author_path) == AUTHOR_SHA and C.sha(parent_path) == PARENT_REPORT_SHA,
           'Exact current saved70 author and separately labelled historical parent report required')
    author = json.loads(author_path.read_bytes())
    C.need(C.inventory(cap/'inputs') == ctx['RAW'] and author['private107_RAW'] == ctx['RAW'],
           'Complete current captured107/source authority differs')
    build_path = C.safe(cap/'build.json')
    build = json.loads(build_path.read_text(encoding='utf-8-sig'))
    C.need(build['package_sha256'] == ctx['RAW'] and build['source_author_sha256'] == AUTHOR_SHA,
           'Matching actual107 build ledger required')
    protected = {str(q):C.sha(q) for q in (author_path,parent_path,build_path,Path(__file__),Path(C.__file__))}
    files = {n:dict(bytes=(cap/'inputs'/n).stat().st_size,sha256=ctx['RAW'][n]) for n in OUTPUTS}
    C.need(len(files) == 68 and set(author['animations']) == set(SLOTS) and len(SLOTS) == 63,
           'Complete current fresh ordinary68/63 report domain required')
    for slot in SLOTS:
        row = author['animations'][slot]
        actual = files['animations/'+slot+'.bin']
        C.need(row['sha256'] == actual['sha256'] and row['bytes'] == actual['bytes']
               and row['action'] == ctx['bindings'][slot]['action'],
               'Current animation report differs from actual source packet/binding: '+slot)
    C.need(author['model']['main_sha256'] == files['main.bin']['sha256']
           and author['model']['character_sha256'] == files['character.bin']['sha256']
           and author['shield']['sha256'] == files['shield_pose.bin']['sha256'],
           'Current source model/Main/shield metadata differs from actual RAW')
    changed = {'animations/'+s+'.bin' for s in C.SLOTS}
    preserved = [n for n in OUTPUTS if n not in changed]
    C.need(len(preserved) == 63 and all(ctx['RAW'][n] == author['parent105_RAW'][n] for n in preserved),
           'Exact63 protected ordinary generated outputs required')
    entry_paths = ('entry_hill.blend','animations/ENTRY_HILL.bin','entry_hill.bin','entry_sources.json',
                   'entry_source_export.json','entry_resource.json','SkellingtonEntry.asm',
                   'skellington.blend','profile.json','main.asm','main_reqlist.txt')
    C.need(all(ctx['RAW'][n] == author['parent105_RAW'][n] for n in entry_paths),
           'Entry/hill metadata may carry only with its entire unchanged source/resource closure')
    entry_source = json.loads((cap/'inputs/entry_source_export.json').read_bytes())
    entry = json.loads((cap/'inputs/entry_sources.json').read_bytes())
    C.need(entry_source['body_sha256'] == ctx['RAW']['animations/ENTRY_HILL.bin']
           and entry_source['prop_sha256'] == ctx['RAW']['entry_hill.bin']
           and entry_source['source_sha256'] == ctx['RAW']['entry_hill.blend']
           and entry['original_source_sha256'] == ctx['RAW']['skellington.blend'],
           'Actual retained entry body/prop/original source identity differs')
    animations = dict(author['animations'])
    animations['ENTRY_HILL'] = entry_source['body']
    report = dict(schema='skellington-current-source70-private107-capture-export-metadata-v1',
        status='metadata_adapted_from_actual_saved_source70_full68_repeat_not_a_new_export',
        source_blend_sha256=ctx['RAW']['movement_feedback.blend'],profile_sha256=ctx['RAW']['profile.json'],
        model=author['model'],animations=animations,shield_pose=author['shield'],files=files,
        source_roles=dict(active70='movement_feedback.blend',original65='skellington.blend',hill='entry_hill.blend'),
        current_source_author_sha256=AUTHOR_SHA,current_source107_RAW=ctx['RAW'],
        actual_saved_source797_basis_readback_maximum=author['saved_readback797_maximum'],
        actual_current_fresh_full68_saved_repeat=True,protected63_generated_outputs_RAW_exact=preserved,
        mixed_native16_profile=author['native_six_rotation_codec'],
        retained_entry_metadata=dict(source='inputs/entry_source_export.json',
            sha256=ctx['RAW']['entry_source_export.json'],entire_original_source_resource_closure_RAW_exact=True),
        historical_parent_report=dict(path='parent-export-report.json',sha256=PARENT_REPORT_SHA,
            used_for_new_mixed_animation_metadata=False),
        metadata_helper_sha256=C.sha(__file__),ROM_reader_export_native_GPU_or_install_accepted=False)
    C.unchanged(ctx)
    C.need(C.inventory(cap/'inputs') == ctx['RAW'] and all(C.sha(Path(n)) == h for n,h in protected.items()),
           'Metadata adapter changed a source/capture/helper input')
    with out.open('xb') as stream:
        stream.write((json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    print(json.dumps(dict(created=str(out),sha256=C.sha(out),current_ordinary_outputs=68,
        animations_with_RAW_unchanged_entry=64,new_export_or_native_acceptance=False)))


if __name__ == '__main__':
    main()
