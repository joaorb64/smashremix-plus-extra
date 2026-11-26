"""Read selected actual mesh records without library-catalog legacy ID decoding.

Open the unmodified original via --disable-autoexec on Blender's command line.
Only a JSON derivative is written; unavailable image pixels are not recovered.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy

PARTS=('Cube','Cube.004','Cube.001','Circle.000','Circle.003')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath)
    identity=hashlib.sha256(source.read_bytes()).hexdigest();rows={}
    if identity!='abef9d7e1161dd29d47d43772b7ae00f0814b1716a3fdc42c07483e80d6fe8a4':
        raise ValueError('Original acquired carriage archive differs')
    for name in PARTS:
        obj=bpy.data.objects[name]
        if obj.type!='MESH' or obj.modifiers or obj.constraints or obj.data.shape_keys:
            raise ValueError('Selected source part needs explicit deformation handling: '+name)
        materials=[]
        for index,material in enumerate(obj.data.materials):
            try:label=material.name
            except UnicodeDecodeError as error:label=dict(legacy_encoding_error=str(error),audit_index=index)
            materials.append(label)
        rows[name]=dict(vertices=[list(v.co) for v in obj.data.vertices],
            faces=[list(p.vertices) for p in obj.data.polygons],material_indices=[p.material_index for p in obj.data.polygons],
            uv_layers={uv.name:[list(loop.uv) for loop in uv.data] for uv in obj.data.uv_layers},
            matrix_world=[list(row) for row in obj.matrix_world],materials=materials,
            source_mesh_name=obj.data.name,source_modifiers=[],source_constraints=[])
    report=dict(schema='cu-lotnik-selected-actual-mesh-v1',source=str(source.resolve()),source_sha256=identity,
        source_saved=False,missing_original_wood_images=True,recovered_source_image_pixels=False,parts=rows)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=identity:raise ValueError('Read-only extraction changed source')
    print(json.dumps(dict(output=str(args.output),parts=list(rows),source_sha256=identity,source_saved=False)))


if __name__=='__main__':main()
