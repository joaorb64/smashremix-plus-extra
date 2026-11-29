"""Actual emitted Main constructor followed by the unchanged native File player.

Prepared bridge only. The own28 control remains in the original fixture. The
own32 constructor reaches actual COMMON/descriptors/auxiliaries and six real
captured dependencies, using the already executed actual_constructor function.
No graph/NULL/matrix/mode/program/player or body result is replaced.
"""
import struct
from scripts.godzilla import constructor_loader_fixture as OLD
from scripts.godzilla import constructor_loader_fixture_v2 as F
from scripts.godzilla import probe_actual_main_constructor_v1 as A
from scripts.godzilla.alias_setup import masks
from scripts.godzilla.alias_setup_v2 import validate_graph
from scripts.godzilla.constructor_fixture_v3 import snapshot,O,FP,MAIN,MOTION,ALIAS_IDS,need

AnimPool,FT,SCRIPT,TRS = OLD.AnimPool,OLD.FT,OLD.SCRIPT,OLD.TRS
pointers,state = OLD.pointers,OLD.state


def _install_native(rom,fighter,descriptors,character,detail,binary,head,flags,requests,resources):
    c,pools,mapping=A.actual_constructor(rom,fighter,requests,resources,detail);c.constructor_attr=fighter.attr
    initial=snapshot(c,pools);initial_ps=pointers(c,pools);alias_clocks={g:c.read(initial_ps[g]+0x7C)for g in ALIAS_IDS if g in initial_ps};anims=AnimPool(c);array,relocations=FT.pointer_array(binary,head)
    data=bytearray(binary)
    for field,target in relocations.items():struct.pack_into('>I',data,field,SCRIPT+target)
    c.map(SCRIPT,data)
    c.map(0x80130100,rom.block(0x80130100,0x74))
    c.write(FP+0x9CC,SCRIPT);c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.)
    # Resume the actual SetStatus hidden/neutral/load/detach/locks fragment.
    # Resource lookup and caller frame are services, no body instruction trap.
    saved=c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
    try:
        c.r[29]-=0x100;c.r[16],c.r[17],c.r[14]=0,FP,MOTION;c.write(MOTION+8,flags);c.write(c.r[29]+0x80,0)
        c.run(0x800E75B8,stop_at=0x800E766C,limit=500000)
        before=snapshot(c,pools);ps=pointers(c,pools);children={g:[]for g in ps}
        for game,row in before['nodes'].items():
            child=row['child']
            while child is not None:
                children[game].append(child);child=before['nodes'][child]['next']
        top=children[0];need(len(top)==1,'Actual pre-loader tree must have one TopN child')
        order=[]
        def walk(game):
            order.append(game)
            for child in children[game]:walk(child)
        walk(top[0]);need(len(order)==len(array),'Actual constructor parser order/array length mismatch')
        c.write(c.r[29]+0x84,MAIN+fighter.attr);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.);c.write(c.r[29]+0xA0,0)
        c.run(0x800E766C,stop_at=0x800E78A8,limit=700000)
        loaded=state(c,pools,anims)
        aliases={g:initial['nodes'][g]['local_TRS_words']for g in ALIAS_IDS if g in initial['nodes']}
        for g,wanted in aliases.items():need([c.read(ps[g]+off)for off in TRS]==wanted,'Native loader changed a NULL alias descriptor-rest pose')
        c.run(0x800E07D4,a0=O,limit=700000)
        return c,pools,anims,dict(initial_constructor=initial,pre_loader=before,pre_load_parser_order=order,
            actual_parser_NULL_games=[g for g,start in zip(order,array)if start is None],loaded_before_first_player=loaded,alias_descriptor_rest_TRS=aliases,alias_initial_inactive_clock_words=alias_clocks)
    except BaseException as error:
        error.actual_constructor_cpu=c;raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def install(rom,fighter,descriptors,character,detail,binary,head,flags,*,policy,requests,resources):
    need(len(descriptors)==32*44+4 and struct.unpack_from('>I',descriptors,32*44)[0]==18,
         'Actual complete32 descriptor contract required')
    depths=[struct.unpack_from('>I',descriptors,i*44)[0]for i in range(32)]
    need(depths==policy['descriptor_depths'] and list(masks(fighter)['setup'])==policy['setup_words'] and
         all(game<36 for game,_ in policy['selected_setup_game_depths']),
         'Actual Main graph policy must match all32 descriptors/setup bits')
    desc=fighter.details['hi']['dobjdesc'];raw=bytearray(fighter.char[desc:desc+32*44+4])
    need(fighter.details['lo']['dobjdesc']==desc,'Actual high/low source descriptor identity required')
    for i in range(32):
        field=desc+44*i+4
        need(field in fighter.char_int,'Actual descriptor pair must be relocated')
        struct.pack_into('>I',raw,44*i+4,A.C.CHARACTER+fighter.char_int[field])
    need(bytes(raw)==descriptors,'Actual candidate32 descriptor words/pairs differ from accepted source descriptor block')
    c,pools,anims,info=_install_native(rom,fighter,descriptors,character,detail,binary,head,flags,requests,resources)
    try:
        validation=dict(
            initial_constructor=validate_graph(info['initial_constructor'],policy,'initial_constructor'),
            pre_loader=validate_graph(info['pre_loader'],policy,'pre_loader'),
            loaded_before_first_player=validate_graph(info['loaded_before_first_player']['graph'],policy,'post_native_detach_and_locks'))
        F.state(c,pools,anims,policy=policy)
    except BaseException as error:
        error.actual_constructor_cpu=c;error.actual_loader_install_observation=info;raise
    info['actual_descriptor_hidden_graph_validation']=validation
    info['actual_candidate_Main_constructor_without_COMMON_descriptor_aux_override']=True
    info['actual_captured_dependency_resource_count']=len(resources)
    return c,pools,anims,info
