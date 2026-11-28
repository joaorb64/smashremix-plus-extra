"""Read-only actual-head UI preparation; no image or replacement mesh generation.

Crop from the qualified fitted head/face/mask, not model.normal_head_bounds
(which isNone) or the historical41 prepared-but-not-all-selected tile list.
"""

MODEL_SHA256 = '1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303'
PROFILE_SHA256 = '7694217a865aec564706d706de8b01bd9b87c3ef52c59ae7ee03d803b23a8eb5'
PLACEHOLDER_PORTRAIT_SHA256 = 'abd2480f75568264dda76766916075d38f3917d0d349034fde61522a9bfcc56a'
PLACEHOLDER_STOCK_SHA256 = '420fa92e04d5eb160f3faf716855e57c607832fc512469d131915826d3f99f31'
HEAD_INDEX, HEAD_ENGINE = 8, 12
NECK_INDEX, NECK_ENGINE = 7, 11
ORIGINAL_HEAD_PARTS = {'Face': 27, 'Mask': 61}
SOURCE_FORWARD = (0., -1., 0.)
SOURCE_UP = (0., 0., 1.)
PORTRAIT_SIZE = (32, 32)
STOCK_SIZE = (8, 10)
SELECTED_NATIVE_TILES = 32
SELECTED_SOURCE_OBJECT = 'SubZero_actual_MK4_fitted'
ORIGINAL_FACE_ATTRIBUTE = 'mk4_source_face'


def geometry_contract(profile, manifest):
    """Only measured static ownership; caller must separately prove qualification."""
    head, neck = profile['joints'][HEAD_INDEX], profile['joints'][NECK_INDEX]
    if (head['index'], head['name'], head['engine_id'], head['parent']) != (HEAD_INDEX, 'head', HEAD_ENGINE, NECK_INDEX):
        raise ValueError('Actual fitted head route differs')
    if (neck['index'], neck['name'], neck['engine_id']) != (NECK_INDEX, 'neck', NECK_ENGINE):
        raise ValueError('Actual fitted neck route differs')
    if len(manifest['model']['textures']) != SELECTED_NATIVE_TILES or manifest['model']['character_sha256'] != MODEL_SHA256:
        raise ValueError('Use the actual selected blue741 model/current32 diffuse payloads')
    return dict(head_vertex_owner='head', head_profile_index=HEAD_INDEX,
        head_engine_joint=HEAD_ENGINE, measured_original_part_faces=ORIGINAL_HEAD_PARTS,
        actual_selected_source_mesh=SELECTED_SOURCE_OBJECT,
        required_original_face_ID_attribute=ORIGINAL_FACE_ATTRIBUTE,
        unused_or_procedural_datablocks_must_not_be_rendered=True,
        head_bounds_must_come_from_actual_evaluated_weighted_vertices=True,
        generic_projectile_head_metadata_is_not_a_crop=True,
        original_packed_diffuse_pixels_unchanged=True,
        source_forward=SOURCE_FORWARD, source_up=SOURCE_UP,
        proposed_readonly_views=('front', 'modest-three-quarter'),
        no_imagegen_or_mobile_geometry_substitution=True,
        native_UI_sizes=dict(portrait=PORTRAIT_SIZE, stock=STOCK_SIZE),
        portrait_native_format='RGBA5551/binary alpha/clean transparent RGB',
        stock_native_format='shared CI4 shape; actual palette per six configured slots',
        six_authored_costume_colorways_claimed=False,
        source_or_image_generation_performed=False)
