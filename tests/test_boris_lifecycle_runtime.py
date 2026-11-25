"""Execute compiled Boris throw scripts, carry hook and entry/menu bindings.

Offline bounded MIPS execution with explicit release/audio/matrix boundaries.
Requires one freshly built ROM and that build's matching symbols.
"""
import argparse,hashlib,json,math,struct,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_boris_melee_runtime as melee
from test_boris_nsp_runtime import GOBJ,PLAYER,STACK
from test_boris_walk_runtime import parameters
from scripts.boris.lifecycle import SLOTS,GRABS,THROWS
from scripts.humanoid.animation import decode_tracks
from scripts.humanoid.profile import target
from smashremix_extra.image_appender import rgba5551,ia8,interleave
from PIL import Image

CONFIG=None
PACKAGE=ROOT/'extra_characters/Boris'
CARRY=GOBJ+0x7200
VICTIM=GOBJ+0x7400
VICTIM_PLAYER=GOBJ+0x7600

class LifecycleRom(melee.MeleeRom):
    @staticmethod
    def offset(address):
        if 0x8013D930<=address<0x8013E000:
            return address-0x800855C0
        return melee.MeleeRom.offset(address)

@unittest.skipUnless(CONFIG,'Requires matching fresh ROM and symbols')
class CompiledLifecycleTests(unittest.TestCase):
    fixture=melee.CompiledMeleeTests.fixture
    params=melee.CompiledMeleeTests.params

    @classmethod
    def setUpClass(cls):
        melee.CONFIG=CONFIG;melee.CompiledMeleeTests.setUpClass.__func__(cls)
        cls.rom=LifecycleRom(CONFIG.rom);cls.native=LifecycleRom(CONFIG.native_rom)
        cls.data=json.loads(Path(CONFIG.export_report).read_text())['lifecycle']

    def test_game_and_menu_records_select_exact_authored_resources(self):
        for action,slot in [(0xE0,'ENTRY'),(0xE1,'ENTRY'),(0xA6,'GRAB'),(0xA7,'GRAB_PULL'),(0xA9,'THROW_F'),(0xAA,'THROW_B')]:
            anim,script,flags=self.params(action)
            self.assertEqual(self.table[anim].extract('data'),(PACKAGE/'animations'/f'{slot}.bin').read_bytes())
            self.assertEqual(flags,1)
            for track in decode_tracks(self.table[anim].extract('data'),26).values():
                self.assertEqual(track.duration,self.data[slot]['schedule']['DURATION'])
        self.assertEqual(self.table[self.params(0xA)[0]].extract('data'),(PACKAGE/'animations/IDLE.bin').read_bytes())
        self.assertEqual(self.params(0xA)[1],parameters(self.native,self.native_struct,0xA)[1])
        menus={0:'IDLE',1:'VICTORY_1',2:'VICTORY_2',3:'VICTORY_3',4:'SELECTED',5:'CLAP',13:'SELECTED',14:'SELECTED'}
        for index,slot in menus.items():
            anim,script,flags=struct.unpack('>III',self.rom.block(self.rom.word(self.own_struct+0x68)+index*12,12))
            self.assertEqual(self.table[anim].extract('data'),(PACKAGE/'animations'/f'{slot}.bin').read_bytes())
            self.assertEqual(script,self.labels['BorisLifecycleData.empty_moveset']);self.assertEqual(flags,1)

    def test_throw_scripts_release_once_at_authored_frames_and_native_launch_direction(self):
        for slot,tune in THROWS.items():
            release=self.data[slot]['schedule']['RELEASE'];duration=self.data[slot]['schedule']['DURATION']
            for facing in (-1,1):
                cpu=self.fixture();cpu.write(PLAYER+0x24,0xA9 if slot=='THROW_F' else 0xAA)
                cpu.write(PLAYER+0x44,facing&0xffffffff);cpu.write(PLAYER+0x840,VICTIM)
                cpu.write(PLAYER+0x86C,self.labels[f'BorisLifecycleData.{slot}_moveset']);cpu.float_at(PLAYER+0x868,1.)
                calls=[]
                cpu.traps[0x8014AB64]=lambda c:None # native victim matrix service, separately checked below
                cpu.traps[0x8014AFD0]=lambda c:calls.append(tuple(c.r[4:8])) # native damage/launch service
                cpu.traps[0x800E8098]=lambda c:None # native capture-immunity setter
                for frame in range(duration):
                    cpu.float_at(GOBJ+0x78,frame)
                    cpu.run(0x800E02A8,a0=GOBJ) # real native motion interpreter
                    self.assertEqual(cpu.read(PLAYER+0x184),tune['direction'] if frame==release else 0)
                    if frame==release:
                        descriptor=cpu.read(PLAYER+0x848)
                        self.assertEqual(tuple(cpu.read(descriptor+i*4) for i in range(7)),
                                         (0x34,tune['damage'],tune['angle'],tune['kbg'],0,tune['bkb'],0))
                    if frame>0:
                        cpu.run(0x8014A0C0,a0=GOBJ) # actual native ThrowProcUpdate clears latch/catch
                    self.assertEqual(len(calls),int(frame>=release))
                direction=facing if tune['direction']==2 else -facing
                self.assertEqual(calls,[(VICTIM,direction&0xffffffff,int(slot=='THROW_B'),1)])
                self.assertEqual(cpu.read(PLAYER+0x840),0)

    def test_native_grab_search_window_uses_low_hand_and_clears(self):
        cpu=self.fixture();cpu.write(PLAYER+0x24,0xA6)
        cpu.write(PLAYER+0x86C,self.labels['BorisLifecycleData.GRAB_moveset']);cpu.float_at(PLAYER+0x868,1.)
        for frame in range(24):
            cpu.float_at(GOBJ+0x78,frame);cpu.run(0x800E02A8,a0=GOBJ)
            self.assertEqual(bool(cpu.read(PLAYER+0x294)),6<=frame<10)
            if 6<=frame<10:
                self.assertEqual(cpu.read(PLAYER+0x29C),16)
                self.assertAlmostEqual(cpu.float_at(PLAYER+0x2B8),160.)

    def test_carry_samples_interpolate_and_clamp_without_changing_source_joint_contract(self):
        for action,slot in zip(range(0xA6,0xAB),GRABS):
            points=self.data[slot]['anchor'];end=len(points)-1
            for frame in (-1,0,.5,end/2,end,end+5):
                cpu=self.fixture();cpu.write(PLAYER+0x24,action);cpu.write(PLAYER+0x95C,CARRY);cpu.float_at(GOBJ+0x78,frame)
                cpu.run(self.labels['BorisLifecycle.update_anchor_'],a0=GOBJ)
                t=max(0,min(end,frame));i=int(t);j=min(i+1,end);weight=t-i
                for axis in range(3):self.assertAlmostEqual(cpu.float_at(CARRY+0x1C+axis*4),points[i][axis]*(1-weight)+points[j][axis]*weight,delta=.0003)
                self.assertEqual(cpu.r[29],STACK)

    def test_capture_hook_is_boris_only_and_replays_native_prologue(self):
        for fighter in (self.own_id,7,10):
            cpu=self.fixture();cpu.write(PLAYER+0x24,0xA9);cpu.write(PLAYER+0x95C,CARRY)
            cpu.write(PLAYER+8,fighter);cpu.write(VICTIM+0x84,VICTIM_PLAYER);cpu.write(VICTIM_PLAYER+0x844,GOBJ)
            cpu.float_at(GOBJ+0x78,13);cpu.float_at(CARRY+0x1C,-987.)
            cpu.r[5]=GOBJ+0x7800;cpu.r[6]=GOBJ+0x7900
            cpu.run(0x8014A5F0,a0=VICTIM,stop_at=0x8014A5F8)
            self.assertEqual(cpu.r[4:7],[VICTIM,GOBJ+0x7800,GOBJ+0x7900])
            self.assertEqual(cpu.r[29],STACK-0x68)
            expected=self.data['THROW_F']['anchor'][13][0] if fighter==self.own_id else -987.
            self.assertAlmostEqual(cpu.float_at(CARRY+0x1C),expected,delta=.0003)

    def test_entry_and_throw_callback_overrides_are_local_and_entry_exits_natively(self):
        for action in (5,0xE0,0xE1,0xA9,0xAA,0xA8,0xA6):
            cpu=self.fixture();cpu.write(PLAYER+0x9D4,0x11223344);cpu.write(PLAYER+0x9E0,0x55667788)
            cpu.r[5]=action;cpu.run(self.labels['BorisMelee.on_action_changed_'],a0=PLAYER)
            if action in (0xA9,0xAA):self.assertEqual(cpu.read(PLAYER+0x9E0),0x800D8BB4)
            else:self.assertEqual(cpu.read(PLAYER+0x9E0),0x55667788)
        for name,values in [('entry_action',(0xE0,0xE1)),('entry_script',(0x8013DD68,))]:
            self.assertEqual(tuple(self.rom.word(self.labels[f'Character.{name}.table']+self.own_id*len(values)*4+i*4) for i in range(len(values))),values)
        for facing in (-1,1):
            cpu=self.fixture();action=0xE0 if facing==1 else 0xE1
            record=self.labels['Character.BORIS_action_array']+(action-0xDC)*20
            self.assertEqual(tuple(self.rom.word(record+i*4) for i in range(1,5)),(0x8013DA94,0,0,0))
            cpu.write(PLAYER+0x9D4,self.rom.word(record+4))
            cpu.write(PLAYER+0xB1C,facing&0xffffffff);cpu.write(PLAYER+0xB20,7)
            for axis,value in enumerate((100.,200.,300.)):cpu.float_at(PLAYER+0x854+axis*4,value)
            calls=[];cpu.traps[0x8013E1C8]=lambda c:calls.append(c.r[4])
            cpu.float_at(GOBJ+0x78,1.)
            cpu.run(cpu.read(PLAYER+0x9D4),a0=GOBJ);self.assertEqual(calls,[])
            cpu.float_at(GOBJ+0x78,0.)
            cpu.run(cpu.read(PLAYER+0x9D4),a0=GOBJ)
            self.assertEqual(calls,[GOBJ]);self.assertEqual(cpu.read(PLAYER+0x44),facing&0xffffffff)
            self.assertEqual(cpu.read(PLAYER+0xEC),7)
            top=cpu.read(GOBJ+0x74)
            self.assertEqual([cpu.float_at(top+0x1C+i*4) for i in range(3)],[100.,200.,300.])
            self.assertEqual(cpu.r[29],STACK)

    def test_compiled_stock_icon_is_ci4_16px_with_all_six_costume_palettes(self):
        model=self.table[self.rom.word(self.own_struct+0xC)].extract('data')
        sprites=target(self.main,self.attr+0x340);footer=target(self.main,sprites);bitmap=target(model,footer+0x34)
        self.assertEqual(struct.unpack_from('>HH',model,footer+4),(16,16));self.assertEqual(model[footer+0x30:footer+0x34],bytes.fromhex('02000000'))
        texture=target(model,bitmap+8);native=model[texture:texture+128]
        # Undo native odd-row word swaps and independently decode CI4 palette.
        decoded=bytearray(native);interleave(decoded,16)
        indices=[v for byte in decoded for v in (byte>>4,byte&15)]
        source=list(Image.open(PACKAGE/'stock_icon.png').convert('RGBA').getdata())
        palettes=target(self.main,sprites+4)
        for costume in range(6):
            p=target(self.main,palettes+costume*4);colors=model[p:p+32]
            actual=b''.join(colors[index*2:index*2+2] for index in indices)
            self.assertEqual(actual,rgba5551(source))

    def test_css_boris_name_portrait_flash_selection_and_voice_are_installed(self):
        def image_bytes(file_id,offset,name,mode):
            blob=self.table[file_id].extract('data');header=offset-16
            source=Image.open(PACKAGE/name).convert('RGBA');w,h=source.size
            self.assertEqual(struct.unpack_from('>HH',blob,header),(w,w))
            pixels=(struct.unpack_from('>I',blob,header+8)[0]&0xFFFF)*4
            expected=bytearray((ia8 if mode=='IA8' else rgba5551)(list(source.getdata())))
            interleave(expected,h)
            self.assertEqual(blob[pixels:pixels+len(expected)],expected)
        name=self.rom.word(self.labels['CharacterSelect.name_texture_table']+self.own_id*4)
        portrait=self.rom.word(self.labels['CharacterSelect.portrait_offset_by_character_table']+self.own_id*4)
        image_bytes(0x11,name,'nameplate.png','IA8')
        image_bytes(0xA05,portrait,'portrait.png','RGBA16')
        image_bytes(0xA05,portrait+0x860,'portrait_flash.png','RGBA16')
        self.assertEqual(self.rom.word(self.labels['CharacterSelect.selection_action_table']+self.own_id*4),0x10004)
        voice=struct.unpack('>H',self.rom.block(self.labels['CharacterSelect.fgm_table']+self.own_id*2,2))[0]
        # All custom sounds are allocated above the original sound range.
        self.assertGreater(voice,0x500)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);p.add_argument('--symbols',type=Path,required=True);p.add_argument('--export-report',type=Path,required=True);p.add_argument('--native-rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    CONFIG=p.parse_args();CompiledLifecycleTests.__unittest_skip__=False
    print('ROM SHA256: '+hashlib.sha256(CONFIG.rom.read_bytes()).hexdigest());unittest.main(argv=[__file__],verbosity=2)
