"""In Blender: a stage export -> two pictures of the stage over a transparent background:

  stage_icon   the Stage Select screen's 3D preview as the game frames it (its camera, the stage's
               zoom and position there), zoomed out a little
  stage_front  the game camera (38 degrees, tilted by the stage's light angle), framing its floors

The front view reaches no further than the match camera can (the stage's camera bounds): it
follows fighters up to them and keeps some room around them.

    blender -b DIR/model.blend --python stage_render.py -- DIR [ICON.png FRONT.png WIDTH HEIGHT]
                                                  (default: DIR/previews/, 960 x 720)
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_device  # noqa: E402
import stage_views  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:]
folder = args[0]
if len(args) == 1:
    args += [os.path.join(folder, 'previews', f'{name}.png') for name in ('stage_icon', 'stage_front')] + [960, 720]
out_diorama, out_front, width, height = args[1], args[2], int(args[3]), int(args[4])
aspect = width / height
man = json.load(open(os.path.join(folder, 'manifest.json')))
scene = bpy.context.scene

points = [p for line in (man.get('stage_collision') or {}).get('lines', []) for p in line['points']]
if not points:
    raise SystemExit('no collision lines: nothing to frame')
view = man.get('stage_view') or {}
bounds = dict(zip(('top', 'bottom', 'right', 'left'), view.get('camera_bounds') or (6000, -3000, 6000, -6000)))
PREVIEW_ZOOM_OUT = 1.6                      # more of the stage than the Stage Select window shows
PAD = 700                                   # gmCameraUpdateInterests: around a fighter, fully zoomed out
view_l, view_r = bounds['left'] - PAD, bounds['right'] + PAD
view_b, view_t = bounds['bottom'] - PAD, bounds['top'] + PAD


def in_view(x, y):
    return min(max(x, view_l), view_r), min(max(y, view_b), view_t)


xs, ys = zip(*(in_view(*p) for p in points))
floor_l, floor_r, floor_b, floor_t = min(xs), max(xs), min(ys), max(ys)
span = max(floor_r - floor_l, 2000)

cam_old = bpy.data.objects.get('Game Camera') or scene.camera
tilt = 0.17453294
if cam_old is not None:                     # (its tilt: how far below horizontal it looks)
    look = cam_old.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    tilt = math.asin(max(-1.0, min(1.0, -look.z)))
for coll in bpy.data.collections:
    if coll.name.startswith(('Collision', 'Stage objects', 'Reference')):
        coll.hide_render = True
cam = bpy.data.objects.new('TSH', bpy.data.cameras.new('TSH'))
scene.collection.objects.link(cam)
cam.data.sensor_fit = 'VERTICAL'
cam.data.clip_start, cam.data.clip_end = 128.0, 400000.0
scene.camera = cam
r = scene.render
r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
r.pixel_aspect_x = r.pixel_aspect_y = 1.0
r.film_transparent = True
r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGBA'
render_device.setup(scene)


render_device.emulator_memory(scene)
render_device.lift_decals(scene)
# pieces the game doesn't show that nothing in the data marks as hidden: a 6th argument, "L1_j04,L1_j18"
for name in (args[5].split(',') if len(args) > 5 else ()):
    if name in bpy.data.objects:
        bpy.data.objects[name].hide_render = True
face_painted = render_device.paint_order(scene)
render_device.cull_faces()


def shoot(out, at, toward, dist, fovy):
    """toward: unit vector from the point looked at to the camera."""
    cam.data.angle_y = fovy
    cam.location = at + toward * dist
    cam.rotation_euler = (-toward).to_track_quat('-Z', 'Y').to_euler()
    face_painted(cam.location, -toward)
    bpy.context.view_layer.update()
    axes = cam.rotation_euler.to_matrix()
    render_device.texgen_for_camera(axes.col[0], axes.col[1])        # reflective (metal) surfaces
    r.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)


def fit(out, pts, yaw, pitch, fovy, air):
    """The nearest camera looking from (yaw, pitch) that sees every point. Picture height to spare
    goes above them: their bottom stays the picture's, so nothing lower shows up."""
    toward = Vector((-math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    rot = (-toward).to_track_quat('-Z', 'Y').to_matrix()
    right, up, forward = rot.col[0], rot.col[1], -toward
    ty = math.tan(fovy / 2) * air
    tx = ty * aspect
    ax = max(p.dot(right) - tx * p.dot(forward) for p in pts)          # (positions in camera axes)
    bx = min(p.dot(right) + tx * p.dot(forward) for p in pts)
    ay = max(p.dot(up) - ty * p.dot(forward) for p in pts)
    by = min(p.dot(up) + ty * p.dot(forward) for p in pts)
    depth = min((bx - ax) / (2 * tx), (by - ay) / (2 * ty))
    position = right * ((ax + bx) / 2) + up * (by - ty * depth) + forward * depth
    shoot(out, position - toward, toward, 1.0, fovy)


def preview(out):
    """The .blend's Stage Select camera (as adjusted there), zoomed out."""
    select = stage_views.preview_camera(scene, man)
    wide = select.data.copy()
    fov = math.tan(wide.angle_y / 2)
    wide.angle_y = 2 * math.atan(fov * PREVIEW_ZOOM_OUT)
    wide.shift_x /= PREVIEW_ZOOM_OUT                     # (shift is in pictures: the same spot stays)
    wide.shift_y /= PREVIEW_ZOOM_OUT
    mine = cam.data
    cam.data, cam.matrix_world = wide, select.matrix_world.copy()
    face_painted(cam.matrix_world.translation, -(cam.matrix_world.to_3x3().col[2]))
    bpy.context.view_layer.update()
    axes = cam.matrix_world.to_3x3()
    render_device.texgen_for_camera(axes.col[0], axes.col[1])
    r.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)
    cam.data = mine


preview(out_diorama)

# front: room for fighters above the highest floor and some of the stage's underside
left, bottom = in_view(floor_l - 0.14 * span, floor_b - 0.08 * span)
right, top = in_view(floor_r + 0.14 * span, floor_t + 0.18 * span)
pts = [Vector((x, 0.0, y)) for x in (left, right) for y in (bottom, top)]       # game (x, y) = Blender (x, z)
fit(out_front, pts, 0.0, tilt, math.radians(38.0), 1.0)
