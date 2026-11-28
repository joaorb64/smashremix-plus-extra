"""Verify the actual compiled source-HUD File, exact320-byte scope and native draw.

The unchanged source identity inputs reproduce the qualified pre-HUD model;
no ignored baseline or temporary substitution supplies the current ROM pixels.
"""
import argparse,hashlib,json,os,struct,sys,traceback,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from tests.blitz_mips import CompiledRom,Mips,symbols,float_word
from smashremix_extra.character import hud_icons as H

from scripts.drmundo.hud_contract import guard,subject,QUAL_SHA
from scripts.drmundo.verify_classic_runtime import expected_body_with_identity
PNG_SHA='e343b9752ceaba7a52b1eb3c72b76ad4a5b372aa4cd91d19d95073c140ef3b19'
REVIEW_SHA='e9d4c5625bbb6b1d1b5ceb2d5f9e04112807e6e832b8c573f92e4d0193502803'
MAIN,MODEL=0x82000000,0x82100000
GOBJ,FIGHTER,FP=0x81700000,0x81700200,0x81701000
BATTLE,GROUND,SOBJ=0x81703000,0x81704000,0x81710000
INTERFACE=0x80131580
# Deliberately distinct stage-color fixture inputs, not a costume-color claim.
COLORS=((207,53,41),(71,127,211),(223,181,67),(51,173,109))


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def encoded(value):return (json.dumps(value,indent=2)+'\n').encode('utf-8')


def relocate(raw,head,base):
    value=bytearray(raw)
    for field in H._chain(raw,head):struct.pack_into('>I',value,field,base+H._target(raw,field))
    return value


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator sole existing lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();capture=a.capture.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every compiled HUD capture')
    out.mkdir(parents=True);result=dict(pass_all=False,rows=[],prototype_only=False,actual_compiled_File_resource_verified=False,GPU_output_verified=False,canonical_changed=False,binary_file_written=False);c=None
    def save():(out/'hud-draw-probe.json').write_bytes(encoded(result))
    try:
        build=read(capture/'build.json');source=capture/'source-inputs';view=guard(source)
        q=subject(view['proof'],'qualified253');fit=subject(view['proof'],'source_fit');prototype=subject(view['proof'],'native_prototype')
        manifest=read(source/'source-manifest.json');before={n:sha(source/n) for n in [*manifest['generated_files'],'source-manifest.json']}
        if len(before)!=(261 if manifest.get('own_menu_acting') else 255):raise ValueError('Actual captured255 source-HUD inputs required')
        rom_path=capture/'DrMundo-bonesaw-dosage.z64';symbols_path=capture/'symbols.log';PNG=source/'hud.png'
        if sha(rom_path)!=build['rom_sha256'] or sha(symbols_path)!=build['symbols_sha256'] or sha(PNG)!=PNG_SHA:raise ValueError('Actual captured ROM/symbols/HUD identities differ')
        rom=CompiledRom(rom_path);labels=symbols(symbols_path);table=SSBtbl.fromROM(N64(rom.data));own=labels['Character.DRMUNDO_character_struct'];kind=rom.fighter_id(own);main_id,model_id=rom.word(own),rom.word(own+0xC);attr=rom.word(own+0x60)
        raw_main=bytes(table[main_id].extract('data'));raw_model=bytes(table[model_id].extract('data'));profile=read(source/'profile.json')
        if raw_main!=(capture/'package/main.bin').read_bytes() or raw_model!=(capture/'package/character.bin').read_bytes() or attr!=profile['engine']['attribute_offset']:raise ValueError('Actual captured Main/model/attributes differ')
        source_main=(source/'main.bin').read_bytes();icons=H.HudIcons(source_main,profile['donor']['main']['table_head'],profile['donor']['main']['resource_head'],(source/'main_reqlist.txt').read_text(encoding='utf-8').splitlines(True))
        if not icons.ok:raise ValueError(icons.reason)
        sprite=H._read_sprite(raw_model,icons.emblem_sprite);bitmap=H._read_bitmap(raw_model,sprite['bitmap']);start=bitmap['buf'];length=bitmap['w_img']*bitmap['h']//2
        if (sprite['w'],sprite['h'],sprite['fmt'],sprite['siz'],bitmap['w_img'],length)!=(30,20,4,0,32,320):raise ValueError('Actual own HUD layout differs from accepted target')
        # Reproduce the original identity processor from precisely the same
        # protected raw inputs, excluding this explicitly new HUD input only.
        # The pinned old native model hash rejects any missing/extra input.
        with tempfile.TemporaryDirectory(prefix='mundo-before-source-hud-') as folder:
            old_inputs=Path(folder)
            for name in ['config.yaml','main.bin','main_reqlist.txt','character.bin',*[p.name for p in source.glob('stock*.png')]]:
                shutil.copyfile(source/name,old_inputs/name)
            old_model,old_identity=expected_body_with_identity(old_inputs)
        expected,new_identity=expected_body_with_identity(source)
        if digest(old_model)!=prototype['old_processed_model_sha256'] or digest(expected)!=prototype['temporary_processed_model_sha256'] or raw_model!=expected:raise ValueError('Actual compiled model differs from exact old/new canonical identity processors')
        temporary=bytearray(raw_model) # Already compiled pixels; never replace them here.
        changed=[i for i,(x,y) in enumerate(zip(old_model,raw_model)) if x!=y]
        if len(old_model)!=len(raw_model) or not changed or any(not start<=i<start+length for i in changed) or old_model[:start]!=raw_model[:start] or old_model[start+length:]!=raw_model[start+length:]:raise ValueError('Compiled changes escape the exact existing320-byte HUD texture')
        if old_identity['expected_main_external_fields']!=new_identity['expected_main_external_fields']:raise ValueError('HUD changed the native Main dependency chain')
        levels=H._unpack4(raw_model[start:],bitmap['w_img'],bitmap['w'],bitmap['h']);full=[]
        for row in levels:full.extend(row+[0,0])
        packed=bytes((full[i]<<4)|full[i+1] for i in range(0,len(full),2))
        # Independently decoded unswapped I4 from the accepted source-fit study.
        if digest(packed)!='166593ef3af32723515f20fb6c69d85eeceb2e0e5c17b5d98bd739a858f69add':raise ValueError('Actual compiled I4 pixels differ from the accepted source face')
        main=relocate(raw_main,table[main_id].tbl,MAIN);model=relocate(temporary,table[model_id].tbl,MODEL);fields=H._chain(raw_main,table[main_id].res);dependencies=[v[0] for v in struct.iter_unpack('>H',table[main_id].idx)]
        if len(fields)!=len(dependencies):raise ValueError('Actual complete Main/reqlist chain differs')
        for field,file in zip(fields,dependencies):
            if file==model_id:struct.pack_into('>I',main,field,MODEL+H._target(raw_main,field))
        ftsprites=H._target(raw_main,attr+0x340);hud=MODEL+H._target(raw_main,ftsprites+8)
        if hud!=MODEL+icons.emblem_sprite or main[attr+0x340:attr+0x344]!=(MAIN+ftsprites).to_bytes(4,'big'):raise ValueError('Actual own FTSprites/emblem relocation differs')
        hook=labels['DragonKingHUD.hide_series_logo_']
        if rom.word(0x8010F50C)!=0x0C000000|((hook>>2)&0x3FFFFFF):raise ValueError('Actual native hide call target differs')
        def fixture(port,hide):
            cpu=Mips(rom);cpu.map(MAIN,main);cpu.map(MODEL,model);cpu.map(GOBJ,bytes(0x88));cpu.map(FIGHTER,bytes(0x88));cpu.map(FP+0x9C8,(MAIN+attr).to_bytes(4,'big'));cpu.map(BATTLE,bytes(0x1F0));cpu.map(GROUND,bytes(0x60));cpu.map(INTERFACE,bytes(16));cpu.map(SOBJ,bytes(0x6C));cpu.map(0x800A50E8,BATTLE.to_bytes(4,'big'));cpu.map(0x80131300,GROUND.to_bytes(4,'big'))
            for i,color in enumerate(COLORS):
                for j,v in enumerate(color):cpu.write(GROUND+0x50+i*3+j,v,1)
            cpu.write(INTERFACE+8,0x8012EC38);cpu.write(INTERFACE+0xC,210,2);cpu.write(GOBJ+0x84,port);cpu.write(GOBJ+0x74,SOBJ);cpu.write(FIGHTER+0x84,FP);cpu.write(BATTLE+port*0x74+0x78,FIGHTER);cpu.write(BATTLE+port*0x74+0x28,port,1)
            for name,value in (('VsRemixMenu.vs_mode_flag',0),('Toggles.entry_dragon_king_hud',hide)):
                address=labels[name]+(4 if name.startswith('Toggles.') else 0);cpu.map(address,rom.block(address,4));cpu.write(address,value)
            cpu.hooks=[];ordinary=cpu.ordinary
            def trace(pc):
                if pc==hook:cpu.hooks.append(pc)
                return ordinary(pc)
            cpu.ordinary=trace;return cpu
        for port,hide,null in [(i,2,False) for i in range(4)]+[(0,1,False),(0,2,True)]:
            c=fixture(port,hide);allocations=[]
            def make(cpu):
                if (cpu.r[4],cpu.r[5],cpu.r[31])!=(GOBJ,hud,0x8010F50C):raise ValueError('Native own HUD constructor ABI differs')
                memory,offset=cpu.region(SOBJ+0x10,0x44);memory[offset:offset+0x44]=model[icons.emblem_sprite:icons.emblem_sprite+0x44];cpu.r[2]=SOBJ;allocations.append(hud)
            c.traps[0x800CCFDC]=make;c.r[2]=FP;c.r[17]=GOBJ;c.r[30]=port;c.r[21]=port*0x74;c.f[20]=float_word(.5)
            if null:c.write(MAIN+attr+0x340,0)
            c.run(0x8010F4C4,stop_at=0x8010F650 if null else 0x8010F660,limit=20000)
            if null:
                if allocations or c.hooks:raise ValueError('Actual NULL guard reached a constructor/hook')
                result['rows'].append(dict(port=port,NULL_control=True,actual_native_NULL_guard=True,unrelated_fallback_constructor_executed=False));continue
            if allocations!=[hud] or c.hooks!=[hook]:raise ValueError('Native own HUD/hide hook did not execute exactly once')
            width,height=c.read(SOBJ+0x14,2),c.read(SOBJ+0x16,2);scale=struct.unpack('>f',rom.block(0x8012EC78+port*4,4))[0];rgb=[c.read(SOBJ+0x28+i,1) for i in range(3)]
            xbase=struct.unpack('>i',rom.block(0x8012EC38+port*4,4))[0];xoff=struct.unpack('>i',rom.block(0x8012EC58+port*4,4))[0];yoff=struct.unpack('>i',rom.block(0x8012EC68+port*4,4))[0]
            # Native width is cached before the hide hook zeroes SObj.width.
            expected_xy=(float(int(xbase-30*scale*.5+xoff)),float(int(210-20*scale*.5+yoff)))
            if (width,height)!=(0 if hide==1 else 30,20) or (c.float_at(SOBJ+0x18),c.float_at(SOBJ+0x1C))!=(scale,scale) or rgb!=list(COLORS[port]) or c.read(SOBJ+0x24,2)!=0x201 or (c.float_at(SOBJ+0x58),c.float_at(SOBJ+0x5C))!=expected_xy:raise ValueError('Actual scale/tint/position/hide fields differ')
            result['rows'].append(dict(port=port,hide_fixture_setting=hide,native_file_dimensions=[30,20],actual_SObj_dimensions=[width,height],actual_native_scale=[scale,scale],stage_RGB_fixture=list(COLORS[port]),actual_native_copied_RGB=rgb,position=list(expected_xy),cached_pre_hide_width=30,actual_hook=hex(hook)))
        if len(result['rows'])!=6:raise ValueError('Four ordinary +hide+NULL controls required')
        if any(sha(source/n)!=h for n,h in before.items()) or sha(PNG)!=PNG_SHA:raise ValueError('Read-only probe changed source/art')
        result.update(pass_all=True,actual_compiled_File_resource_verified=True,helper_sha256=sha(__file__),qualified253_receipt_sha256=QUAL_SHA,captured255_manifest_sha256=sha(source/'source-manifest.json'),decoded_native_I4_sha256=digest(packed),rom_sha256=sha(rom_path),symbols_sha256=sha(symbols_path),fighter_id=hex(kind),actual_Main_file=main_id,actual_model_file=model_id,source_review_sha256=REVIEW_SHA,input_png_sha256=PNG_SHA,HUD_buffer_start=start,HUD_buffer_bytes=320,only_allowed_texture_bytes_changed=changed,old_processed_model_sha256=digest(old_model),actual_compiled_model_sha256=digest(raw_model),Main_headers_pointers_reqlist_unchanged=True,all_non_HUD_geometry_palette_bytes_exact=True,
                      boundaries=['Actual fresh captured255 source/Main/model/File and accepted source-derived I4 pixels verified','Old canonical identity processor is reconstructed from protected raw inputs and pinned old native model hash; all non-HUD bytes remain exact','Actual native emblem/hide/NULL branch and own relocated fresh Main/model execute','Bounded UI/stage-color setup and SObj constructor copy are explicit; GPU allocation/render/output omitted','Core217 resources/native callbacks/heap/boot are separately required; no manual gameplay claim'],live_gameplay_verified=False);save();print(json.dumps(dict(pass_all=True,controls=6,output=str(out/'hud-draw-probe.json'))))
    except BaseException:
        result.update(error=traceback.format_exc(),error_context=None if c is None else dict(pc=hex(c.pc),ra=hex(c.r[31]),args=[hex(v) for v in c.r[4:8]]));save();raise


if __name__=='__main__':main()
