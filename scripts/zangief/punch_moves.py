"""Gated original-hand contact geometry with native jab/rapid event semantics.

No input, timer, callback, physics, selector or shared-row replacement. Native
nongeometry hit fields and all control words/times remain unchanged. This
generates no installed file and requires same-source full movie acceptance.
"""
import math
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.inspect_punch_match_v4 import SOURCE,AUTHOR,AUDIT


def hand_spheres(audit,review,operands):
    if not audit['pass_all']or(audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])!=(522,5742,204)or audit['source_sha256']!=SOURCE or audit['authoring_sha256']!=AUTHOR:raise ValueError('Actual passed source23/strict522 required')
    if not review.get('accepted_for_native_punch_kit')or review.get('source_sha256')!=SOURCE or review.get('strict_audit_sha256')!=AUDIT or review.get('author_sha256')!=AUTHOR or review.get('main_review_RAW_frames')!=316:raise ValueError('Actual same-source full316 RAW/12-movie review required')
    if not operands['pass_all']or operands['source23_sha256']!=SOURCE or operands['strict522_sha256']!=AUDIT:raise ValueError('Actual qualified43 unchanged native route operands required')
    result={};size=audit['default_size_applied_once'];count=0
    for slot,timing in PUNCHES.items():
        result[slot]=[]
        for pulse,(on,off)in enumerate(timing['windows']):
            side=timing['sides'][pulse]if'sides'in timing else timing['side'];rows=[r for r in audit['active_hand_surface_rows']if r['slot']==slot and on<=r['tick']<off and r['side']==side]
            if [r['tick']for r in rows]!=[q/4 for q in range(on*4,off*4)]:raise ValueError('All actual active hand quarters required: '+str((slot,pulse)))
            centers=[r['native_local_center']for r in rows];joints={r['actual_engine_joint']for r in rows}
            if any(c!=centers[0]for c in centers)or len(joints)!=1:raise ValueError('Actual rigid native hand identity changed')
            center=[round(v)for v in centers[0]];shift=math.dist(center,centers[0]);surface=max(r['native_local_radius']for r in rows);radius=math.ceil((surface+shift)*size)+3
            if radius>255 or radius<=0 or any(abs(v)>32767 for v in center):raise ValueError('Representable source-derived native hand sphere required')
            result[slot].append(dict(pulse=pulse,on=on,off=off,side=side,joint=joints.pop(),index=0,group=0,element=0,offset=center,radius=radius,actual_hand_quarters=len(rows),default_size_applied_once=size,minimum_radial_padding=radius-(surface+shift)*size));count+=len(rows)
    if count!=92:raise ValueError('All actual92 active source/native hand quarters required')
    return result


def move_data(audit,review,operands):
    spheres=hand_spheres(audit,review,operands);rows={r['slot']:r for r in operands['native_rows']};lines=['// Original wrestling hand contacts, actual native jab/rapid clocks/routes.',
        '// All source17/ground43 behavior, native callbacks/selectors/timers preserved.',
        '// Native NONE/group0 and nongeometry hit fields; actual hand surfaces.',
        'scope ZangiefPunchData {'];proof={}
    for slot,timing in PUNCHES.items():
        row=rows[slot];records=row['native_script']['records'];cursor=0;emitted=set();events=[];lines.append('    '+slot.lower()+':')
        for item in records:
            op=item['opcode'];tick=item['tick']
            if op in(0,1,2,34,35,36,37):continue
            if op in(3,4):
                if tick in emitted:continue
                selected=[s for s in spheres[slot]if s['on']==tick]
                if len(selected)!=1:raise ValueError('Actual native contact-on lacks one accepted source hand pulse')
                sphere=selected[0];old=item['words'];words=list(old);words[0]=(old[0]&~(127<<13))|(sphere['joint']<<13);x,y,z=sphere['offset'];words[1]=((sphere['radius']*2)<<16)|(x&65535);words[2]=((y&65535)<<16)|(z&65535)
                if (words[0]>>26,(words[0]>>23)&7,(words[0]>>20)&7,words[0]&15)!=(3,0,0,0):raise ValueError('Retain original unscaled NONE/group0/index0 native hit semantics')
                if words[0]&~(127<<13)!=old[0]&~(127<<13)or words[3:]!=old[3:]:raise ValueError('Nongeometry native hitbox fields changed')
                emitted.add(tick);event=dict(tick=tick,kind='source_hand',native_words=words,original_native_words=old,source_sphere=sphere)
            else:event=dict(tick=tick,kind='preserved_native_control',native_words=[item['word']],original_native_offset=item['offset'])
            if tick<cursor:raise ValueError('Actual native event time reverses within first rapid cycle')
            if tick>cursor:lines.append('    Moveset.WAIT('+str(tick-cursor)+')');cursor=tick
            lines.append('    dw '+','.join('0x%08X'%w for w in event['native_words']));events.append(event)
            if slot=='RAPID_LOOP'and tick==0 and op==47:lines.append('    rapid_cycle:')
        if sorted(emitted)!=[on for on,off in timing['windows']]:raise ValueError('Every source/native contact window must begin exactly once')
        if slot=='RAPID_LOOP':
            if not row['native_script']['actual_PauseScript_then_Goto']or cursor!=37:raise ValueError('Actual native PauseScript37/loop continuation required')
            lines.extend(['    dw 0x94000000 // actual native PauseScript, not a timed substitute','    Moveset.GO_TO(rapid_cycle)']);events.append(dict(tick=37,kind='preserved_PauseScript_Goto_cycle',native_PauseScript_word=0x94000000,actual_original_target=row['native_script']['actual_loop_target']))
        else:lines.append('    Moveset.END()')
        proof[slot]=dict(duration=timing['duration'],loop=timing['loop'],source_hand_spheres=spheres[slot],events=events,native_callbacks=row['original_native_callbacks'],native_staling_id=row['staling_id'],no_input_or_selector_changes=True)
    lines.extend(['}','']);return('\n'.join(lines)).encode('ascii'),proof


def integration_source():
    lines=['// Six owned original punches; original native input/main/physics preserved.','include "./jab_data.asm"']
    for slot,row in PUNCHES.items():lines.append('Character.edit_action_parameters(ZANGIEF, 0x%X, File.ZANGIEF_ANIM_%s, ZangiefPunchData.%s, 0x1)'%(row['native_action'],slot,slot.lower()))
    return('\n'.join(lines)+'\n').encode('ascii')
