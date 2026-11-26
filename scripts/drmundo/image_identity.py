"""Narrow proven SaveAs relocation exception; never an image-content exception."""
from pathlib import Path

RELOCATABLE_IMAGES={*(f'body_{x}_{y}.png'for x in range(4)for y in range(4)),
    *(f'weapon_{x}_{y}.png'for x in range(2)for y in range(2))}
PATH_FIELDS={'filepath','filepath_raw'}


def relocation(name,before,after):
    if name not in RELOCATABLE_IMAGES or before==after:return None
    original=before.get('properties',{});candidate=after.get('properties',{})
    changed={k for k in set(original)|set(candidate)if original.get(k)!=candidate.get(k)}
    if not changed or not changed<=PATH_FIELDS:return None
    if not before.get('packed_sha256')or not before.get('actual_pixel_sha256')or before.get('pixel_count',0)<=0:return None
    if any(not isinstance(v,str)or not v for row in (before,after)for v in row.get('resolved_filepaths',{}).values()):return None
    normalized=lambda row:{k:str(Path(v).resolve()).casefold()for k,v in row.get('resolved_filepaths',{}).items()}
    if set(before.get('resolved_filepaths',{}))!=PATH_FIELDS or normalized(before)!=normalized(after):return None
    expected=dict(before);expected['properties']=dict(original,**{k:candidate[k]for k in changed})
    if expected!=after:return None # includes exact pixels/packedPNG/colorspace/alpha/ALL other properties
    return dict(image=name,relocated_fields=sorted(changed),original_locators={k:original[k]for k in PATH_FIELDS},
        candidate_locators={k:candidate[k]for k in PATH_FIELDS},normalized_resolved_source_identities=normalized(before),
        external_source_exists={k:Path(v).is_file()for k,v in before['resolved_filepaths'].items()},
        packed_png_sha256=before['packed_sha256'],actual_pixel_sha256=before['actual_pixel_sha256'],pixel_count=before['pixel_count'],
        all_other_image_properties_exact=True)
