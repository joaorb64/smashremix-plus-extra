"""Original native LANDING_SPECIAL FGM73 device boundary, not audio emulation.

Only the actual retained motion word at23C and exact parser JAL may submit it.
The declared device returns no handle. Parser/native fields continue normally.
"""
from scripts.rodman.kit_native_fixture import O,FP,remember_fault
from scripts.rodman.kit_compiled_fixture import MOTION
from scripts.rodman import crouch_contract as C

WORD_WITNESS='5a126345c105c5269ea253512c8771699e0f718859f3454f9f829e5a67e880f4'
MOTION_SHA256='38a29fd8db206e674c68c1ce1cf122703d185b6d6b67a10d264926d4d2534fda'
DEVICE=0x800269C0
CALLER=0x800DF814
EVENT=0x23C
COMMAND=0x38000049
RESOURCE=73
WORDS=dict(zip(range(0x800DF7FC,0x800DF820,4),
    (0x3C0103FF,0x3421FFFF,0x8C640000,0x24780004,0xAE180004,0x00812024,0x0C009A70,0x3084FFFF,0x10400004)))


def validate_submission(player,row):
    landing=[r for r in player.rows.values()if r['slot']=='LANDING_SPECIAL']
    if(len(landing)!=1 or landing[0]['action']!=0x3B or landing[0]['event']!=EVENT or landing[0]['flags']!=1
            or C.digest(player.motion)!=MOTION_SHA256 or int.from_bytes(player.motion[EVENT:EVENT+4],'big')!=COMMAND
            or any(player.rom.word(pc)!=word for pc,word in WORDS.items())):
        raise ValueError('Actual original landing motion/binding/parser caller differs')
    if(row['caller']!=CALLER or row['resource']!=RESOURCE or row['command_pointer']!=MOTION+EVENT
            or row['source_command']!=COMMAND or row['advanced_script_pointer']!=row['command_pointer']+4
            or row['actual_owner']!=O or row['actual_FP']!=FP):
        raise ValueError('Undeclared native AV caller/resource/script/owner; no generic audio result service')


def install(player,c):
    if DEVICE in c.traps:raise ValueError('Refuse an existing broad audio device service')
    c.original_AV_device_calls=[]
    def audio(state):
        try:
            pointer=state.r[3]
            record=dict(caller=state.r[31]-8,resource=state.r[4],command_pointer=pointer,
                source_command=state.read(pointer),advanced_script_pointer=state.read(state.r[16]+4),
                actual_owner=state.read(FP+4),actual_FP=state.read(O+0x84),actual_slot=state.current['slot'],
                actual_native_clock=state.float_at(O+0x78),device_result_handle=0,
                only_declared_audio_device_result_supplied=True)
            state.original_AV_device_calls.append(record)
            validate_submission(player,record)
            record['accepted_exact_original_submission']=True
            state.r[2]=0 # Explicit no audio-device handle; native NULL path executes.
        except BaseException:
            remember_fault(state,'actual original FGM73 device submission before register restoration')
            raise
    if audio.__code__.co_freevars!=('player',):raise ValueError('AV callback must capture immutable player only')
    c.traps[DEVICE]=audio
