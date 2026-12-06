"""Read-only native-resource/interface audit of an immutable Bomberman capture.

Enumerate compiled descriptors and their recursive aligned file sizes; unused
animation files are not treated as native bindings. This does not execute the
native allocator. Use verify_native_heap.py under the coordinator's lease for
that separate CPU gate. No emulator, build or package mutation occurs here.
"""
from __future__ import annotations
import argparse,hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from blitz_mips import CompiledRom,symbols
from scripts.blitz.boot_check import audit as boot_audit
from scripts.subzero.verify_motion_heap import relocation_size
from smashremix_extra.character import hud_icons as H
from PIL import Image


def sha(x):return hashlib.sha256(x).hexdigest()


def links(data,head):
    out=[];seen=set()
    if head is None:return out
    while head!=0x3fffc:
        if head in seen or head%4 or not 0<=head<=len(data)-4:
            raise ValueError('Invalid relocation chain at'+hex(head))
        out.append(head);seen.add(head);head=struct.unpack_from('>H',data,head)[0]*4
    return out


def rgba5551(pixels):
    return b''.join((((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|int(a>0)).to_bytes(2,'big') for r,g,b,a in pixels)


def portrait_texels(data,css):
    header=css-16
    if struct.unpack_from('>HH',data,header)!=(32,32):raise ValueError('Portrait dimensions')
    off=struct.unpack_from('>H',data,header+10)[0]*4
    raw=data[off:off+2048]
    if len(raw)!=2048:raise ValueError('Truncated portrait')
    rows=[]
    for y in range(32):
        row=raw[y*64:(y+1)*64]
        if y&1:row=b''.join(row[i+4:i+8]+row[i:i+4] for i in range(0,64,8))
        rows.append(row)
    return b''.join(rows),dict(css_offset=hex(css),header_offset=hex(header),texel_offset=hex(off))


def audit(capture):
    capture=Path(capture).resolve();build=json.loads((capture/'build.json').read_text())
    inputs=json.loads((capture/'source-inputs.json').read_text())
    rom=CompiledRom(capture/'ssb64asm_extra.z64');labels=symbols(capture/'symbols.log')
    table=SSBtbl.fromROM(N64(rom.data));own=labels['Character.BOMBERMAN_character_struct']
    fighter=rom.fighter_id(own);fail=[]
    identities={
        'rom_sha256':sha(rom.data),'symbols_sha256':sha((capture/'symbols.log').read_bytes()),
        'source_inputs_sha256':sha((capture/'source-inputs.json').read_bytes())}
    for key,value in identities.items():
        if value!=build[key]:fail.append('capture identity:'+key)
    raw_bad=[name for name,digest in inputs.items() if sha((capture/'inputs'/name).read_bytes())!=digest]
    if raw_bad:fail.append('captured RAW inputs changed')
    ownfiles={n:int(v,16) for n,v in re.findall(r'constant\s+(BOMBERMAN_\w+)\(0x([0-9A-Fa-f]+)\)',(capture/'File.asm').read_text())}
    decoded={};resources=[]
    def data(fid):
        if fid not in decoded:decoded[fid]=bytes(table[fid].extract('data'))
        return decoded[fid]
    for name,fid in ownfiles.items():
        short=name.removeprefix('BOMBERMAN_')
        path=('animations/'+short.removeprefix('ANIM_')+'.bin' if short.startswith('ANIM_') else
              {'MAIN':'main.bin','CHARACTER':'character.bin','FILE_BOMB':'bomb.bin',
               'FILE_SPRITES':'sprites.bin','SHIELD_POSE':'shield_pose.bin'}[short])
        raw=data(fid);entry=table[fid];internal=links(raw,entry.tbl);external=links(raw,entry.res)
        deps=[v[0] for v in struct.iter_unpack('>H',entry.idx)]
        if len(deps)!=len(external):raise ValueError('External link/dependency mismatch '+name)
        bad=[]
        for off in internal:
            target=struct.unpack_from('>H',raw,off+2)[0]*4
            if not 0<=target<len(raw):bad.append(dict(field=off,target=target,kind='internal'))
        for off,dep in zip(external,deps):
            target=struct.unpack_from('>H',raw,off+2)[0]*4
            if not 0<=dep<len(table) or not 0<=target<len(data(dep)):
                bad.append(dict(field=off,target=target,resource=dep,kind='external'))
        match=raw==(capture/'package'/path).read_bytes()
        if bad or not match:fail.append('native resource:'+name)
        resources.append(dict(name=name,file_id=hex(fid),path=path,bytes=len(raw),sha256=sha(raw),
                              processed_package_exact=match,internal_links=len(internal),external_links=len(external),
                              dependencies=[hex(x) for x in deps],bad_targets=bad))
    # Include retained native dependencies in closure validation. Resource
    # identity cycles are visited once; a relocation field-chain cycle fails.
    closure={}
    def visit(fid):
        if fid in closure:return
        raw=data(fid);entry=table[fid];internal=links(raw,entry.tbl);external=links(raw,entry.res)
        deps=[v[0]for v in struct.iter_unpack('>H',entry.idx)]
        if len(deps)!=len(external):raise ValueError('Recursive external dependency count mismatch')
        bad=[]
        for off in internal:
            target=struct.unpack_from('>H',raw,off+2)[0]*4
            if not 0<=target<len(raw):bad.append(dict(field=off,target=target,kind='internal'))
        for off,dep in zip(external,deps):
            target=struct.unpack_from('>H',raw,off+2)[0]*4
            if not 0<=dep<len(table)or not 0<=target<len(data(dep)):
                bad.append(dict(field=off,target=target,resource=dep,kind='external'))
        closure[fid]=dict(file_id=hex(fid),bytes=len(raw),internal_links=len(internal),external_links=len(external),
                          dependencies=[hex(x)for x in deps],bad_targets=bad)
        if bad:fail.append('recursive resource closure:'+hex(fid))
        for dep in deps:visit(dep)
    for fid in ownfiles.values():visit(fid)
    mid=rom.word(own);cid=rom.word(own+12);main=data(mid);char=data(cid)
    motions=rom.word(own+0x64);motion_count=rom.word(own+0x6C)
    menu=rom.word(own+0x68);count_ptr=rom.word(own+0x70);menu_count=rom.word(count_ptr)
    allocated_menu_rows=(count_ptr-menu)//12
    menu_valid=count_ptr>=menu and (count_ptr-menu)%12==0 and menu_count==allocated_menu_rows==15
    if not menu_valid:fail.append('native menu count/allocated descriptor rows disagree')
    routes=[]
    for kind,arr,count in [('motion',motions,motion_count),('menu',menu,allocated_menu_rows)]:
        if not 0<=count<=512:raise ValueError('Malformed compiled descriptor count')
        for index in range(count):
            fid,script,flags=struct.unpack('>3I',rom.block(arr+index*12,12))
            size=relocation_size(table,fid) if fid and not flags&2 else 0
            routes.append(dict(kind=kind,index=index,file_id=hex(fid),flags=hex(flags),script=hex(script),aligned_dependency_bytes=size))
    motion_max=max((x['aligned_dependency_bytes'] for x in routes if x['kind']=='motion'),default=0)
    menu_max=max((x['aligned_dependency_bytes'] for x in routes if x['kind']=='menu'),default=0)
    # Read actual common and own special status descriptors, rather than counting .bin files.
    bound=[]
    for action in range(0xE6):
        words=struct.unpack('>5I',rom.block((0x80128DD8+action*20) if action<0xDC else
                           labels['Character.BOMBERMAN_action_array']+(action-0xDC)*20,20))
        index=words[0]>>22
        # Native ftMainSetStatus treats signed ten-bit -1 and -2 as
        # no-motion sentinels (common status0x45 is -2).
        if index in (0x3FE,0x3FF):continue
        if index>=motion_count:raise ValueError('Status uses missing motion descriptor')
        row=routes[index]
        bound.append(dict(action=hex(action),descriptor=index,file_id=row['file_id'],flags=row['flags'],
                          aligned_dependency_bytes=row['aligned_dependency_bytes']))
    # CSS portraits: exact native pointer + inverse interleave + RGBA5551.
    css=rom.word(labels['CharacterSelect.portrait_offset_by_character_table']+fighter*4)
    portraits=[];packet=data(0xA05)
    for filename,offset in [('portrait.png',css),('portrait_flash.png',css+0x860)]:
        pixels,location=portrait_texels(packet,offset)
        image=Image.open(capture/'inputs'/filename).convert('RGBA')
        exact=image.size==(32,32) and pixels==rgba5551(image.get_flattened_data())
        if not exact:fail.append('native portrait:'+filename)
        portraits.append(dict(input=filename,exact_RGBA5551=exact,**location))
    # Decode actual native FTSprites, even when a producer guard skipped edits.
    internal=links(main,table[mid].tbl);external=links(main,table[mid].res)
    attr=rom.word(own+0x60);fs=H._target(main,attr+0x340);palette=H._target(main,fs+4)
    extdeps=dict(zip(external,[v[0] for v in struct.iter_unpack('>H',table[mid].idx)]))
    if extdeps.get(fs)!=cid or extdeps.get(fs+8)!=cid:raise ValueError('Native HUD does not point at owned model')
    palettes=[];at=palette
    if fs+4 in extdeps:
        if extdeps[fs+4]!=cid:raise ValueError('Stock palette array targets an unexpected file')
        # The normal HUD processor migrates this pointer array into Character.
        # Read actual relocated character fields, including its spare entries.
        charlinks=set(links(char,table[cid].tbl))
        while at in charlinks:
            palettes.append(H._target(char,at));at+=4
        palette_location='character'
    else:
        while at in extdeps and extdeps[at]==cid and at!=fs:
            palettes.append(H._target(main,at));at+=4
        palette_location='main'
    if len(palettes)<5:raise ValueError('Missing native stock costume palettes')
    stocks=[]
    sp=H._read_sprite(char,H._target(main,fs));bm=H._read_bitmap(char,sp['bitmap'])
    rows=H._unpack4(char[bm['buf']:],bm['w_img'],bm['w'],bm['h'])
    for costume in range(5):
        lut=palettes[costume%len(palettes)]
        pal=[H._from5551(H._u16(char,lut+i*2)) for i in range(16)]
        actual=[pal[v] for row in rows for v in row]
        image=Image.open(capture/'inputs'/f'stock_icon_{costume}.png').convert('RGBA')
        expected=[H._from5551(H._rgba5551(*p)) if p[3]>=128 else (0,0,0,0) for p in image.get_flattened_data()]
        exact=image.size==(bm['w'],bm['h']) and actual==expected
        if not exact:fail.append('native stock icon:'+str(costume))
        stocks.append(dict(costume=costume,width=bm['w'],height=bm['h'],exact_RGBA5551=exact,
                           mismatched_pixels=sum(a!=b for a,b in zip(actual,expected)),palette_offset=hex(lut)))
    sp=H._read_sprite(char,H._target(main,fs+8));bm=H._read_bitmap(char,sp['bitmap'])
    actual=[v for row in H._unpack4(char[bm['buf']:],bm['w_img'],bm['w'],bm['h']) for v in row]
    image=Image.open(capture/'inputs/hud.png').convert('RGBA');values=[]
    if max(image.size)>32:raise ValueError('Audit expects source HUD <=32px')
    for r,g,b,a in image.get_flattened_data():values.append(((r*299+g*587+b*114)//1000)*a//255)
    peak=max(values) or 1;expected=[min(15,round(x*15/peak)) for x in values]
    hud_exact=image.size==(bm['w'],bm['h']) and actual==expected
    if not hud_exact:fail.append('native HUD emblem')
    canonical=(ROOT/'src/InputDelay.asm').read_bytes()==(ROOT/'smashremix/src/InputDelay.asm').read_bytes()
    canonical_sha=sha((ROOT/'smashremix/src/InputDelay.asm').read_bytes())
    if not canonical or canonical_sha!=build['canonical_input_delay_sha256']:fail.append('canonical InputDelay')
    boot=boot_audit(capture/'ssb64asm_extra.z64',capture/'symbols.log')
    return dict(schema='bomberman-captured-resource-audit-v1',capture=str(capture),fighter_id=hex(fighter),
                **identities,passed=not fail,failures=fail,raw_inputs=len(inputs),raw_input_mismatches=raw_bad,
                resources=resources,owned_resource_count=len(resources),owned_animation_files=sum(x['name'].startswith('BOMBERMAN_ANIM_') for x in resources),
                recursive_resource_closure=list(closure.values()),
                computed_main_dependency_bytes=relocation_size(table,mid),
                native_menu=dict(array=hex(menu),count_pointer=hex(count_ptr),advertised_count=menu_count,
                                 physically_allocated_rows=allocated_menu_rows,count_valid=menu_valid),
                descriptors=routes,gameplay_bound_descriptors=bound,
                computed_motion_heap=motion_max,computed_menu_and_motion_heap=max(motion_max,menu_max),
                computed_gameplay_bound_max=max(x['aligned_dependency_bytes'] for x in bound),
                menu_heap_valid_for_candidate=menu_valid,native_allocator_executed=False,
                native_ui=dict(portraits=portraits,stocks=stocks,palette_count=len(palettes),palette_array_location=palette_location,
                               hud=dict(width=bm['w'],height=bm['h'],source_size=list(image.size),exact_I4=hud_exact),
                               stock_palette_field_heads_internal_chain=table[mid].tbl==fs+4),
                canonical_input_delay=canonical,canonical_input_delay_sha256=canonical_sha,boot=boot,
                live_gameplay=False,limitations=['native allocator not executed by this read-only audit',
                                              'native UI pixels/pointers, not GPU/UI interaction',
                                              'stage collision, balance and manual gameplay remain unverified'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();result=audit(args.capture);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ['passed','fighter_id','owned_resource_count','owned_animation_files','native_menu','computed_motion_heap','computed_menu_and_motion_heap','failures']}))
    raise SystemExit(0 if result['passed'] else 1)
