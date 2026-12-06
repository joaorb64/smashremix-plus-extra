"""Explicit portrait-only layer over the immutable qualified171 menu subject."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib
import io
import json
from pathlib import Path
from PIL import Image
from scripts.scorpion.source_contract import sha,content_sha
from scripts.scorpion.motion_contract import record,json_record

SCHEMA='scorpion-mk4-matched-portrait-v14'
PROOF_FILE='portrait-source.json'
BASELINE_MANIFEST='a2b9e63f88f1fd2d2099eb627c220aadd28adb302ed323738ebfbf2815a5363c'
SOURCE_SHA='8cd46e0b3fd9eef3ef61196a151167d13919237a81ae983ac84b26b396cda855'
PNG_SHA='06f3c94af7f8834efd0fd99fac75a2b517c86b7abd0225dbe49a3f50274b4acc'
DECODED_PNG_SHA='ab384a6fe76113e0dc443f2cfa81d3dbb71990cd3f8d71e2a9bfa93749569c5c'
VIEW='three-quarter-tight'
OVERLAYS={'source-manifest.json'}
ADDITIONS={'portrait.png','portrait_flash.png',PROOF_FILE}
RECORD_SHA={
    'source':'98e9e336d52ca9f934880b56fafcb24ced2cebd84b51a0ee26375af166eeab42',
    'derived':'25b5b37097c9099fcd5f366e09def1119bfcb9ff427b38fea9e75e9f27c1b42d',
    'context':'4acf512e61c85ec9b48f7313c00dfaac0036b3f041a7cd390d9f37434b14f0de',
    'visual':'c149599c4081591691d202e6c979fbe520a07a805e02cf4fdf41149587361c21',
    'qualified_inputs':'168d99bf4de4c57a3c9cac6abd4b2091ee91cc92dd7723dea23496c2b7156206',
    'qualification':'fea361acc18736c15c9037fa0085b41fdb4503cefdecb24dfd2c69b0131de778'}


def logical(data,name):
    return data.replace(b'\r\n',b'\n')if Path(name).suffix.lower()in{'.asm','.json','.txt','.yaml','.yml','.md'}else data


def validate_png(data):
    """No automatic resize, palette conversion, nonbinary alpha or new pixels."""
    with Image.open(io.BytesIO(data))as image:
        if image.format!='PNG'or image.mode!='RGBA'or image.size!=(32,32):raise ValueError('Portrait must be exactly32x32 RGBA PNG')
        pixels=list(image.getdata())
    if any(a not in(0,255)or(a==0 and(r or g or b))for r,g,b,a in pixels)or sum(a==255 for r,g,b,a in pixels)!=570:raise ValueError('Accepted binary alpha/transparent RGB differs')
    if hashlib.sha256(data).hexdigest()!=PNG_SHA:raise ValueError('Portrait is not the accepted actual-source32 PNG')
    return pixels


def validate_proof(proof):
    if proof.get('schema')!='scorpion-source-portrait-v1'or proof.get('view')!=VIEW or proof.get('source_sha256')!=SOURCE_SHA or set(proof['records'])!=set(RECORD_SHA):raise ValueError('Incomplete portrait source proof')
    if any(proof['records'][n]['sha256']!=h for n,h in RECORD_SHA.items()):raise ValueError('Pinned accepted portrait evidence differs')
    records={n:json_record(proof,n)for n in RECORD_SHA}
    text=proof['prior_manifest_text']
    if hashlib.sha256(text.encode('utf-8')).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Portrait historical subject is not qualified171 menus')
    prior=json.loads(text);inputs=records['qualified_inputs'];q=records['qualification'];s=records['source'];d=records['derived'];c=records['context'];v=records['visual']
    names=set(prior['matched_outputs'])|set(prior['reference_files'])|{'source-manifest.json'}
    if prior['schema']!='scorpion-mk4-matched-menus-v13'or not prior.get('own_menu_presentation')or prior['blend_sha256']!=SOURCE_SHA or len(prior['animations'])!=56 or len(names)!=171 or set(inputs)!=names or inputs['source-manifest.json']!=BASELINE_MANIFEST:raise ValueError('Exact171/56 qualified predecessor inventory differs')
    if not q['pass_all']or(q['unique_checks'],q['data_checks'],q['native_checks'],q['source_actions'],q['owned_native_clips'],q['exact_resources'])!=(166,66,100,59,56,58)or not q['all171_RAW_exact']or q['RAW_exceptions']:raise ValueError('Actual menu166 qualification differs')
    if any(records[n]['source_sha256']!=SOURCE_SHA for n in('source','derived','context','visual'))or s['source_capture_rom_sha256']!=q['rom_sha256']or d['qualified_menu_rom_sha256']!=q['rom_sha256']or c['qualified_menu_rom_sha256']!=q['rom_sha256']:raise ValueError('Portrait was not derived from exact qualified source/capture')
    if not s['canonical171_unchanged']or not s['all59_source_actions_unchanged']or s['actual_source_head']!=[8,12]or s['source_idle_frame']!=0 or s['source_saved']or not s['original_hood_face_mask_textures_used']:raise ValueError('Source hood/rig/59Action preservation differs')
    if len(s['records'])!=1 or len(d['records'])!=1:raise ValueError('Use only the accepted tight three-quarter variant')
    sr=s['records'][0];dr=d['records'][0]
    if sr['view']!=VIEW or dr['view']!=VIEW or sr['minimum_head_margin_in_planned32_pixels']<1.8 or dr['portrait32_sha256']!=PNG_SHA or dr['decoded_native32_sha256']!=DECODED_PNG_SHA or dr['alpha_cutoff']!=128 or dr['opaque_native_pixels']!=570 or dr['native_pair_stride']!=0x860 or not dr['normal_flash_pixels_exact']:raise ValueError('Accepted crop/native5551/flash derivation differs')
    if not d['canonical171_unchanged']or d['source_rig_actions_or_face_changed']or d['shared_appender_changed']or not c['pass_all']or c['captured_scale_witness']['ordinary_scale']!=.8125 or c['captured_scale_witness']['optional12CB_scale']!=1. or c['current_unmodified_own_portrait_offset']!=0x1078 or len(c['records'])!=2 or{r['display_pixels']for r in c['records']}!={26,32}:raise ValueError('Actual native codec/CSS-scale context differs')
    if not v['pass_all']or v['selected_view']!=VIEW or not v['canonical171_unchanged']or v['source_saved']or v['live_UI_or_GPU_verified']:raise ValueError('Coordinator selected-crop review differs')
    return prior,records


def collect_study(package,study,capture):
    """First stage only. Routine exports use exclusively canonical embedded proof."""
    package=Path(package);study=Path(study);capture=Path(capture)
    if sha(package/'source-manifest.json')!=BASELINE_MANIFEST:raise ValueError('First portrait stage requires qualified171 menu source')
    paths=dict(source=study/'source-v2/source-portraits.json',derived=study/'derived-v2/derived-portraits.json',context=study/'context-v2/portrait-context.json',visual=study/'root-tight-portrait-visual-review-v2.json',qualified_inputs=capture/'source-inputs.json',qualification=capture/'menu-qualification.json')
    proof=dict(schema='scorpion-source-portrait-v1',view=VIEW,source_sha256=SOURCE_SHA,prior_manifest_text=(package/'source-manifest.json').read_bytes().decode('utf-8'),records={n:record(p)for n,p in paths.items()})
    prior,records=validate_proof(proof)
    if any(sha(package/n)!=h for n,h in records['qualified_inputs'].items()):raise ValueError('Actual qualified171 bytes changed before portrait stage')
    for name,h in records['visual']['evidence_sha256'].items():
        if sha(study/name)!=h:raise ValueError('Actual reviewed portrait artifact changed: '+name)
    dr=records['derived']['records'][0];path=Path(dr['portrait32']);validate_png(path.read_bytes())
    if sha(dr['decoded_native32'])!=DECODED_PNG_SHA:raise ValueError('Actual reviewed native5551 image changed')
    return proof,path


@historical_scope('portrait')
def baseline_subject(package,manifest=None):
    """Verify174 current files; expose only the pinned historical171 manifest."""
    package=Path(package);actual=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    if manifest is not None and manifest!=actual:raise ValueError('Supplied portrait subject differs from actual manifest')
    current=actual
    if actual.get('own_stock_hud_icons'):
        from scripts.scorpion.icon_contract import baseline_subject as icon_subject
        unused,current=icon_subject(package,actual)
    from scripts.scorpion.entrance_contract import historical_view
    entry=historical_view(package)
    proof=json.loads((package/PROOF_FILE).read_text(encoding='utf-8'));prior,records=validate_proof(proof)
    if current.get('own_source_portrait')is not True or current['schema']!=SCHEMA or not current.get('own_menu_presentation'):raise ValueError('Current portrait schema/required menu subject differs')
    expected=json.loads(proof['prior_manifest_text']);expected.update(schema=SCHEMA,own_source_portrait=True)
    if set(current)!=set(expected)or any(current[n]!=v for n,v in expected.items()if n!='matched_outputs'):raise ValueError('Portrait changed protected qualified input metadata/config/runtime')
    if set(current['matched_outputs'])!=set(prior['matched_outputs'])|ADDITIONS or any(current['matched_outputs'][n]!=r for n,r in prior['matched_outputs'].items()):raise ValueError('Portrait changed protected qualified input identities')
    for name,row in{**prior['matched_outputs'],**prior['reference_files']}.items():
        if entry is not None and name=='scorpion.blend':
            if row!=entry['scene_record']or records['qualified_inputs'][name]!=entry['scene_sha256']:raise ValueError('Portrait changed protected qualified input historical scene')
            continue
        raw=entry['raw'](name)if entry else(package/name).read_bytes();data=raw if row.get('raw_source_asset')else logical(raw,name)
        if hashlib.sha256(raw).hexdigest()!=records['qualified_inputs'][name]:raise ValueError('Portrait changed protected qualified input RAW bytes: '+name)
        if hashlib.sha256(data).hexdigest()!=row['sha256']or len(data)!=row['bytes']:raise ValueError('Portrait changed protected qualified input: '+name)
    for name in ADDITIONS:
        row=current['matched_outputs'][name];raw=(package/name).read_bytes();data=logical(raw,name)
        if hashlib.sha256(data).hexdigest()!=row['sha256']or len(data)!=row['bytes']:raise ValueError('Portrait managed identity differs: '+name)
    normal=(package/'portrait.png').read_bytes();flash=(package/'portrait_flash.png').read_bytes();validate_png(normal)
    if flash!=normal:raise ValueError('Portrait flash must retain accepted exact same-source pixels')
    return proof,prior
