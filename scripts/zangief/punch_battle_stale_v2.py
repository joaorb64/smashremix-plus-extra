"""Declared port0 stale record: u32 index plus five{u16,u16} entries.

Native InitPlayerBattleStats tail clears the typed24-byte region. No damage,
stale multiplier, queue update, callback state or source pose is supplied.
"""
import struct
from scripts.rodman.kit_native_fixture import FP,remember_fault

BATTLE=0x81706000
STALE_OFFSET=0x7C
STALE_BYTES=4+5*4
PREFIX=(0x800E7C4C,0x800E7C50,0x800E7C54,0x800E7C58,0x800E7C5C,0x800E7C60,0x800E7C64,0x800E7C6C)
WORDS={0x800E7C4C:0x3C08800A,0x800E7C50:0x000410C0,0x800E7C54:0x250850E8,
    0x800E7C58:0x00441023,0x800E7C5C:0x8D0E0000,0x800E7C60:0x00021080,
    0x800E7C64:0x00441021,0x800E7C6C:0x00021080,
    0x800E7CF0:0x24060001,0x800E7CF4:0x00063880,
    0x800E7D78:0x8D190000,0x800E7D88:0xAD20007C,0x800E7D9C:0xA5800080,
    0x800E7DB0:0xA5C00082,0x800E7DCC:0x01275021,0x800E7DD4:0xA5400080,
    0x800E7ECC:0x03E00008,0x800E7ED0:0xA560008E,
    0x800EA4A4:0x8DE2007C,0x800EA4B8:0x24060004,0x800EA4D8:0x0002C880,
    0x800EA7D8:0x24010005,0x800EA7E0:0x93190000}


def initialize(subject,c):
    if any(subject.rom.word(pc)!=value for pc,value in WORDS.items()):
        raise ValueError('Actual Zangief typed stale-index/5-entry native initialization ABI changed')
    if c.read(0x800A50E8)!=BATTLE or c.read(FP+0xD,1)!=0 or c.read(BATTLE,1)!=0 or c.read(BATTLE+2,1)!=0:
        raise ValueError('Only declared controlled actor-port0/non1P game_type0/non-team state is provided')
    if 0x800EA470 in c.traps or 0x800EA54C in c.traps or 0x800EA614 in c.traps:
        raise ValueError('Real native staling/queue update must execute, no return-fresh service')
    c.map(BATTLE+STALE_OFFSET,bytes(STALE_BYTES))
    saved=c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
    first_write=len(c.writes)
    try:
        c.r[4]=0 # independent controlled player port, not an expected fighter status
        # Actual initializer's pure register setup. Its unrelated place/custom
        # mode hook is outside this selected queue-initialization fragment.
        for pc in PREFIX:c.ordinary(pc)
        c.run(0x800E7CF0,stop_at=0x800E7CF8,limit=16)
        c.r[11]=c.r[2] # ABI port stride computed by actual prefix, not arbitrary memory padding
        c.run(0x800E7D78,limit=300)
        values=bytes(c.read(BATTLE+STALE_OFFSET+i,1)for i in range(STALE_BYTES))
        expected_writes=[(BATTLE+0x7C,4)]+[(BATTLE+0x80+i*4+j,2)for i in range(5)for j in (0,2)]
        if values!=bytes(STALE_BYTES)or c.writes[first_write:]!=expected_writes:
            raise ValueError('Actual native initializer did not clear exactly index+allfive typed entries')
        c.battle_stale_environment=dict(schema='zangief-controlled-port0-native-empty-stale-v1',
            game_type=0,non1P_native_compare_value=5,is_team_battle=False,actor_player=0,
            region=[hex(BATTLE+STALE_OFFSET),STALE_BYTES],all_fields_initialized_by_native=True,
            native_initialization_fragments=['actual register prefix','800E7CF0..7CF8','800E7D78..return'],
            native_initialized_bytes=values.hex(),actual_native_writes=[(hex(p),n)for p,n in expected_writes],
            stale_multiplier_or_damage_trapped=False)
    except BaseException:
        remember_fault(c,'Zangief typed index/five-entry native empty-stale initializer before restore')
        raise
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved
