"""Actual Boris129 capture view; V2 matches native LUI/ADDIU File operands.

This does not manufacture a player, execute CPU code, or borrow another
fighter's source qualification. The coordinator supplies actual capture pins.
"""
import hashlib
import json
from pathlib import Path
import re
import stat
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model'), str(ROOT/'tests')]
import yaml
from SSB import N64, SSBtbl
from tests.blitz_mips import symbols
from scripts.boris.native_jab_man_v1 import ManRom
from scripts.humanoid.animation import decode_tracks

SOURCE = 'b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286'
PROFILE = '1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af'
ACTIONS = {'IDLE': 0xA, 'JAB1': 0xBE, 'JAB2': 0xBF, 'JAB3': 0xDC,
           'RAPID_START': 0xDD, 'RAPID_LOOP': 0xDE, 'RAPID_END': 0xDF}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe(path):
    p = Path(path).absolute()
    for part in [*reversed(p.parents), p]:
        if part.exists():
            st = part.lstat()
            need(not stat.S_ISLNK(st.st_mode) and not getattr(st, 'st_file_attributes', 0)&0x400,
                 'Reparse input/output path refused: '+str(part))
    return p


def inventory(root):
    out = {}
    for path in sorted(safe(root).rglob('*')):
        safe(path)
        if path.is_file():
            out[path.relative_to(root).as_posix()] = sha(path)
        else:
            need(path.is_dir(), 'Nonregular protected input')
        need(len(out) < 20000, 'Protected inventory exceeds bound')
    return out


def load(path):
    return json.loads(safe(path).read_bytes())


def asm_value(raw, hi, lo):
    a, b = struct.unpack_from('>I', raw, hi)[0], struct.unpack_from('>I', raw, lo)[0]
    need(a>>26 == 15 and b>>26 == 9 and (a>>16&31)==(b>>21&31)==(b>>16&31),
         'Expected native File metadata LUI/ADDIU operands')
    low=b&0xFFFF
    return (((a&0xFFFF)<<16)+(low-0x10000 if low&0x8000 else low))&0xFFFFFFFF


class CapturedBoris129:
    def __init__(self, capture, package, ready):
        self.capture, self.package = safe(capture), safe(package)
        self.RAW = inventory(self.package)
        need(len(self.RAW)==129 and self.RAW==ready['canonical129_RAW']
             and self.RAW['boris.blend']==SOURCE and self.RAW['profile.json']==PROFILE,
             'Exact current Boris129 source role required')
        self.source = self.capture/'source-snapshot-Boris'
        self.processed = self.capture/'processed-Boris'
        need(inventory(self.source)==self.RAW, 'Actual complete captured Boris source differs')
        self.processed_RAW = inventory(self.processed)
        need(self.processed_RAW==ready['processed_Boris_RAW'], 'Actual processed capture ledger differs')
        self.authority = self.capture/'Boris-capture-authority.json'
        need(sha(self.authority)==ready['Boris_capture_authority_sha256'], 'Actual Boris capture authority pin required')
        self.capture_RAW = ready['capture_evidence_RAW']
        for relative, digest in self.capture_RAW.items():
            need(not Path(relative).is_absolute() and '..' not in Path(relative).parts,
                 'Capture authority paths must stay relative')
            need(sha(self.capture/relative)==digest, 'Actual capture evidence changed: '+relative)
        self.rom_path = safe(self.capture/ready['rom_filename'])
        self.symbol_path = safe(self.capture/'symbols.log')
        need(self.rom_path.parent==self.capture and sha(self.rom_path)==ready['rom_sha256']
             and sha(self.symbol_path)==ready['symbols_sha256'], 'Matching captured ROM/symbols required')
        self.rom, self.labels = ManRom(self.rom_path), symbols(self.symbol_path)
        need(self.rom.data[:4]==bytes.fromhex('80371240') and
             self.rom.data[0x20:0x34].rstrip(b' ')==b'REMIX EXTRA SRAM96' and
             self.rom.data[0x3C:0x40]==b'EDE\x40', 'Explicit full29 SRAM96 ROM subject required')
        self.table_position = struct.unpack_from('>I', self.rom.data, 0x41F08)[0]
        self.table_count = asm_value(self.rom.data, 0x527E8, 0x527F8)
        need(self.table_position==asm_value(self.rom.data,0x527E4,0x527F4)
             and 0<self.table_count<65536 and 0<self.table_position<len(self.rom.data)-(self.table_count+1)*12,
             'Actual File table code/data extent required')
        self.table = SSBtbl.fromROM(N64(self.rom.data),pos=self.table_position,num=self.table_count)
        need(len(self.table)==self.table_count, 'Decoded native File extent differs')
        pairs = re.findall(r'constant\s+(BORIS_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',
                           safe(self.capture/'File.asm').read_text())
        self.definitions = {name.upper():int(value,16) for name,value in pairs}
        need(len(pairs)==len(self.definitions) and len(set(self.definitions.values()))==len(pairs),
             'Boris File definitions duplicate or alias')
        self.profile, self.animations = load(self.source/'profile.json'), load(self.source/'animation_sources.json')
        need(len(self.animations)==82 and len(self.profile['joints'])==26
             and self.profile['engine']['common_start']==4, 'Actual current82/26 source contract required')
        self.tracks, self.resource_rows = {}, []
        for slot in self.animations:
            fid = self.definitions['BORIS_ANIM_'+slot]
            need(0<=fid<self.table_count, 'Absent own animation File')
            entry = self.table[fid]
            raw = bytes(entry.extract('data'))
            need(raw==(self.source/'animations'/f'{slot}.bin').read_bytes()
                 ==(self.processed/'animations'/f'{slot}.bin').read_bytes()
                 and (entry.tbl,entry.res)==(0,None), 'Actual full compiled/source/processed clip differs: '+slot)
            tracks = self.tracks[slot] = decode_tracks(raw,26)
            need(set(tracks)==set(range(26)) and len({t.duration for t in tracks.values()})==1
                 and all(t.loop is self.animations[slot]['loop'] for t in tracks.values()),
                 'Actual initialized native16 clip domain differs: '+slot)
            self.resource_rows.append(dict(slot=slot,file=fid,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.struct = self.labels['Character.BORIS_character_struct']
        # Derive the roster domain from matching sizing symbols; no fixed Boris ID.
        first,last = [self.labels[n] for n in ('Character.SEGMENT_SIZE_TABLE','Character.SEGMENT_SIZE_TABLE_END')]
        count,rem = divmod(last-first,12)
        need(not rem and 0<count<256, 'Matching actual roster extent required')
        matches = [i for i in range(count) if self.rom.word(0x80116E10+4*i)==self.struct]
        need(len(matches)==1, 'Boris FTData is not unique in actual roster')
        self.fighter_id = matches[0]
        need((self.rom.word(self.struct),self.rom.word(self.struct+12))==
             (self.definitions['BORIS_MAIN'],self.definitions['BORIS_CHARACTER']),
             'Derived Boris Main/model File mapping differs')
        self.static_rows = []
        cfg = yaml.safe_load((self.processed/'config.yaml').read_text())
        for role,name,key in (('BORIS_MAIN','main.bin','main'),('BORIS_CHARACTER','character.bin','character')):
            entry=self.table[self.definitions[role]];raw=bytes(entry.extract('data'))
            heads=tuple(None if int(str(v),16)==0x3FFFC else int(str(v),16) for v in cfg['offsets'][key])
            need(raw==(self.processed/name).read_bytes() and (entry.tbl,entry.res)==heads,
                 'Actual compiled/processed Main/model bytes or relocations differ: '+name)
            self.static_rows.append(dict(role=role,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
        self.bindings={slot:self.binding(slot,action) for slot,action in ACTIONS.items()}

    def binding(self,slot,action):
        at=(0x80128DD8+20*action if action<0xDC else
            self.labels['Character.BORIS_action_array']+20*(action-0xDC))
        words=[self.rom.word(at+4*i) for i in range(5)]
        index=words[0]>>22
        count=self.rom.word(self.struct+0x6C)
        need(not index&0x200 and 0< count <=512 and index<count, 'Actual direct primary motion count/index invalid')
        params=self.rom.word(self.struct+0x64)+12*index
        fid,command,flags=[self.rom.word(params+4*i) for i in range(3)]
        need(fid==self.definitions['BORIS_ANIM_'+slot] and flags==1,
             'Actual last-writer ordinary File/flags1 differs: '+slot)
        if slot!='IDLE':
            need(command==self.labels['BorisMeleeData.'+slot+'_moveset'], 'Boris-owned move script differs: '+slot)
        return dict(slot=slot,action=action,descriptor=at,descriptor_words=words,index=index,
                    file=fid,command=command,flags=flags,binary=bytes(self.table[fid].extract('data')))
