"""Read-only packed-image provenance before the owned hurt export."""
import argparse,hashlib,json,os,sys
from pathlib import Path
import bpy


def sha(b):return hashlib.sha256(b).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('blend','selected-source','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh read-only image receipt required')
    before=sha(a.blend.read_bytes());bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
    if bpy.data.libraries:raise ValueError('Standalone source preflight found linked Blender libraries')
    rows=[];users=bpy.data.user_map()
    for image in bpy.data.images:
        owners=sorted(type(owner).__name__+':'+owner.name for owner in users.get(image,()))
        row=dict(name=image.name,source=image.source,dimensions=list(image.size),ID_owners=owners,
          use_fake_user=bool(image.use_fake_user),declared_users=image.users)
        if image.source=='FILE':
            slots=list(image.packed_files)
            if not slots and image.packed_file is not None:slots=[image]
            packed=[]
            for slot in slots:
                data=getattr(slot,'packed_file',None)
                if data is None:raise ValueError('Unknown packed image slot '+image.name)
                raw=bytes(data.data)
                if not raw:raise ValueError('Empty packed source image '+image.name)
                packed.append(dict(bytes=len(raw),sha256=sha(raw)))
            # Retained donor-image datablocks have no ID consumers. The
            # frozen extractor may still copy an existing filepath, so record
            # that optional read below rather than treating it as scene art.
            if not packed and owners:raise ValueError('Referenced FILE image lacks saved packed content: '+image.name)
            original=Path(bpy.path.abspath(image.filepath))if image.filepath else None
            exists=original.is_file()if original else False
            row.update(packed=packed,unreferenced_unpacked_metadata=not packed and not owners,original_filepath=image.filepath,resolved_original=str(original)if original else None,
              inside_selected_source=original.resolve().is_relative_to(a.selected_source.resolve())if original else False,
              original_path_is_file=exists,optional_copy_input_sha256=sha(original.read_bytes())if exists else None)
        rows.append(row)
    if before!=sha(a.blend.read_bytes()):raise ValueError('Read-only inspection changed source scene')
    report=dict(schema='bomberman-owned-source-packed-image-preflight-v1',passed=True,source_scene_sha256=before,images=rows,
      all_referenced_FILE_images_packed=True,unreferenced_unpacked_FILE_images=sum(r.get('unreferenced_unpacked_metadata',False)for r in rows),linked_libraries=0,scene_or_image_saved_or_reloaded=False,
      external_path_probes_and_optional_copy_inputs_recorded=True,external_texture_availability_independence_qualified=False)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,images=len(rows),FILE_images=sum(r['source']=='FILE'for r in rows))),flush=True)


if __name__=='__main__':main()
