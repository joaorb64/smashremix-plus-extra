"""Read the compiled Up B variants and compare their active poses at matched scale."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.bomberman import jet_visibility as jet, render_preview as render
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table
from tests.test_css_preview_runtime import CssRom

SCHEDULE = (0x18000000, 0xa0300001, 0x04000008, 0x54000001, 0xa0300002,
            0x0400001b, 0xa0300001, 0x04000011, 0xa0300000, 0)


def capture(path):
    image=CssRom(path/'ssb64asm_extra.z64')
    build=json.loads((path/'build.json').read_bytes())
    sym=path/'symbols.log'
    if jet.sha(image.data)!=build['rom_sha256'] or jet.sha(sym.read_bytes())!=build['symbols_sha256']:
        raise ValueError('Jet readback requires the matched native ROM and symbols')
    labels=symbols(sym)
    fighter=labels['Character.BOMBERMAN_character_struct']
    table=compiled_file_table(image)
    source=path/'inputs'
    package=path.parent.parent/'workspace/build/extra_characters/Bomberman'
    main_hash=jet.sha(bytes(table[image.word(fighter)].extract('data')))
    native=image.word(fighter+0xc)
    compiled=bytes(table[native].extract('data'))
    if compiled!=(package/'character.bin').read_bytes() or main_hash!=jet.sha((package/'main.bin').read_bytes()):
        raise ValueError('Processed fighter model or Main differs from its compiled native File')
    raw=(source/'character.bin').read_bytes()
    # The appender processes the character textures and extends the resource;
    # the supported fighter builds retain the packed Jet data at these offsets.
    if raw[0x97e8:0xc488]!=compiled[0x97e8:0xc488]:
        raise ValueError('The compiled Jet display lists or vertex payload differ from the authored model')
    rows={}
    packets={}
    for state,slot in ((0xe1,'USP_GROUND'),(0xe2,'USP_AIR')):
        index=image.word(labels['Character.BOMBERMAN_action_array']+(state-0xdc)*20)>>22
        row=image.word(fighter+0x64)+index*12
        fid, addr, flags=struct.unpack('>3I',image.block(row,12))
        if addr!=labels['Bomberman.BombermanMoves.jet'] or flags!=1 or struct.unpack('>10I',image.block(addr,40))!=SCHEDULE:
            raise ValueError('Compiled Up B source selector or animation flags changed')
        packets[slot]=bytes(table[fid].extract('data'))
        rows[slot]=dict(status=state, native_file=fid, packet_sha256=jet.sha(packets[slot]))
    f=render.native_fighter(package)
    for name,packet in packets.items():
        motion=render.FT.load(f,packet,flags=1)
        if motion['note'] or motion['frames']!=53 or motion['loop']:
            raise ValueError('Up B must cover the complete finite 52-tick selector schedule: '+name)
    # SpecialFall retains the helpless status/physics. Read its actual bound
    # motion instead of decoding the similarly named loose animation by habit.
    ix=image.word(0x80128dd8+0x3a*20)>>22
    row=image.word(fighter+0x64)+ix*12
    fid,_,flags=struct.unpack('>3I',image.block(row,12))
    aliases=dict((int(value,16),name) for name,value in re.findall(
        r'constant BOMBERMAN_ANIM_(FALL(?:_SPECIAL)?)\(0x([a-fA-F0-9]+)\)',(path/'File.asm').read_text()))
    slot=aliases.get(fid)
    expected='FALL' if jet.sha(raw)==jet.R13 else 'FALL_SPECIAL'
    if slot!=expected or flags!=1:
        raise ValueError('SpecialFall has the wrong compiled output motion')
    packets['after_jet']=bytes(table[fid].extract('data'))
    rows['after_jet']=dict(status=0x3a,slot=slot,native_file=fid,packet_sha256=jet.sha(packets['after_jet']))
    for detail in (0,1):
        for index,count in enumerate((42,162,218)):
            part=f.modelparts[2][index][detail]
            if part['dl']!=f.modelparts[2][index][0]['dl']:
                raise ValueError('Active low LOD selects a different Jet modelpart')
            mesh,_=render.MF.decode_model(f,[],{},[(2,part['dl'])])
            if len(mesh.tris)!=count:
                raise ValueError('Unexpected Bomberman torso variant composition')
            if index==2:
                thrust=mesh.tris[:56]
                colors=set()
                geometry_modes=set()
                for tri in thrust:
                    for c in tri.corners:
                        colors.add(tuple(c[4][:3]))
                    geometry_modes.add(mesh.materials[tri.material]['geom'] & 0x20000)
                if jet.sha(raw)==jet.R13 and (geometry_modes!={0} or colors!=set(jet.COLORS.values())):
                    raise ValueError('New exhaust is missing its self-lit nozzle/tip colors')
    return package, packets, dict(rom_sha256=build['rom_sha256'], character_sha256=jet.sha(compiled), source_character_sha256=jet.sha(raw),
            fighter_id=image.fighter_id(fighter), character_file=image.word(fighter+0xc), rows=rows, compiled_main_sha256=main_hash,
            torso_lists=[r[0]['dl'] for r in f.modelparts[2][:3]],
            selectors=[[0,1],[8,2],[35,1],[52,0]])


def render_pair(old, new, old_packet, new_packet, output, fall_packets=None):
    """Use the same matched native pose, costume, camera and coordinate limits per panel."""
    actors=[]
    for package,packet in ((old,old_packet),(new,new_packet)):
        f=render.native_fighter(package)
        with tempfile.TemporaryDirectory() as d:
            decode=Path(d)/'model'
            script=ROOT/'scripts/ssb64_model/export_model.py'
            cmd=[sys.executable,'-B',str(script),str(package),str(decode),'--no-preview','--no-animations','--no-reference']
            subprocess.run(cmd,cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
            model=render.AnimatedModel(package,decode,f,0)
        pose=render.poses(f,render.FT.load(f,packet,flags=1))
        falls=render.poses(f,render.FT.load(f,fall_packets[len(actors)],flags=1)) if fall_packets else []
        actors.append((model,render.AttachedSprites(package,f),pose,falls))
    views=(('Front',0.),('Side',math.pi/2))
    frames=[(0,1,'Ignition'),(18,2,'Thrust'),(36,1,'Coast')]
    if fall_packets:
        frames.append((9,0,'Fall +9'))
    size=140
    width=2*len(frames)*size
    sheet=Image.new('RGB',(width,2*(size+22)+105),(42,42,42))
    ink=ImageDraw.Draw(sheet)
    bounds=np.array([-158.,-15.,-158.]),np.array([158.,301.,158.])
    # Use one physical scale for all four small views. The first old pose's
    # base torso and limbs (without Jet or exhaust) set a 48-pixel fighter.
    first_model,first_sprites,first_poses,_=actors[0]
    pose=first_poses[18]
    body=first_model.geometry(pose,0,{2:0})+first_sprites.geometry(pose,math.pi/2)
    low,high=render.PV.bounds_of(body,math.pi/2,0.)
    small_size=round(16+48*(bounds[1][1]-bounds[0][1])/(high[1]-low[1]))
    for row,(model,sprites,poses,falls) in enumerate(actors):
        for view,(_,yaw) in enumerate(views):
            for i,(t,p,title) in enumerate(frames):
                pose=falls[t] if p==0 else poses[t]
                triangles=model.geometry(pose,0,{2:p})+sprites.geometry(pose,yaw)
                # One world scale and anchor across both builds and both views.
                img=render.PV.render(triangles,yaw,size,bounds)
                x=(view*len(frames)+i)*size; y=row*(size+22)
                sheet.paste(img,(x,y+22))
                ink.text((x+3,y+3),f'R{12+row}  {views[view][0]}  {title}',fill='white')
        for direction,yaw in enumerate((math.pi/2,-math.pi/2)):
            pose=poses[18]
            tris=model.geometry(pose,0,{2:2})+sprites.geometry(pose,yaw)
            img=render.PV.render(tris,yaw,small_size,bounds)
            x=(row*2+direction)*(width//4)
            sheet.paste(img,(x+64,2*(size+22)+18))
            ink.text((x+10,2*(size+22)+3),f'R{12+row}  48 px  '+('Left' if direction else 'Right'),fill='white')
    sheet.save(output)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('baseline','capture','output'):
        p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Use the shared CPU/IO lease')
    old,op,baseline=capture(a.baseline)
    new,npkt,candidate=capture(a.capture)
    old_raw=(a.baseline/'inputs/character.bin').read_bytes()
    revised,meta=jet.stage(old_raw)
    current_compiled=bytearray((old/'character.bin').read_bytes())
    for index,(before,after) in enumerate(zip(old_raw,revised,strict=True)):
        if before!=after:
            current_compiled[index]=after
    if (revised!=(a.capture/'inputs/character.bin').read_bytes() or bytes(current_compiled)!=(new/'character.bin').read_bytes()
            or baseline['compiled_main_sha256']!=candidate['compiled_main_sha256']
            or baseline['torso_lists']!=candidate['torso_lists']):
        raise ValueError('Compiled jet differs from the source-only visibility change')
    a.output.mkdir(parents=True,exist_ok=False)
    preview='jet-comparison.png'
    render_pair(old,new,op['USP_AIR'],npkt['USP_AIR'],a.output/preview,(op['after_jet'],npkt['after_jet']))
    result=dict(passed=True,baseline=baseline,candidate=candidate,visuals=meta,preview=preview,
                basis='Packed geometry and respective Up B air pose, costume 0, matched front/side at 0/18/36 and 9 ticks into the compiled 0x3A motion; left/right at 48-pixel fighter scale.',
                gameplay_or_GPU=False)
    (a.output/'jet.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
