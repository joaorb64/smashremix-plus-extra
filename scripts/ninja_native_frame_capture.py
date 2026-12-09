"""Read-only native ninja frame capture with fresh matching Boot sizing.

Run through heavy_resource.py. ROM I/O, audio/controller/kernel submission are
explicit boundaries. No emulator input or source/model mutation is performed.
The frame dump flattens actual mapped RAM in native memory precedence order.
"""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,sys
r=Path.cwd();sys.path[:0]=[str(r),str(r/'tests')]
p=argparse.ArgumentParser();p.add_argument('--fighter',choices=('SubZero','Scorpion'),required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--rom',type=Path,default=r/'artifacts/full-roster-stability-20261129-r3/EXTRA28-STABLE3-SRAM96.z64');a=p.parse_args()
assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
from tests.test_css_preview_runtime import CssRom
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table
subject=CssRom(a.rom);subject_sha=hashlib.sha256(subject.data).hexdigest()
labels=symbols(a.rom.parent/'symbols.log');ft=labels['Character.'+a.fighter.upper()+'_character_struct']
compiled_model=bytes(compiled_file_table(subject)[subject.word(ft+0xC)].extract('data'))
if subject_sha!='901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5':
    processed=a.rom.parent/('processed-'+a.fighter)/'character.bin'
    assert processed.read_bytes()==compiled_model,'Matching whole processed model required'
    proof=r/'extra_characters'/a.fighter/'render_source/alpha-edge-profile.json'
    if proof.exists():
        for row in json.loads(proof.read_bytes())['patches']:
            assert compiled_model[row['offset']:row['offset']+8].hex()==row['after']
source=r/'scripts/subzero/probe_native_display_v7.py'
spec=importlib.util.spec_from_file_location('native_frame_capture',source);g=importlib.util.module_from_spec(spec);sys.modules[spec.name]=g;spec.loader.exec_module(g)
def frame_dump(q,rom,roots,out,selected,context):
 flat=bytearray(0x800000)
 for address,data in q.regions:
  begin=max(address,0x80000000);end=min(address+len(data),0x80800000)
  if begin<end:flat[begin-0x80000000:end-0x80000000]=data[begin-address:end-address]
 name=f'frame-{int(selected)}-{context}'
 (out/(name+'.ram')).write_bytes(flat);(out/'header.bin').write_bytes(rom.data[:64])
 data=dict(task_roots=roots,ucodes=[[q.read(0x8003B6EC+i*8+j*4)for j in range(2)]for i in range(10)],
  native_ucode_selector=[q.read(0x80046624,2),q.read(0x80046626,2),q.read(0x80046628,2)],
  video=[q.read(at)for at in (0x80046674,0x80046678,0x8004667C,0x80046688,0x8004668C,0x80046690)],
  native_RAM_sha256=hashlib.sha256(flat).hexdigest(),native_driver_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),fighter=a.fighter,
  ROM_sha256=subject_sha,compiled_model_sha256=hashlib.sha256(compiled_model).hexdigest(),
  frame_capture_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 (out/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
g.frame_dump=frame_dump
def guard_body_source(package,protected):
    authority=(r/'artifacts/subzero/appearance-runtime-20261206/native-display-v6/native-display.json' if a.fighter=='SubZero' else r/'artifacts/scorpion/native-display-diagnosis-20261206-v4/native-display.json')
    old=json.loads(authority.read_bytes())['source_package_RAW']
    compare=protected
    if (package/'render_source/alpha-edge-profile.json').is_file():
        from scripts.ninja_alpha_edge import guard
        compare={n:hashlib.sha256(b).hexdigest()for n,b in guard(package)['old'].items()}
    for name in ('character.bin','main.bin','profile.json','config.yaml'):
        assert compare[name]==old[name],('Historical body authority changed',a.fighter,name)
    if (package/'render_source/alpha-edge-profile.json').is_file():return
    if a.fighter=='SubZero':
        from scripts.subzero.ground_compact_public_contract_v1 import guard
        guard(package)
    else:
        from scripts.scorpion.verify_specials import verify
        verify(package)
g.guard_body_source=guard_body_source
text=source.read_text().replace("assert sha(rompath)==receipt['rom_sha256']=='901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5'","assert sha(rompath)==receipt['rom_sha256']").replace("assert len(protected)==95 and protected==json.loads(parent_v6.read_bytes())['source_package_RAW']",'guard_body_source(package,protected)')
text=text.replace("data,at=q.region(start,end-start);data[at:at+end-start]=(old/'revised-animation-sizes.bin').read_bytes()","q.run(0x800D6FE0,limit=30000000)")
text=text.replace('q.traps[0x804A2C40]=lambda c:None',"q.traps[labels['BGM.alt_menu_music_']]=lambda c:None")
tree=ast.parse(text);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
class Modify(ast.NodeTransformer):
 def visit_Constant(self,node):
  if isinstance(node.value,str):
   node.value=node.value.replace('extra_characters/SubZero','extra_characters/'+a.fighter).replace('Character.SUBZERO_character_struct','Character.'+a.fighter.upper()+'_character_struct')
   if node.value=='SubZero':node.value=a.fighter
  return node
 def visit_Assign(self,node):
  if any(isinstance(t,ast.Name)and t.id=='trace'for t in node.targets)and isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Name)and node.value.func.id=='trace_draw':
   return ast.parse('frame_dump(q,rom,task_roots,out,selected,context)').body+[node]
  return self.generic_visit(node)
fn=Modify().visit(fn);exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(source)+'::<RAM capture only>','exec'),g.__dict__)
sys.argv=[str(source),'--rom',str(a.rom),'--output-dir',str(a.output)];g.main()
