"""Read-only exact image/raw source diagnostics across original and candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.source_contract import snapshot,compare


def main():
    ap=argparse.ArgumentParser()
    for name in ('source','candidate','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest()for p in (a.source,a.candidate)}
    samples=[];paths=[]
    for path in (a.source,a.candidate):
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False);samples.append(snapshot())
        paths.append({i.name:dict(filepath=i.filepath,filepath_raw=i.filepath_raw,source=i.source,packed=bool(i.packed_file),
            resolved_filepath=bpy.path.abspath(i.filepath),resolved_raw=bpy.path.abspath(i.filepath_raw))for i in bpy.data.images})
    def difference(x,y,prefix=''):
        if isinstance(x,dict)and isinstance(y,dict):return [row for k in sorted(set(x)|set(y))for row in difference(x.get(k),y.get(k),prefix+'/'+k)]
        return []if x==y else[dict(field=prefix,original=x,candidate=y)]
    images={}
    for name,before in samples[0]['images'].items():
        after=samples[1]['images'].get(name)
        images[name]=dict(differences=difference(before,after),original_paths=paths[0][name],candidate_paths=paths[1].get(name),
            packed_sha256_exact=after is not None and before['packed_sha256']==after['packed_sha256'],
            actual_pixel_sha256_exact=after is not None and before['actual_pixel_sha256']==after['actual_pixel_sha256'])
    result=dict(hashes=hashes,source_differences=compare(*samples),images=images)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    for path in (a.source,a.candidate):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[str(path.resolve())]:raise ValueError('Read-only audit changed source')
    print(json.dumps(dict(images=len(images),changed_images=sum(bool(i['differences'])for i in images.values()),source_saved=False,output=str(a.output))))


if __name__=='__main__':main()
