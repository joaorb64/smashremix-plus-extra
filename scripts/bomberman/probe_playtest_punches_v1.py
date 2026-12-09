"""Real Man fighters, native jab/tilt/smash event threads and damage processing.

Reuse the established fresh native scene prefix, retaining its service boundaries.
Scenario inputs go through FTDesc/SetStatus; no attack/hurt/timer fields are seeded.
"""
from pathlib import Path
import argparse,ast,copy,hashlib,importlib.util,json,os,struct,sys,time,traceback
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]

def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--smoke',action='store_true')
    p.add_argument('--facing',type=int,choices=(-1,1));p.add_argument('--slot');p.add_argument('--joint-trace',action='store_true');a=p.parse_args()
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1' and not a.output.exists();a.output.mkdir(parents=True)
    source=ROOT/'scripts/bomberman/probe_native_bomb_contact_v5.py';raw=source.read_bytes()
    spec=importlib.util.spec_from_file_location('feedback_native_prefix',source)
    G=importlib.util.module_from_spec(spec);sys.modules[spec.name]=G;spec.loader.exec_module(G)
    # Materialize this capture's real dependency closure; never copy an old
    # fighter's File IDs into the fresh native fixture.
    subject=G.InitRom(a.capture/'ssb64asm_extra.z64');syms=G.symbols(a.capture/'symbols.log')
    table=G.FILES.compiled_file_table(subject);main_id=subject.word(syms['Character.BOMBERMAN_character_struct'])
    closure=[];visiting=set()
    def walk(fid):
        assert fid not in visiting and 0<=fid<len(table)
        if fid in closure:return
        visiting.add(fid);idx=table[fid].idx;assert len(idx)%2==0
        for(child,)in struct.iter_unpack('>H',idx):walk(child)
        visiting.remove(fid);closure.append(fid)
    walk(main_id)
    graph=dict(passed=True,rom_sha256=hashlib.sha256(subject.data).hexdigest(),
        forward_closure_ids=[hex(fid)for fid in closure],new_aligned_closure_bytes=G.relocation_size(table,main_id))
    graph_path=a.capture/'owned-aux-graph-v1.json'
    if graph_path.exists():assert json.loads(graph_path.read_bytes())==graph
    else:graph_path.write_text(json.dumps(graph,indent=2)+'\n')
    tree=ast.parse(raw);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
    outer=next(n for n in fn.body if isinstance(n,ast.Try))
    stop=next(i for i,n in enumerate(outer.body)if isinstance(n,ast.Assign)and
        any(isinstance(t,ast.Subscript)and isinstance(t.value,ast.Name)and t.value.id=='report'and
            isinstance(t.slice,ast.Constant)and t.slice.value=='victim_states'for t in n.targets))
    outer.body=outer.body[:stop]+ast.parse("report['prefix_only']=True\nreturn locals()").body
    # Use the actual flat Duel Zone through the scene request, avoiding the
    # Castle's moving platform putting the two ground fighters at different Y.
    scene_call=next(i for i,n in enumerate(outer.body)if isinstance(n,ast.Try)and any(
        isinstance(x,ast.Call)and isinstance(x.func,ast.Name)and x.func.id=='run'and
        x.args and isinstance(x.args[0],ast.Constant)and x.args[0].value==0x8018E190 for x in ast.walk(n)))
    outer.body[scene_call:scene_call]=ast.parse('q.write(0x800A4ADF,0xE,1)\nq.write(0x800A4D09,0xE,1)').body
    camera_at=next(i for i,n in enumerate(outer.body)if isinstance(n,ast.Assign)and
        isinstance(n.value,ast.Constant)and n.value.value=='native-complete-IT-initializer')
    outer.body[camera_at:camera_at]=ast.parse('''
assert rom.word(0x8010D868)==0xAC221460
run(0x8010E598,10,10,310,230,limit=12000000)
run(0x8010DB00,limit=12000000)
assert q.read(0x80131460) and q.read(q.read(0x80131460)+0x74)
report['native_battle_camera']=dict(entry='0x8010DB00',viewport=[10,10,310,230],native_quake_updates=True)
''').body
    # Reserve two real FT allocations instead of the original single DK actor.
    class TwoPlayers(ast.NodeTransformer):
        changes=0
        def visit_Call(self,node):
            if isinstance(node.func,ast.Name)and node.func.id=='run'and len(node.args)==3 and all(isinstance(x,ast.Constant)for x in node.args)and[x.value for x in node.args]==[0x800D7194,2,1]:
                node.args[2]=ast.Constant(2);self.changes+=1
            if isinstance(node.func,ast.Attribute)and node.func.attr=='NativePreviewFiles':
                node.keywords.extend([ast.keyword('real_particles',ast.Constant(True)),
                    ast.keyword('status_count',ast.Constant(120)),ast.keyword('force_count',ast.Constant(7))])
            # With real particle services enabled these old boundary traps do
            # not exist. The frozen prefix removes them before native init.
            if (isinstance(node.func,ast.Attribute)and node.func.attr=='pop'and
                isinstance(node.func.value,ast.Attribute)and node.func.value.attr=='traps'and
                len(node.args)==1 and isinstance(node.args[0],ast.Constant)and
                node.args[0].value in (0x801159F8,0x801159B0)):
                node.args.append(ast.Constant(None))
            return self.generic_visit(node)
    change=TwoPlayers();fn=change.visit(fn);assert change.changes==1
    fn.name='feedback_prefix';module=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    exec(compile(module,'<native prefix with two FT API allocations>','exec'),G.__dict__)
    saved_argv=sys.argv;sys.argv=[str(source),'--capture',str(a.capture),'--output',str(a.output/'prefix'),'--scenario','contact']
    try:ctx=G.feedback_prefix()
    finally:sys.argv=saved_argv
    q,run,rom,labels,victim,fp,own=(ctx[k]for k in ('q','run','rom','labels','victim','fp','own'))
    report=dict(schema='bomberman-real-native-feedback-punches-v1',passed=False,
        ROM_sha256=hashlib.sha256(rom.data).hexdigest(),prefix_source_sha256=hashlib.sha256(raw).hexdigest(),
        scenario='FTDesc position/facing/player and SetStatus API only; native Man updates/collision',
        scope='four matched full-roster cases'if a.smoke else'twelve complete punch cases',rows=[])
    def save():
        (a.output/'punches.json').write_text(json.dumps(report,indent=2)+'\n')
    def snapshot():
        return dict(regions=[(at,bytes(b))for at,b in q.regions],r=q.r[:],f=q.f[:],
                    scalars={n:v for n,v in vars(q).items()if type(v)in(int,float,bool)},contact=copy.deepcopy(q.contact))
    def restore(s):
        q.regions=[(at,bytearray(b))for at,b in s['regions']];q._region_lookup={}
        q.r=s['r'][:];q.f=s['f'][:]
        for n,v in s['scalars'].items():setattr(q,n,v)
        q.contact=copy.deepcopy(s['contact']);q.calls.clear();q.reads.clear();q.writes.clear()
    # The frozen contact fixture's skip-entry DK starts in Wait at the native
    # elevated spawn marker. Request Fall through the real transition APIs so
    # both fighters find the actual stage surface before testing ground moves.
    run(0x800DEEC8,fp);run(0x800DEE54,victim)
    base=snapshot();started=time.monotonic()
    try:
        for distance,facing,actions in [(200,1,[('JAB1',0xBE,3),('JAB2',0xBF,4),('JAB3',0xDC,5),('FTILT',0xC3,7),('FSMASH',0xCC,14)]),
                                        (200,-1,[('JAB1',0xBE,3),('JAB2',0xBF,4),('JAB3',0xDC,5),('FTILT',0xC3,7),('FSMASH',0xCC,14)]),
                                        (600,-1,[('JAB1',0xBE,3),('FSMASH',0xCC,14)])]:
            if a.facing is not None and facing!=a.facing:continue
            if a.slot:actions=[row for row in actions if row[0]==a.slot]
            if not actions:continue
            if a.smoke:
                selected=('JAB1','FSMASH')if facing==1 else('JAB1',)if distance==200 else('FSMASH',)
                actions=[row for row in actions if row[0]in selected]
            restore(base)
            run(0x800D786C,own);anim=run(0x800D78B4,own)
            desc=0x81004200
            for i,v in enumerate(rom.block(0x80116DD0,0x40)):q.write(desc+i,v,1)
            q.write(desc,own);position=q.read(fp+0x78)
            for i in range(3):q.float_at(desc+4+i*4,q.float_at(position+i*4))
            q.float_at(desc+4,q.float_at(position)-facing*distance)
            q.write(desc+0x10,facing);q.write(desc+0x14,1,1);q.write(desc+0x15,1,1)
            q.write(desc+0x1F,q.read(desc+0x1F,1)|0x80,1);q.write(desc+0x28,0)
            q.write(desc+0x2C,0x80045228+10);q.write(desc+0x38,anim)
            actor=run(0x800D7F3C,desc,limit=12000000);own_fp=q.read(actor+0x84)
            assert q.read(own_fp+8)==own and q.read(own_fp+0xD,1)==1
            assert G.signed(q.read(own_fp+0x44))==facing
            run(0x800E7C4C,1,actor,limit=12000000)
            grounding=[]
            for tick in range(90):
                run(0x8000A5E4,limit=12000000)
                grounding.append(dict(tick=tick,own_kinetic=q.read(own_fp+0x14C),victim_kinetic=q.read(fp+0x14C),
                    own_position=[q.float_at(q.read(own_fp+0x78)+i*4)for i in range(3)],
                    victim_position=[q.float_at(q.read(fp+0x78)+i*4)for i in range(3)]))
                if tick>=3 and q.read(own_fp+0x14C)==0 and q.read(fp+0x14C)==0:break
            report['grounding']=grounding;save()
            assert q.read(own_fp+0x14C)==0 and q.read(fp+0x14C)==0,'Scenario actors did not naturally land'
            if a.joint_trace:
                hurt=[]
                for part in range(11):
                    at=fp+0x5BC+part*44
                    for i in range(3):q.write(0x81006000+i*4,q.read(at+0x14+i*4))
                    run(0x800EDF24,q.read(at+8),0x81006000)
                    hurt.append(dict(part=part,hitstatus=q.read(at),center=[q.float_at(0x81006000+i*4)for i in range(3)],
                        size=[q.float_at(at+0x20+i*4)for i in range(3)]))
                report['native_victim_hurt']=hurt;save()
            pair=snapshot()
            for slot,action,damage in actions:
                restore(pair);before=q.read(fp+0x2C)
                q.write(q.r[29]+0x10,0)
                run(0x800E6F24,actor,action,0,0x3F800000,limit=12000000)
                begin=len(q.contact['commits']);trace=[]
                for tick in range(46):
                    run(0x8000A5E4,limit=12000000)
                    row=dict(tick=tick,status=q.read(own_fp+0x24),percent=q.read(fp+0x2C),LR=G.signed(q.read(own_fp+0x44)))
                    if a.joint_trace and 3<=tick<=13:
                        row['gloves']={}
                        for joint in (10,16):
                            for i in range(3):q.write(0x81006000+i*4,0)
                            run(0x800EDF24,q.read(own_fp+0x8E8+joint*4),0x81006000)
                            row['gloves'][str(joint)]=[q.float_at(0x81006000+i*4)for i in range(3)]
                        row['active_attacks']=[]
                        for off in range(0x14,0x5AC,4):
                            base_at=own_fp+off-0x14
                            if q.read(own_fp+off)==q.read(own_fp+0x8E8+16*4) and q.read(base_at)in(1,2,3)and q.read(base_at+8)==16:
                                row['active_attacks'].append(dict(offset=hex(off-0x14),radius=q.float_at(base_at+0x24),
                                    position=[q.float_at(base_at+0x44+i*4)for i in range(3)]))
                    trace.append(row)
                applied=q.read(fp+0x2C)-before
                positive=[r for r in q.contact['commits'][begin:]if r.get('after_percent',0)>r['before_percent']]
                expected=damage if distance==200 else 0
                report['current_case']=dict(slot=slot,distance=distance,facing=facing,trace=trace)
                assert applied==expected,(slot,distance,facing,applied,expected,trace)
                assert len(positive)==(1 if expected else 0)
                report['rows'].append(dict(slot=slot,facing=facing,FTDesc_distance=distance,applied_damage=applied,
                    expected_damage=expected,native_commits=positive,trace=trace))
                print(slot,distance,facing,'native damage',applied,flush=True);save()
        report.update(passed=True,seconds=time.monotonic()-started,cases=len(report['rows']))
    except BaseException:
        report.update(exception=traceback.format_exc(),pc=hex(q.pc),registers=[hex(v)for v in q.r]);save();raise
    save()

if __name__=='__main__':main()
