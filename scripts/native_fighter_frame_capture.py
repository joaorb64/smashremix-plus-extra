"""Read-only humanoid fighter frame capture with matching compiled/source guards.

Run through heavy_resource.py. ROM I/O, audio/controller/kernel submission are
explicit boundaries. No emulator input or source/model mutation is performed.
The frame dump flattens actual mapped RAM in native memory precedence order.
"""
from pathlib import Path
import argparse,ast,hashlib,importlib.util,json,os,sys
r=Path.cwd();sys.path[:0]=[str(r),str(r/'tests')]
p=argparse.ArgumentParser();p.add_argument('--fighter',choices=('Skellington','Blitz','Boris'),required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--rom',type=Path,required=True)
p.add_argument('--source-package',type=Path,help='Exact captured source inputs; defaults to the canonical package')
p.add_argument('--observer',type=Path,help='Optional read-only diagnostic module with observe(context), after all four body captures')
a=p.parse_args()
assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
from tests.test_css_preview_runtime import CssRom
from tests.blitz_mips import symbols
from tests.css_native_files import compiled_file_table
subject=CssRom(a.rom);subject_sha=hashlib.sha256(subject.data).hexdigest()
labels=symbols(a.rom.parent/'symbols.log');ft=labels['Character.'+a.fighter.upper()+'_character_struct']
compiled_model=bytes(compiled_file_table(subject)[subject.word(ft+0xC)].extract('data'))
processed=a.rom.parent/('processed-'+a.fighter)/'character.bin'
assert processed.read_bytes()==compiled_model,'Matching whole processed model required'
source_receipt=json.loads((a.rom.parent/'package-before.json').read_bytes())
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
g._source_package=(a.source_package or r/'extra_characters'/a.fighter).resolve()
if a.observer:
    observer_path=a.observer.resolve()
    observer_raw=observer_path.read_bytes()
    observer_spec=importlib.util.spec_from_file_location('owned_native_pose_observer',observer_path)
    observer=importlib.util.module_from_spec(observer_spec);observer_spec.loader.exec_module(observer)
    def extra_observe(q,rom,labels,actor,fp,profile,out,report):
        assert observer_path.read_bytes()==observer_raw,'Observer changed during execution'
        result=observer.observe(dict(cpu=q,rom=rom,labels=labels,actor=actor,fp=fp,
            profile=profile,output=out,ROM_sha256=subject_sha,
            observer_sha256=hashlib.sha256(observer_raw).hexdigest()))
        assert observer_path.read_bytes()==observer_raw,'Observer changed during execution'
        report['additional_observation']=result
    g.extra_observe=extra_observe
def guard_body_source(package,protected):
    prefix='extra_characters/'+a.fighter+'/'
    required={name.replace('\\','/')[len(prefix):]:h for name,h in source_receipt.items()if name.replace('\\','/').startswith(prefix)}
    assert required and all(protected.get(n)==h for n,h in required.items()),'Source differs from matching compiled capture'
    assert hashlib.sha256((package/'character.bin').read_bytes()).hexdigest()==required['character.bin']

g.guard_body_source=guard_body_source
text=source.read_text().replace("assert sha(rompath)==receipt['rom_sha256']=='901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5'","assert sha(rompath)==receipt['rom_sha256']").replace("assert len(protected)==95 and protected==json.loads(parent_v6.read_bytes())['source_package_RAW']",'guard_body_source(package,protected)')
text=text.replace("data,at=q.region(start,end-start);data[at:at+end-start]=(old/'revised-animation-sizes.bin').read_bytes()","q.run(0x800D6FE0,limit=30000000)")
text=text.replace('q.traps[0x804A2C40]=lambda c:None',"q.traps[labels['BGM.alt_menu_music_']]=lambda c:None")
# Remove only ninja-specific historical authority checks. Matching source
# hashes from this exact ROM build remain mandatory for each selected fighter.
text=text.replace("    parent_v6=ROOT/'artifacts/subzero/appearance-runtime-20261206/native-display-v6/native-display.json'\n",'')
text=text.replace("    assert sha(parent_v6)=='72eda8b230cdfac05a123ee3523ca96d1c9340a6c3aedbbdfc0ee3d05e6157f2'\n",'')
text=text.replace("if trace['own_triangles'] != 741:","if trace['own_triangles'] != sum(expected.values()):")
text=text.replace("subzero-native-display-observation-v7","humanoid-native-display-observation-v1")
text=text.replace('differs from741','differs from the actual source part total')
tree=ast.parse(text);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
class Modify(ast.NodeTransformer):
 def visit_Constant(self,node):
  if isinstance(node.value,str):
   node.value=node.value.replace('extra_characters/SubZero','extra_characters/'+a.fighter).replace('Character.SUBZERO_character_struct','Character.'+a.fighter.upper()+'_character_struct')
   if node.value=='SubZero':node.value=a.fighter
  return node
 def visit_Assign(self,node):
  if any(isinstance(t,ast.Name)and t.id=='package'for t in node.targets):
   node.value=ast.Name(id='_source_package',ctx=ast.Load());return node
  if any(isinstance(t,ast.Name)and t.id=='trace'for t in node.targets)and isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Name)and node.value.func.id=='trace_draw':
   return ast.parse('frame_dump(q,rom,task_roots,out,selected,context)').body+[node]
  return self.generic_visit(node)
 def visit_Expr(self,node):
  if a.observer and isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Attribute)and node.value.func.attr=='update'and isinstance(node.value.func.value,ast.Name)and node.value.func.value.id=='report'and any(k.arg=='phase'and isinstance(k.value,ast.Constant)and k.value.value=='complete'for k in node.value.keywords):
   return ast.parse('extra_observe(q,rom,labels,actor,fp,profile,out,report)').body+[node]
  return self.generic_visit(node)
fn=Modify().visit(fn);exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),str(source)+'::<RAM capture only>','exec'),g.__dict__)
sys.argv=[str(source),'--rom',str(a.rom),'--output-dir',str(a.output)];g.main()
