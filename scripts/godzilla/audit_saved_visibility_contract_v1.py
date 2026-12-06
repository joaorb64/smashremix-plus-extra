"""Read-only code/saved-native-state counterexample; no MIPS/BASS/model writes."""
import argparse,ast,hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PAIR=ROOT/'artifacts/godzilla/coherent-breath-Float32-native-pair-v1/native-flags8-pair.json'
PAIR_SHA='d588884d3ff0b41642e7e7beccf7aa9762cac855fb851a0cf828c81df50c1320'
LOGICAL=ROOT/'scripts/godzilla/render_visibility_runtime.py'
DRAW=ROOT/'scripts/godzilla/probe_alias_refresh_draw_v2.py'
PRIMARY=ROOT/'artifacts/godzilla/cache-boundary-v1/primary-ftdisplaymain.c'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bits(w):return struct.unpack('>f',int(w).to_bytes(4,'big'))[0]
def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
    if out.exists()or not out.is_relative_to(ROOT/'artifacts/godzilla'):raise ValueError('Fresh own diagnostic output required')
    if sha(PAIR)!=PAIR_SHA:raise ValueError('Exact actual native pair required')
    d=json.loads(PAIR.read_bytes());text=LOGICAL.read_text();draw=DRAW.read_text();primary=PRIMARY.read_text()
    if not d['measurements_completed']or d['pass_bounded_native_pair']or d['actual_alias_refresh_or_draw']or len(d['cases'])!=2:raise ValueError('Preserve exact negative geometry-only scope')
    if 'for i, parent in enumerate(parents):'not in text or "f'  lw t1,0x{0x8E8 + (i + 4) * 4:X}(t0)'"not in text or "'  beqz t1,_native'"not in text:raise ValueError('Old full32 mandatory-node guard changed')
    if 'c.traps[0x800F293C] = outer_display'not in draw or 's.run(0x800F1E60, a0=s.read(O + 0x74)'not in draw:raise ValueError('Old default-draw fixture boundary changed')
    if '// 0x800F24A0'not in primary or '// 0x800F293C'not in primary or 'scSubsysFighterDrawLightColorGetAlpha'not in primary:raise ValueError('Exact primary DrawAll/outer-lighting split required')
    cases=[]
    for case in d['cases']:
        g=case['state_before_points']['graph'];nodes=g['nodes'];present=set(map(int,nodes));missing=[game for game in range(4,36)if game not in present]
        if missing!=[9,31]or g['motion_flags']!=8 or g['original_hidden_helper_game9_present']or g['original_hidden_helper_game31_present']:raise ValueError('Actual flags8 helper absence changed')
        differences=[]
        for source,alias in ((5,32),(6,33),(7,34),(8,35)):
            original,copied=nodes[str(source)]['local_TRS_words'],nodes[str(alias)]['local_TRS_words']
            rows=[dict(channel_index=i,original_word=f'{int(x):08X}',alias_word=f'{int(copied[i]):08X}',original_value=bits(x),alias_value=bits(copied[i]))for i,x in enumerate(original)if x!=copied[i]]
            differences.append(dict(source_game=source,alias_game=alias,local_word_differences=rows,alias_true_NULL_no_AObjs=nodes[str(alias)]['script_cursor']==0 and not nodes[str(alias)]['AObjs']))
        if [x['alias_game']for x in differences if x['local_word_differences']]!=[33,34,35]:raise ValueError('Actual unrefreshed neutral alias evidence changed')
        cases.append(dict(detail=case['detail'],actual_flags=8,actual_present_games=sorted(present),mandatory_guard_missing_games=missing,first_failing_body_index=5,first_failing_game=9,first_failing_FP_field='0x90C',second_missing_FP_field='0x964',branch_target='_native',guard_fallback_is_code_and_actual_data_inference_not_fresh_CPU_call=True,actual_alias_word_differences=differences,geometry_TOTAL_negative_retained=case['actual_TOTAL_external_Size2_5_world'],actual_scalar_error=case['actual_scalar_maximum']))
    result=dict(schema='godzilla-saved-flags8-visibility-contract-counterexample-v1',completed=True,actual_native_pair_sha256=PAIR_SHA,old_runtime_sha256=sha(LOGICAL),default_draw_observer_sha256=sha(DRAW),primary_display_sha256=sha(PRIMARY),cases=cases,
        diagnosis='Old logical visibility full32 guard cannot accept actual flags8 graphs: game9 and31 are legitimately absent. Fallback precedes alias TRS/preload selection.',
        old_refresh_wrapper_optional_helpers_are_separate=True,default_draw_observer_skips_native_DrawAll_and_outer=True,logical_V2_executes_native_DrawAll_but_skips_outer=True,
        ninja_EnvColor_BSS_failure_not_observed_in_this_geometry_pair=True,ninja_fix_does_not_resolve_existing_native_geometry_negative=True,
        native_outer_camera_lighting_and_GPU_still_unobserved=True,new_native_BASS_or_geometry_calls=0,source_Main_model_packets_or_shared_code_written=False,
        next_bounded_probe='Real allocated flags8 graph plus old visibility guard to first native-display boundary; no forced missing helpers, masks, visible flags, light colors, matrix/point results. Full render separately requires genuine outer init/camera/light context.',
        native_visibility_or_geometry_or_functional_positive=None)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(completed=True,cases=2,first_missing_game=9,other_missing_game=31,new_native_calls=0,output=str(out))))
if __name__=='__main__':main()
