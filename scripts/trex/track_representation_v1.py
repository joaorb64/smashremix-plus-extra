"""Source-derived event serialization with explicit boundary/phase choices."""
import struct
import numpy as np
from scripts.trex import probe_original_clock_native_prefix_f32_v2 as N
S,B=N.S,N.B

def word(x):return struct.unpack('>I',struct.pack('>f',float(x)))[0]
def signature(lookup,x):return tuple(word(lookup.value(np.float32(x),c)[0])for c in(False,True))

def choose_right_word(lookup,first,last):
    S.need(word(first)==0x40490FDB and word(last)==0xC1AFEDDF,'Exact measured initial/returned Right-rx source words')
    target=signature(lookup,first);choices=[]
    for direction in(-1,1):
        value=np.float32(last)
        for distance in range(9):
            if distance:value=np.nextafter(value,np.float32(-np.inf if direction<0 else np.inf))
            if signature(lookup,value)==target:choices.append((distance,word(value),float(value),direction*distance))
    S.need(choices,'No finite nearby representation matches actual initial native phase')
    chosen=min(choices);S.need(chosen[0]==1 and chosen[1]==0xC1AFEDE0,'Measured one-ULP representation only, no expanded search/retuning')
    return chosen[1],dict(initial_word=word(first),old_return_word=word(last),selected_word=chosen[1],
        selected_delta=float(np.float32(chosen[2])-np.float32(last)),signed_ULP_steps=chosen[3],native_signature=list(target),
        finite_neighbor_limit=8,choice_is_serializer_representation_not_source_curve_edit=True)

def serialize(original,head,duration,loop,xyz,active,right_word=None):
    """The existing writer grammar; choices apply to source events before writing."""
    array,old=B.programs(original,head,duration,loop);scripts=[];choices=[]
    S.need(active=={i+4 for i,p in enumerate(array)if p is not None}and{26,31}.isdisjoint(active),'Original exact clip-specific program domain')
    expected=[]
    for owner,record in enumerate(old):
        game=owner+4
        if record is None and game not in(26,31):scripts.append(None);expected.append(None);continue
        if game in(26,31):tracks={k:[[0,float(xyz[0,owner,i]),'CONSTANT',0.,0.]]for i,k in enumerate(('tx','ty','tz'),3)}
        else:tracks={k:[[t,float(xyz[t*4,owner,i]),'LINEAR',0.,0.]for t in range(duration+1)]for i,k in enumerate(('tx','ty','tz'),3)}
        by_clock={};ledger=[]
        if record is not None:
            for e in record['events']:
                values=[]
                for track,raw in e['values']:
                    if track not in B.ANGULAR_SCALE:continue
                    chosen=list(raw);target=e['clock']+e['payload']
                    if right_word is not None and game==21 and track==0 and e['opcode']in(4,6,11)and target>=80:
                        S.need(e['opcode']==6 and e['payload']==1 and 80<=target<=96 and chosen[0]==0xC1AFEDDF,
                            'Only actual17 Right-rx finite plateau VALUEs; no RATE/op/time choice')
                        choices.append(dict(game=game,track=track,clock=e['clock'],target_tick=target,old_word=chosen[0],new_word=right_word))
                        chosen[0]=right_word
                    values.append((track,tuple(chosen)));ledger.append(dict(clock=e['clock'],opcode=e['opcode'],payload=e['payload'],track=track,raw_words=chosen))
                if values:by_clock.setdefault(e['clock'],[]).append({**e,'values':values})
        expected.append(ledger)
        for e in B.xyz_events(tracks,duration,loop):by_clock.setdefault(e['clock'],[]).append(e)
        raw=bytearray();clock=0
        for at,events in sorted(by_clock.items()):
            if at>clock:raw.extend(B.MA._cmd(2,0,at-clock));clock=at
            for e in events:
                raw.extend(B.MA._cmd(e['opcode'],sum(1<<k for k,w in e['values']),e['payload']))
                for k,values in e['values']:
                    for w in values:raw.extend(struct.pack('>I',w))
        if clock<duration:raw.extend(B.MA._cmd(2,0,duration-clock))
        if loop:raw.extend(B.MA._cmd(1,0,0));fix=[(len(raw),0)];raw.extend(bytes(4))
        else:raw.extend(B.MA._cmd(0,0,0));fix=[]
        scripts.append((bytes(raw),fix))
    data=B.FT.write_file(scripts);newhead=min(i*4 for i,p in enumerate(scripts)if p is not None)
    newarray,new=B.programs(data,newhead,duration,loop)
    S.need(len(data)<=S.CAP and{i+4 for i,p in enumerate(newarray)if p is not None}==active|{26,31},'Unchanged cap/header and two already-proposed leaf programs only')
    for before,after in zip(expected,new):
        if before is None:S.need(after is None,'Original otherNULL remains NULL')
        else:S.need(after['nontranslation_ledger']==before,'Every source angular/scale event/rate/clock preserved except declared value choices')
    S.need((not choices)if right_word is None else len(choices)==17 and[x['target_tick']for x in choices]==list(range(80,97)),
        'Exactly17 semantic right plateau values or none')
    return data,newhead,dict(bytes=len(data),original_programs=len(active),new_programs=len(active)+2,
        terminal=1 if loop else 0,duration=duration,right_value_choices=choices,all_other_nontranslation_event_words_exact=True,
        raw_generated_binary_edits=False,source_event_recipe_before_existing_serialization=True)
