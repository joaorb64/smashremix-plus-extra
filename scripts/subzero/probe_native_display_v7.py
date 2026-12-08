"""Observe actual Sub-Zero native CSS construction and emitted body displays.

No source/model modification, GPU/emulator operation or native pose injection.
Reuses the previously executed actor fixture's exact CPU implementation only.
"""
import argparse, ast, hashlib, json, math, os, struct, sys, time, traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.test_css_preview_runtime import CssRom
from tests.blitz_mips import Mips, symbols, signed, word_float
import tests.css_native_files as files
from scripts.blitz_humanoid.profile import target
from scripts.subzero.native_specials import triangles as display_triangles
from scripts.subzero.native_material_capture_v1 import capture_draw as trace_draw

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args();assert os.environ.get('BLITZ_HEAVY_LOCK_HELD')=='1'
    out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    rompath=a.rom.resolve();capture=rompath.parent;receipt=json.loads((capture/'build-receipt.json').read_text())
    assert sha(rompath)==receipt['rom_sha256']=='901b9d14363da51b7cbeab0b247fbef689fd44a66e54656428a5e99a751694c5'
    package=ROOT/'extra_characters/SubZero';profile=json.loads((package/'profile.json').read_text());model=(package/'character.bin').read_bytes()
    protected={str(p.relative_to(package)).replace('\\','/'):sha(p) for p in package.rglob('*') if p.is_file()}
    parent_v6=ROOT/'artifacts/subzero/appearance-runtime-20261206/native-display-v6/native-display.json'
    assert sha(parent_v6)=='72eda8b230cdfac05a123ee3523ca96d1c9340a6c3aedbbdfc0ee3d05e6157f2'
    assert len(protected)==95 and protected==json.loads(parent_v6.read_bytes())['source_package_RAW']
    # Use only the exact existing Cpu class AST; never run the old full-roster job.
    old=ROOT/'artifacts/css-stability-audit-20261129';support=old/'probe_all_extra_graphics.py'
    node=next(n for n in ast.parse(support.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='Cpu')
    seed=(old/'initial-live.ram').read_bytes();namespace=dict(Mips=Mips,signed=signed,word_float=word_float,math=math,seed=seed)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(support),'exec'),namespace)
    class LightObservedCpu(namespace['Cpu']):
        def __init__(self, *args, **kwargs):
            self.light_calls=[];self.light_writes=[]
            super().__init__(*args, **kwargs)
        def ordinary(self, pc):
            if pc == 0x803904E0:
                self.light_calls.append(dict(entry=pc,return_address=self.r[31],
                    f12_word=self.f[12],f14_word=self.f[14],
                    a2=self.r[6],a3=self.r[7],stack_arg4=self.read(self.r[29]+0x10),
                    stack_arg5=self.read(self.r[29]+0x14)))
            return super().ordinary(pc)
        def write(self, address, value, size=4):
            if address < 0x803929E4 and address + size > 0x803929D8:
                self.light_writes.append(dict(pc=self.pc,address=address,size=size,value=value))
            return super().write(address, value, size)
    class VideoObservedCpu(LightObservedCpu):
        def __init__(self, *args, **kwargs):
            self.video_calls=[];self.video_writes=[];self.video_messages=[]
            super().__init__(*args, **kwargs)
        def ordinary(self, pc):
            if pc in (0x8013B33C,0x80007024,0x80006DC4,0x80006FB8,0x80006E64,0x80006E7C):
                self.video_calls.append(dict(entry=pc,return_address=self.r[31],arguments=list(self.r[4:8])))
            return super().ordinary(pc)
        def write(self, address, value, size=4):
            if address < 0x8004669C and address + size > 0x80046670:
                self.video_writes.append(dict(pc=self.pc,address=address,size=size,value=value))
            return super().write(address, value, size)
    files.Mips=VideoObservedCpu;rom=CssRom(rompath);labels=symbols(capture/'symbols.log')
    f=files.NativePreviewFiles(rom,labels);q=f.cpu
    report=dict(schema='subzero-native-display-observation-v7',rom_sha256=sha(rompath),symbols_sha256=sha(capture/'symbols.log'),
        support_sha256=sha(support),seed_sha256=sha(old/'initial-live.ram'),source_package_RAW=protected,
        boundaries=['ROM DMA','VPK decompression','particle registration','libc bzero','audio device commands','controller mailbox','task scheduler/GPU submission'],
        actual_native_constructor=False,actual_native_CPU_draw=False,GPU_or_live_acceptance=False,rows=[],phase='setup')
    def save():(out/'native-display.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    def run(entry,**kw):report['active_entry']=hex(entry);q.run(entry,limit=2000000,**kw)
    def block(at,n):
        region=q.region(at,n)
        if region is None:
            report['unavailable_GBI_read'] = dict(address=hex(at),bytes=n,active_entry=report.get('active_entry'))
            raise ValueError(f'Actual GBI read unavailable at {at:#x} length {n:#x}')
        data,offset=region;return bytes(data[offset:offset+n])
    def zero(c):
        data,offset=c.region(c.r[4],c.r[5]);data[offset:offset+c.r[5]]=bytes(c.r[5])
    def snap(actor):
        fp=q.read(actor+0x84);rows=[]
        for joint in profile['joints']:
            game=joint['engine_id'];d=q.read(fp+0x8E8+4*game)
            if not d:rows.append(dict(joint=joint['name'],game=game,DObj=None));continue
            parts=q.read(d+0x84)
            rows.append(dict(joint=joint['name'],game=game,DObj=d,parent=q.read(d+0x14),dl=q.read(d+0x50),flags=q.read(d+0x54,1),
                TRS_words=[q.read(d+o) for o in (0x1C,0x20,0x24,0x30,0x34,0x38,0x40,0x44,0x48)],parts=parts,
                parts_mode=q.read(parts) if parts else None,parts_flags=q.read(parts+0xC,1) if parts else None))
        return fp,rows
    # All mapped regions / device boundaries are copied from the passed native graphics fixture.
    q.map(0x80000400,rom.data[0x1000:0x1000+0x3F6D0])
    for begin,end,delta in ((0x800C7840,0x800D62E0,0x80084620),(0x800D6FE0,0x80116000,0x80084800),(0x803903E0,0x803929D0,0x80288A20),(0x80131B00,0x8013BA88,0x80001D80)):
        q.map(begin,rom.data[begin-delta:end-delta])
    q.traps[0x800315B0]=zero;q.traps.pop(0x80009968)
    q.traps.pop(0x803904E0, None) # actual native scene callback, not a lighting result service
    # Matching native overlay records: ROM data stops at BSS, not80392FF0.
    overlay_words=(0x001079C0,0x00109FB0,0x803903E0,0x803903E0,0x80390BE0,
                   0x80390BE0,0x803929D0,0x803929D0,0x80392A00)
    for record in (0x41DE4,0x923F0):
        assert struct.unpack_from('>9I',rom.data,record)==overlay_words
    report['lighting_context_correction']=dict(native_overlay_record_ROM_offsets=[0x41DE4,0x923F0],
        native_overlay_words=list(overlay_words),preserved_BSS_before_scene=[q.read(at) for at in (0x803929D8,0x803929DC,0x803929E0)],
        old_ROM_over_BSS_word=struct.unpack_from('>I',rom.data,0x803929E0-0x80288A20)[0],
        actual_native_setter_calls=q.light_calls,actual_BSS_writes=q.light_writes,
        manual_light_color_or_pose_writes=False)
    # New context: actual CSS outer entry owns native video setup. No direct
    # Video/ZBuffer/dimension/color writes are supplied by this observer.
    evidence_path=ROOT/'artifacts/subzero/native-video-context-preparation-v1/static-evidence.json'
    assert sha(evidence_path)=='0195a492762152ec8cadd26206fc350a346c1e15bd9d768358b04c39fb392ae6'
    evidence=json.loads(evidence_path.read_bytes())
    for row in evidence['ranges']:
        offset=int(row['ROM_offset'],16);begin=int(row['begin'],16);end=int(row['end'],16)
        raw=rom.data[offset:offset+end-begin]
        assert hashlib.sha256(raw).hexdigest()==row['sha256'] and block(begin,end-begin)==raw
    manager=rom.data[0x413E8:0x41428]
    assert hashlib.sha256(manager).hexdigest()==evidence['manager_wrapper']['sha256']
    assert block(0x800A2698,0x40)==manager, 'Resident actual manager wrapper differs from matching ROM'
    config=list(struct.unpack('>7I',block(0x8013B980,28)))
    assert config==evidence['actual_CSS_config_words']
    def video_snapshot():
        return {hex(at):q.read(at) for at in [*range(0x80046670,0x8004669C,4),0x8003B930,0x8003B934,0x8003B938,0x8003B93C]}
    report['native_video_context']=dict(parent_v6_capture_sha256='72eda8b230cdfac05a123ee3523ca96d1c9340a6c3aedbbdfc0ee3d05e6157f2',
        static_evidence_sha256=sha(evidence_path),actual_CSS_config_address=0x8013B980,actual_CSS_config_before=config,
        before_native_outer=video_snapshot(),native_calls=q.video_calls,native_writes=q.video_writes,
        synchronous_framebuffer_VI_messages=q.video_messages,manual_video_dimension_ZBuffer_or_color_writes=False,
        VI_hardware_scheduler_GPU_pixels_or_live_acceptance=False)
    def video_message(c):
        address,caller=c.r[4],c.r[31]
        if caller==0x80006E08:
            raw=block(address,0x30);words=list(struct.unpack('>12I',raw))
            assert words[:2]==[5,100] and words[9:12]==config[:3], 'Native framebuffer device message differs'
            kind='native_framebuffer_message'
        elif caller==0x80007014:
            raw=block(address,0x38);words=list(struct.unpack('>14I',raw))
            assert words[:2]==[4,100] and words[9:12]==config[4:7], 'Native VI device message differs'
            kind='native_VI_message'
        else:
            raise AssertionError('Unapproved native synchronous scheduler caller: '+hex(caller))
        c.video_messages.append(dict(kind=kind,entry=0x80000970,return_address=caller,address=address,
            raw_hex=raw.hex(),words=words,device_submission_only=True,no_result_register_or_native_state_injected=True))
        # The native routine is void. Only scheduler/VI/device transport stops.
    q.traps[0x80000970]=video_message
    report['boundaries'].append('Only two real native framebuffer/VI synchronous scheduler message submissions')
    q.traps[0x800269C0]=lambda c:c.r.__setitem__(2,0)
    q.traps[0x804A2C40]=lambda c:None
    task_roots=[]
    def submit(c):task_roots.append(dict(kind=c.r[4],begin=c.r[5],bytes=16))
    q.traps[0x80005240]=submit
    for at in (0x80004368,0x80005DA0):q.traps[at]=lambda c:None
    started=time.monotonic()
    try:
        data,at=q.region(0x8013BA88,0xA38);data[at:at+0xA38]=bytes(0xA38)
        start,end=labels['Character.SEGMENT_SIZE_TABLE'],labels['Character.SEGMENT_SIZE_TABLE_END']
        data,at=q.region(start,end-start);data[at:at+end-start]=(old/'revised-animation-sizes.bin').read_bytes()
        report['phase']='native_outer_scene_video_start';q.run(0x8013B33C,limit=15000000)
        report['native_video_context'].update(after_native_outer=video_snapshot(),
            actual_CSS_config_after=list(struct.unpack('>7I',block(0x8013B980,28))),actual_native_outer_returned=True)
        assert [m['kind'] for m in q.video_messages]==['native_framebuffer_message','native_VI_message']
        assert q.read(0x80046678)==config[4] and q.read(0x8004667C)==config[5]
        assert q.read(0x80046674)==(2 if config[6]&0x10 else 3)
        assert [q.read(at) for at in (0x80046688,0x8004668C,0x80046690)]==config[:3]
        assert q.read(0x80046670)==q.read(0x8013B98C)==0x800A3940
        assert q.video_writes and any(c['entry']==0x80007024 for c in q.video_calls)
        assert q.read(0x8013B9A8)==0x8013C4C0 and q.read(0x8013B9AC)==0x803903E0-0x8013C4C0
        report['lighting_context_correction']['BSS_after_native_scene']=[q.read(at) for at in (0x803929D8,0x803929DC,0x803929E0)]
        assert any(call['return_address']==0x8013B2E0 for call in q.light_calls), 'Genuine CSS scene light initializer was not observed'
        assert q.light_writes, 'No actual native menu-light BSS writes observed'
        own=rom.fighter_id(labels['Character.SUBZERO_character_struct']);report['fighter_id']=own
        for port in range(4):q.write(0x8013BA88+port*0xBC+0x84,0)
        panel=0x8013BA88;q.write(panel+0x48,own);run(0x80136128,a0=0)
        for frame in range(20):
            q.write(0x8003CB30,q.read(0x8003CB30)+1);run(labels['CharacterSelect.sync_slot_used_by_port'])
            if q.read(labels['CharacterSelect.dynamic_css.pending_ids'])==0xFFFFFFFF:break
        else:raise AssertionError('Sub-Zero preview queue did not drain')
        actor=q.read(panel+8);fp=q.read(actor+0x84);assert q.read(fp+8)==own
        report.update(actual_native_constructor=True,actor=actor,fp=fp)
        for selected in (False,True):
            q.write(panel+0x88,int(selected));run(0x8013494C,a0=actor)
            for tick in range(2):run(0x80390584,a0=actor)
            for context in (0,1):
                report['phase']='native_draw';report['selected']=selected;report['context']=context
                q.write(0x80046630,context);q.write(0x8003B6E8,q.read(0x8003B6E8)+1)
                task_roots.clear()
                for entry in (0x800049B0,0x80004AB0,0x800A26B8,0x800053CC,0x80004B9C):run(entry)
                _,nodes=snap(actor);known={r['dl']:r for r in nodes if r.get('dl')}
                streams=[]
                for channel in range(4):
                    meta=0x80046570+context*0x20+channel*8;begin,length=q.read(meta),q.read(meta+4);head=q.read(0x800465B0+channel*4)
                    assert begin<=head<=begin+length
                    if head>begin:
                        data=block(begin,head-begin);path=out/f'{int(selected)}-{context}-channel{channel}.bin';path.write_bytes(data)
                        streams.append(dict(channel=channel,begin=begin,bytes=len(data),sha256=sha(path)))
                assert task_roots,'Actual GPU task submission not observed'
                for task in task_roots:
                    wrapper=struct.unpack('>4I',block(task['begin'],16))
                    assert wrapper[0]==0xDE000000 and wrapper[2]==0xDE010000,wrapper
                report['pending_draw_state']=dict(selected=selected,context=context,
                    nodes=nodes,streams=streams,actual_task_roots=list(task_roots));save()
                trace = trace_draw(block, task_roots, nodes)
                calls = [dict(joint=n['joint'],dl=n['address'],entry_geometry=n['geometry'],
                    modelview_tokens=n['modelview_tokens'],projection_tokens=n['projection_tokens'])
                    for n in trace['own_DL_entries']]
                expected={j['name']:len(display_triangles(model,target(model,profile['descriptor']['high_offset']+j['index']*44+4))) for j in profile['joints'] if target(model,profile['descriptor']['high_offset']+j['index']*44+4)}
                emitted={n:sum(t['joint']==n for t in trace['triangles']) for n in expected}
                row=dict(selected=selected,context=context,actual_task_roots=list(task_roots),nodes=nodes,body_calls=calls,streams=streams,expected_triangles=expected,emitted_triangles=emitted,missing_or_changed={n:[v,emitted[n]]for n,v in expected.items()if v!=emitted[n]})
                trace_path = out / f'{int(selected)}-{context}-GBI-provenance.json'
                trace_path.write_text(json.dumps(trace, indent=2)+'\n', encoding='utf-8')
                row['GBI_provenance'] = dict(path=str(trace_path),sha256=sha(trace_path),
                    own_triangles=trace['own_triangles'],own_vertex_loads=trace['own_vertex_loads'],
                    matrices=len(trace['matrices']),maximum_modelview_depth=trace['maximum_modelview_depth'],
                    actual_native_fixed_matrix_words_and_cache_indices_saved=True,
                    RSP_fixed_point_transform_or_GPU_execution=False)
                report['rows'].append(row);report['actual_native_CPU_draw']=True;save()
                if trace['own_triangles'] != 741:
                    raise AssertionError('Actual native own GBI triangle/cache count differs from741')
                report['pending_draw_state']=None;save();q.calls.clear();q.writes.clear()
        report.update(phase='complete',all_body_DL_triangle_counts_match=all(not r['missing_or_changed']for r in report['rows']))
        if not report['all_body_DL_triangle_counts_match']:
            raise AssertionError('Actual native Sub-Zero draw omits or changes owned part triangles')
    except BaseException:
        report.update(exception=traceback.format_exc(),fault_pc=hex(q.pc),registers=[hex(v)for v in q.r],last_calls=[(hex(pc),args)for pc,args in q.calls[-16:]])
        raise
    finally:
        report['seconds']=time.monotonic()-started
        report['package_unchanged']=all(sha(package/n)==h for n,h in protected.items());save()
    print(json.dumps({k:report[k]for k in ('phase','seconds','fighter_id','all_body_DL_triangle_counts_match','package_unchanged')}))

if __name__=='__main__':main()
