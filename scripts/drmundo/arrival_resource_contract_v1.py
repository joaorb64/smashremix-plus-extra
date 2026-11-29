"""Own current265 ordinary-body arrival resources, not entry transport."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.drmundo import entrance_study_v2 as S
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from tests import test_drmundo_motions_runtime as M
from tests import test_drmundo_dash_runtime as D
from tests import test_drmundo_recovery_runtime as R
from scripts.rodman.kit_native_fixture import fault_context
import model_files as MF
import figatree as FT
from SSB import N64,SSBtbl
BASE=ROOT/'artifacts/drmundo/entrance-next-20261128'
SOURCE=BASE/'original-arrival-source-v2'
AUTHOR_SHA='58df3276dee670d020b66c54797ac03811e4717c8470d9cc2afc1f6e364b5de9'
SOURCE_SHA='042b49c90749bb203ec2f79374e241dd4e8fd19319ca160f42a4a5f7628c0f81'
AUDIT_SHA='78f48a641394a0ce4146d9042e08bf7b41436582259c6be9255cbef36a5956e4'
AUDIT_ROOT=ROOT/'artifacts/drmundo/root-original-arrival-full482-job-v2/root-full482-review.json'
AUDIT_ROOT_SHA='861bb7fb34bf8a4c4a0bade80846f934360e41027c8d7d79f2c46b131cda830d'
ROM_SHA='bb2e749309055727af377b0acacd36e6fb7293c8908c0c43bb666d7153d2404c'
SYMBOL_SHA='79953a6f73804944cdbe55901a6f501c70d6c50b9001e0a9bbe067315170a333'
SLOTS={'ENTRANCE_ARRIVE':dict(duration=90,prefix_quarter=96,selected=(0,1,4,48,96)),
       'ENTRANCE_SETTLE':dict(duration=30,prefix_quarter=40,selected=(0,1,4,24,40))}
SPEED_RANGE=(0x8000BAA0,0x8000BB4C)
SPEED_SHA='47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def frozen(ready):
    for key in('helper_sha256','actual_input_RAW_sha256'):
        need(all(sha(ROOT/k)==v for k,v in ready[key].items()),'Exact own immutable helper/source/capture bytes required')
    for k,p in ready['helper_archives'].items():need(sha(ROOT/p)==ready['helper_sha256'][k],'Exact archived helper bytes required')
    for k,v in ready['additional_input_archives'].items():need(sha(ROOT/v['path'])==v['sha256']==ready['actual_input_RAW_sha256'][k],
        'Actual source61/readiness/strict archives required')


def packet(data,duration):
    need(type(data)is bytes and len(data)%4==0 and 104<len(data)<=262140,'Complete bounded ordinary source26 packet')
    head=FT.first_pointer_head(data);pointers,links=FT.pointer_array(data,head)
    need(head==0 and len(pointers)==len(links)==26 and all(v is not None for v in pointers)and
         pointers==sorted(set(pointers))and pointers[0]==104 and set(links)==set(range(0,104,4)),
         'Exact ordinary26 NONNULL header, including retained heavy compatibility program')
    tracks=decode_tracks(data,26)
    need(len(tracks)==26 and all(t.duration==duration and not t.loop for t in tracks.values()),
         'Exact finite source duration, no loop/NULL/type reinterpretation')
    return pointers,tracks


class ArrivalRom(M.StatusRom):
    @staticmethod
    def offset(address):
        # Own captured gcGetTreeDObjNext/gcSetAnimSpeed needed by actual.25.
        # No new globals, results, angles or parser instructions are supplied.
        if SPEED_RANGE[0]<=address<SPEED_RANGE[1]:return address-0x7FFFF400
        return M.StatusRom.offset(address)


def authority():
    baseline=S.baseline265();author=read(SOURCE/'authoring.json');audit=read(SOURCE/'audit-v1/source-native-entrance-audit.json');review=read(AUDIT_ROOT)
    need(sha(SOURCE/'authoring.json')==AUTHOR_SHA and sha(author['candidate'])==SOURCE_SHA==author['candidate_sha256']and
         author['pass_all']and author['saved_reload_passed']and author['source_actions']==61 and
         author['old58_native_reexports']and author['baseline265_RAW']==baseline and
         sha(SOURCE/'audit-v1/source-native-entrance-audit.json')==AUDIT_SHA and audit['pass_all']and
         (audit['quarter_count'],audit['hurtbox_rows'],audit['actual_faces'],audit['actual_held_faces'])==(482,5302,5295,104)and
         audit['source_sha256']==SOURCE_SHA and sha(AUDIT_ROOT)==AUDIT_ROOT_SHA and review['actual_audit_sha256']==AUDIT_SHA and
         review['original_motion2_rigid003_grid9093266_and_per_vertex_triangle_closure_predicates_preserved']and
         review['maximum_evaluated_source_packed2_168154_is_not_a_TOTAL2_claim']and
         not review['native_entry_transport_effect_policy_File_GPU_gameplay_accepted'],
         'Actual source61/strict482 is offline source evidence only; original evaluated2.168 is not TOTAL2')
    profile=read(S.PACKAGE/'profile.json');need(len(profile['joints'])==26 and profile['joints'][25]['name']=='item_heavy'and
        not profile['joints'][25]['setup'],'Actual own25 body plus unsetup heavy compatibility role')
    for slot,config in SLOTS.items():
        report=author['new_animation_reports'][slot]['report'];p=SOURCE/'animations'/(slot+'.bin');unused,tracks=packet(p.read_bytes(),config['duration'])
        need(sha(p)==report['sha256']and len(p.read_bytes())==report['bytes']and
             (report['duration_ticks'],report['samples'],report['loop'],report['pointer_count'])==(config['duration'],config['duration']+1,False,26)and
             len(tracks)==26 and all(t.duration==config['duration']and not t.loop for t in tracks.values()),
             'Exact ordinary typed16 source26 finite90/30 resources required')
    return baseline,author,audit,profile


def code_guard(rom):
    need(hashlib.sha256(rom.block(SPEED_RANGE[0],SPEED_RANGE[1]-SPEED_RANGE[0])).hexdigest()==SPEED_SHA,
         'Actual own ROM speed/tree code closure required')
    for pc,w in((0x8000BAA0,0x8C820010),(0x8000BB04,0x27BDFFD8),(0x8000BB14,0x8C900074),
                (0x8000BB24,0xE6140078),(0x8000BB28,0x0C002EA8),(0x8000BB44,0x03E00008),(0x8000BB48,0x27BD0028),
                (0x800D5E80,0xFF7FFFFF),(0x800E6F9C,0xAE2B0024)):
        need(rom.word(pc)==w,'Own captured native code/sentinel word changed: '+hex(pc))
    for address in(SPEED_RANGE[0]-4,SPEED_RANGE[1]):
        try:expected=M.StatusRom.offset(address)
        except ValueError:
            try:ArrivalRom.offset(address)
            except ValueError:continue
            raise ValueError('Private speed mapping expanded outside captured function closure')
        need(ArrivalRom.offset(address)==expected,'Existing mapping outside speed/tree closure must remain unchanged')
