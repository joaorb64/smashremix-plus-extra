"""Two measured source-to-track choices, preserving the first Run8 policy."""
import hashlib
import numpy as np
from scripts.achilles import ground_word_policy_v1 as OLD
from scripts.achilles.ground_word_policy_v1 import STUDY,SOURCE,AUTHOR,RUN
from scripts.achilles import ground_reach_data_v4 as D
from scripts.blitz_humanoid.animation import decode_tracks

WITNESS_DIR=D.ROOT/'artifacts/achilles/ground-word-run25-diagnosis-v1/witness-v1'
WITNESS='dc49bdc50df843fa31b73f62bef23b3d06bb416908f5cce617fad71d7e6d7003'
REVIEW='c60522e024c93fcd73256736d858a86a03da3170786c50027e7ea6af5a015ba4'
CLOUDS='57e6b39adc8e64e346f4ddf3aecaee31e405d2b0a2c522e2b0f80890dc33b1e9'
SCREEN=D.ROOT/'artifacts/achilles/ground-word-run25-codec-preparation-v2/measured-cloud-screen.json'
SCREEN_SHA='c345d0516b51adf027a9c24bdd7496c46eb18a9cc97ba9f9036da0bcf135ffd9'
CURRENT=D.ROOT/'artifacts/achilles/ground-word-codec-v1/derived-export-api-v2'
CURRENT_EXPORT='695649ec8d2fbe484bc6213cc4adc88c4fb6aa46b1b3de18e2395286547c0be2'
CURRENT_RUN='52c275fb13026def45b8236e93db74a7f1ba4aad91e52bf591ca5e2f90f2cf34'
CHANGES=((8,1,2,1,0),(25,1,2,0,-1))


def guard():
    author=OLD.guard()
    D.need(D.sha(WITNESS_DIR/'run-codec-witness.json')==WITNESS and
           D.sha(WITNESS_DIR/'root-Run25-witness-review-v1.json')==REVIEW and
           D.sha(WITNESS_DIR/'whole-clouds.npz')==CLOUDS and D.sha(SCREEN)==SCREEN_SHA and
           D.sha(CURRENT/'derived-export.json')==CURRENT_EXPORT and
           D.sha(CURRENT/'animations/GROUND_RUN.bin')==CURRENT_RUN,'Actual Run25 cause/current derived packet/root/screen changed')
    witness=D.read(WITNESS_DIR/'run-codec-witness.json');review=D.read(WITNESS_DIR/'root-Run25-witness-review-v1.json')
    D.need(witness['diagnostic_completed']and witness['actual_source33_integer26x9_words_exact']and
           witness['current_word8_policy_source_reexport_RAW_exact']and
           witness['actual_current_derived_packet_sha256']==CURRENT_RUN and
           review['actual_witness_sha256']==WITNESS and review['accepted_for_scoped_second_neighbor_code_diagnosis_only']and
           not review['full1319_visual_native_File_GPU_or_gameplay_accepted'],
           'Actual second-code witness authorizes only a new finite source-code experiment')
    screen=D.read(SCREEN);best=screen['all_one_word_plus_minus1_candidates'][0]
    D.need(screen['screen_only']and len(screen['all_one_word_plus_minus1_candidates'])==24 and
           screen['actual_witness_sha256']==WITNESS and screen['actual_current_word8_Run_sha256']==CURRENT_RUN and
           (best['joint'],best['channel'],best['old_word'],best['new_word'])==(1,2,0,-1)and
           best['maximum_known_TOTAL']<2.,'Actual four-cloud finite screen, not assumed symmetry, required')
    return author


def export_run(profile,rig,action):
    """Regenerate from all original source floats; no saved-BIN patch."""
    from scripts.blitz_humanoid import export_animation as E
    author=guard()
    D.need(action.name==author['actions']['GROUND_RUN']['action']and
           profile['joints'][1]['name']=='pelvis'and profile['joints'][1]['engine_id']==5 and
           1 not in profile['authoring']['immutable_joints'],'Actual visual pelvis1/game5 only')
    current,unused,old_policy=OLD.export_run(profile,rig,action)
    D.need(hashlib.sha256(current).hexdigest()==CURRENT_RUN,
           'Original first-word source policy must still reproduce entire actual derived Run')
    with np.load(WITNESS_DIR/'whole-clouds.npz',allow_pickle=False)as z:
        source=np.array(z['source_integer_values33']);words=np.array(z['source_packed_integer_words33'])
    D.need(source.shape==words.shape==(33,26,9)and np.ptp(words[:,1,2])>0,
           'Actual original858 complete source samples and active rotation required')
    original=E.pack_pose;seen=[];changes=[]
    def choose(values):
        tick,joint=divmod(len(seen),26);D.need(tick<33,'Unexpected actual source sample count')
        packed=original(values)
        D.need(np.array_equal(np.asarray(values),source[tick,joint])and tuple(packed)==tuple(words[tick,joint]),
               'Any actual source float/unwrap/default/immutable sample differs from original measured producer')
        new=list(packed)
        for t,j,c,old_word,new_word in CHANGES:
            if(tick,joint)==(t,j):
                D.need(new[c]==old_word,'Measured source-code predecessor differs')
                new[c]=new_word;changes.append(dict(tick=t,joint=j,channel=c,source_scalar=float(values[c]),
                                                  old_word=old_word,new_word=new_word))
        seen.append(tuple(new));return tuple(new)
    try:
        E.pack_pose=choose;binary,report=E.export_action(profile,rig,action,loop=True)
    finally:E.pack_pose=original
    D.need(len(seen)==858 and len(changes)==2 and len(binary)<=262140 and
           (report['duration_ticks'],report['loop'],report['source_fps'])==(32,True,60),
           'Exact two source words/858 samples/ordinary32 LOOP/File cap required')
    original_tracks=decode_tracks((STUDY/'animations/GROUND_RUN.bin').read_bytes(),26)
    current_tracks=decode_tracks(current,26);after=decode_tracks(binary,26)
    D.need(int.from_bytes(binary[:4],'big')==0x0001001A and len(after)==26 and
           all(t.duration==32 and t.loop and t.initial==t.final for t in after.values()),
           'Actual complete26 linked header and exact32 LOOP/endpoints changed')
    for tick in range(33):
        for joint in range(26):
            expected=list(original_tracks[joint].sample(tick))
            for t,j,c,old_word,new_word in CHANGES:
                if(tick,joint)==(t,j):expected[c]=new_word
            D.need(tuple(expected)==after[joint].sample(tick),'Any undeclared original integer source channel changed')
    for q in range(129):
        tick=q/4
        for joint in range(26):
            expected=list(current_tracks[joint].sample(tick))
            if joint==1:expected[2]-=max(0.,1-abs(tick-25.))
            D.need(tuple(expected)==after[joint].sample(tick),
                   'Any quarter changed beyond the declared Run25 selected-channel linear hat')
    return binary,report,dict(recipe='Actual original source exporter; retain Run8 RZ1->0 and add measured Run25 RZ0->-1',
        source55_sha256=SOURCE,author_sha256=AUTHOR,original_Run_packet_sha256=RUN,current_word8_Run_sha256=CURRENT_RUN,
        actual_first_policy=old_policy,actual_Run25_witness_sha256=WITNESS,actual_Run25_root_review_sha256=REVIEW,
        actual_measured24_candidate_screen_sha256=SCREEN_SHA,exact_changes=changes,
        all_original858x9_source_floats_unchanged=True,other7720_integer_scalars_exact=True,
        current_word8_interval_and_every_other_quarter_channel_exact=True,
        selected_Run25_channel_quarters24_to26_change_only_by_exact_linear_hat=True,
        original_exporter_local_quantization_guards_not_changed=True,
        native_flags=1,ordinary_body25_plus_unused_compat26=True,
        source_bodydrive_root_physics_scale_T_S_compat_and_loop_endpoints_unchanged=True,
        actual_adjacent_interval_full1319_visual_or_native_accepted=False)
