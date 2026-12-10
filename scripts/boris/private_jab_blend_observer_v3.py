"""V3 observes guarded BNE decisions, never aliased fallback target labels."""
import hashlib
import struct
from scripts.boris import native_jab_man_v2 as M
from scripts.boris.probe_native_jab_chain_v4 import Observe,state
from scripts.boris.probe_native_tween_primitive_v2 import fp_guard,physical_residual
from scripts.boris.captured_jab_subject_v2 import need
from scripts.humanoid.animation import unpack_pose


class PrivateManContext(M.ManContext):
    def __init__(self,view,facing):
        super().__init__(view,facing)
        q=self.q;begin=view.labels['BorisJabBlend.records'];end=view.labels['BorisJabBlend.records_end']
        base=view.labels['custom_heap'];pointer=view.labels['custom_heap_address'];raw=view.rom.block(begin,end-begin)
        need(end-begin==4288 and raw==bytes(4288)and 0x80400000<=begin<end<=base<0x80800000
             and view.rom.word(pointer)==base,'Exact compiled zero record image before custom_heap required')
        writes=[r for r in q.writes if max(begin,r[0])<min(end,r[0]+r[1])]
        reads=[at for at in q.reads if begin<=at<end]
        need(not writes,'Constructor mutated the records before the declared image mapping')
        for row in q.malloc_rows:
            at,n=row['result'],row['args'][0]
            need(not max(begin,at)<min(end,at+n),'Records alias an actual native allocation')
        for at,data in self.resources.values():
            need(not max(begin,at)<min(end,at+len(data)),'Records alias an actual relocated resource')
        need(not max(begin,self.anim)<min(end,self.anim+self.anim_size),'Records alias the real figatree heap')
        region=q.region(begin,len(raw))
        if region is None:
            need(not any(max(begin,at)<min(end,at+len(data))for at,data in q.regions),
                 'Record image partly overlaps a mapped region')
            q.map(begin,raw);mapping='new_exact_compiled_zero_image'
        else:
            need(self.block(begin,len(raw))==raw,'Existing record region is live/nonzero; never overwrite it')
            mapping='existing_unmutated_exact_compiled_zero_image'
        need(all(view.rom.block(at,4)==bytes(4)for at in reads),'Constructor reads differ from the zero ROM image')
        self.record_image_boundary=dict(begin=begin,end=end,bytes=len(raw),compiled_custom_heap_base=base,
            compiled_custom_heap_pointer=pointer,current_native_custom_heap_cursor=q.read(pointer),
            constructor_observed_read_addresses=reads,constructor_native_writes=writes,
            exact_ROM_zero_sha256=hashlib.sha256(raw).hexdigest(),mapping=mapping,
            no_actor_FP_pose_clock_cache_or_publisher_seed=True,whole8Mi_capacity_accepted=False)


def banks(ctx):
    begin=ctx.view.labels['BorisJabBlend.records']
    return [ctx.block(begin+i*0x430,0x430).hex()for i in range(4)]


class BlendObserve(Observe):
    def __init__(self,ctx):
        super().__init__(ctx)
        self.private={ctx.view.labels['BorisJabBlend.'+n]:'BorisJabBlend.'+n
            for n in('capture_','install_','on_status_','handoff_','clear_')}
        self.fallbacks=[];self.branch_decisions=[]
        labels=ctx.view.labels;prefix='BorisJabBlend.prime_.'
        rate,missed,handoff=[labels[prefix+n] for n in('_rate_fallback','_missed_fallback','_handoff')]
        need(missed==handoff,'Expected actual shared missed/normal handoff label ABI differs')
        self.fallback_branches={}
        for pc in range(labels['BorisJabBlend.prime_'],labels['BorisJabBlend.handoff_'],4):
            word=ctx.rom.word(pc);offset=word&65535;offset=offset-65536 if offset&32768 else offset
            target=(pc+4+4*offset)&0xFFFFFFFF
            if word>>26==5 and target in(rate,missed):
                self.fallback_branches[pc]=dict(word=word,rs=(word>>21)&31,rt=(word>>16)&31,
                    target=target,kind='_rate_fallback' if target==rate else '_missed_fallback')
        actual=[(r['rs'],r['rt'],r['kind']) for r in self.fallback_branches.values()]
        need(actual==[(24,0,'_rate_fallback'),(25,0,'_missed_fallback'),
                      (8,9,'_rate_fallback'),(19,18,'_missed_fallback')],
             'Exact four compiled fallback BNE predicates differ')

    def close(self,pc):
        waiting=[r for r in self.pending if not r['returned']]
        super().close(pc)
        for row in waiting:
            if row['returned']and row['kind'].startswith('BorisJabBlend.'):
                row['banks_after']=banks(self.ctx);row['FP_guard_after']=fp_guard(self.ctx)

    def entry(self,pc):
        self.close(pc)
        if pc in self.fallback_branches:
            q=self.ctx.q;branch=self.fallback_branches[pc]
            need(pc not in q.traps and q.read(pc)==self.ctx.rom.word(pc)==branch['word']
                 and q.read(pc+4)==self.ctx.rom.word(pc+4)==0,
                 'Actual fallback conditional/delay instruction differs')
            left,right=q.r[branch['rs']],q.r[branch['rt']];taken=left!=right
            row=dict(iteration=self.tick,site=pc,**branch,left=left,right=right,taken=taken,
                native=state(self.ctx),actual_body_signature=[dict(source_joint=i,DObj=node,
                    cursor=q.read(node+0x70),anim_wait_word=q.read(node+0x74),
                    anim_frame_word=q.read(node+0x7C),anim_speed_word=q.read(node+0x78))
                    for i,node in enumerate(self.ctx.body)],
                observation='Actual guarded BNE operand comparison before execution; target alias is not a fallback witness')
            self.branch_decisions.append(row)
            if taken:self.fallbacks.append(row)
        if pc not in self.private:return super().entry(pc)
        q=self.ctx.q;kind=self.private[pc]
        need(pc not in q.traps and q.read(pc)==self.ctx.rom.word(pc),'Own runtime entry is trapped/stale')
        begin=self.ctx.view.labels['BorisJabBlend.records']
        expected=self.ctx.fp if kind.endswith('on_status_')else self.ctx.actor
        if kind.endswith('clear_'):
            need(q.r[4]in[begin+i*0x430 for i in range(4)],'Own clear is outside its exact record domain')
        else:need(q.r[4]==expected,'Own runtime received a foreign actor/FP')
        process=q.read(0x80046A60)
        need(process and q.read(process+0x18)==self.ctx.actor,'Own runtime lacks its actual scheduler owner')
        row=dict(sequence=len(self.events),iteration=self.tick,kind=kind,entry=pc,args=list(q.r[4:8]),
            return_pc=q.r[31],SP=q.r[29],before=state(self.ctx),banks_before=banks(self.ctx),
            FP_guard_before=fp_guard(self.ctx),returned=False)
        self.events.append(row);self.pending.append(row)


def scrubbed_banks(ctx):
    raw=[bytes.fromhex(b) for b in banks(ctx)]
    need(all(b[:0x2C]==bytes(0x2C) and b[0x30:]==bytes(0x400) for b in raw),
         'Snapshot header/pointers/pose survived a completed scheduler update')
    return [b.hex() for b in raw]


def remaining_packet(ctx,obs,handoff,slot,target):
    """Check native players before Map; retain finite EOF clock0 separately."""
    action=ctx.view.bindings[slot]['action'];tracks=ctx.view.tracks[slot]
    duration=tracks[0].duration;rows=[]
    for event in obs.events:
        if event['sequence']<=handoff['sequence'] or event['kind']!='PlayAnim':continue
        state_=event['after']
        if state_['status']!=action:continue
        clock=state_['clock'];eof=clock==0
        if eof:
            need(event['before']['clock']==duration-1 and
                 all(b['anim_wait_word']==0xFF7FFFFF for b in state_['body']),
                 'Finite EOF is not the retained authenticated terminal pose')
            expected_clock=duration
        else:
            need(clock>=target and all(b['anim_frame']==clock for b in state_['body']),
                 'Unexpected post-contact native body-clock domain')
            expected_clock=clock
        expected=[list(unpack_pose(tracks[i].sample(expected_clock))) for i in range(25)]
        residual=[physical_residual(b['TRS'],expected[i],expected[i]) for i,b in enumerate(state_['body'])]
        need(all(r['within_budget'] for r in residual),
             'Ordinary post-contact player differs from the unchanged packet/terminal pose')
        rows.append(dict(iteration=event['iteration'],sequence=event['sequence'],
            native_clock=clock,reference_packet_clock=expected_clock,finite_EOF_retained=eof,
            maximum_local_residual=max(x for r in residual for x in r['errors']),
            F32_budget='Unchanged eight-ULP physical_residual; before native Map'))
    need(rows and rows[0]['native_clock']==target,'First ordinary player must reach exact contact4/5')
    return dict(slot=slot,contact=target,players=rows,
        maximum_local_residual=max(r['maximum_local_residual'] for r in rows),
        EOF_clock_not_rewritten=True)


def check_runtime(ctx,out,obs,scenario):
    out['actual_fallback_conditional_decisions']=obs.branch_decisions
    out['fallback_classification']='Actual guarded BNE predicates, never aliased label entry'
    out['rate_or_missed_clock_branch_witnesses']=obs.fallbacks
    need(not obs.fallbacks,'Normal-rate private smoke took an unsupported rate/missed-clock fallback')
    port=ctx.q.read(ctx.fp+0xD,1);need(0<=port<4,'Actual actor port outside fixed four-row storage')
    installs=[r for r in obs.events if r['kind']=='BorisJabBlend.install_']
    handoffs=[r for r in obs.events if r['kind']=='BorisJabBlend.handoff_']
    captures=[r for r in obs.events if r['kind']=='BorisJabBlend.capture_' and
              int.from_bytes(bytes.fromhex(r['banks_after'][port])[:4],'big')==2]
    count=0 if scenario=='single' else 2
    need(len(installs)==len(handoffs)==len(captures)==count,'Actual capture/install/prepare domain differs')
    witnesses=[]
    for capture,install,handoff,(slot,target) in zip(captures,installs,handoffs,(('JAB2',4),('JAB3',5))):
        need(capture['return_pc']==0x800E74C8,'Capture was not called by the real pre-reset proc_status JALR')
        row=bytes.fromhex(capture['banks_after'][port])
        expected_pose=b''.join(struct.pack('>9f',*r['TRS']) for r in capture['before']['body'])
        need(row[0xA4:0x428]==expected_pose and
             struct.unpack_from('>25I',row,0x40)==tuple(ctx.body),
             'Captured225 words/pointers differ bitwise from actual pre-reset DObjs')
        pose=[[struct.unpack_from('>f',row,0xA4+36*i+4*j)[0] for j in range(9)] for i in range(25)]
        residual=[physical_residual(r['TRS'],pose[i],pose[i]) for i,r in enumerate(install['after']['body'])]
        need(all(r['within_budget'] for r in residual) and install['after']['clock']==0,
             'Runtime restore/tween-apply0 differs from incoming pose')
        need(install['FP_guard_before']==install['FP_guard_after'],'Install changed protected FP/scripts/physics')
        need(handoff['before']['clock']==handoff['after']['clock']==target-1 and
             all(a['TRS']==b['TRS'] for a,b in zip(handoff['before']['body'],handoff['after']['body'])) and
             handoff['FP_guard_before']==handoff['FP_guard_after'],
             'Runtime handoff changed pre-contact visible pose/clock/scripts')
        packet=remaining_packet(ctx,obs,handoff,slot,target)
        witnesses.append(dict(target=target,capture_clock=capture['before']['clock'],
            capture_return_PC=capture['return_pc'],captured225_words_bit_exact=True,
            restore_F32_max=max(x for r in residual for x in r['errors']),
            prime_clock=handoff['after']['clock'],next_player_clock=packet['players'][0]['native_clock'],
            remaining_packet=packet))
    out['private_runtime_witnesses']=witnesses
    out['mid_blend_rate_or_skipped_clock_accepted']=False
