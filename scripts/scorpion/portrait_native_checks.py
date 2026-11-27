"""Captured actual0A05/CSS portrait and four native white-flash paths.

Active UI layout/sprite-object setup and sprite/GPU allocation are explicit
fixture services. Actual compiled footer selection, flash stride, position,
flags and scale copying execute. This is CPU/texture evidence, not live UI.
"""
import argparse,hashlib,json,os,struct,sys,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from PIL import Image
from SSB import N64,SSBtbl
from blitz_mips import CompiledRom,Mips,symbols,float_word
from scripts.scorpion.source_contract import sha
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.portrait_contract import baseline_subject,validate_proof,validate_png

CONFIG=None
SCREENS={
    'versus':(0x80136524,0x801365BC,0x1347A4,0x3C),
    'training':(0x80134104,0x8013419C,0x1436E4,0x3C),
    'one-player':(0x80135A84,0x80135B1C,0x13DC84,0x2C),
    'bonus':(0x801349A4,0x80134A3C,0x14A9D4,0x2C)}


class PortraitRom(CompiledRom):
    @staticmethod
    def offset(address):
        for start,end,physical,stack_offset in SCREENS.values():
            if start<=address<end:return physical+address-start
        return CompiledRom.offset(address)


def texels(data,css_offset):
    header=css_offset-16
    if struct.unpack_from('>HH',data,header)!=(32,32)or data[header+13]!=32 or struct.unpack_from('>HH',data,header+20)!=(32,32):raise ValueError('Compiled native portrait header dimensions differ')
    start=struct.unpack_from('>H',data,header+10)[0]*4
    raw=data[start:start+2048]
    if len(raw)!=2048:raise ValueError('Compiled native portrait texels truncated')
    # Independent inverse of the native odd-row 4-byte half swap.
    restored=bytearray()
    for row in range(32):
        line=raw[row*64:(row+1)*64]
        if row&1:line=b''.join(line[i+4:i+8]+line[i:i+4]for i in range(0,64,8))
        restored.extend(line)
    return bytes(restored),dict(struct_offset=header,css_offset=css_offset,texel_offset=start,width=32,height=32)


class PortraitNativeChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture=Path(CONFIG.capture).resolve();cls.build=json.loads((cls.capture/'build.json').read_text(encoding='utf-8'));cls.package=cls.capture/'inputs'
        for name,key in(('ssb64asm_extra.z64','rom_sha256'),('symbols.log','symbols_sha256'),('source-inputs.json','source_inputs_sha256'),('File.asm','file_definitions_sha256')):
            if sha(cls.capture/name)!=cls.build[key]:raise ValueError('Fresh portrait capture identity differs: '+name)
        cls.inputs=json.loads((cls.capture/'source-inputs.json').read_text(encoding='utf-8'))
        current=json.loads((cls.package/'source-manifest.json').read_text(encoding='utf-8'));expected_count=181 if current.get('own_grounded_entry')else 177 if current.get('own_stock_hud_icons')else 174
        if len(cls.inputs)!=expected_count or any(sha(cls.package/n)!=h for n,h in cls.inputs.items()):raise ValueError('Use exact fresh portrait/icon captured input inventory')
        cls.manifest=verify(cls.package);cls.proof,cls.prior=baseline_subject(cls.package,cls.manifest);unused,cls.records=validate_proof(cls.proof)
        if not cls.manifest.get('own_source_portrait'):raise ValueError('Actual portrait image layer missing')
        cls.labels=symbols(cls.capture/'symbols.log');cls.rom=PortraitRom(cls.capture/'ssb64asm_extra.z64');cls.fighter=int(cls.build['fighter_id'],16)
        if cls.rom.fighter_id(cls.labels['Character.SCORPION_character_struct'])!=cls.fighter:raise ValueError('Actual fresh fighter ID differs')
        cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.payload=bytes(cls.table[0xA05].extract('data'));cls.derived=cls.records['derived']['records'][0];cls.normal=cls.derived['headers'][0]['actual_CSS_texture_offset'];cls.flash=cls.normal+0x860
        baseline=Path(CONFIG.baseline).resolve();q=json.loads((baseline/'menu-qualification.json').read_text(encoding='utf-8'))
        if q!=cls.records['qualification']or sha(baseline/'ssb64asm_extra.z64')!=q['rom_sha256']:raise ValueError('Use exact qualified166 menu predecessor')
        cls.old_rom=PortraitRom(baseline/'ssb64asm_extra.z64');cls.old_labels=symbols(baseline/'symbols.log');cls.baseline_payload=bytes(SSBtbl.fromROM(N64(cls.old_rom.data))[0xA05].extract('data'));cls.results={}

    def test_portrait_01_full_actual0A05_normal_flash_headers_and_pixels(self):
        baseline=self.baseline_payload;actual=self.payload;derived=self.records['derived'];pixels=validate_png((self.package/'portrait.png').read_bytes())
        self.assertEqual(hashlib.sha256(baseline).hexdigest(),derived['captured_original_0A05_sha256']);self.assertEqual(hashlib.sha256(actual).hexdigest(),self.derived['appended_packet_sha256']);self.assertEqual(len(actual)-len(baseline),0x860*2)
        changed=[i for i,(a,b)in enumerate(zip(baseline,actual))if a!=b];self.assertEqual(changed,self.derived['baseline_changed_byte_indices']);self.assertEqual(changed,[199324,199325])
        self.assertEqual(self.normal,len(baseline)+8+2048+16);self.assertEqual(self.flash-self.normal,0x860)
        expected=b''.join((((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|(a!=0)).to_bytes(2,'big')for r,g,b,a in pixels);headers=[]
        for offset in(self.normal,self.flash):
            packed,header=texels(actual,offset);self.assertEqual(packed,expected);headers.append(header)
        self.assertEqual((self.capture/'package/portrait.png').read_bytes(),(self.package/'portrait.png').read_bytes());self.assertEqual((self.capture/'package/portrait_flash.png').read_bytes(),(self.package/'portrait.png').read_bytes())
        self.results['full_texture']=dict(actual0A05_sha256=hashlib.sha256(actual).hexdigest(),bytes=len(actual),old_prefix_changed_exactly=changed,pair_added_bytes=4288,headers=headers,normal_flash_RGBA5551_pixels_exact=True)

    def test_portrait_02_actual_CSS_character_cell_neighbors_scale_and_config(self):
        label='CharacterSelect.portrait_offset_by_character_table';address=self.labels[label];old_address=self.old_labels[label]
        length=self.labels['CharacterSelect.portrait_id_table_pointer']-address;self.assertEqual(length,self.old_labels['CharacterSelect.portrait_id_table_pointer']-old_address);self.assertEqual(length,98*4)
        actual=[self.rom.word(address+i*4)for i in range(length//4)];before=[self.old_rom.word(old_address+i*4)for i in range(length//4)]
        self.assertEqual(before[self.fighter],0x1078);self.assertEqual(actual[self.fighter],self.normal);self.assertEqual([i for i,(a,b)in enumerate(zip(actual,before))if a!=b],[self.fighter]);self.assertNotEqual(actual[self.fighter],actual[0])
        start=self.labels['CharacterSelect.draw_portraits_'];length=self.labels['CharacterSelect.draw_portraits_._end']-start;words=list(struct.unpack('>'+str(length//4)+'I',self.rom.block(start,length)));self.assertTrue(any(words[i:i+3]==[0x3C153F50,0x54800001,0x3C153F80]for i in range(len(words)-2)))
        self.assertEqual(self.manifest['config_sha256'],self.prior['config_sha256']);self.assertEqual(sha(self.package/'config.yaml'),self.records['qualified_inputs']['config.yaml'])
        self.results['CSS_binding']=dict(actual_cell_address=hex(address+self.fighter*4),fighter_id=hex(self.fighter),own_portrait_offset=self.normal,old_Mario_fallback=0x1078,other97_character_cells_exact=True,ordinary_scale=.8125,optional12CB_scale=1.,native_file_size=[32,32],display_sizes=[26,32],configuration_RAW_unchanged=True)

    def flash_case(self,screen,scale,*,fallback=False):
        start,end,physical,spoff=SCREENS[screen];c=Mips(self.rom);table=0x81700000;file=0x81800000;objects=0x81710000;output=0x81711000;slot=2;offset=0x1078 if fallback else self.normal
        c.map(table,struct.pack('>3I',0x1078,0x2138,offset));c.map(objects,bytes(0x700));c.map(output,bytes([0xA5])*0x100)
        for name,value in(('CharacterSelect.portrait_offset_table_pointer',table),('Render.file_pointer_1',file),('Render.file_pointer_2',0x81900000)):
            cell=self.labels[name];c.map(cell,self.rom.block(cell,4));c.write(cell,value)
        c.map(0x80046800+0x1B*4,objects.to_bytes(4,'big'))
        for i in range(3):
            obj=objects+i*0x100;image=objects+0x400+i*0x100;c.write(obj+0x20,objects+(i+1)*0x100);c.write(obj+0x74,image)
        image=objects+0x600
        fields={0x58:float_word(121.25),0x5C:float_word(62.5),0x18:float_word(scale),0x1C:float_word(scale)}
        for off,value in fields.items():c.write(image+off,value)
        c.write(image+0x24,0x1234,2);c.write(c.r[29]+spoff,0x81712000);c.r[16]=slot;calls=[]
        def allocate(cpu):
            self.assertEqual(cpu.r[4],0x81712000);self.assertEqual(cpu.r[5],file+offset+0x860);calls.append(dict(object=hex(cpu.r[4]),footer_pointer=hex(cpu.r[5])));cpu.r[2]=output
        c.traps[0x800CCFDC]=allocate;before=len(c.writes);c.run(start,limit=1000,stop_at=end)
        self.assertEqual(len(calls),1)
        for off,value in fields.items():self.assertEqual(c.read(output+off),value)
        self.assertEqual(c.read(output+0x24,2),0x1234);self.assertEqual(c.writes[before:],[(output+0x58,4),(output+0x5C,4),(output+0x24,2),(output+0x18,4),(output+0x1C,4)])
        return dict(screen=screen,actual_native_entry=hex(start),actual_ROM_patch_offset=hex(physical),scale=scale,flash_footer_pointer=calls[0]['footer_pointer'],normal_offset=offset,flash_offset=offset+0x860,position_flags_scale_copied_exact=True,only_expected_output_fields_written=True,deliberate_Mario_layout_control=fallback)

    def test_portrait_03_four_actual_flash_paths_copy_position_flags_and_scales(self):
        rows=[self.flash_case(screen,scale)for screen in SCREENS for scale in(.8125,1.)];control=self.flash_case('versus',.8125,fallback=True);self.assertNotEqual(control['flash_offset'],self.flash)
        self.results['flash_native']=dict(rows=rows,wrong_layout_positive_control=control,actual_native_service_boundary='0x800CCFDC sprite creation/GPU IO only; actual footer arithmetic and all5 copied fields execute',active_screen_layout_and_linked_sprite_setup_supplied=True,rendered_UI_not_claimed=True)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True);CONFIG=p.parse_args()
    if CONFIG.output.exists():raise FileExistsError('Preserve first capture proof/failure')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(PortraitNativeChecks);result=unittest.TextTestRunner(verbosity=2).run(suite);complete=result.wasSuccessful()and result.testsRun==3 and not(result.skipped or result.errors or result.failures)
    report=dict(pass_all=complete,helper_sha256=sha(__file__),rom_sha256=sha(CONFIG.capture/'ssb64asm_extra.z64'),actual_cases=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),results=getattr(PortraitNativeChecks,'results',{}),live_UI_GPU_verified=False)
    CONFIG.output.parent.mkdir(parents=True,exist_ok=True);CONFIG.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');raise SystemExit(0 if complete else 1)


if __name__=='__main__':main()
