"""Fresh actual full29 Skellington105 battle-entry feasibility context.

No CSS actor or RAM image is reused. This names the existing native subsystem
prefix used by the character probes, with current compiled File/size metadata.
Only scene/constructor API arguments and scratch descriptors are host inputs.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import struct
import sys
import time

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import symbols
from scripts.bomberman.probe_native_source_throw_v1 import Cpu,InitRom
from scripts.bomberman.runtime.verify_native_heap import relocation_size

MAPPED=((0x800A1980,0x800A44D0),(0x80131B00,0x8018CF80),(0x8018D0C0,0x8018E480))


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def chain(path):
    p=path.absolute()
    for node in [*reversed(p.parents),p]:
        if not node.exists():continue
        s=node.lstat()
        need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,
             'Reparse path refused: '+str(node))
    return p


def inventory(root,limit=12000):
    root=chain(root);out={}
    for p in sorted(root.rglob('*')):
        chain(p);s=p.lstat()
        if stat.S_ISREG(s.st_mode):out[p.relative_to(root).as_posix()]=sha(p.read_bytes())
        else:need(stat.S_ISDIR(s.st_mode),'Nonregular protected input')
        need(len(out)<=limit,'Protected inventory exceeds bound')
    return out


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    spec.loader.exec_module(m);return m


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capture','observer','output','readiness'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('rom-sha256','symbols-sha256','observer-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args();cap=chain(a.capture);out=chain(a.output);observer=chain(a.observer)
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator sole lease required')
    need('..'not in out.parts and out.is_relative_to(ROOT/'artifacts/skellington'),
         'Entry feasibility output must stay in ignored artifacts/skellington')
    need(not out.exists() and cap!=out and cap not in out.parents and out not in cap.parents,
         'Fresh disjoint output required')
    need(sha(observer.read_bytes())==a.observer_sha256,'Exact observer pin required')
    ready=json.loads(chain(a.readiness).read_bytes())
    need(ready['schema']=='skellington-full29-entry-feasibility-readiness-v1','Exact own full29 readiness role required')
    for name,digest in ready['consumed_code_RAW'].items():
        need(sha((ROOT/name).read_bytes())==digest,'Frozen entry-feasibility code differs: '+name)
    readiness_raw_at_start=sha(chain(a.readiness).read_bytes())
    before=inventory(cap);canonical=inventory(ROOT/'extra_characters/Skellington',512)
    need(canonical==ready['source105_RAW'],'Installed105 input differs from this baseline probe; do not project another layer')
    delays={str(x):sha(x.read_bytes()) for x in (ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm')}
    build=json.loads((cap/'build.json').read_bytes())
    receipt=json.loads((cap/'build-receipt.json').read_bytes())
    need(receipt['rom_sha256']==ready['rom_sha256']==a.rom_sha256
         and receipt['package_count']==29 and receipt['Jack_private_movement_excluded'] is True
         and receipt['package_inputs_unchanged'] is True,'Exact delivered full29/current105 input role required')
    for name,digest in ready['delivered_evidence_RAW'].items():
        need(sha((cap/name).read_bytes())==digest,'Actual full29 authority differs: '+name)
    rom_path=cap/ready['rom_filename']
    need(sha(rom_path.read_bytes())==build['rom_sha256']==a.rom_sha256,
         'Matching captured ROM required')
    need(sha((cap/'symbols.log').read_bytes())==build['symbols_sha256']==a.symbols_sha256,
         'Matching captured symbols required')
    source=inventory(cap/'source-snapshot-Skellington',512)
    need(source==ready['source105_RAW'] and len(source)==105,'Full actual installed105 source-input ledger differs')
    profile=json.loads((cap/'source-snapshot-Skellington/profile.json').read_bytes())
    bindings=json.loads((cap/'source-snapshot-Skellington/animation_sources.json').read_bytes())
    need(len(profile['joints'])==26,'Current native26 source required')
    need(len(bindings)==63,'Actual original63 ordinary bindings required')
    rom=InitRom(rom_path);labels=symbols(cap/'symbols.log')
    own=rom.fighter_id(labels['Character.SKELLINGTON_character_struct'])
    ft=labels['Character.SKELLINGTON_character_struct']
    need(own==int(receipt['packages']['Skellington'],0),'Actual symbols/FT roster kind differs')
    content=json.loads((cap/'compiled-current-content.json').read_bytes())
    rows=[r for r in content['packages']if r['package']=='Skellington']
    need(content['passed'] is True and len(rows)==1 and rows[0]['kind']==own
         and rows[0]['animation_count']==64,'Exact full29 own compiled identity absent')
    # A private copy changes its CPU factory only; the shared test module stays immutable.
    FILES=module(ROOT/'tests/css_native_files.py','_skellington_fresh_battle_files')
    FILES.Mips=Cpu
    files=FILES.NativePreviewFiles(rom,labels,screen=0x16,status_count=120,force_count=7)
    q=files.cpu
    observer_module=module(observer,'_skellington_fresh_battle_observer')
    helpers={str(Path(m.__file__).absolute().relative_to(ROOT)):sha(Path(m.__file__).read_bytes())
        for m in list(sys.modules.values()) if getattr(m,'__file__',None)
        and str(Path(m.__file__).absolute()).startswith(str(ROOT))
        and Path(m.__file__).suffix=='.py' and Path(m.__file__).is_file()}
    helpers[Path(__file__).absolute().relative_to(ROOT).as_posix()]=sha(Path(__file__).read_bytes())
    out.mkdir(parents=True)
    report=dict(schema='skellington-full29-installed105-fresh-battle-entry-feasibility-v1',passed=False,
        ROM_sha256=a.rom_sha256,symbols_sha256=a.symbols_sha256,fighter_id=own,
        source_inventory=source,helpers=helpers,no_live_RAM_seed=True,no_host_FP_or_moveset_pointer=True,
        native_setup_API_then_actual_GC_entry=True,Man_or_terrain_or_gameplay_accepted=False,native_GPU_accepted=False,
        initialization=q.initialization_receipt,native_entries=[],subsystems=[],phase='mapping')
    started=time.monotonic()
    def save():
        (out/'native-battle-context.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    def block(at,n):
        r=q.region(at,n);need(r is not None,'Unmapped actual native range: '+hex(at))
        data,off=r;return bytes(data[off:off+n])
    def run(entry,a0=None,a1=0,a2=0,a3=0,limit=12000000):
        report['entry']=hex(entry)
        need(entry not in q.traps and q.read(entry,instruction=True)==rom.word(entry),
             'Native required entry trapped or not matching captured ROM: '+hex(entry))
        report['native_entries'].append(entry);q.r[5:8]=[a1,a2,a3]
        q.run(entry,a0=a0,limit=limit)
        if q.pc==0x8FFFFFFC and getattr(q,'native_entry_observer',None):q.native_entry_observer(q.pc)
        return q.r[2]
    def zero(c):
        r=c.region(c.r[4],c.r[5]);need(r is not None,'bzero outside mapped native range')
        data,off=r;data[off:off+c.r[5]]=bytes(c.r[5])
    class Boundary(Exception):pass
    def boundary(c):raise Boundary()
    def prefix(entry,stop):
        need(stop not in q.traps,'Preexisting prefix stop service')
        q.traps[stop]=boundary
        try:run(entry,limit=300000)
        except Boundary:report['subsystems'].append(dict(entry=entry,declared_stop=stop))
        else:raise ValueError('Actual native prefix did not reach declared stop')
        finally:q.traps.pop(stop,None)
    def status():
        table_at=labels['file_table'];table_end=labels['custom_heap_address']
        hook=labels['CharacterSelect.move_filetable_']
        need(table_end-table_at==0x800,'Actual compiled static File reservation differs')
        words=[0x3C0B0000,0x356B0300,0xAC4B001C,0x3C0B0000|(table_at>>16),
               0x356B0000|(table_at&0xFFFF),0xAC4B0020,0x03E00008,0xAC4E002C]
        need(q.read(0x800CE018,instruction=True)==0x08000000|((hook>>2)&0x03FFFFFF)
             and [q.read(hook+i*4,instruction=True) for i in range(8)]==words,
             'Actual native occupied-File pointer/capacity producer differs')
        rows=[]
        for count,capacity,pointer,expected_at,declared,backing in (
                (0x800D62F8,0x800D62FC,0x800D6300,table_at,768,256),
                (0x800D6304,0x800D6308,0x800D630C,0x803A2000,7,7)):
            n,cap_,at=[q.read(x) for x in (count,capacity,pointer)]
            # Source_main's native patch declares768 but its actual .fill is0x800.
            need(at==expected_at and cap_==declared and 0<=n<=min(cap_,backing,files.table_count),
                 'Native occupied File metadata/extent exceeds physical backing')
            need(at and q.region(at,n*8) is not None,'Native File table range missing')
            entries=[]
            for i in range(n):
                fid,base=q.read(at+i*8),q.read(at+i*8+4)
                need(fid<len(files.table) and base and q.region(base,len(files.table[fid].extract('data'))) is not None,
                     'Native resident File identity/extent invalid')
                entries.append(dict(file_id=fid,base=base))
            rows.append(dict(count=n,capacity=cap_,pointer=at,physical_records=backing,entries=entries))
        return rows
    try:
        q.map(0x800C7840,rom.data[0x800C7840-0x80084620:0x800D62E0-0x80084620])
        q.map(0x800D6FE0,rom.data[0x800D6FE0-0x80084800:0x80116000-0x80084800])
        q.map(0x803903E0,rom.data[0x803903E0-0x80288A20:0x803929D0-0x80288A20])
        # Map battle text/data BEFORE any actor exists, never over a CSS heap.
        for begin,end in MAPPED:q.map(begin,rom.block(begin,end-begin))
        report['fresh_battle_segments']=[dict(begin=b,end=e,sha256=sha(block(b,e-b))) for b,e in MAPPED]
        for i in range(files.fighter_count):
            data=q.read(0x80116E10+i*4);menu,at=q.read(data+0x68),q.read(data+0x70)
            if 0x80390000<=at<0x80400000:q.map(at,rom.data[at-0x80288A20:at-0x80288A20+4])
            n=q.read(at);need(n<=64,'Current native menu extent out of bound')
            if 0x80390000<=menu<0x80400000:q.map(menu,rom.data[menu-0x80288A20:menu-0x80288A20+n*12])
        q.map(0x81000000,bytes(0x10000));q.map(0x81300000,bytes(0x2000))
        q.traps.pop(0x80009968);q.traps[0x800315B0]=zero
        task=rom.offset(0x8018E3F4)
        setup=[0]*27
        for index,off in ((2,0x44),(10,0x58),(20,0x74),(23,0x7C),(26,0x84)):
            setup[index]=struct.unpack_from('>I',rom.data,task+off)[0]
        for i,v in enumerate(setup):q.write(0x81008000+i*4,v)
        run(0x8000A6E0,0x81008000)
        report['phase']='native-all-kind-sizing';requests=[];cache={}
        def size(c):
            fid=c.r[4]
            if fid not in cache:cache[fid]=relocation_size(files.table,fid)
            requests.append(fid);c.r[2]=cache[fid]
        q.traps[0x800CDBD0]=size
        try:run(0x800D6FE0,limit=30000000)
        finally:q.traps.pop(0x800CDBD0,None)
        expected=[relocation_size(files.table,q.read(ft)),0,0];routes=[]
        for domain,array,n in (('main',q.read(ft+0x64),q.read(ft+0x6C)),
                               ('menu',q.read(ft+0x68),q.read(q.read(ft+0x70)))):
            need(0<n<=512,'Bounded actual motion extent required');maximum=0
            for i in range(n):
                fid,offset,flags=[q.read(array+i*12+k*4) for k in range(3)]
                if fid and not flags&2:
                    length=relocation_size(files.table,fid);maximum=max(maximum,length)
                    routes.append(dict(domain=domain,index=i,file_id=fid,offset=offset,flags=flags,bytes=length))
            if domain=='main':expected[1]=maximum
            else:expected[2]=max(expected[1],maximum)
        actual=[q.read(labels['Character.SEGMENT_SIZE_TABLE']+own*12+k*4) for k in range(3)]
        need(actual==expected,'Actual native all-kind sizing differs from current descriptor enumeration')
        report['native_sizing']=dict(actual=actual,mathematical=expected,routes=routes,requests=len(requests))
        for i,v in enumerate((files.table_start,files.table_count,0,0,0x803A1000,120,0x803A2000,7)):
            q.write(0x81009000+i*4,v)
        run(0x800CDF78,0x81009000)
        q.alloc_calls=[];q.observe_alloc=True
        q.traps.pop(0x801159F8);q.traps.pop(0x801159B0)
        run(0x80115890);run(0x800D7194,2,1)
        report['phase']='native-scene-defaults'
        default=block(0x800A3FC8,0x1F0);scene=block(0x800A3F80,0x48)
        prefix(0x800A19E0,0x800D6FE0)
        expected_default=bytearray(default)
        for off,value in ((3,3),(6,8),(7,3),(9,1),(0x1C,0)):expected_default[off]=value
        need(block(0x800A4B18,0x1F0)==default and block(0x800A4EF8,0x1F0)==default
             and block(0x800A4D08,0x1F0)==expected_default and block(0x800A4AD0,0x48)==scene,
             'Native SC default copy/Settings hook differs')
        transfer=0x800A4D08
        for off,v in ((1,6),(2,0),(4,1),(5,0)):q.write(transfer+off,v,1)
        q.write(0x800A4ADF,6,1);q.write(0x800A4AD0,0x16,1)
        for port in range(4):
            row=transfer+0x20+port*0x74;q.write(row+2,0 if port==0 else 2,1)
            if port==0:
                for off,v in ((3,own),(4,0),(5,0),(0xB,q.read(transfer+7,1))):q.write(row+off,v,1)
        q.r[29]=0x81301000;prefix(0x8018E190,0x80007024)
        need(q.read(0x800A50E8)==transfer and q.read(transfer,1)==1 and q.read(transfer+1,1)==6,
             'Native VS match publication differs')
        for name,entry in (('placement',0x800EC130),('MP',0x800FC284),('IT',0x8016DEA0),
                           ('GR',0x80105600),('WP',0x801654B0),('EF',0x800FD300)):
            report['phase']='native-'+name
            if name=='EF':q.record_processes=True;q.native_processes=[];q.root_ejections=[]
            run(entry);report['subsystems'].append(dict(name=name,entry=entry,returned=True))
        ground,geom=q.read(0x80131300),q.read(0x80131368)
        need(ground and geom and q.read(ground+0x40)==geom,'Actual native stage publication missing')
        for published,off in ((0x80131370,4),(0x80131374,8),(0x80131378,12),(0x80131380,24)):
            need(q.read(published)==q.read(geom+off),'Actual stage array/header join differs')
        def controller(c):
            need(c.r[4] in range(4) and c.r[5] in (0,1,2),'Invalid rumble-device command')
        def sound(c):c.r[2]=0
        q.traps[0x800043C0]=controller;q.traps[0x800269C0]=sound
        run(0x801156E4);run(0x801653E0)
        report['phase']='native-one-actor-construction'
        run(0x800FAF64,0,0x81005000)
        need(all(q.read(q.read(ft+off))==0 for off in (0x28,0x2C,0x34)),
             'Fresh constructor must not inherit CSS file publication')
        run(0x800D786C,own);anim=run(0x800D78B4,own)
        published={name:dict(file_id=q.read(ft+id_off),pointer_cell=q.read(ft+cell_off),
            base=q.read(q.read(ft+cell_off))) for name,id_off,cell_off in
            (('Main',0,0x28),('motionbank',4,0x2C),('model',0xC,0x34))}
        residents={r['file_id']:r['base'] for b in status() for r in b['entries']}
        for name,row in published.items():
            need(row['base'] and residents.get(row['file_id'])==row['base'],'Native file publication absent: '+name)
            raw=bytes(files.table[row['file_id']].extract('data'));row['File_RAW_sha256']=sha(raw);row['bytes']=len(raw)
            if name in ('Main','model'):
                expected_file=cap/'processed-Skellington'/('main.bin' if name=='Main' else 'character.bin')
                need(raw==expected_file.read_bytes(),'Compiled file differs from matching processed package: '+name)
        desc=0x81004000
        for i,v in enumerate(rom.block(0x80116DD0,0x40)):q.write(desc+i,v,1)
        q.write(desc,own)
        for i,v in enumerate(block(0x81005000,12)):q.write(desc+4+i,v,1)
        q.write(desc+0x10,1);q.write(desc+0x14,0,1);q.write(desc+0x15,0,1)
        q.write(desc+0x1B,q.read(transfer+0x20+0xB,1),1)
        q.write(desc+0x1F,q.read(desc+0x1F,1)|0x80,1)
        q.write(desc+0x28,0);q.write(desc+0x2C,0x80045228);q.write(desc+0x38,anim)
        need(block(0x80045228,10)==bytes(10),'Fresh actual controller must be neutral')
        begin=len(q.native_processes);actor=run(0x800D7F3C,desc);fp=q.read(actor+0x84)
        run(0x800E7C4C,0,actor)
        need(q.read(fp+8)==own and q.read(fp+0x20)==0 and q.read(fp+0x9C4)==ft
             and q.read(transfer+0x20+0x58)==actor,'Actual constructed actor/FTData/scene identity differs')
        need(q.read(0x800466FC)==actor and q.read(actor+4)==0,'Native one-actor fighter list differs')
        procs=[r for r in q.native_processes[begin:] if int(r['gobj'],16)==actor]
        need(len(procs)==6 and {r['priority'] for r in procs}==set(range(6)),'Native six actor processes missing')
        for at,n in ((actor,0x88),(fp,0xB00),(q.read(actor+0x74),0x88),(anim,actual[1])):
            need(0x80000000<=at<at+n<=0x80800000 and q.region(at,n) is not None,
                 'Actual actor/native animation heap range invalid')
        # The initialized battle DATA contains native pool pointers and changes
        # legitimately. Only executable text is immutable after initialization.
        for b,e in ((0x800A1980,0x800A3F80),(0x80131B00,0x8018CF80)):
            need(block(b,e-b)==rom.block(b,e-b),'Initialization allocations overwrote battle initialized text/data')
        report.update(actor=actor,FP=fp,published_files=published,native_processes=procs,
            actual_descriptor=block(desc,0x40).hex(),native_File_status=status(),native_allocations=q.alloc_calls,
            native_DMA_count=len(files.dma_reads),native_decompressions=len(files.decompressions),
            phase='actual-native-observation')
        result=observer_module.observe(dict(cpu=q,rom=rom,labels=labels,actor=actor,fp=fp,profile=profile,
            output=out,ROM_sha256=a.rom_sha256,observer_sha256=a.observer_sha256,
            full29_source_package=cap/'source-snapshot-Skellington',native_File_status=status,
            fresh_battle_context=dict(schema=report['schema'],initialized=True,mapped_segments=report['fresh_battle_segments'],
                published_files=published,source_inventory=source,actor=actor,FP=fp)))
        report.update(observation=result,passed=result['passed'],phase='complete')
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e),PC=getattr(q,'pc',None),GPR=list(q.r));raise
    finally:
        checks=dict(captured_inputs_unchanged=inventory(cap)==before,canonical_source_unchanged=inventory(ROOT/'extra_characters/Skellington',512)==canonical,
            readiness_unchanged=sha(chain(a.readiness).read_bytes())==readiness_raw_at_start,
            helper_bytes_unchanged=all(sha((ROOT/n).read_bytes())==v for n,v in helpers.items()),
            InputDelay_unchanged=all(sha(Path(n).read_bytes())==v for n,v in delays.items()))
        report.update(protections=checks,passed=report['passed'] and all(checks.values()),elapsed_seconds=time.monotonic()-started)
        save();need(all(checks.values()),'Protected fixture inputs changed')


if __name__=='__main__':main()
