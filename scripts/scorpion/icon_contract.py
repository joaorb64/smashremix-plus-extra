"""Exact177-file stock/HUD layer over the qualified174 portrait subject."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib,io,json
from pathlib import Path
from PIL import Image
from scripts.scorpion.source_contract import sha
from scripts.scorpion.motion_contract import record,json_record
from scripts.scorpion.portrait_contract import logical,SOURCE_SHA

SCHEMA='scorpion-mk4-matched-stock-hud-v15'
PROOF_FILE='stock-hud-source.json'
BASELINE_MANIFEST='894e2e6340f38ca00117637f0ce6122da6fef707cedc411fd135b9133940296c'
ADDITIONS={'stock_icon_0.png','hud.png',PROOF_FILE}
PNG_SHA={'stock_icon_0.png':'f71191b687a9b21895c6c9642406c5877253ad2cbcd465b3df9b16233bc98c6e','hud.png':'aaabf7035908a94ca2ce0e6d93148f061446366a9ab623b11d1556734f5d4b02'}
RECORD_SHA={
    'study':'75746138d1d513369f26a0f0ab1b5bac954a550b828756e92a7f394fa66145e4',
    'visual':'e01ac7141c4b32779a69961ce504b2b370598476cd56a8f4e2685fe77266f449',
    'layout':'cc0c2a98a1a0753099501f576f67cd66d380388540d1cde1cfd23dfcce088d1c',
    'draw':'e3fbad7af95505463db619b4ff4b3a472e621d323573426eb17c1946ff2374b4',
    'qualified_inputs':'7d68dcab44ddabf5a4242e92367b959e50e1f0a02180c56830b46ac4c4262c9d',
    'qualification':'ec74348c602876e5f0633158edde0f60e6b6233d9b4f18e0fe4fc0f5734f40a6'}


def validate_image(name,raw):
    if name not in PNG_SHA:raise ValueError('Undeclared stock/HUD source image')
    with Image.open(io.BytesIO(raw))as image:
        expected=(8,10)if name=='stock_icon_0.png'else(30,20)
        if image.format!='PNG'or image.mode!='RGBA'or image.size!=expected:raise ValueError('Exact native file dimensions/RGBA PNG required: '+name)
        pixels=list(image.getdata())
    if name.startswith('stock'):
        colors={((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|1 for r,g,b,a in pixels if a>=128}
        if len(colors)!=15 or any(a not in(0,255)or(a==0 and(r or g or b))for r,g,b,a in pixels):raise ValueError('Stock must retain accepted15 opaque CI4 colors and binary clean alpha')
    if hashlib.sha256(raw).hexdigest()!=PNG_SHA[name]:raise ValueError('Image differs from the accepted actual-source stock/HUD art: '+name)
    return pixels


def validate_proof(proof):
    fields={'schema','source_sha256','prior_manifest_text','records'}
    if set(proof)not in(fields,fields|{'transaction_fixture_note'})or not isinstance(proof.get('transaction_fixture_note',''),str)or proof.get('schema')!='scorpion-stock-hud-source-v1'or proof.get('source_sha256')!=SOURCE_SHA or set(proof['records'])!=set(RECORD_SHA):raise ValueError('Incomplete stock/HUD source proof')
    if any(proof['records'][n]['sha256']!=h for n,h in RECORD_SHA.items()):raise ValueError('Pinned accepted stock/HUD evidence differs')
    r={n:json_record(proof,n)for n in RECORD_SHA};text=proof['prior_manifest_text']
    if hashlib.sha256(text.encode('utf-8')).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Stock/HUD historical subject is not qualified174 portraits')
    prior=json.loads(text);inputs=r['qualified_inputs'];q=r['qualification'];study=r['study'];visual=r['visual'];layout=r['layout'];draw=r['draw'];names=set(prior['matched_outputs'])|set(prior['reference_files'])|{'source-manifest.json'}
    if prior['schema']!='scorpion-mk4-matched-portrait-v14'or prior.get('own_source_portrait')is not True or prior['blend_sha256']!=SOURCE_SHA or len(prior['animations'])!=56 or len(names)!=174 or set(inputs)!=names or inputs['source-manifest.json']!=BASELINE_MANIFEST:raise ValueError('Exact174/56 qualified portrait predecessor differs')
    if not q['pass_all']or(q['unique_checks'],q['data_checks'],q['native_checks'],q['source_actions'],q['owned_native_clips'],q['exact_resources'])!=(175,72,103,59,56,58)or not q['all174_RAW_exact']or q['RAW_exceptions']:raise ValueError('Actual175 portrait qualification missing')
    if not study['pass_all']or study['source_render_sha256']!='71a39a5a74206c1c0e481e680afe2154dad4d4c42efe06387453a3b147a9db22'or study['source_head_mesh_or_face_changed']or study['stock_dimensions']!=[8,10]or study['hud_dimensions']!=[30,20]or study['stock_opaque_colors']!=15 or not study['native_stock_RGBA5551_decode_pixels_exact']or not study['six_stock_palettes_same_original_yellow']or study['distinct_body_costumes_claimed']or study['official_MK_dragon_logo_claimed']:raise ValueError('Accepted actual-source icon identity/codec differs')
    if not visual['accepted_for_next_matched_presentation_layer']or not visual['six_stock_palettes_use_same_original_yellow']or visual['distinct_costumes_claimed']or not visual['contexts_show_native_file_dimensions_only']or visual['live_UI_GPU_verified']:raise ValueError('Actual bounded icon art review missing')
    if not layout['pass_all']or not layout['independent_full_model_and_Main_derivation_exact']or(layout['FTSprites'],layout['palette_array_field'],layout['external_reqlist_insert_index'],layout['processed_model_bytes'],layout['processed_model_growth_bytes'])!=(928,932,52,198632,280)or layout['exact_processed_Main_changed_bytes']!=[380,381,929,932,933,934,935]or not layout['all_other_reqlist_entries_and_order_exact']or not layout['original_model_other_bytes_exact']:raise ValueError('Exact temporary Main/model/reqlist derivation differs')
    if not draw['pass_all']or draw['rom_sha256']!=q['rom_sha256']or(draw['stock_case_count'],draw['HUD_case_count'])!=(72,4)or not draw['old_positive_banks_preserved_without_rerun']or not draw['source_code_change_exactly_one_expected_hidden_X_expression']or not draw['temporary_resources_only']or draw['actual_resource_loader_or_compiler_executed']or draw['production_changed']or draw['actual_UI_pixels_or_GPU_verified']:raise ValueError('Bounded actual native draw/prototype proof differs')
    if{(x['port'],x['costume'],x['stock_count'])for x in draw['stock_rows']}!={(p,c,n)for p in range(4)for c in range(6)for n in(1,3,6)}or{row['port']for row in draw['HUD_rows']}!=set(range(4)):raise ValueError('Complete actual72+4 draw coverage missing')
    if any(row['native_SObj_scale']!=[1.,1.]or row['actual_SObj_dimensions']!=[30,20]for row in draw['HUD_rows'])or draw['DragonKingHUD_hide_positive_control']['actual_SObj_dimensions']!=[0,20]or not draw['NULL_sprites_negative_control']['actual_native_NULL_guard']:raise ValueError('Actual native scale/hide/NULL controls missing')
    return prior,r


def collect_study(package,study,capture):
    package=Path(package);study=Path(study);capture=Path(capture)
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('First icon stage requires the qualified174 portrait set')
    paths=dict(study=study/'v1/study.json',visual=study/'v1/root-visual-review-v1.json',layout=study/'layout-probe-v1/layout-proof.json',draw=study/'native-draw-controls-v2/draw-proof.json',qualified_inputs=capture/'source-inputs.json',qualification=capture/'portrait-qualification.json')
    proof=dict(schema='scorpion-stock-hud-source-v1',source_sha256=SOURCE_SHA,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()});unused,r=validate_proof(proof)
    if any(sha(package/n)!=h for n,h in r['qualified_inputs'].items()):raise ValueError('Actual qualified174 bytes changed before icon stage')
    for n,h in r['visual']['evidence_sha256'].items():
        if sha(study/'v1'/n)!=h:raise ValueError('Actual reviewed icon image/receipt changed: '+n)
    for n,h in r['layout']['outputs'].items():
        if sha(study/'layout-probe-v1'/n)!=h:raise ValueError('Measured temporary Main/model/reqlist changed: '+n)
    images={n:study/'v1'/n for n in PNG_SHA}
    for n,path in images.items():validate_image(n,path.read_bytes())
    return proof,images


@historical_scope('icon')
def baseline_subject(package,manifest=None):
    """Verify177 files; expose only the pinned historical174 portrait manifest."""
    package=Path(package);current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=current:raise ValueError('Supplied stock/HUD subject differs from actual manifest')
    entry=None
    if current.get('own_grounded_entry'):
        from scripts.scorpion.entrance_contract import baseline_subject as entry_subject
        entry,current=entry_subject(package,current)
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,r=validate_proof(proof);expected=json.loads(proof['prior_manifest_text']);expected.update(schema=SCHEMA,own_stock_hud_icons=True)
    if current.get('own_stock_hud_icons')is not True or current['schema']!=SCHEMA or set(current)!=set(expected)or any(current[n]!=v for n,v in expected.items()if n!='matched_outputs'):raise ValueError('Icons changed protected qualified input metadata/config/runtime')
    if set(current['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or any(current['matched_outputs'][n]!=row for n,row in prior['matched_outputs'].items()):raise ValueError('Icons changed protected qualified input identities')
    for n,row in{**prior['matched_outputs'],**prior['reference_files']}.items():
        if entry is not None and n=='scorpion.blend':
            # Exactly the qualified177 historical scene, after the outer
            # entry guard validated current6265 and all59 old source Actions.
            old=json.loads(entry['prior_manifest_text'])['matched_outputs'][n]
            if row!=old or r['qualified_inputs'][n]!=old['raw_stage_sha256']:raise ValueError('Icons changed protected qualified input historical scene')
            continue
        fields={'main.asm':'prior_main_text','animation_sources.json':'prior_bindings_text'}
        raw=entry[fields[n]].encode('utf-8')if entry is not None and n in fields else(package/n).read_bytes();data=raw if row.get('raw_source_asset')else logical(raw,n)
        if hashlib.sha256(raw).hexdigest()!=r['qualified_inputs'][n]or hashlib.sha256(data).hexdigest()!=row['sha256']or len(data)!=row['bytes']:raise ValueError('Icons changed protected qualified input RAW bytes: '+n)
    for n in ADDITIONS:
        row=current['matched_outputs'][n];data=logical((package/n).read_bytes(),n)
        if hashlib.sha256(data).hexdigest()!=row['sha256']or len(data)!=row['bytes']:raise ValueError('Stock/HUD managed identity differs: '+n)
    for n in PNG_SHA:validate_image(n,(package/n).read_bytes())
    if any((package/f'stock_icon_{i}.png').exists()for i in range(1,6)):raise ValueError('Undeclared stock costume variants would change accepted six-yellow native processing')
    return proof,prior
