"""One reproducible source-pack choice; never a generated-BIN patch."""
from pathlib import Path
import numpy as np
from scripts.achilles import ground_reach_data_v4 as D
from scripts.blitz_humanoid.animation import decode_tracks

STUDY=D.ROOT/'artifacts/achilles/ground-study-source-v4'
SOURCE='0a17f0d2252d659998df18ee0401f72518fa58f9838491ed1b503f9cc1d3f37d'
AUTHOR='8d9224b45b797652d53d1b12ed21417d262007335a5833c70061f2dd5ae1dfe1'
RUN='282055be489dd2380527bd6d23ed5b81cadbea4d9dfeaefdaf3ff21ed4f3e0f8'
WITNESS_DIR=D.ROOT/'artifacts/achilles/ground-reach-codec-diagnosis-v2/witness-v2'
WITNESS='61643a0f75bcaf8f748e6e4a612b7ae671585d215547e75c74726673010dd4fa'
REVIEW='9701f8f34c90acb4392a544e52225369562de44544e1ec7659ae18806fa36bcb'
CLOUDS='87715451667e4fb92209d457fff74d3b412bfdba3f9f9ac191b00504a98d58fd'
SCREEN=D.ROOT/'artifacts/achilles/ground-word-codec-preparation-v1/measured-cloud-screen.json'
SCREEN_SHA='6a07c98e270e827a881085f73a764d95e0df5abbfed05bbc69093292ece54e4e'
TICK,JOINT,CHANNEL,OLD_WORD,NEW_WORD=8,1,2,1,0


def guard():
    D.need(D.sha(STUDY/'achilles-ground-study.blend')==SOURCE and D.sha(STUDY/'authoring.json')==AUTHOR and
           D.sha(STUDY/'animations/GROUND_RUN.bin')==RUN,'Immutable actual source55/author/negative Run required')
    D.need(D.sha(WITNESS_DIR/'run-codec-witness.json')==WITNESS and
           D.sha(WITNESS_DIR/'root-codec-witness-review-v2.json')==REVIEW and
           D.sha(WITNESS_DIR/'whole-clouds.npz')==CLOUDS and D.sha(SCREEN)==SCREEN_SHA,'Actual whole-cloud/cause/root/screen pins differ')
    review=D.read(WITNESS_DIR/'root-codec-witness-review-v2.json')
    D.need(review['accepted_for_scoped_source_or_serializer_correction_preparation_only']and
           review['original_packet_entire_BIN_and_858x9_words_exact']and not review['source_packet_pose_native_GPU_or_full_strict_positive'],
           'Actual causal review is preparation authority only, never full strict acceptance')
    return D.require_study(STUDY,AUTHOR)


def export_run(profile,rig,action):
    """Original real exporter, with exactly one declared source-to-word choice."""
    from scripts.blitz_humanoid import export_animation as E
    D.need(action.name==D.ACTIONS['GROUND_RUN']and profile['joints'][JOINT]['name']=='pelvis'and
           profile['joints'][JOINT]['engine_id']==5 and JOINT not in profile['authoring']['immutable_joints'],
           'Only the actual authored visual pelvis/game5 Run take is eligible')
    guard()
    with np.load(WITNESS_DIR/'whole-clouds.npz',allow_pickle=False)as z:
        source=np.array(z['source_integer_values33']);words=np.array(z['source_packed_integer_words33'])
    D.need(source.shape==words.shape==(33,26,9)and int(words[TICK,JOINT,CHANNEL])==OLD_WORD and
           np.ptp(words[:,JOINT,CHANNEL])>0,'Only an already-active measured rotation channel is eligible')
    original=E.pack_pose;seen=[];changes=[]
    def choose(values):
        tick,joint=divmod(len(seen),26);D.need(tick<33,'Unexpected actual exporter sample count')
        packed=original(values)
        D.need(np.array_equal(np.asarray(values),source[tick,joint])and tuple(packed)==tuple(words[tick,joint]),
               'Actual source floats/unwrap/default/immutable packing differs from measured producer')
        new=list(packed)
        if(tick,joint)==(TICK,JOINT):
            D.need(new[CHANNEL]==OLD_WORD,'Measured old neighboring rotation word changed')
            new[CHANNEL]=NEW_WORD;changes.append(dict(tick=tick,joint=joint,channel=CHANNEL,
                source_scalar=float(values[CHANNEL]),old_word=OLD_WORD,new_word=NEW_WORD))
        seen.append(tuple(new));return tuple(new)
    try:
        E.pack_pose=choose
        binary,report=E.export_action(profile,rig,action,loop=True)
    finally:E.pack_pose=original
    D.need(len(seen)==858 and len(changes)==1 and len(binary)<=262140 and
           report['duration_ticks']==32 and report['loop']and report['source_fps']==60,
           'Complete actual source858 samples/one word/ordinary32 LOOP/File cap required')
    before=decode_tracks((STUDY/'animations/GROUND_RUN.bin').read_bytes(),26);after=decode_tracks(binary,26)
    D.need(int.from_bytes(binary[:4],'big')==0x0001001A and len(after)==26 and
           all(t.duration==32 and t.loop and t.initial==t.final for t in after.values()),
           'Ordinary complete26 linked header and exact32 LOOP seam changed')
    for tick in range(33):
        for joint in range(26):
            expected=list(before[joint].sample(tick))
            if(tick,joint)==(TICK,JOINT):expected[CHANNEL]=NEW_WORD
            D.need(tuple(expected)==after[joint].sample(tick),'Any undeclared integer channel changed')
    for q in range(129):
        tick=q/4
        for joint in range(26):
            expected=list(before[joint].sample(tick))
            if joint==JOINT:expected[CHANNEL]+=(NEW_WORD-OLD_WORD)*max(0.,1-abs(tick-TICK))
            D.need(tuple(expected)==after[joint].sample(tick),'Any unaccounted adjacent-quarter interpolation change')
    return binary,report,dict(recipe='Actual unchanged exporter with one source-to-track neighboring rotation code',
        source55_sha256=SOURCE,author_sha256=AUTHOR,original_Run_packet_sha256=RUN,
        actual_causal_witness_sha256=WITNESS,actual_root_review_sha256=REVIEW,actual_measured_cloud_screen_sha256=SCREEN_SHA,
        exact_changes=changes,source_all858x9_floats_unchanged=True,other7721_integer_scalars_exact=True,
        selected_channel_quarters7_to9_change_only_by_exact_linear_hat=True,
        all_other_quarters_channels_T_S_compat_root_endpoints_exact=True,
        original_exporter_local_quantization_guards_not_changed=True,source_or_bodydrive_or_root_physics_unchanged=True,
        native_flags=1,ordinary_body25_plus_unused_compat26=True,actual_full1319_or_native_acceptance=False)
