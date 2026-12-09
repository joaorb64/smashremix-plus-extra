"""CPU preview of exact bomb DLs driven by captured native scale/phase traces."""
from pathlib import Path
import argparse,hashlib,json,os,sys
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.bomberman.runtime.preview_hero_fireball_v2 import geometry,background_renderer,MF

def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--controls',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and not a.output.exists()
    j=json.loads(a.controls.read_bytes());assert j['passed']and len(j['pulse_trace'])==179 and len(j['blast_trace'])==18
    raw=(a.capture/'inputs/bomb.bin').read_bytes();manifest=json.loads((a.capture/'inputs/source-manifest.json').read_bytes())
    assert hashlib.sha256(raw).hexdigest()==manifest['bomb']['sha256']
    pointers=MF.chain(raw,0x40);prop=geometry(raw,pointers,manifest['bomb']['owned_Hero_fireball']['native_Item_tree']['visible_child_DL'])[0]
    phases={r['DL_offset']:geometry(raw,pointers,r['DL_offset'])[0]for r in j['blast_trace']}
    a.output.mkdir(parents=True);render=background_renderer(35);outputs=[]
    for name,rows,radius in [('fuse',j['pulse_trace'][::2],120),
        ('round-blast',[dict(scale=j['pulse_trace'][-1]['scale'])]*8+j['blast_trace']+[dict(blank=True)]*12,340)]:
        images=[]
        for tick,row in enumerate(rows):
            if row.get('blank'):im=Image.new('RGB',(320,320),(35,)*3)
            else:
                source=phases[row['DL_offset']]if'DL_offset'in row else prop
                tris=[(t[0]*row['scale'],*t[1:])for t in source]
                im=render(tris,0.,320,(np.full(3,-float(radius)),np.full(3,float(radius))))
            canvas=Image.new('RGB',(320,354),(20,)*3);canvas.paste(im,(0,34));d=ImageDraw.Draw(canvas)
            d.text((5,3),'Bomberman '+name+' / captured native scale',fill='white')
            d.text((5,18),'Exact resource; CPU preview, not gameplay',fill='white');images.append(canvas)
        target=a.output/(name+'.gif');images[0].save(target,save_all=True,append_images=images[1:],duration=33,loop=0,optimize=False,disposal=2)
        outputs.append(dict(file=target.name,sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
        picks=[0,len(images)//4,len(images)//2,3*len(images)//4]
        sheet=Image.new('RGB',(1280,354))
        for i,n in enumerate(picks):sheet.paste(images[n],(i*320,0))
        sheet.save(a.output/(name+'-sheet.png'))
    (a.output/'preview.json').write_text(json.dumps(dict(passed=True,resource_sha256=hashlib.sha256(raw).hexdigest(),
        actual_native_trace=True,outputs=outputs,GPU_or_gameplay=False),indent=2)+'\n')

if __name__=='__main__':main()
