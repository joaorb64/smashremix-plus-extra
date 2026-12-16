"""Trace the grounded item, execute its native draw matrix, and measure its floor contact."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.bomberman import bomb_floor, bomb_tilt, bomb_wick, probe_native_source_kick_v1 as kick
from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF, PV, geometry
from scripts.skellington.probe_entry_placement import MatrixRom, Mips, unpack_matrix


def bytes_at(cpu, address, size):
    memory, start = cpu.region(address, size)
    return bytes(memory[start:start + size])


def snapshot(cpu, gobj, ip, dobj):
    if cpu.read(gobj + 0x74) != dobj or cpu.read(dobj + 0x14) != 1:
        raise ValueError('The flight node is not the promoted visible root')
    count = cpu.read(dobj + 0x56, 1)
    if count != 1:
        raise ValueError(f'Unexpected visible-root transform count {count}')
    xobj = cpu.read(dobj + 0x58)
    base = cpu.read(ip + 0x2d4) - 0x40
    blobs = [(gobj, bytes_at(cpu, gobj, 0x88)), (dobj, bytes_at(cpu, dobj, 0x80)),
             (xobj, bytes_at(cpu, xobj, 0x48))]
    return dict(gobj=gobj, dobj=dobj, xobj=xobj, blocks=[(a,b.hex()) for a,b in blobs],
                xobj_kind=cpu.read(xobj+4,1), draw_offset=cpu.read(dobj+0x50)-base,
                floor=list(struct.unpack('>3f',bytes_at(cpu,ip+0xa0,12))),
                normal=list(struct.unpack('>3f',bytes_at(cpu,ip+0xb8,12))),
                map_bounds=list(struct.unpack('>4f',bytes_at(cpu,ip+0x70,16))),
                ground_line=cpu.read(ip+0xb0), kinetics=cpu.read(ip+0x108),
                shape=cpu.read(ip+0x350), damage_radius=cpu.float_at(ip+0x138),
                position=list(struct.unpack('>3f',bytes_at(cpu,dobj+0x1c,12))),
                scale=list(struct.unpack('>3f',bytes_at(cpu,dobj+0x40,12))))


def native_matrix(rom, sample):
    """Replay the actual GObj, DObj and XObj in an empty uncached graphics context."""
    cpu = Mips(rom)
    dl, heap, heads = 0x82500000, 0x82200000, 0x800465b0
    for address, data in sample['blocks']:
        cpu.map(address, bytes.fromhex(data))
    cpu.map(0x80040000, bytes(0x10000))
    cpu.map(dl, bytes(0x1000))
    cpu.map(heap, bytes(0x4000))
    # Make this a fresh draw. All transform data and the actual XObj kind are retained.
    cpu.write(sample['gobj'] + 0xe, 0xfe, 1)
    cpu.write(heads, dl)
    for addr,val in [(0x800465dc,heap),(0x800465e0,heap+0x4000),(0x800465e4,heap)]:
        cpu.write(addr,val)
    cpu.float_at(0x80046fa4,1.)
    cpu.r[5] = sample['dobj']
    cpu.run(0x80010d70, a0=heads, limit=50000)
    if cpu.r[2] != 1 or cpu.read(heads) != dl+8 or cpu.read(dl) != 0xda380000:
        raise ValueError('Native gcPrepDObjMatrix did not emit one modelview matrix')
    address = cpu.read(dl+4)
    data = bytes(cpu.read(address+i,1) for i in range(64))
    return np.array(unpack_matrix(data)).reshape(4,4).T, data.hex()


def footprint(tris, matrix, sample, rolled=False):
    """Signed distances of the opaque packed mesh from the native floor plane."""
    vertices = np.unique(np.concatenate([tri[0] for tri in tris]),axis=0)
    world = vertices @ matrix[:3,:3].T + matrix[:3,3]
    delta = world - sample['floor']
    normal = np.asarray(sample['normal'])
    if abs(np.linalg.norm(normal)-1) > .001 or normal[1] < .9:
        raise ValueError('The expected native platform ground plane is absent')
    distances = delta @ normal
    result=dict(lowest_triangle_distance=float(distances.min()),draw_width=float(np.ptp(world[:,0])))
    result.update(ground_section(tris[:144],matrix,sample))
    if rolled:
        return result
    ring = vertices[:,1] == -54
    if ring.sum() != 12 or vertices[:,1].min() != -60:
        raise ValueError('Unexpected packed opaque sphere meridians')
    result.update(first_ring_distance=[float(v) for v in [distances[ring].min(),distances[ring].max()]],
                  support_ring_width=float(np.ptp(world[ring,0])))
    return result


def ground_section(shell, matrix, sample):
    """Intersect the actual triangle edges with the ground; also sample all 144 face interiors."""
    normal=np.asarray(sample['normal'])
    tangent=np.array([normal[1],-normal[0],0.])
    tangent/=np.linalg.norm(tangent)
    depth=np.cross(tangent,normal)
    edges=[]
    # Include all vertices, edges and interiors on an eighth-triangle grid.
    bary=np.array([(i,j,8-i-j) for i in range(9) for j in range(9-i)])/8.
    under=0
    for tri in shell:
        xyz=tri[0] @ matrix[:3,:3].T + matrix[:3,3] - sample['floor']
        distance=xyz @ normal
        under+=int(np.count_nonzero(bary @ distance<=0))
        for i,j in ((0,1),(1,2),(2,0)):
            if distance[i]==0:
                edges.append(xyz[i])
            elif distance[i]*distance[j]<0:
                t=distance[i]/(distance[i]-distance[j])
                edges.append(xyz[i]+t*(xyz[j]-xyz[i]))
    unique=np.unique(np.round(edges,8),axis=0)
    return dict(floor_intersection_points=len(unique),shell_surface_samples=len(shell)*len(bary),
                samples_touching_or_below_floor=under,
                floor_section_width=float(np.ptp(unique @ tangent)) if len(unique) else 0.,
                floor_section_depth=float(np.ptp(unique @ depth)) if len(unique) else 0.)


def capture(subject, path, out):
    raw = (path/'inputs/bomb.bin').read_bytes()
    digest = bomb_floor.sha(raw)
    seated = subject != 'R9'
    expected = {'R9': bomb_floor.R9_BOMB, 'R10': bomb_floor.R10_BOMB,
                'R11': bomb_floor.R10_BOMB, 'R12': bomb_wick.R12_BOMB, 'R13': bomb_wick.R12_BOMB,
                'R14': bomb_tilt.R14_BOMB}
    if digest != expected[subject]:
        raise ValueError('Capture contains the wrong bomb for '+subject)
    rom = MatrixRom(path/'ssb64asm_extra.z64')
    samples = {}
    def observe(phase,cpu,gobj,ip,dobj):
        sample = snapshot(cpu,gobj,ip,dobj)
        samples[phase] = sample
        # Save original physical subjects before graphics diagnostics or further simulation.
        (out/'snapshots.json').write_text(json.dumps(samples,indent=2)+'\n')
    previous = sys.argv
    try:
        sys.argv = [kick.__file__,'--capture',str(path),'--output',str(out/'kick')]
        kick.main(observe_item=observe)
    finally:
        sys.argv = previous
    actor = json.loads((out/'kick/actor.json').read_bytes())
    if not actor['passed'] or not actor['native_source_conditional_kick']['passed']:
        raise ValueError('The grounded kick callback did not pass')
    resource = json.loads((path/'inputs/source-manifest.json').read_bytes())['bomb']['owned_Hero_fireball']
    pointers = MF.chain(raw,0x40)
    visible = pointers[pointers[0x40] + 44 + 4]
    tris,_ = geometry(raw,pointers,visible)
    mesh = np.concatenate([tri[0] for tri in tris])
    wick_top = 91 if digest == bomb_wick.R12_BOMB else 120
    minimum, maximum = (([-59,-60,-58],[59,86,58]) if subject == 'R14'
                        else ([-58,-60,-58],[58,wick_top,58]))
    if len(tris)!=174 or not np.array_equal(mesh.min(axis=0),minimum) or not np.array_equal(mesh.max(axis=0),maximum):
        raise ValueError('The compiled visible child differs from its matched sphere and fuse')
    rows = {}
    rendered = None
    for phase,sample in samples.items():
        matrix,words = native_matrix(rom,sample)
        if sample['xobj_kind'] != (28 if seated else 27):
            raise ValueError('Actual promoted XObj kind differs from the candidate descriptor')
        expected_scale = 1. if not seated else (1.25 if phase=='blast' else bomb_floor.GROUND_SCALE)
        np.testing.assert_allclose(matrix[:3,:3],np.identity(3)*expected_scale,atol=.0001)
        np.testing.assert_allclose(matrix[:3,3],sample['position'],atol=.001)
        row = {k:v for k,v in sample.items() if k != 'blocks'}
        if tuple(row['map_bounds']) != (bomb_floor.BOUNDS if seated else bomb_floor.R9_BOUNDS):
            raise ValueError('Native ITStruct collision bounds differ from packed ITAttributes')
        row.update(native_matrix=words, effective_scale=float(matrix[1,1]))
        if phase == 'blast':
            if sample['shape'] != 1 or sample['draw_offset'] != resource['phases'][0]['display_list_offset'] or sample['damage_radius'] != 275:
                raise ValueError('Explosion did not select the expected first blast geometry and hitbox')
            phase_tris,_ = geometry(raw,pointers,sample['draw_offset'])
            radii = np.linalg.norm(np.concatenate([t[0] for t in phase_tris]) @ matrix[:3,:3].T,axis=1)
            row['visible_max_radius'] = float(radii.max())
        else:
            if sample['kinetics'] != 0 or sample['shape'] != 0 or sample['draw_offset'] != visible:
                raise ValueError('Timed grounded item did not publish the flight display list')
            row.update(footprint(tris,matrix,sample,rolled=subject=='R14'))
            if phase == 'settled':
                rendered = (tris,matrix,sample)
        rows[phase] = row
    if set(rows) != {'contact','settled','blast'}:
        raise ValueError('Missing native contact, settled or blast observation')
    return dict(ROM_sha256=bomb_floor.sha(rom.data),bomb_sha256=digest,observations=rows,
                packed_geometry=dict(triangles=len(tris),flight_DL=visible,
                                     minimum=mesh.min(axis=0).tolist(),maximum=mesh.max(axis=0).tolist()),
                grounded_source_kick=True,placed_to_grounded=actor['native_source_conditional_kick']['prepared']['grounding']), rendered


def panel(tris, matrix, sample, label):
    normal = sample['normal']
    points = []
    for tri in tris:
        xyz = tri[0] @ matrix[:3,:3].T + matrix[:3,3] - sample['floor']
        # Rotate both samples to their own collision plane. The camera views the X/Y plane.
        x = xyz[:,0]*normal[1] - xyz[:,1]*normal[0]
        y = xyz @ normal
        points.append((np.column_stack((x,y,xyz[:,2])), *tri[1:]))
    size = 280
    lo,hi = np.array([-130.,-25.,-130.]),np.array([130.,235.,130.])
    img = PV.render(points,0.,size,(lo,hi))
    ground_y = round((hi[1]/(hi[1]-lo[1]))*(size-16)+8)
    draw = ImageDraw.Draw(img)
    draw.rectangle((0,ground_y,img.width,img.height),fill=(76,86,74))
    draw.line((0,ground_y,img.width,ground_y),fill=(180,200,168))
    draw.text((9,7), label, fill='white')
    return img


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('baseline','capture','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    parser.add_argument('--candidate-label', choices=('R10', 'R11', 'R12', 'R13', 'R14'), default='R10')
    args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Use the shared heavy-resource lease')
    args.output.mkdir(parents=True,exist_ok=False)
    result = {}; images=[]
    for label,path in [('R9',args.baseline),(args.candidate_label,args.capture)]:
        out=args.output/label;out.mkdir()
        result[label], data = capture(label,path,out)
        images.append(panel(*data,label+'   grounded Down B'))
    old=result['R9']['observations']['settled']
    new=result[args.candidate_label]['observations']['settled']
    ratio=new['draw_width']/old['draw_width']
    expected_ratio=(118 if args.candidate_label=='R14' else 116)*bomb_floor.GROUND_SCALE/116
    if not (45.5<old['lowest_triangle_distance']<46.5 and abs(ratio-expected_ratio)<.001):
        raise ValueError('Unexpected R9 hover or measured candidate diameter ratio')
    for phase in ('contact','settled'):
        row=result[args.candidate_label]['observations'][phase]
        if not (-10<row['lowest_triangle_distance']<0 and 60<row['floor_section_width']<74
                and 60<row['floor_section_depth']<74 and row['samples_touching_or_below_floor']>0):
            raise ValueError('The shell must visibly intersect the actual floor across a broad footprint')
        if args.candidate_label!='R14' and not -2<row['first_ring_distance'][0]<=row['first_ring_distance'][1]<0:
            raise ValueError('The upright support ring must meet the actual floor')
    image=Image.new('RGB',(images[0].width*2,images[0].height))
    for i,img in enumerate(images):
        image.paste(img,(i*img.width,0))
    image.save(args.output/'side-by-side.png')
    result.update(passed=True,diameter_ratio=ratio,native_source_kick=True,native_matrix_emitted=True,
                  comparison_view='Orthographic X/Y match profile, facing the stage plane along -Z. '
                                  'Both cameras use the same 260-unit span, with the sampled ground normal vertical. '
                                  'Flat line represents the native collision surface; stage display meshes and game camera are omitted.',
                  gameplay_or_GPU=False,preview='side-by-side.png')
    (args.output/'floor.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,diameter_ratio=ratio,R9_gap=old['lowest_triangle_distance'],
                          candidate=args.candidate_label, section_width=new['floor_section_width'])))


if __name__ == '__main__':
    main()
