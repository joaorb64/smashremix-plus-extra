"""Artifact-only source62 low-ready study from the actual installed source60."""
from pathlib import Path
import stat
from scripts.subzero import run_articulated_public_contract_v1 as P
C = P.C
ROOT = Path(__file__).resolve().parents[2]
SOURCE = C.SOURCE60
SOURCE_PATH = C.SCENE
CANDIDATE_NAME = 'subzero-entry-low-ready-source62-v1.blend'
CONTRACT_KEY = 'subzero_entry_low_ready_original60_contract'
AUTHOR_KEY = 'subzero_entry_low_ready_authoring'
FULL_REVIEW = ROOT/'artifacts/subzero/entrance-visual-current97-20261208-v2/complete-critical-visual-review-v1.json'
FULL_REVIEW_SHA = '6c1c7f98192d1533f470030a8c0fae9d92ffc95e6e6c08102d5c89661eda0a16'
OLD_STUDY = ROOT/'artifacts/subzero/presentation-next-20261127/entrance-source-v1'
OLD_PINS = {'subzero-entrance.blend':'cc5446624c9558171218224d3ba6aa903d2a5f9b33399863df163328b0f6de44',
    'authoring.json':'e00dbac3bdaee47e5d26bfd6123c97a4d5ea10ef0d0248b96d3ca923ee29b2d1',
    'audit-v1/source-native-entrance-audit.json':'cd4fe3253d7a6e4e0733e034d326203136f4dcc56db6d6f14099ee369555a62c',
    'animations/ENTRY_START.bin':'d5a2a8ef55087b892ff17e603ff295534c686cb74c785f695ea2f89c85f14867',
    'animations/ENTRY_END.bin':'30fa264d7c3a215ccaf55105be53560aeb2197b171a2543852146afd8310fd15'}
ENTRY = {'ENTRY_START':dict(duration=90,loop=False,proposed_actions=[0xE0,0xE1],
        action='SUBZERO_ENTRY_LOW_READY_START_V1',meaning='Idle0 to one deliberate low-ready closed fist'),
    'ENTRY_END':dict(duration=30,loop=False,proposed_actions=[0xE2,0xE3],
        action='SUBZERO_ENTRY_LOW_READY_END_V1',meaning='same low-ready pose to exact Idle0')}
CONTACTS = {'ENTRY_START':(0,6,12,24,27,36,42,60,84,90),
            'ENTRY_END':(0,3,6,9,12,15,18,24,27,30)}


def baseline_guard(package):
    package = Path(package).resolve()
    view = P.guard(package)
    if C.sha(C.safe(package,SOURCE_PATH)) != SOURCE or len(view['manifest']['animations']) != 59:
        raise ValueError('Actual installed current97/source60/active59 required')
    if C.sha(FULL_REVIEW) != FULL_REVIEW_SHA:
        raise ValueError('Actual complete source61 visual HOLD must remain immutable')
    review = C.read(FULL_REVIEW)
    if review['decision'] != 'HOLD_ACTING_AFTER_ALL_FOUR_VIEWS' or review['acting_approved'] is not False:
        raise ValueError('This source successor follows only the actual complete HOLD')
    for name,h in OLD_PINS.items():
        if C.sha(C.safe(OLD_STUDY,name)) != h:
            raise ValueError('Preserve every prior source61 study byte: '+name)
    return view


def sample_counts():
    return dict(integer_poses=122,quarter_poses=482,contact_poses=20)


def output_guard(output,package):
    raw=Path(output).absolute()
    for parent in (raw,*raw.parents):
        if parent.exists():
            status=parent.lstat()
            if stat.S_ISLNK(status.st_mode) or getattr(status,'st_file_attributes',0)&0x400:
                raise ValueError('No linked/reparse study output ancestry')
    output,package = raw.resolve(),Path(package).resolve()
    if (output.exists() or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())
            or any(output.is_relative_to(p) or p.is_relative_to(output)
                   for p in (package,OLD_STUDY.resolve(),FULL_REVIEW.parent.resolve()))):
        raise ValueError('One fresh disjoint artifact-only low-ready output required')
    return output
