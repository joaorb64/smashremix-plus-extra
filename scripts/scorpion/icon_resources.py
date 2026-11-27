"""Independent full processed icon resources from exact canonical source inputs.

This derives bytes directly from PNG texels, native structures and the measured
linked lists. It does not call the appender, its icon codec or its processor.
"""
import hashlib,io,json,struct
from pathlib import Path
from PIL import Image
import yaml
from scripts.scorpion.icon_contract import validate_image,validate_proof

END=0x3FFFC


def half(data,offset):return struct.unpack_from('>H',data,offset)[0]
def target(data,offset):return half(data,offset+2)*4
def digest(raw):return hashlib.sha256(raw).hexdigest()


def chain(data,start):
    rows=[]
    while start!=END:
        if start in rows or not 0<=start<=len(data)-4:raise ValueError('Actual resource relocation chain invalid')
        rows.append(start);start=half(data,start)*4
    return rows


def pack4(values,width,height):
    raw=bytearray((values[i]<<4)|values[i+1]for i in range(0,len(values),2));line=width//2
    for y in range(1,height,2):
        for offset in range(y*line,(y+1)*line,8):
            a=raw[offset:offset+8];raw[offset:offset+8]=a[4:8]+a[:4]
    return bytes(raw)


def unpack4(raw,width,height):
    data=bytearray(raw);line=width//2
    for y in range(1,height,2):
        for offset in range(y*line,(y+1)*line,8):
            a=data[offset:offset+8];data[offset:offset+8]=a[4:8]+a[:4]
    return[(data[i//2]>>(0 if i&1 else 4))&15 for i in range(width*height)]


def expected_resources(package,proof):
    """Return fully derived postprocessor Main/model/reqlist; no broad masks."""
    package=Path(package);unused,records=validate_proof(proof);layout=records['layout'];config=yaml.safe_load((package/'config.yaml').read_text(encoding='utf-8'))
    main0=(package/'main.bin').read_bytes();model0=(package/'character.bin').read_bytes();main=bytearray(main0);model=bytearray(model0)
    if digest(main0)!=layout['source_main_sha256']or digest(model0)!=layout['source_character_sha256']:raise ValueError('Original protected model/Main changed')
    if config['num_costumes']!=6 or config['offsets']!={'main':['0164','0000'],'character':['0004','A1A4']}or config.get('extend_main_reqlist',0)or config.get('append_files'):raise ValueError('Native icon source/resource settings differ')
    stock=layout['stock'];hud=layout['hud'];stock_pixels=validate_image('stock_icon_0.png',(package/'stock_icon_0.png').read_bytes());hud_pixels=validate_image('hud.png',(package/'hud.png').read_bytes())
    colors={};indices=[]
    for r,g,b,a in stock_pixels:
        if a<128:indices.append(0);continue
        value=((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|1
        if value not in colors:colors[value]=len(colors)+1
        indices.append(colors[value])
    if len(colors)!=15:raise ValueError('Exact accepted15-color native stock palette missing')
    stock_nibbles=[]
    for y in range(10):stock_nibbles+=indices[y*8:(y+1)*8]+[0]*8
    intensity=[((299*r+587*g+114*b)//1000)*a//255 for r,g,b,a in hud_pixels];peak=max(intensity)or 1;hud_nibbles=[]
    for y in range(20):hud_nibbles+=[min(15,round(x*15/peak))for x in intensity[y*30:(y+1)*30]]+[0,0]
    for row,pixels in((stock,pack4(stock_nibbles,16,10)),(hud,pack4(hud_nibbles,32,20))):
        model[row['buffer']:row['buffer']+len(pixels)]=pixels
        for at,a,b in((row['offset']+4,row['width'],row['height']),(row['offset']+0x2C,row['height'],row['height']),(row['bitmap'],row['width'],row['padded_width'])):struct.pack_into('>HH',model,at,a,b)
        struct.pack_into('>H',model,row['bitmap']+0xC,row['height'])
    palette=[0]*16
    for value,index in colors.items():palette[index]=value
    palettes=[]
    for i in range(6):
        model.extend(bytes((-len(model))%8));palettes.append(len(model));model.extend(struct.pack('>16H',*palette)+bytes(8))
    model.extend(bytes((-len(model))%8));array=len(model);targets=palettes+[palettes[0]]*4
    if palettes!=layout['six_identical_palette_offsets']or array!=layout['new_palette_array_offset']:raise ValueError('Derived native LUT/array position differs')
    struct.pack_into('>H',model,stock['offset']+0x22,palettes[0]//4);model_chain=chain(model0,4);struct.pack_into('>H',model,model_chain[-1],array//4)
    for i,value in enumerate(targets):model.extend(struct.pack('>HH',(array+(i+1)*4)//4 if i<9 else 0xFFFF,value//4))
    if len(model)!=198632 or digest(model)!=layout['outputs']['codec-character.bin']or chain(model,4)!=model_chain+[array+i*4 for i in range(10)]:raise ValueError('Independent complete native model differs from accepted layout derivation')
    internal=chain(main0,0x164);external=chain(main0,0);slot=932;before=928;previous=internal[internal.index(slot)-1]
    if internal!=layout['old_internal_chain']or external!=layout['old_external_chain']or previous!=380:raise ValueError('Protected original Main topology differs')
    struct.pack_into('>H',main,previous,half(main0,slot));struct.pack_into('>H',main,slot,half(main0,before));struct.pack_into('>H',main,before,slot//4);struct.pack_into('>H',main,slot+2,array//4)
    if digest(main)!=layout['outputs']['codec-main.bin']or chain(main,0x164)!=layout['new_internal_chain']or chain(main,0)!=layout['new_external_chain']:raise ValueError('Exact seven-byte Main promotion/array pointer differs')
    lines=(package/'main_reqlist.txt').read_text(encoding='utf-8').splitlines();entries=[line.strip()for line in lines if line.strip()and not line.startswith('END OF')];position=external.index(before)+1
    if len(entries)!=len(external)or position!=52:raise ValueError('Original external chain/reqlist pairing differs')
    entries.insert(position,'${CHARACTER}')
    # These eight already-qualified actor mute replacements are the complete
    # configured attribute transform. They are unrelated to icon promotion.
    attr=layout['FTAttributes_sprites_field']-0x340
    sound_fields=dict(death_fgm=0xB4,death_fgm_2=0xB6,star_ko_fgm=0xB8,damaged_fgm=0xBA,attack_sfx_1=0xBC,attack_sfx_2=0xBE,attack_sfx_3=0xC0,heavy_lift_fgm=0xE8)
    if set(config['attributes'])!=set(sound_fields)or any(config['attributes'][n]!='02B7'for n in sound_fields):raise ValueError('Protected native mute-only attribute settings differ')
    for name,offset in sound_fields.items():struct.pack_into('>H',main,attr+offset,int(config['attributes'][name],16))
    return bytes(main),bytes(model),entries,dict(stock=stock,hud=hud,FTAttributes=attr,FTSprites=928,palette_offsets=palettes,palette_array=array,external_chain=chain(main,0),internal_chain=chain(main,0x164),stock_indices=indices,stock_palette=palette,HUD_nibbles=[hud_nibbles[y*32+x]for y in range(20)for x in range(30)],full_model_sha256=digest(model),full_Main_sha256=digest(main),all_other_Main_model_bytes_exact=True,added_model_bytes=280,Main_length_unchanged=True,original_mute_fields_exact=True)
