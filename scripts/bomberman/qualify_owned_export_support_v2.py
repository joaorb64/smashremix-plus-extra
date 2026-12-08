"""Qualify the exact routine support projection; no preview/cache prerequisites.

Generation remains V1's unchanged output-local native recipe. Historical
comparison is explicit preparation only and never a routine export dependency.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import prepare_owned_export_support_v1 as GEN

V1_SHA='151193b0bedcf1d40ab79191882c01e1dfb4d4aa86c4f57e1b1b78efa1f26335'
V1_RECEIPT_SHA='47b5a87e7fa791403237a4e7dc8ef5338ee6243e9f1e406073fe6a9d681df92f'
ROM_SHA='cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846'
OMITTED={'native-fit/Bomberman': ['resolved-character.bin'], 'authoring-reference': ['model.blend', 'reference/items/BOX/manifest.json', 'reference/items/BOX/model.bin', 'reference/items/BOX/model.gltf', 'reference/items/BOX/textures/mat_000.png', 'reference/items/BOX/textures/mat_001.png', 'reference/items/HAMMER/manifest.json', 'reference/items/HAMMER/model.bin', 'reference/items/HAMMER/model.gltf', 'reference/items/HAMMER/textures/mat_000.png', 'reference/items/LGUN/manifest.json', 'reference/items/LGUN/model.bin', 'reference/items/LGUN/model.gltf', 'reference/items/LGUN/textures/mat_000.png', 'reference/items/LGUN/textures/mat_001.png', 'reference/items/LGUN/textures/mat_002.png', 'reference/items/SWORD/manifest.json', 'reference/items/SWORD/model.bin', 'reference/items/SWORD/model.gltf', 'reference/items/SWORD/textures/mat_001.png', 'reference/items/TARU/manifest.json', 'reference/items/TARU/model.bin', 'reference/items/TARU/model.gltf', 'reference/items/TARU/textures/mat_000.png', 'reference/items/TARU/textures/mat_001.png', 'reference/opponent/fighter/character.bin', 'reference/opponent/fighter/main.bin', 'reference/opponent/manifest.json', 'reference/opponent/model.bin', 'reference/opponent/model.gltf', 'reference/opponent/textures/mat_000.png', 'reference/opponent/textures/mat_000_pal1.png', 'reference/opponent/textures/mat_000_pal2.png', 'reference/opponent/textures/mat_000_pal3.png', 'reference/opponent/textures/mat_000_pal4.png', 'reference/opponent/textures/mat_003.png', 'reference/opponent/textures/mat_003_img1.png', 'reference/opponent/textures/mat_003_img2.png', 'reference/opponent/textures/mat_003_img3.png', 'reference/opponent/textures/mat_004.png', 'reference/opponent/textures/mat_004_pal1.png', 'reference/opponent/textures/mat_004_pal2.png', 'reference/opponent/textures/mat_004_pal3.png', 'reference/opponent/textures/mat_004_pal4.png', 'reference/reference.json', 'reference/shield.png'], 'native-mario': ['reference/items/BOX/manifest.json', 'reference/items/BOX/model.bin', 'reference/items/BOX/model.gltf', 'reference/items/BOX/textures/mat_000.png', 'reference/items/BOX/textures/mat_001.png', 'reference/items/HAMMER/manifest.json', 'reference/items/HAMMER/model.bin', 'reference/items/HAMMER/model.gltf', 'reference/items/HAMMER/textures/mat_000.png', 'reference/items/LGUN/manifest.json', 'reference/items/LGUN/model.bin', 'reference/items/LGUN/model.gltf', 'reference/items/LGUN/textures/mat_000.png', 'reference/items/LGUN/textures/mat_001.png', 'reference/items/LGUN/textures/mat_002.png', 'reference/items/SWORD/manifest.json', 'reference/items/SWORD/model.bin', 'reference/items/SWORD/model.gltf', 'reference/items/SWORD/textures/mat_001.png', 'reference/items/TARU/manifest.json', 'reference/items/TARU/model.bin', 'reference/items/TARU/model.gltf', 'reference/items/TARU/textures/mat_000.png', 'reference/items/TARU/textures/mat_001.png', 'reference/opponent/fighter/character.bin', 'reference/opponent/fighter/main.bin', 'reference/opponent/manifest.json', 'reference/opponent/model.bin', 'reference/opponent/model.gltf', 'reference/opponent/textures/mat_000.png', 'reference/opponent/textures/mat_000_pal1.png', 'reference/opponent/textures/mat_000_pal2.png', 'reference/opponent/textures/mat_000_pal3.png', 'reference/opponent/textures/mat_000_pal4.png', 'reference/opponent/textures/mat_003.png', 'reference/opponent/textures/mat_003_img1.png', 'reference/opponent/textures/mat_003_img2.png', 'reference/opponent/textures/mat_003_img3.png', 'reference/opponent/textures/mat_004.png', 'reference/opponent/textures/mat_004_pal1.png', 'reference/opponent/textures/mat_004_pal2.png', 'reference/opponent/textures/mat_004_pal3.png', 'reference/opponent/textures/mat_004_pal4.png', 'reference/reference.json', 'reference/shield.png']}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def fingerprints(support):
    out={}
    for name in GEN.OLD:
        files=GEN.inventory(support/name)
        for n,raw in files.items():
            if n=='manifest.json':
                value=json.loads(raw);value['source']['folder']='<OUTPUT-LOCAL-NATIVE-SOURCE>'
                raw=(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
            out[name+'/'+n]=sha(raw)
    return out


def compare_projection(support):
    rows={}
    for name,relative in GEN.OLD.items():
        actual,old=GEN.inventory(support/name),GEN.inventory(ROOT/relative)
        omitted=set(OMITTED[name])
        GEN.SAFE.need(omitted<=set(old)and set(actual)==set(old)-omitted,
            'Actual routine support projection differs: '+name)
        transports=[]
        for n,raw in actual.items():
            if raw==old[n]:continue
            GEN.SAFE.need(n=='manifest.json','Routine support payload differs: '+name+'/'+n)
            a,b=json.loads(raw),json.loads(old[n]);before,after=b['source']['folder'],a['source']['folder']
            a['source']['folder']=before
            GEN.SAFE.need(a==b,'Support manifest differs beyond its explicit source.folder')
            transports.append(dict(path=n,field='source.folder',before=before,after=after))
        omitted_rows=[]
        for n in sorted(omitted):
            reason=('unused prepare.load_folder resolved-character cache' if n=='resolved-character.bin' else
                'unused interactive authoring scene; actual owned scene is explicit' if n=='model.blend' else
                'unused reference item/opponent/shield preview; GameSpace reads model.gltf only; compatibility reads manifest fighter_files only')
            omitted_rows.append(dict(path=n,sha256=sha(old[n]),reason=reason))
        rows[name]=dict(required_files=len(actual),all_required_payload_bytes_exact=True,
            explicit_path_transports=transports,omitted_historical_files=omitted_rows)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--qualify-existing',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();support=GEN.SAFE.chain(a.qualify_existing);out=GEN.SAFE.chain(a.output,True)
    GEN.SAFE.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman')and not out.is_relative_to(support),'Fresh disjoint qualification output required')
    GEN.SAFE.need(sha(Path(GEN.__file__).read_bytes())==V1_SHA,'Frozen V1 recipe changed')
    old_receipt=(support/'support.json').read_bytes();r=json.loads(old_receipt)
    GEN.SAFE.need(sha(old_receipt)==V1_RECEIPT_SHA and r['passed']is False
        and all(r['final_protection'].values())and r['original_ROM_sha256']==ROM_SHA,'Exact preserved negative V1 generation required')
    before={n:GEN.inventory(support/n)for n in GEN.OLD}
    for n,files in before.items():GEN.SAFE.need({p:sha(b)for p,b in files.items()}==r['support_RAW'][n],'Actual fresh support changed')
    rows=compare_projection(support);projected=fingerprints(support)
    GEN.SAFE.need(before=={n:GEN.inventory(support/n)for n in GEN.OLD},'Support mutated during qualification')
    report=dict(schema='bomberman-output-local-native-support-readset-qualification-v2',passed=True,
        support_root=str(support),original_V1_passed=False,original_generation_receipt_sha256=sha(old_receipt),
        original_ROM_sha256=ROM_SHA,projection=rows,normalized_required_support_SHA256=projected,
        routine_historical_artifact_dependency=False,source_or_support_mutated=False,
        helper_sha256=sha(Path(__file__).read_bytes()))
    out.mkdir(parents=True,exist_ok=False)
    with(out/'support-qualification.json').open('xb')as stream:stream.write(GEN.SAFE.encode(report))
    print(json.dumps(dict(passed=True,required_support_files=len(projected),output=str(out))))


if __name__=='__main__':main()
