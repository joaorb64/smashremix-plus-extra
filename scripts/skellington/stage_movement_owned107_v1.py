"""First closed107 metadata bridge; never install or change a source input.

Study and parent artifacts are allowed only at this first bridge. Subsequent
exports consume the resulting owned package, its donor and no study path.
All qualification pins remain fail-closed in the separate owned contract.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-study',type=Path,required=True)
    p.add_argument('--parent-stage',type=Path,required=True)
    p.add_argument('--parent-package',type=Path,required=True)
    p.add_argument('--root-review',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args()
    Q.complete_pins()
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    study = C.require_study(a.source_study,Q.AUTHOR_SHA)
    parent,stage,review = map(C.safe,(a.parent_package,a.parent_stage,a.root_review))
    C.need(C.sha(stage) == C.PARENT_STAGE_SHA,'Exact qualified private105 parent stage required')
    history = json.loads(stage.read_bytes())
    C.need(history['pass_all'] is True
           and history['private105_RAW'] == study['report']['parent105_RAW']
           and C.inventory(parent) == history['private105_RAW'],
           'True canonical105 and private4be roles must stay distinct')
    review_raw = review.read_bytes()
    Q.review(review_raw)
    protected = {str(stage):C.sha(stage),str(review):C.sha(review),
                 str(Path(__file__).resolve()):C.sha(Path(__file__)),
                 str(Path(Q.__file__).resolve()):C.sha(Path(Q.__file__)),
                 str(Path(C.__file__).resolve()):C.sha(Path(C.__file__))}
    before_parent = C.inventory(parent)
    out = C.safe(a.output)
    C.need('..' not in out.parts and out.is_relative_to(ROOT/'artifacts/skellington'),
           'Owned stage output must stay in ignored artifacts/skellington')
    C.need(not os.path.lexists(out),'Fresh closed107 stage output required')
    for source in (study['folder'],parent,stage,review):
        C.need(out != source and source not in out.parents and out not in source.parents,
               'Output must be disjoint from all source/evidence inputs')
    marker = Q.make_marker((study['package']/Q.MARKER).read_bytes(),study['RAW'],
        history['baseline105_RAW'],history['private105_RAW'],
        (parent/'animation_sources.json').read_bytes(),review_raw)
    out.mkdir(parents=True)
    package = out/'package'
    package.mkdir()
    for name,digest in study['RAW'].items():
        destination = C.safe(package/name)
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(C.safe(study['package']/name),destination)
        C.need(C.sha(destination) == digest,'Source copy differs: '+name)
    (package/Q.MARKER).write_bytes(Q.encode(marker))
    verified = Q.guard(package)
    C.need({n for n in study['RAW'] if verified['RAW'][n] != study['RAW'][n]} == {Q.MARKER},
           'First bridge may replace only the source metadata envelope')
    C.unchanged(study)
    C.need(C.inventory(parent) == before_parent
           and all(C.sha(Path(name)) == digest for name,digest in protected.items()),
           'Stage changed a source/evidence/helper input')
    report = dict(schema='skellington-owned-movement107-first-stage-v1',passed=True,
        source_author_sha256=Q.AUTHOR_SHA,root_review_sha256=Q.ROOT_REVIEW_SHA,
        original_private107_RAW=study['RAW'],owned107_RAW=verified['RAW'],
        changed_metadata_only=Q.MARKER,source70_sha256=Q.SOURCE70_SHA,
        preserved_original65_source=True,preserved_hill=True,
        historical_canonical105_RAW=history['baseline105_RAW'],
        historical_private105_RAW=history['private105_RAW'],
        all_inputs_unchanged=True,helpers_and_evidence_RAW=protected,
        installed=False,Man_full_scene8Mi_GPU_manual_accepted=False)
    with (out/'stage.json').open('xb') as stream:stream.write(Q.encode(report))
    print(json.dumps(dict(passed=True,package=str(package),stage_sha256=C.sha(out/'stage.json'))))


if __name__ == '__main__':
    main()
