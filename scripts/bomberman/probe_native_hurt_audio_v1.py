"""Actual ordinary hurt API and damaged-field selection on a constructed fighter.

Reuses the existing complete native two-Man bootstrap. One fixture AST anchor
selects this post-settling task instead of the catch task. No ROM instruction,
fighter field, native status result or hurt audio identifier is patched.
"""
import ast,hashlib,json,os,struct,sys,types
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def hurt_task(c,small):
    q,run,block,report,rom=(c[n]for n in('q','run','block','report','rom'))
    owner,target=c['owner'],c['target'];g,fp=owner['gobj'],owner['FP'];build=c['build']
    actual=int(build['compiled_Main']['actual_global_FGM'],16);attr=q.read(fp+0x9C8)
    if not actual or q.read(attr+0xBA,2)!=actual or q.read(fp+8)!=c['own']:raise ValueError('Actual constructed Bomberman Main/attribute hurt mapping differs')
    if struct.unpack('>f',block(attr+0x80,4))[0]!=72:raise ValueError('Protected native width differs')
    if any(q.read(attr+off,2)!=0x2B7 for off in(0xB4,0xB6,0xB8,0xBC,0xBE,0xC0,0xE8)):raise ValueError('Unrelated voice role changed')
    selected=run(0x800E7ED4,target['native_player_num'],limit=12000000)
    if selected!=target['gobj']:raise ValueError('Actual native player-number selector does not resolve the declared attacker')
    expected_words={0x80140EF8:0xAFA60088,0x80141480:0x3C0142A0,0x8014149C:0x4612303E,0x801414A4:0x45000006,0x801414B4:0x956400BA,0x801414CC:0x95A400BA,0x801414D0:0x0C009A70}
    if any(rom.word(at)!=v for at,v in expected_words.items()):raise ValueError('Exact s32-damage/80-hitstun/LHU/caller contract differs')
    field_reads=[];requests=[];thresholds=[];old_read=q.read;old_audio=q.traps[0x800269C0];old_observer=getattr(q,'native_entry_observer',None)
    def observe(pc):
        if old_observer:old_observer(pc)
        if pc==0x8014149C:
            thresholds.append(dict(PC=hex(pc),minimum_bits=hex(q.f[6]),actual_hitstun_bits=hex(q.f[18]),minimum=struct.unpack('>f',q.f[6].to_bytes(4,'big'))[0],actual_hitstun=struct.unpack('>f',q.f[18].to_bytes(4,'big'))[0]))
    def read(at,size=4,instruction=False):
        value=old_read(at,size,instruction=instruction)
        if not instruction and at==attr+0xBA:
            field_reads.append(dict(PC=hex(q.pc),word=hex(rom.word(q.pc)),address=hex(at),size=size,value=value,FP=hex(fp),attribute=hex(attr)))
        return value
    def sound(cpu):
        requests.append(dict(FGM=cpu.r[4],return_PC=hex(cpu.r[31]),SP=hex(cpu.r[29]),actor=hex(g),FP=hex(fp)))
        cpu.r[2]=0
    q.read=read;q.traps[0x800269C0]=sound;q.native_entry_observer=observe
    knob=1.0 if small else 150.0
    # Declared ftCommonDamageInitDamageVars API inputs, including all stack
    # arguments. There is no damage collision/contact acceptance in this task.
    args=[45,1,1,0,target['native_player_num'],0,0,0]
    for i,value in enumerate(args):q.write(q.r[29]+0x10+i*4,value)
    before=c['state'](owner);target_before=c['state'](target)
    report['phase']='native-ordinary-hurt-small-gate'if small else'native-ordinary-hurt-damaged-field-selection'
    try:run(0x80140EE4,g,0xFFFFFFFF,10,struct.unpack('>I',struct.pack('>f',knob))[0],limit=12000000)
    finally:
        q.read=old_read;q.traps[0x800269C0]=old_audio;q.native_entry_observer=old_observer
        report['native_hurt_audio_diagnostic']=dict(declared_knockback=knob,native_field_reads=field_reads,native_requests=requests,thresholds=thresholds,actor_after=c['state'](owner))
    if len(thresholds)!=1 or thresholds[0]['minimum']!=80.0 or(thresholds[0]['actual_hitstun']>=80.0)!= (not small):raise ValueError('Actual native hitstun threshold operands differ')
    ordinary=[row for row in requests if row['return_PC']=='0x801414d8']
    other=[row for row in requests if row['return_PC']!='0x801414d8']
    if any(row['FGM']==actual for row in other):raise ValueError('Hurt alias requested by an unexplained caller')
    if small:
        if ordinary:raise ValueError('Subthreshold ordinary hurt unexpectedly requested its voice')
    else:
        if len(ordinary)!=1 or ordinary[0]['FGM']!=actual:raise ValueError('Native ordinary hurt did not request its actual Main damaged mapping once')
        if not field_reads or any(row['size']!=2 or row['value']!=actual or not 0x80140EE4<=int(row['PC'],16)<0x80141560 or int(row['word'],16)>>26!=0x25 for row in field_reads):raise ValueError('Native causal unsigned halfword damaged-field reads not observed')
        caller=int(ordinary[0]['return_PC'],16)-8
        if not 0x80140EE4<=caller<0x80141560 or rom.word(caller)!=0x0C009A70:raise ValueError('Audio request is not from actual ordinary hurt caller')
    if q.read(g+0x84)!=fp or q.read(fp+0x9C8)!=attr or q.read(attr+0xBA,2)!=actual or c['state'](target)!=target_before:raise ValueError('Hurt API changed fighter generation/attribute/other participant')
    if any(block(at,16)!=c['guard']for at in c['guard_addresses']):raise ValueError('Native File status guard changed')
    report['native_hurt_audio']=dict(passed=True,scenario='subthreshold-negative'if small else'ordinary-hurt',entry='0x80140EE4',declared_API=dict(damage=10,knockback=knob,angle=45,force_voice=False,normal_element=0),
      actor=hex(g),FP=hex(fp),attribute=hex(attr),actual_global_FGM=hex(actual),proposed_source_key='7FF1',native_field_reads=field_reads,native_requests=requests,
      ordinary_hurt_requests=ordinary,other_native_audio_requests=other,other_audio_roles_qualified=False,
      actual_native_threshold_operands=thresholds,actual_pinned_consumer_words={hex(at):hex(v)for at,v in expected_words.items()},
      native_attacker_selector=dict(entry='0x800E7ED4',argument=target['native_player_num'],actual_result=hex(selected)),damage_argument_type='s32; original ftCommonDamageInitDamageVars prototype',
      actor_before=before,actor_after=c['state'](owner),actual_native_constructor_and_three_or_more_GC_updates=True,
      source_PCM_or_RSP_or_audible_or_collision_or_GPU_or_install_accepted=False,audio_device_return_zero_is_declared_boundary=True)
    report.update(passed=True,constructor_executed=True,phase='complete-native-ordinary-hurt-audio-selection')
    print(json.dumps(dict(passed=True,scenario=report['native_hurt_audio']['scenario'],field_reads=len(field_reads),requests=requests)),flush=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole heavy lease required')
    small='--hurt-small'in sys.argv
    if small:sys.argv.remove('--hurt-small')
    helper=ROOT/'scripts/bomberman/probe_native_capture_hold_v1.py';raw=helper.read_bytes();tree=ast.parse(raw);anchors=0
    class Task(ast.NodeTransformer):
        def visit_Assign(self,node):
            nonlocal anchors
            if ast.unparse(node)=="report['native_settling'] = settled":
                anchors+=1;return[node,*ast.parse('run_hurt_task(locals())\nreturn').body]
            return self.generic_visit(node)
    tree=Task().visit(tree)
    if anchors!=1:raise ValueError('Exactly one unchanged native-bootstrap task anchor required')
    module=types.ModuleType('bomberman_hurt_audio_native_bootstrap');module.__file__=str(helper);sys.modules[module.__name__]=module
    def wrapped(c):
        c['report']['hurt_fixture']=dict(bootstrap_sha256=hashlib.sha256(raw).hexdigest(),helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),AST_changes=['post-settling task only'],no_native_instruction_or_actor_field_patch=True)
        hurt_task(c,small)
    module.__dict__['run_hurt_task']=wrapped
    exec(compile(ast.fix_missing_locations(tree),str(helper),'exec'),module.__dict__);module.__dict__['main']()


if __name__=='__main__':main()
