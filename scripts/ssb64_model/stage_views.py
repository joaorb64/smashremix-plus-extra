"""Camera views of a stage as the game shows it, for the .blend (build_blend.py) and the still
pictures (stage_render.py)."""
import math

import bpy
from mathutils import Vector

PREVIEW_CAMERA = 'Stage Select preview'


def preview_camera(scene, man):
    """The Stage Select screen's 3D preview, as mnMapsMakePreviewCamera / mnMapsSetPreviewCameraPosition
    frame it: a 30 degree, 4:3 camera on a 320x240 screen (viewport 10..310 x 10..230), of which the
    preview shows the window at (40, 127), 111 x 81.4. The game scales and moves the stage there (by
    the stage's zoom and position); the camera is moved the other way instead. An existing camera
    of this name is kept as it is (it may have been adjusted)."""
    cam = bpy.data.objects.get(PREVIEW_CAMERA)
    if cam is not None:
        return cam
    zoom, position = (man.get('stage_view') or {}).get('preview') or (0.5, None)
    position = Vector(position or (0.0, 0.0, 0.0))
    eye, at = Vector((-3000.0, 3000.0, 9000.0)), Vector((1600.0, 1600.0, 0.0))
    eye, at = (eye - position) / zoom, (at - position) / zoom
    eye, at = (Vector((v.x, -v.z, v.y)) for v in (eye, at))        # game -> Blender
    ty = math.tan(math.radians(15.0))
    tx = ty * 4 / 3
    left, right = (40 - 160) / 150 * tx, (40 + 111 - 160) / 150 * tx      # (of the view's axis, at distance 1)
    top, bottom = -(127 - 120) / 110 * ty, -(127 + 81.4 - 120) / 110 * ty
    height = top - bottom
    data = bpy.data.cameras.new(PREVIEW_CAMERA)
    data.sensor_fit = 'VERTICAL'
    data.angle_y = 2 * math.atan(height / 2)
    data.shift_x = (left + right) / 2 / height                    # (in units of the fitted side)
    data.shift_y = (top + bottom) / 2 / height
    # (the game's far plane, 16384 / zoom, cuts off the far scenery of some stages: keep it all)
    data.clip_start, data.clip_end = 128.0 / zoom, 400000.0
    cam = bpy.data.objects.new(PREVIEW_CAMERA, data)
    scene.collection.objects.link(cam)
    cam.location = eye
    cam.rotation_euler = (at - eye).normalized().to_track_quat('-Z', 'Y').to_euler()
    return cam
