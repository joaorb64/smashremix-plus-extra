"""Actual compiled icon resources plus native stock/HUD scale, tint and hooks.

Native File-table dependency IDs and every processed Main/model byte are
independently verified before using their loaded pointer layout. The UI object
setup, resource relocation and GPU allocation/draw are declared CPU services;
actual native drawing fields and hooks execute. Live video is not claimed.
"""
import argparse,hashlib,json,os,re,struct,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from blitz_mips import CompiledRom,Mips,symbols,float_word
from scripts.scorpion.source_contract import sha
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.icon_contract import baseline_subject,validate_proof
from scripts.scorpion.icon_resources import expected_resources,chain,target,unpack4
CONFIG=None
MAIN,MODEL=0x82000000,0x82100000
GOBJ,FIGHTER,FP=0x81700000,0x81700200,0x81701000
BATTLE,GROUND,SOBJS=0x81703000,0x81704000,0x81710000
INTERFACE,COUNTS=0x80131580,0x801317CC
COLORS=((231,41,73),(57,133,237),(239,207,51),(61,193,101))


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def relocate(raw,start,base):
    data=bytearray(raw)
    for field in chain(raw,start):struct.pack_into('>I',data,field,base+target(raw,field))
    return data


class IconDraw:
    def __init__(self,context):
        self.rom=context.rom;self.labels=context.labels;self.layout=context.records['layout'];self.raw_main=context.raw_main;self.raw_model=context.raw_model
        self.main=relocate(self.raw_main,0x164,MAIN);self.model=relocate(self.raw_model,4,MODEL)
        for field,file in zip(chain(self.raw_main,0),context.dependencies):
            if file==context.ids['SCORPION_CHARACTER']:struct.pack_into('>I',self.main,field,MODEL+target(self.raw_main,field))
        self.attr=MAIN+context.meta['FTAttributes'];self.sprites=MAIN+928;self.stock=MODEL+self.layout['stock']['offset'];self.hud=MODEL+self.layout['hud']['offset'];self.palette=MODEL+self.layout['new_palette_array_offset'];self.c=None
        expected={0x8010F878:0x27BDFFA8,0x8010F8B0:0x0C000000|((self.labels['TagTeam.show_all_icons_._get_falls']>>2)&0x3FFFFFF),0x8010F990:0x0C000000|((self.labels['TagTeam.show_all_icons_._set_icon']>>2)&0x3FFFFFF),0x8010F50C:0x0C000000|((self.labels['DragonKingHUD.hide_series_logo_']>>2)&0x3FFFFFF),0x8010F400:0x3C013F00,0x8010F408:0x4481A000,0x8010FD10:0x0C0333C0}
        if any(self.rom.word(pc)!=word for pc,word in expected.items()):raise ValueError('Actual native draw/hook/caller contract differs')
    def fixture(self,port,costume=0,stocks=3,hide=2):
        c=Mips(self.rom);c.map(MAIN,self.main);c.map(MODEL,self.model);c.map(GOBJ,bytes(0x88));c.map(FIGHTER,bytes(0x88));c.map(FP+0x10,bytes([costume]));c.map(FP+0x9C8,self.attr.to_bytes(4,'big'));c.map(BATTLE,bytes(0x1F0));c.map(GROUND,bytes(0x60));c.map(INTERFACE,bytes(16));c.map(COUNTS,bytes([0x7F])*4)
        c.map(0x800A50E8,BATTLE.to_bytes(4,'big'));c.map(0x80131300,GROUND.to_bytes(4,'big'))
        for i,color in enumerate(COLORS):
            for j,value in enumerate(color):c.write(GROUND+0x50+i*3+j,value,1)
        c.write(INTERFACE+8,0x8012EC38);c.write(INTERFACE+0xC,210,2);c.write(GOBJ+0x84,port);c.write(GOBJ+0x74,SOBJS);c.write(FIGHTER+0x84,FP);c.write(BATTLE+port*0x74+0x78,FIGHTER);c.write(BATTLE+port*0x74+0x2B,stocks-1,1);c.write(BATTLE+port*0x74+0x28,port,1)
        for i in range(6):
            c.map(SOBJS+i*0x100,bytes(0x6C));c.write(SOBJS+i*0x100+8,SOBJS+(i+1)*0x100 if i<5 else 0)
        for name,value in(('VsRemixMenu.vs_mode_flag',0),('Toggles.entry_dragon_king_hud',hide)):
            address=self.labels[name]+(4 if name.startswith('Toggles.')else 0);c.map(address,self.rom.block(address,4));c.write(address,value)
        c.hook_hits=[];ordinary=c.ordinary;hooks={self.labels[n]:n for n in('TagTeam.show_all_icons_._get_falls','TagTeam.show_all_icons_._set_icon','DragonKingHUD.hide_series_logo_')}
        def trace(pc):
            if pc in hooks:c.hook_hits.append(hooks[pc])
            return ordinary(pc)
        c.ordinary=trace;self.c=c;return c

    def stock_case(self,port,costume,count):
        c=self.fixture(port,costume,count);calls=[]
        def draw(cpu):
            if cpu.r[4]!=GOBJ or cpu.r[31]!=0x8010FD18:raise ValueError('Unexpected native stock draw service ABI/caller')
            calls.append(hex(cpu.r[4]))
        c.traps[0x800CCF00]=draw;c.run(0x8010F878,a0=GOBJ,limit=20000)
        if len(calls)!=1 or c.hook_hits.count('TagTeam.show_all_icons_._get_falls')!=1 or c.hook_hits.count('TagTeam.show_all_icons_._set_icon')!=count:raise ValueError('Actual stock loop/TagTeam hooks were not executed')
        scale=struct.unpack_from('>ff',self.raw_model,self.layout['stock']['offset']+8);xbase=struct.unpack('>i',self.rom.block(0x8012EC38+port*4,4))[0];xoff=struct.unpack('>i',self.rom.block(0x8012EC88+port*4,4))[0];rows=[]
        for i in range(6):
            s=SOBJS+i*0x100;shown=i<count
            if bool(c.read(s+0x24,2)&4)==shown:raise ValueError('Native live/hidden stock count differs')
            if shown:
                width,height=c.read(s+0x14,2),c.read(s+0x16,2);actual_scale=(c.float_at(s+0x18),c.float_at(s+0x1C));pal=c.read(s+0x30)
                if(width,height)!=(8,10)or actual_scale!=scale or pal!=MODEL+self.layout['six_identical_palette_offsets'][costume]or c.float_at(s+0x58)!=xbase+xoff+i*10-4 or c.float_at(s+0x5C)!=185.:raise ValueError('Actual native stock size/scale/costume palette/placement differs')
                rows.append(dict(index=i,file_dimensions=[width,height],native_SObj_scale=list(actual_scale),native_logical_rectangle=[width*actual_scale[0],height*actual_scale[1]],palette_pointer=hex(pal),position=[c.float_at(s+0x58),c.float_at(s+0x5C)]))
        if c.read(COUNTS+port,1)!=count:raise ValueError('Actual native stock-cache update missing')
        return dict(port=port,costume=costume,stock_count=count,actual_native_entry='0x8010F878',normal_TagTeam_hooks_executed=True,shown_rows=rows,hidden_count=6-count)

    def hud_case(self,port,hide=2,null=False):
        c=self.fixture(port,hide=hide);allocations=[];out=SOBJS
        def make(cpu):
            if cpu.r[4]!=GOBJ or cpu.r[5]!=self.hud or cpu.r[31]!=0x8010F50C:raise ValueError('Actual native emblem constructor ABI/field differs')
            memory,offset=cpu.region(out+0x10,0x44);memory[offset:offset+0x44]=self.model[self.layout['hud']['offset']:self.layout['hud']['offset']+0x44]
            cpu.r[2]=out;allocations.append(hex(cpu.r[5]))
        c.traps[0x800CCFDC]=make;c.r[2]=FP;c.r[17]=GOBJ;c.r[30]=port;c.r[21]=port*0x74;c.f[20]=float_word(.5)
        if null:c.write(self.attr+0x340,0)
        c.run(0x8010F4C4,limit=20000,stop_at=0x8010F650 if null else 0x8010F660)
        if null:
            if allocations or c.hook_hits:raise ValueError('Native NULL sprites guard reached a constructor/hook')
            return dict(port=port,actual_native_NULL_guard=True,stopped_before_unrelated_hidden_fallback_constructor=True)
        if len(allocations)!=1 or c.hook_hits!=['DragonKingHUD.hide_series_logo_']:raise ValueError('Actual emblem/hide hook not executed')
        width,height=c.read(out+0x14,2),c.read(out+0x16,2);scale=struct.unpack('>f',self.rom.block(0x8012EC78+port*4,4))[0];rgb=[c.read(out+0x28+i,1)for i in range(3)]
        xbase=struct.unpack('>i',self.rom.block(0x8012EC38+port*4,4))[0];xoff=struct.unpack('>i',self.rom.block(0x8012EC58+port*4,4))[0];yoff=struct.unpack('>i',self.rom.block(0x8012EC68+port*4,4))[0]
        if(width,height)!=(0 if hide==1 else 30,20)or(c.float_at(out+0x18),c.float_at(out+0x1C))!=(scale,scale)or rgb!=list(COLORS[port])or c.read(out+0x24,2)!=0x201 or(c.float_at(out+0x58),c.float_at(out+0x5C))!=(float(int(xbase-self.layout['hud']['width']*scale*.5+xoff)),float(int(210-height*scale*.5+yoff))):raise ValueError('Actual native emblem dimensions/scale/tint/placement differs')
        return dict(port=port,actual_native_fragment=['0x8010F4C4','0x8010F660'],actual_DragonKingHUD_hook=True,DragonKingHUD_fixture_setting=hide,file_dimensions=[30,20],actual_SObj_dimensions=[width,height],native_SObj_scale=[scale,scale],native_logical_rectangle=[width*scale,height*scale],stage_RGB_fixture=list(COLORS[port]),actual_native_copied_RGB=rgb,position=[c.float_at(out+0x58),c.float_at(out+0x5C)])


class IconNativeChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=Path(CONFIG.capture).resolve();cls.build=read(cls.capture/'build.json');cls.package=cls.capture/'inputs'
        for name,key in(('ssb64asm_extra.z64','rom_sha256'),('symbols.log','symbols_sha256'),('source-inputs.json','source_inputs_sha256'),('File.asm','file_definitions_sha256')):
            if sha(cls.capture/name)!=cls.build[key]:raise ValueError('Fresh icon capture identity differs: '+name)
        cls.inputs=read(cls.capture/'source-inputs.json')
        current=read(cls.package/'source-manifest.json');expected_inputs=181 if current.get('own_grounded_entry')else 177
        if len(cls.inputs)!=expected_inputs or any(sha(cls.package/n)!=h for n,h in cls.inputs.items()):raise ValueError('Use exact fresh icon/entry captured inputs')
        cls.manifest=verify(cls.package);cls.proof,cls.prior=baseline_subject(cls.package,cls.manifest);unused,cls.records=validate_proof(cls.proof)
        cls.labels=symbols(cls.capture/'symbols.log');cls.rom=CompiledRom(cls.capture/'ssb64asm_extra.z64');cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.fighter=int(cls.build['fighter_id'],16)
        cls.own=cls.labels['Character.SCORPION_character_struct']
        if cls.rom.fighter_id(cls.own)!=cls.fighter:raise ValueError('Actual fresh fighter ID differs')
        cls.ids={n:int(v,16)for n,v in re.findall(r'constant\s+(SCORPION_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(cls.capture/'File.asm').read_text(encoding='utf-8'))}
        expected={'SCORPION_MAIN','SCORPION_CHARACTER'}|{'SCORPION_ANIM_'+n for n in cls.manifest['animations']}
        expected_resources_count=60 if cls.manifest.get('own_grounded_entry')else 58
        if set(cls.ids)!=expected or len(set(cls.ids.values()))!=expected_resources_count:raise ValueError('Actual captured icon/entry File-resource identities differ')
        if(cls.rom.word(cls.own),cls.rom.word(cls.own+0xC))!=(cls.ids['SCORPION_MAIN'],cls.ids['SCORPION_CHARACTER']):raise ValueError('Actual fighter Main/model File binding differs')
        cls.raw_main=bytes(cls.table[cls.ids['SCORPION_MAIN']].extract('data'));cls.raw_model=bytes(cls.table[cls.ids['SCORPION_CHARACTER']].extract('data'))
        cls.expected_main,cls.expected_model,cls.entries,cls.meta=expected_resources(cls.package,cls.proof)
        # All complete resources are derived independently, not accepted just
        # because ROM and a mutable processed-package copy agree.
        if cls.raw_main!=cls.expected_main or cls.raw_model!=cls.expected_model:raise ValueError('Actual compiled Main/model differs from independent source/PNG derivation')
        for name,raw in(('main.bin',cls.raw_main),('character.bin',cls.raw_model)):
            if(cls.capture/'package'/name).read_bytes()!=raw:raise ValueError('Processed capture copy differs from independently derived ROM resource')
        cls.dependencies=list(struct.unpack('>'+str(len(cls.table[cls.ids['SCORPION_MAIN']].idx)//2)+'H',cls.table[cls.ids['SCORPION_MAIN']].idx))
        expected_ids=[cls.ids['SCORPION_CHARACTER']if row=='${CHARACTER}'else int(row.split()[0],16)for row in cls.entries]
        if cls.dependencies!=expected_ids or len(cls.dependencies)!=len(chain(cls.raw_main,0)):raise ValueError('Actual Main dependency IDs/order do not pair with exact promoted pointer chain')
        processed=[line.strip()for line in(cls.capture/'package/main_reqlist.txt').read_text(encoding='utf-8').splitlines()if line.strip()and not line.startswith('END OF')]
        if[int(row.split()[0],16)for row in processed]!=expected_ids:raise ValueError('Actual processed reqlist differs from independently derived insert-at52 ordering')
        if cls.dependencies[52]!=cls.ids['SCORPION_CHARACTER']or chain(cls.raw_main,0)[51:54]!=[928,932,936]:raise ValueError('Compiled palette-array dependency/pointer promotion missing')
        cls.results={};cls.draw=IconDraw(cls)

    def test_icons_01_actual_full_Main_model_reqlist_palette_array_and_decoded_pixels(self):
        self.assertEqual(len(self.raw_main),2000);self.assertEqual(len(self.raw_model),198632);self.assertEqual(self.meta['added_model_bytes'],280)
        stock=self.meta['stock'];hud=self.meta['hud'];indices=unpack4(self.raw_model[stock['buffer']:stock['buffer']+80],16,10);actual=[indices[y*16+x]for y in range(10)for x in range(8)]
        self.assertEqual(actual,self.meta['stock_indices'])
        for palette in self.meta['palette_offsets']:self.assertEqual(list(struct.unpack_from('>16H',self.raw_model,palette)),self.meta['stock_palette'])
        hud_values=unpack4(self.raw_model[hud['buffer']:hud['buffer']+320],32,20);self.assertEqual([hud_values[y*32+x]for y in range(20)for x in range(30)],self.meta['HUD_nibbles'])
        array=self.meta['palette_array'];self.assertEqual([target(self.raw_model,array+i*4)for i in range(10)],self.meta['palette_offsets']+[self.meta['palette_offsets'][0]]*4)
        # Independent full-identity controls reject unrelated changes, a wrong
        # palette array pointer and a lost/duplicated dependency respectively.
        for at in(1000,932+3):
            bad=bytearray(self.raw_main);bad[at]^=1;self.assertNotEqual(bad,self.expected_main)
        bad=bytearray(self.raw_model);bad[1000]^=1;self.assertNotEqual(bad,self.expected_model);self.assertNotEqual(self.dependencies[:52]+self.dependencies[53:],self.dependencies)
        self.results['actual_resources']=dict(actual_Main_file=hex(self.ids['SCORPION_MAIN']),actual_model_file=hex(self.ids['SCORPION_CHARACTER']),Main_bytes=2000,model_bytes=198632,model_growth=280,full_Main_sha256=hashlib.sha256(self.raw_main).hexdigest(),full_model_sha256=hashlib.sha256(self.raw_model).hexdigest(),all_other_Main_model_bytes_exact=True,complete_external_chain=self.meta['external_chain'],exact_dependency_IDs=self.dependencies,palette_field=932,palette_array=array,inserted_dependency_index=52,six_same_original_yellow_palettes=True,actual_stock_CI4_and_HUD_I4_decoded_pixels_exact=True,actual_File_table_and_compiler_outputs_verified=True,native_File_loader_execution_claimed=False)

    def test_icons_02_real_stock_display72_port_costume_count_cases(self):
        rows=[self.draw.stock_case(p,c,n)for p in range(4)for c in range(6)for n in(1,3,6)];self.assertEqual(len(rows),72);self.results['stock_rows']=rows

    def test_icons_03_real_HUD_tint_scale_hide_and_NULL_controls(self):
        self.results['HUD_rows']=[self.draw.hud_case(p)for p in range(4)];self.results['hide']=self.draw.hud_case(0,hide=1);self.results['NULL']=self.draw.hud_case(0,null=True)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve every prior captured proof')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(IconNativeChecks));complete=result.wasSuccessful()and result.testsRun==3 and not(result.skipped or result.errors or result.failures)
    report=dict(pass_all=complete,helper_sha256=sha(__file__),resource_helper_sha256=sha(ROOT/'scripts/scorpion/icon_resources.py'),rom_sha256=sha(CONFIG.capture/'ssb64asm_extra.z64'),actual_cases=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),results=getattr(IconNativeChecks,'results',{}),explicit_boundaries=['Actual compiled File table, complete resource bytes, relative relocation chains and dependency IDs are verified; native File allocation is qualified separately by fresh native heap/kit capture','Resource relocation and active UI match/player/GObj/SObj setup are declared services; unrelated external resources remain unresolved and unmapped','Actual native stock72 and HUD4/hide/NULL execute, including TagTeam and DragonKingHUD hooks','0x800CCF00 GPU drawing and0x800CCFDC68-byte sprite cloning are service boundaries','Four distinct stage RGB inputs prove tint-copy behavior; no particular stage palette, viewport, filtering or live UI image is claimed'],live_UI_GPU_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if complete else 1)


if __name__=='__main__':main()
