"""Separate fuller spiral option; walking shoulder and v5/v6 actor stay exact.

The larger background coil stays behind the walking crest. It is an original
prop silhouette alternative, not a chosen final hill or a source-film asset.
"""
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base
from scripts.skellington import forward_entrance as actor
from scripts.skellington import forward_roll_entrance as compact

REVISION='fuller-forward-material-roll-v7-option'
step=actor.step
yaw=actor.yaw
coil_turn=compact.coil_turn
material_phase=compact.material_phase


def curve(frame):
    length,height,_,_,intake=actor.shape(frame);travel=base.smooth(frame/46)
    radius=(.42-.18*travel)*intake
    # Place the whole larger spiral behind the frozen walking shoulder: even
    # its nearest radial point stays beyond the crest, avoiding the feet/body.
    center=(length+radius+.02*intake,height+.20*radius)
    points=[(length*i/6,height*i/6) for i in range(7)]
    for i in range(1,11):
        t=i/10;angle=material_phase(frame)-coil_turn(frame)*t;r=radius*(1-.55*t)
        points.append((center[0]-r*math.sin(angle),center[1]+r*math.cos(angle)))
    return points


def hill_vertices(frame):
    intake=actor.shape(frame)[4];c=math.cos(yaw(frame));s=math.sin(yaw(frame));out=[]
    for i,(y,z) in enumerate(curve(frame)):
        ratio=i/16;width=(.84*(1-ratio)**1.15+.08*ratio)*intake
        thickness=(.30*(1-ratio)**1.6+.025*ratio)*intake
        for x,h in ((-width/2,z),(width/2,z),(width/2,z-thickness),(-width/2,z-thickness)):
            out.append((c*x-s*y,s*x+c*y,h))
    return out


def configure():
    base.body_arc=actor.body_y;base.at_arc=actor.at_arc;base.hill_vertices=hill_vertices;base.PROP_CLEAR_MODE=0xD9FDF9FF


def main():
    # Explicit opt-in wrapper: the ordinary compact/v3/v4/v5 modules retain
    # their defaults in every other process. No source body/rig function changes.
    compact.REVISION=REVISION;compact.configure=configure
    original_assemble=base.assemble
    def assemble(a):
        a.caption='Skellington | fuller forward ROLL study'
        return original_assemble(a)
    base.assemble=assemble
    compact.main()
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if args[0]=='prepare':
        folder=Path(args[args.index('--output-dir')+1]);path=folder/'study.json';m=json.loads(path.read_text())
        m.update(coil_option='Separate fuller background spiral; walking shoulder and native actor exact',
            original_compact_v6_preserved=True,initial_coil_radius_m=.42,
            coil_readability_tradeoff='Larger curled summit is behind Jack; his accepted walking height/path are unchanged',
            extra_body_or_prop_triangles=0)
        path.write_text(json.dumps(m,indent=2)+'\n')


if __name__=='__main__':main()
