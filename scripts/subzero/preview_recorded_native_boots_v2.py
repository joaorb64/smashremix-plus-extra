"""Draw only actual recorded native boot vertices, floor line1 and root.

No animation sampler, pose/prefix reconstruction, native replay or source edits.
The nominal60Hz movie is a diagnostic view of97 recorded scheduler states.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from PIL import Image, ImageDraw
import PIL
import model_files as MF
from scripts.subzero import ground_compact_public_contract_v1 as P

FULL = 'c899d9bb349304e54481e956495c90217ef3578276131816dae13622ceba8959'
PLAN = 'f1c6839741ebc69b9d2904397253d9c57a7a2cf49321873f1f2ecaa18ffd806e'
RUNWAY = '7f698447332cf56c52937e0965e76378c0cf98c8b256318c1c6325e8522f7c7f'
STATUSES = {10:'WAIT', 15:'DASH', 16:'RUN', 17:'BRAKE'}
COLORS = {'19':(81,205,238), '24':(248,192,84)}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rgb_hash(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def code_readset():
    result = {}
    for module in list(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if name:
            path = Path(name).resolve()
            if path.suffix == '.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                result[str(path)] = sha(path)
    result[str(Path(__file__).resolve())] = sha(Path(__file__))
    return result


def validate(args):
    if sha(args.native) != FULL or sha(args.plan) != PLAN or sha(args.runway) != RUNWAY:
        raise ValueError('Exact completed native subject, vertex plan and runway required')
    native, plan, runway = [P.C.read(p) for p in (args.native,args.plan,args.runway)]
    public = P.guard(args.package)
    parity = P.require_public_compile(args.capture,args.package)
    if (native['passed'] is not True or native['mode'] != 'full'
            or native['finally_all_readsets_unchanged'] is not True
            or native['public104_RAW'] != public['RAW'] or native['ROM_sha256'] != P.ROM_SHA
            or [c['facing'] for c in native['contexts']] != [1,-1]
            or native['runway_sha256'] != RUNWAY or runway['stage']['stage'] != 1):
        raise ValueError('Current public104 and complete two-facing native subject differ')
    protected = dict(native['protected_readset_RAW'])
    protected.update({str(p.resolve()):sha(p) for p in (args.native,args.plan,args.runway)})
    protected.update(code_readset())
    if not all(sha(Path(p)) == h for p,h in protected.items()):
        raise ValueError('An actual consumed native or renderer input changed')
    cap = args.capture.resolve()
    profile = P.C.read(cap/'inputs/profile.json')
    main, model = cap/'processed/main.bin', cap/'processed/character.bin'
    if (sha(main) != plan['processed_Main_sha256']
            or sha(model) != plan['processed_model_sha256']):
        raise ValueError('Actual processed model/Main differ from the vertex authority')
    for path in (main,model,cap/'inputs/profile.json'):
        protected[str(path)] = sha(path)
    fighter = MF.load(main,model,main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail = fighter.details['hi']
    geometry,_ = MF.decode_model(fighter,detail['joints'],detail['mobjs'],
        [(j.index,j.dl) for j in detail['joints']])
    if len(geometry.tris) != 741:
        raise ValueError('Actual selected model geometry changed')
    meshes = {}
    for joint in ('19','24'):
        expected = plan['boot_geometry'][joint]
        point_rows = native['model_foot_points'][joint]
        lookup = {(int(owner),tuple(xyz)):i for i,(owner,xyz) in enumerate(point_rows)}
        triangles = [[lookup[(c[0],tuple(c[1]))] for c in tri.corners]
            for tri in geometry.tris if tri.joint == int(joint)]
        if (len(lookup) != 11 or triangles != expected['triangle_indices']
                or len(triangles) != 18 or set(i for tri in triangles for i in tri) != set(range(11))):
            raise ValueError('All36 original boot triangles must map to exactly22 measured vertices')
        meshes[joint] = triangles
    coordinates = []
    for context in native['contexts']:
        frames = context['frames']
        if (context['passed'] is not True or len(frames) != 97
                or [f['iteration'] for f in frames] != list(range(97))
                or context['status_order'] != [10,15,16,17,10]
                or context['actual_RUN_wraps'] != 2 or context['Wait_suffix_updates'] != 8
                or context['native_destroy']['body_AObjs_returned_once'] != 225):
            raise ValueError('Exact complete native97-state trace and cleanup required')
        for frame in frames:
            if frame['status'] not in STATUSES or frame['floor_line'] != 1:
                raise ValueError('Recorded trace left its declared status/floor domain')
            world = []
            for joint in ('19','24'):
                points = frame['feet'][joint]
                identities = [[p['owner'],p['local_xyz']] for p in points]
                if identities != native['model_foot_points'][joint] or len(points) != 11:
                    raise ValueError('Native foot identities/order changed')
                for point in points:
                    xyz = point['world_xyz']
                    if (len(xyz) != 3 or not all(math.isfinite(v) for v in xyz)
                            or list(struct.unpack('>3f',struct.pack('>3f',*xyz))) != xyz):
                        raise ValueError('Recorded coordinates must remain exact finite binary32')
                    world.extend(xyz)
            coordinates.append(dict(facing=context['facing'],iteration=frame['iteration'],
                status=frame['status'],native_clock_word=frame['clock_word'],
                native_clock=frame['clock'],native_root_position=frame['position'],
                all22_world_xyz_BEfloat32_sha256=hashlib.sha256(struct.pack('>66f',*world)).hexdigest()))
    floors = [f['points'] for group in runway['stage']['collision_groups']
        for f in group['floors'] if f['line'] == 1]
    if len(floors) != 1:
        raise ValueError('Unique qualified native main-floor polyline required')
    protected.update(code_readset())
    return native,public,parity,protected,meshes,floors[0],coordinates


def board(images,path):
    tw,th = 192,125
    result = Image.new('RGB',(tw*10,th*10),(17,23,36))
    for i,image in enumerate(images):
        thumb = image.copy()
        thumb.thumbnail((tw,th),Image.Resampling.LANCZOS)
        result.paste(thumb,((i%10)*tw,(i//10)*th))
    result.save(path)


def draw_frame(frame,facing,meshes,floor,bounds):
    width,height = 800,480
    picture = Image.new('RGB',(width,height),(17,23,36))
    draw = ImageDraw.Draw(picture)
    draw.text((18,12),f'ACTUAL NATIVE BOOTS / facing{facing:+d} / scheduler iteration{frame["iteration"]}',fill=(235,241,248))
    draw.text((18,31),f'{STATUSES[frame["status"]]} clock={frame["clock"]:g}  ground speed={frame["ground_velocity"][0]:g}',fill=(235,241,248))
    plot = Image.new('RGB',(764,364),(23,31,47))
    ink = ImageDraw.Draw(plot)
    low_x,high_x,low_y,high_y = bounds
    scale = min((plot.width-32)/(high_x-low_x),(plot.height-32)/(high_y-low_y))
    cx,cy = (low_x+high_x)/2,(low_y+high_y)/2
    root_x,root_y = frame['position'][:2]
    def project(x,y):
        return ((x-cx)*scale+plot.width/2,plot.height/2-(y-cy)*scale)
    line = [project(p[0]-root_x,p[1]-root_y) for p in floor]
    ink.polygon([*line,(line[-1][0],plot.height+100),(line[0][0],plot.height+100)],fill=(39,47,56))
    ink.line(line,fill=(218,226,225),width=2)
    # Fixed world-X references expose ground travel under the following camera.
    # They are visual marks on the same verified polyline, not new collision data.
    for world_x in range(math.ceil(floor[0][0]/100)*100,floor[-1][0]+1,100):
        a,b = next((a,b) for a,b in zip(floor,floor[1:]) if a[0]<=world_x<=b[0])
        world_y = a[1]+(b[1]-a[1])*(world_x-a[0])/(b[0]-a[0])
        x0,y0 = project(world_x-root_x,world_y-root_y)
        x1,y1 = project(world_x-root_x,world_y-root_y-12)
        ink.line((x0,y0,x1,y1),fill=(168,183,192),width=2)
        if world_x%500==0:
            ink.text((x1+2,y1+2),str(world_x),fill=(168,183,192))
    # Mesh data are used directly. Only camera translation/projection follows root.
    faces = []
    for joint in ('19','24'):
        points = frame['feet'][joint]
        for tri in meshes[joint]:
            xyz = [points[i]['world_xyz'] for i in tri]
            faces.append((sum(v[2] for v in xyz)/3,joint,
                [project(v[0]-root_x,v[1]-root_y) for v in xyz]))
    for _,joint,triangle in sorted(faces,key=lambda x:x[0]):
        ink.polygon(triangle,fill=COLORS[joint],outline=(37,61,82))
    for joint in ('19','24'):
        for point in frame['feet'][joint]:
            x,y,z = point['world_xyz']
            px,py = project(x-root_x,y-root_y)
            if not 5 <= px < plot.width-5 or not 5 <= py < plot.height-5:
                raise ValueError('Fixed camera clipped a recorded boot vertex')
    rx,ry = project(0,0)
    ink.ellipse((rx-4,ry-4,rx+4,ry+4),outline=(245,246,249),width=2)
    ink.line((rx-10,ry,rx+10,ry),fill=(245,246,249))
    picture.paste(plot,(18,62))
    draw.text((18,435),'Cyan: source foot19 | Gold: foot24 | White: native root/floor line1',fill=(224,232,240))
    draw.text((18,454),'97 recorded states; nominal60Hz preview. No body reconstruction / GPU pixels / stance or slip verdict.',fill=(192,204,219))
    return picture


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('native','capture','package','plan','runway','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    args = ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Run through the existing sole lease; no nested launcher')
    output = P.fresh_output(args.output,[args.native,args.capture,args.package,args.plan,args.runway])
    native,public,parity,protected,meshes,floor,coordinates = validate(args)
    relative = [(p['world_xyz'][0]-f['position'][0],p['world_xyz'][1]-f['position'][1])
        for c in native['contexts'] for f in c['frames'] for points in f['feet'].values() for p in points]
    extent = max(abs(x) for x,y in relative)+45
    bounds = [-extent,extent,min(y for x,y in relative)-45,max(y for x,y in relative)+45]
    output.mkdir(parents=True)
    result = dict(schema='subzero-recorded-native-Man-boots-floor-preview-v2',passed=False,
        actual_native_report_sha256=FULL,vertex_plan_sha256=PLAN,runway_sha256=RUNWAY,
        source_public104_RAW=public['RAW'],public_compile=parity,protected_readset_RAW=protected,
        PIL_version=PIL.__version__,triangles_per_frame=36,recorded_vertices_per_frame=22,
        frames_per_context=97,world_coordinate_copy_max_ULP=0,world_coordinate_copy_exact=True,
        coordinate_identities=coordinates,camera_bounds_root_relative_XY=bounds,
        camera='World X/Y orthographic, fixed scale and bounds for both facings, translation follows actual root XY only.',
        world_fixed_floor_X_tick_interval=100,world_X_labels_every=500,
        body_pose_prefix_or_native_clock_reconstruction_used=False,
        RAW_vs_GIF_pixel_identity_claim=False,
        full_body_GPU_manual_appearance_or_contact_slip_aesthetic_accepted=False,outputs=[])
    error = None
    try:
        durations = [round((i+1)*100/60)*10-round(i*100/60)*10 for i in range(97)]
        for context in native['contexts']:
            facing = context['facing']
            folder = output/('facing-plus' if facing==1 else 'facing-minus')
            folder.mkdir()
            pictures,records = [],[]
            for frame in context['frames']:
                picture = draw_frame(frame,facing,meshes,floor,bounds)
                path = folder/f'iteration-{frame["iteration"]:03}.png'
                picture.save(path)
                pictures.append(picture)
                records.append(dict(iteration=frame['iteration'],native_status=frame['status'],
                    native_clock_word=frame['clock_word'],image=str(path),sha256=sha(path)))
            raw_board = folder/'all97-RAW.png'
            board(pictures,raw_board)
            palette = Image.open(raw_board).convert('RGB').quantize(colors=224)
            indexed = [p.quantize(palette=palette,dither=Image.Dither.NONE) for p in pictures]
            gif = folder/'recorded-native-boots.gif'
            indexed[0].save(gif,save_all=True,append_images=indexed[1:],duration=durations,
                loop=0,disposal=2,optimize=False)
            decoded,actual_durations = [],[]
            with Image.open(gif) as movie:
                actual_loop = movie.info['loop']
                for i in range(movie.n_frames):
                    movie.seek(i)
                    decoded.append(movie.convert('RGB').copy())
                    actual_durations.append(movie.info['duration'])
            expected = [rgb_hash(p) for p,ms in zip(indexed,durations) for _ in range(ms//10)]
            actual = [rgb_hash(p) for p,ms in zip(decoded,actual_durations) for _ in range(ms//10)]
            if expected != actual or sum(actual_durations) != sum(durations) or actual_loop != 0:
                raise ValueError('GIF decoded palette/timeline differs from the complete measured sequence')
            decoded_board = folder/'all97-decoded.png'
            board(decoded,decoded_board)
            result['outputs'].append(dict(facing=facing,RAW_frames=records,
                RAW_board=str(raw_board),RAW_board_sha256=sha(raw_board),
                gif=str(gif),gif_sha256=sha(gif),gif_container_loop=actual_loop,
                gif_container_repeats_forever=True,recorded_sequence_one_period_only=True,
                decoded_frames=len(decoded),decoded_board=str(decoded_board),decoded_board_sha256=sha(decoded_board),
                requested_durations_ms=durations,decoded_durations_ms=actual_durations,
                actual_period_ms=sum(actual_durations),nominal60Hz_diagnostic_timing_only=True,
                actual_scene_frame_counter_before=context['scene_frame_counter_before'],
                actual_scene_frame_counter_after=context['scene_frame_counter_after']))
        result['passed'] = True
    except BaseException as caught:
        error = caught
        result['error'] = dict(type=type(caught).__name__,message=str(caught),traceback=traceback.format_exc())
    finally:
        try:
            current_code = code_readset()
            unchanged = all(sha(Path(p))==h for p,h in protected.items())
            unchanged &= current_code=={p:h for p,h in protected.items() if p in current_code}
            unchanged &= P.guard(args.package)['RAW']==public['RAW']
        except BaseException as protection_error:
            unchanged = False
            result['protection_error'] = repr(protection_error)
        result['all_readsets_unchanged'] = bool(unchanged)
        if not unchanged:
            result['passed'] = False
            if error is None:
                error = ValueError('A consumed source/capture/helper input changed')
        with (output/'preview.json').open('xb') as stream:
            stream.write(P.C.encode(result))
    if error is not None:
        raise error
    print(json.dumps(dict(passed=True,report=str(output/'preview.json'),RAW_frames=194,GIFs=2,
        coordinate_copy_ULP=0,readsets_unchanged=True)))


if __name__ == '__main__':
    main()
