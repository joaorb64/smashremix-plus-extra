"""Owned56 extraction with explicit fresh reference and packed image transport.

The executed pose/model recipe is the frozen matched extractor. Only reference
selection and temporary file transport change; no scene is saved.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
site=ROOT/'.venv/Lib/site-packages'
if str(site)not in sys.path:sys.path.append(str(site))
from scripts.bomberman.jet_corner_normals_v1 import capture,restore

EXTRACTOR='scripts/bomberman/extract_captured_source56_v1.py'
EXTRACTOR_SHA='0113290928b3d6d5665c17da7b528b728bf7166b21b3660c8c14f2e4af19a5d9'


def isolate_owned_images(work):
    """Transport exact packed FILE bytes; unused fake donor images need no path."""
    owners=bpy.data.user_map(); rows=[]
    isolated=work/'images/saved-scene';isolated.mkdir(parents=True,exist_ok=True)
    for index,image in enumerate(bpy.data.images):
        if image.source!='FILE':continue
        users=list(owners.get(image,()))
        packed=image.packed_file
        destination=isolated/f'{index:03d}.png'
        row=dict(name=image.name,ID_owners=[x.name for x in users],fake_user=bool(image.use_fake_user),
            original_metadata_path=image.filepath,external_original_path_probed=False)
        if packed is None:
            if users or not image.use_fake_user or image.users!=1:
                raise ValueError('Material/ID-used FILE image lacks actual packed content: '+image.name)
            row['role']='unused fake donor metadata; no external data read'
        else:
            if len(image.packed_files)!=1 or not packed.data:
                raise ValueError('Exactly one nonempty packed FILE image required: '+image.name)
            raw=bytes(packed.data)
            with destination.open('xb')as stream:stream.write(raw)
            row.update(role='exact packed FILE transport',packed_bytes=len(raw),
                packed_sha256=hashlib.sha256(raw).hexdigest())
        image.filepath_raw=str(destination.absolute());image.file_format='PNG';rows.append(row)
    (work/'owned-image-readset.json').write_text(json.dumps(dict(
        schema='bomberman-owned56-packed-FILE-readset-v1',rows=rows,
        unused_donor_metadata_external_file_dependency=False))+'\n')


def module_namespace():
    path=ROOT/EXTRACTOR;raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=EXTRACTOR_SHA:raise ValueError('Frozen extractor differs')
    tree=ast.parse(raw);tree.body=[n for n in tree.body if not(isinstance(n,ast.If)and
        isinstance(n.test,ast.Compare)and isinstance(n.test.left,ast.Name)and n.test.left.id=='__name__')]
    counts=dict(reference=0,images=0,metadata=0)
    class ExplicitReference(ast.NodeTransformer):
        def visit_BinOp(self,node):
            if ast.dump(node)==ast.dump(ast.parse("ROOT/'artifacts/bomberman/authoring-reference'",mode='eval').body):
                counts['reference']+=1
                return ast.copy_location(ast.parse('a.reference',mode='eval').body,node)
            return self.generic_visit(node)
        def visit_FunctionDef(self,node):
            if node.name!='main':return node
            node=self.generic_visit(node);body=[]
            for item in node.body:
                if isinstance(item,ast.For)and ast.unparse(item.iter)=='enumerate(bpy.data.images)':
                    counts['images']+=1;body.extend(ast.parse('isolate_owned_images(a.work)').body);continue
                if isinstance(item,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='a'for t in item.targets):
                    body.extend(ast.parse("ap.add_argument('--reference',type=Path,required=True)").body)
                if isinstance(item,ast.Assign)and any(isinstance(t,ast.Attribute)and isinstance(t.value,ast.Name)and t.value.id=='sys'and t.attr=='argv'for t in item.targets):
                    counts['metadata']+=1
                    body.extend(ast.parse("bpy.context.scene['n64_export_dir']=str(a.reference.absolute())\nif 'fighter_export_dir' in bpy.context.scene:\n bpy.context.scene['fighter_export_dir']=str(a.reference.absolute())").body)
                body.append(item)
            node.body=body;return node
    tree=ExplicitReference().visit(tree);ast.fix_missing_locations(tree)
    if counts!=dict(reference=2,images=1,metadata=1):raise ValueError('Exact owned reference/image transport sites differ: '+repr(counts))
    namespace=dict(__name__='_bomberman_owned56_extractor',__file__=str(path),
        isolate_owned_images=isolate_owned_images)
    exec(compile(tree,str(path),'exec'),namespace)
    return namespace,counts


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    for n in ('source-package','work','blend','reference'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--sprites',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    source_raw=a.blend.read_bytes();source_sha=hashlib.sha256(source_raw).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.absolute()),load_ui=False)
    records=capture()
    a.work.mkdir(parents=True,exist_ok=True)
    (a.work/'Jet-saved-corner-normals.json').write_text(json.dumps(dict(source_scene_sha256=source_sha,objects=records))+'\n')
    namespace,counts=module_namespace();namespace['main']()
    restore(a.work,records,source_sha)
    if a.blend.read_bytes()!=source_raw:raise ValueError('Owned source scene changed')
    (a.work/'owned-reference-transport.json').write_text(json.dumps(dict(
        schema='bomberman-owned56-explicit-reference-transport-v1',
        reference=str(a.reference.absolute()),original_extractor_sha256=EXTRACTOR_SHA,
        exact_adapted_sites=counts,scene_saved=False))+'\n')


if __name__=='__main__':main()
