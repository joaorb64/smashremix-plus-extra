"""Native stock/rebirth/Item coexistence using the qualified two-Man bootstrap.

Only three fixture AST anchors change: the target's native MapSpawn call,
unconditional native battle-camera setup, and the post-settling stock task.
No native instruction, fighter field, timer, ownership link or resource is patched.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import types

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def run_cycle(c):
    q,run,block,state=(c[n]for n in ('q','run','block','state'))
    owner,target,report,labels=(c[n]for n in ('owner','target','report','labels'))
    og,fp=owner['gobj'],owner['FP'];match=c['match'];rom=c['rom']
    native_ko=c.get('native_KO',False)
    report['phase']='native-common-HUD-resource-publication'
    report['native_two_Man']['constructor_opportunity']=dict(native_MapSpawn_players=[0,1],host_post_construction_position_write=False)
    expected={0x8018E388:0x3C048011,0x8018E38C:0x24846BD0,0x8018E390:0x0C0337BB,
              0x8018E394:0x24050008,0x8018E39C:0x0C001260,0x8018E3A0:0x24050010,
              0x8018E3AC:0x24C60D40,0x8018E3B4:0x24050008,0x8018E3B8:0x0C033781}
    if any(rom.word(at)!=word for at,word in expected.items()):raise ValueError('Matching compiled common-file caller contract differs')
    # Native list-size/malloc/list-load APIs from actual VS setup. Retain the
    # already-live 120/7 File buffers; do not reinitialize native relocation.
    size=run(0x800CDEEC,0x80116BD0,8,limit=12000000)
    heap=run(0x80004980,size,16,limit=12000000)
    run(0x800CDE04,0x80116BD0,8,0x80130D40,heap,limit=12000000)
    common=[q.read(0x80130D40+i*4)for i in range(8)]
    if not all(common):raise ValueError('Native common-file list left unpublished resources')
    report['native_HUD_resources']=dict(list='0x80116BD0',count=8,destination='0x80130D40',native_bytes=size,native_heap=hex(heap),published=[hex(x)for x in common],existing_File_buffers_retained=True)
    for entry,args in ((0x80115DE8,(255,)),(0x8010F3A0,()),(0x8010F3C0,()),(0x80110514,()),(labels['ComboMeter.setup_'],()),(0x801121C4,())):
        run(entry,*args,limit=12000000)
    combo_map=[q.read(labels['ComboMeter.combo_struct_map']+4*i)for i in range(4)]
    if len(set(combo_map))!=4 or set(combo_map)!={labels['ComboMeter.combo_struct_p'+str(i)]for i in range(1,5)}:raise ValueError('Native enabled ComboMeter setup did not publish its four structs')
    if any(q.read(combo_map[actor['port']]+0x20)!=actor['FP']for actor in(owner,target)):raise ValueError('Native combo port mapping did not retain actual fighter identity')
    report['native_HUD_and_GO']=dict(entries=['0x80115DE8','0x8010F3A0','0x8010F3C0','0x80110514',hex(labels['ComboMeter.setup_']),'0x801121C4'],native_combo_struct_map=[hex(v)for v in combo_map],native_combo_texture_base=hex(q.read(labels['ComboMeter.file_address'])),countdown_video_draw_or_RDP_executed=False)
    if not q.read(match+3,1)&2 or q.read(fp+0x14,1)==255:raise ValueError('Native initial scene is not a nonterminal stock scenario')
    scene=match+0x20+owner['port']*0x74
    ft_data=q.read(0x80116E10+owner['kind']*4)
    sprite_cell=q.read(ft_data+0x40)
    if not sprite_cell or q.read(q.read(sprite_cell))!=0x424D5350:raise ValueError('Native FTData file7 sprite publication differs')

    def chain(head,bound=256):
        out=[];at=q.read(head)
        while at:
            if at in out or len(out)>=bound:raise ValueError('Native live list invalid')
            out.append(at);at=q.read(at+4)
        return out
    def free_count():
        out=[];at=q.read(0x8018D094)
        while at:
            if at in out or at not in c['nodes']:raise ValueError('Native Item free pool invalid')
            out.append(at);at=q.read(at)
        return len(out)
    def sprites(only=None):
        rows=[]
        for g in chain(0x80046724):
            if only is not None and g!=only:continue
            part=q.read(g)-0x424D5350
            if part not in (0,1,2)or q.read(g+0x84)!=og:continue
            root=q.read(g+0x74)
            if q.read(root+0x7C)!=fp:raise ValueError('Sprite FT identity differs')
            resource=q.read(sprite_cell);row=resource+0x10+part*0x20
            joint=q.read(row);live=q.read(fp+0x8E8+joint*4)
            if not live or q.read(live+4)!=og or q.read(root+0x84)!=live or q.read(root+0x50)!=q.read(row+4):raise ValueError('Sprite did not reacquire live joint/resource')
            rows.append(dict(part=part,GObj=hex(g),DObj=hex(root),joint=joint,attachment=hex(live),hidden=q.read(root+0x54,1)))
        if (only is None and sorted(r['part']for r in rows)!=[0,1,2])or(only is not None and len(rows)!=1):raise ValueError('Missing or duplicate fighter-owned sprite')
        return rows

    initial_free=free_count();release=labels['Bomberman.BombermanBomb.release_'];bombs=[]
    for _ in range(3):
        before=set(chain(0x80046700));result=run(release,og,1,limit=12000000)
        born=set(chain(0x80046700))-before
        if not result or born!={result}:raise ValueError('Native placement did not return its one born Item GObj')
        g=born.pop();ip=q.read(g+0x84)
        if q.read(ip+8)!=og or q.read(ip+0x354)!=fp:raise ValueError('New bomb lacks actual creator/owner')
        bombs.append(dict(GObj=g,IT=ip,DObj=q.read(g+0x74)))
    if q.read(fp+0x84C)!=0:raise ValueError('Spawned bomb was unexpectedly held')
    ledger=dict(tick=-1,events=[],counter_writes=[],sprite_refreshes=[],bomb_callbacks=[],frames=[],initial_stock=q.read(fp+0x14,1),initial_scene_stock=q.read(scene+0xB,1),initial_player_num=q.read(fp+0x18),initial_free=initial_free,bombs=bombs,initial_sprites=sprites())
    report['native_stock_cycle']=ledger
    original_write=q.write
    fields={fp+0x14:'fighter_stock',scene+0xB:'scene_stock',fp+0x18:'native_player_num',fp+0xB18:'death_wait',fp+0xB30:'halo_despawn',fp+0xB38:'halo_lower'}
    def write(at,value,size=4):
        if at in fields:
            ledger['counter_writes'].append(dict(tick=ledger['tick'],field=fields[at],address=hex(at),PC=hex(q.pc),word=hex(q.read(q.pc,instruction=True)),before=q.read(at,size),after=value,size=size))
        return original_write(at,value,size)
    q.write=write
    pending=[]
    watched={0x8013CB7C:'DeadBoundsCheck',0x8013C120:'DeadInit',0x8013C1C4:'DeadDown',0x8013BD64:'DeadScore',0x8013C0EC:'DeathUpdate',0x8013BF94:'RebirthCheck',0x8013CF60:'RebirthDown',0x800D79F0:'InitFighter',0x8013D2DC:'RebirthStand',0x8013D518:'RebirthWait',0x8013D3A4:'RebirthWaitInterrupt'}
    stamina_hook=labels['Stamina.stamina_ko_prevent']
    refresh=labels['Bomberman.BombermanSprites.refresh_'];bomb_main=labels['Bomberman.BombermanBomb.main_']
    def observe(pc):
        if pending and pc==pending[-1]['return_PC']and q.r[29]==pending[-1]['SP']:
            e=pending.pop();e['result']=q.r[2];e['returned']=True;e['sprites_after']=sprites(int(e['GObj'],16))
            if e['result']!=1:raise ValueError('Live fighter sprite refresh failed during stock cycle')
        if pc==refresh and q.read(q.r[4]+0x84)==og:
            e=dict(tick=ledger['tick'],GObj=hex(q.r[4]),return_PC=q.r[31],SP=q.r[29],returned=False)
            ledger['sprite_refreshes'].append(e);pending.append(e)
        if pc in watched and q.r[4]==og:
            ledger['events'].append(dict(tick=ledger['tick'],kind=watched[pc],PC=hex(pc),state=state(owner),native_player_num=q.read(fp+0x18),S0=hex(q.r[16]),S1=hex(q.r[17]),RA=hex(q.r[31]),SP=hex(q.r[29])))
        if pc in(stamina_hook,stamina_hook+0x14):
            ledger['events'].append(dict(tick=ledger['tick'],kind='StaminaHook',PC=hex(pc),S0=hex(q.r[16]),S1=hex(q.r[17]),expected_FP=hex(fp),S1_is_this_FP=q.r[17]==fp,RA=hex(q.r[31]),SP=hex(q.r[29])))
        if pc==bomb_main and q.r[4]in[b['GObj']for b in bombs]:ledger['bomb_callbacks'].append(dict(tick=ledger['tick'],GObj=hex(q.r[4])))
    q.native_entry_observer=observe
    initial_target_stock=q.read(target['FP']+0x14,1);initial_target_num=q.read(target['FP']+0x18)
    report['phase']='native-constructor-boundary-KO-stock-rebirth-and-natural-bombs'if native_ko else'native-DeadDown-API-stock-rebirth-and-natural-bombs'
    if not native_ko:
        run(0x8013C1C4,og,limit=12000000)
        if q.read(fp+0x14,1)!=ledger['initial_stock']-1 or q.read(scene+0xB,1)!=ledger['initial_scene_stock']-1:raise ValueError('Actual death did not decrement both stock fields once')
    else:
        ledger['constructor_boundary']=dict(bottom_bound=c['bounds'][1],declared_owner_descriptor_Y=c['bounds'][1]-100,blast_zone_detection_requested=True,no_host_register_or_position_write_after_constructor=True)
    pulsed=False;departure=None;retired=None;cross_stock=None;controller=0x80045228
    for tick in range(280):
        ledger['tick']=tick;stimulus=q.read(fp+0x24)==9 and not pulsed
        if stimulus:
            saved=block(controller,10);q.write(controller+8,20,1);pulsed=True
        try:run(0x8000A5E4,limit=12000000)
        finally:
            if stimulus:q.write(controller+8,saved[8],1)
        if native_ko and tick==0 and(q.read(fp+0x14,1)!=ledger['initial_stock']-1 or q.read(scene+0xB,1)!=ledger['initial_scene_stock']-1):raise ValueError('Declared constructor boundary did not trigger native stock death')
        live=set(chain(0x80046700));rows=[]
        for b in bombs:
            alive=b['GObj']in live;row=dict(GObj=hex(b['GObj']),live=alive)
            if alive:
                if q.read(b['GObj']+0x84)!=b['IT']:raise ValueError('Live bomb generation changed')
                row.update(fuse=q.read(b['IT']+0x2C0),phase=q.read(b['IT']+0x350),owner=hex(q.read(b['IT']+8)),creator_FP=hex(q.read(b['IT']+0x354)))
            rows.append(row)
        current=dict(tick=tick,owner=state(owner),native_player_num=q.read(fp+0x18),stock=q.read(fp+0x14,1),scene_stock=q.read(scene+0xB,1),death_wait=q.read(fp+0xB18),halo_despawn=q.read(fp+0xB30),halo_lower=q.read(fp+0xB38),bombs=rows,sprites=sprites())
        ledger['frames'].append(current)
        if stimulus:
            departure=current
            if block(controller,10)!=saved or current['owner']['current_stick_x']!=20 or current['owner']['status']<10:raise ValueError('Native RebirthWait input did not earn control departure')
            if all(b['live']and b['phase']in(0,1)and b['fuse']>0 for b in rows):
                before_free=free_count();before_live=chain(0x80046700);mark=len(q.alloc_calls)
                result=run(release,og,1,limit=12000000)
                if result!=0 or free_count()!=before_free or chain(0x80046700)!=before_live or len(q.alloc_calls)!=mark:raise ValueError('Cross-stock fourth placement did not refuse before allocation')
                cross_stock=dict(tick=tick,result=result,three_original_flight_bombs=rows,no_allocation=True)
        if not any(b['live']for b in rows)and retired is None:retired=tick
        if q.read(og+0x84)!=fp or q.read(scene+0x58)!=og or q.read(target['gobj']+0x84)!=target['FP']:raise ValueError('Stock changed actor allocation or registration')
        if q.read(target['FP']+0x14,1)!=initial_target_stock or q.read(target['FP']+0x18)!=initial_target_num:raise ValueError('Unrelated target stock/epoch changed')
        if tick%16==0:
            print(json.dumps(dict(stock_tick=tick,status=current['owner']['status'],stock=current['stock'],live_bombs=sum(b['live']for b in rows),halo=current['halo_despawn'])),flush=True);c['save']()
        if departure is not None and retired is not None and tick>=max(departure['tick'],retired)+8:break
    else:raise ValueError('Bounded stock cycle did not earn native control and natural bomb retirement')
    if pending or not all(e['returned']for e in ledger['sprite_refreshes']):raise ValueError('Stock sprite refresh return ledger incomplete')
    if q.read(fp+0x18)==ledger['initial_player_num']:raise ValueError('Native rebirth did not advance its player-number epoch')
    if free_count()!=initial_free:raise ValueError('Natural stock/bomb cycle did not restore Item capacity')
    if len([e for e in ledger['events']if e['kind']=='RebirthDown'])!=1 or len([e for e in ledger['events']if e['kind']=='InitFighter'])!=1:raise ValueError('Native rebirth/init transition count differs')
    for address in c['guard_addresses']:
        if block(address,16)!=c['guard']:raise ValueError('Native File guard changed during stock cycle')
    ledger.update(passed=True,departure=departure,cross_stock_cap=cross_stock,natural_retirement_tick=retired,final_free=free_count(),allocation_identity_retained=True,native_player_number_epoch_advanced=True,blast_zone_detection_or_match_end_or_GPU_accepted=False)
    report.update(passed=True,constructor_executed=True,phase='complete-native-stock-rebirth-and-Item-coexistence')
    print(json.dumps(dict(passed=True,phase=report['phase'],cross_stock_cap_earned=cross_stock is not None,retired=retired)),flush=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole heavy lease required')
    native_ko='--native-ko'in sys.argv
    if native_ko:sys.argv.remove('--native-ko')
    helper=ROOT/'scripts/bomberman/probe_native_capture_hold_v1.py';raw=helper.read_bytes();tree=ast.parse(raw)
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
    camera=spawn=anchor=ctor=skip_loop=skip_ground=0
    for node in ast.walk(fn):
        if isinstance(node,ast.If)and any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='run'and n.args and isinstance(n.args[0],ast.Constant)and n.args[0].value==0x8010DB00 for n in ast.walk(ast.Module(body=node.body,type_ignores=[]))):
            if ast.unparse(node.test)!='a.throw_direction':raise ValueError('Camera fixture anchor changed')
            node.test=ast.Constant(True);camera+=1
        if isinstance(node,ast.If)and ast.unparse(node.test)=='port'and len(node.body)==1 and isinstance(node.body[0],ast.Expr)and ast.unparse(node.body[0]).startswith('q.write(desc + 4,'):
            node.body=ast.parse('run(0x800FAF64,port,desc+4,limit=12000000)').body;spawn+=1
    class Insert(ast.NodeTransformer):
        def visit_For(self,node):
            nonlocal skip_loop
            if native_ko and isinstance(node.target,ast.Name)and node.target.id=='tick'and any(isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)and n.func.value.id=='settled'and n.func.attr=='append'for n in ast.walk(node)):
                skip_loop+=1;return ast.Pass()
            return self.generic_visit(node)
        def visit_If(self,node):
            nonlocal skip_ground
            if native_ko and len(node.body)==1 and isinstance(node.body[0],ast.Raise)and isinstance(node.body[0].exc,ast.Call)and node.body[0].exc.args and isinstance(node.body[0].exc.args[0],ast.Constant)and node.body[0].exc.args[0].value=='No legitimate two-player ground opportunity':
                skip_ground+=1;return ast.Pass()
            return self.generic_visit(node)
        def visit_Expr(self,node):
            nonlocal ctor
            if native_ko and ast.unparse(node)=='q.write(desc + 56, anim)':
                ctor+=1
                return[node,*ast.parse("if port==0:\n bottom=struct.unpack('>h',block(ground+0x76,2))[0]\n q.write(desc+8,struct.unpack('>I',struct.pack('>f',bottom-100.0))[0])").body]
            return self.generic_visit(node)
        def visit_Assign(self,node):
            nonlocal anchor
            if ast.unparse(node)=="report['native_settling'] = settled":
                anchor+=1
                return [node,*ast.parse('run_stock_cycle(locals())\nreturn').body]
            return node
    tree=Insert().visit(tree)
    if (camera,spawn,anchor)!=(1,1,1):raise ValueError('Exactly three declared bootstrap fixture anchors required')
    if native_ko and(ctor,skip_loop,skip_ground)!=(1,1,1):raise ValueError('Exactly three additional native-KO fixture anchors required')
    module=types.ModuleType('native_stock_bootstrap');module.__file__=str(helper)
    sys.modules[module.__name__]=module
    env=module.__dict__;env['run_stock_cycle']=run_cycle
    exec(compile(ast.fix_missing_locations(tree),str(helper),'exec'),env)
    original=run_cycle
    def qualified(c):
        c['report']['stock_fixture']=dict(helper_sha256=hashlib.sha256(raw).hexdigest(),stock_helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),AST_changes=['native target MapSpawn1','native battle camera enabled','post-settling stock task'])
        if native_ko:c['report']['stock_fixture']['AST_changes']+=['owner constructor Y below actual published bottom bound','defer first GC until native HUD/GO ready','airborne constructor admitted']
        c['native_KO']=native_ko
        original(c)
    env['run_stock_cycle']=qualified;env['main']()


if __name__=='__main__':main()
