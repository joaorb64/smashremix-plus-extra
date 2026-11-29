"""T-Rex-private resident tree/speed mapping; original loader stays exact.

The native format32 attach/parser/player remain inherited actual ROM code.
No engine result, tree, transform mode, animation field or matrix is supplied.
"""
import hashlib
from pathlib import Path
from scripts.godzilla import constructor_loader_fixture as Original

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = ROOT/'artifacts/scorpion/research/objanim.c'
PRIMARY_SHA256 = 'eddedabd7aaffb4090e01fe0edcfac77f4262f42b91a3fe8faeddae2e3356dde'
ROM_SHA256 = '6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'
RESIDENT_DELTA = 0x7FFFF400
SPEED_TEXT = (0x8000BAA0, 0x8000BB4C)
SPEED_TEXT_SHA256 = '47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'
# Primary objanim.c:11-38 gcGetTreeDObjNext, :40-49 gcSetAnimSpeed.
# The loader's native .25-rate request reaches gcSetAnimSpeed at 800E7800.
WORDS = {
    0x8000BAA0:0x8C820010, 0x8000BACC:0x8C820014,
    0x8000BB04:0x27BDFFD8, 0x8000BB14:0x8C900074,
    0x8000BB18:0x4485A000, 0x8000BB24:0xE6140078,
    0x8000BB28:0x0C002EA8, 0x8000BB44:0x03E00008,
    0x8000BB48:0x27BD0028,
    0x800E77DC:0x8FA80090, 0x800E77E0:0xC7B0009C,
    0x800E77E8:0xC5320078, 0x800E77EC:0x46128032,
    0x800E77F4:0x45030005, 0x800E77FC:0x44058000,
    0x800E7800:0x0C002EC1, 0x800E7804:0x01002025,
}


class LoaderRom(Original.LoaderRom):
    @staticmethod
    def offset(address):
        if SPEED_TEXT[0] <= address < SPEED_TEXT[1]:
            return address-RESIDENT_DELTA
        return Original.LoaderRom.offset(address)


def format32_dependency_proof(rom):
    need=Original.need
    need(hashlib.sha256(rom.data).hexdigest()==ROM_SHA256,
         'Exact selected native6874 ROM required; no generic resident mapping')
    need(hashlib.sha256(PRIMARY.read_bytes()).hexdigest()==PRIMARY_SHA256,
         'Original primary objanim tree/speed source changed')
    lo,hi=SPEED_TEXT
    raw=rom.data[lo-RESIDENT_DELTA:hi-RESIDENT_DELTA]
    need(rom.block(lo,hi-lo)==raw and hashlib.sha256(raw).hexdigest()==SPEED_TEXT_SHA256,
         'Exact resident tree/speed text differs from independent ROM bytes')
    need(all(rom.word(pc)==word for pc,word in WORDS.items()),
         'Actual native speed/tree/loader caller words changed')
    words=[int.from_bytes(raw[i:i+4],'big')for i in range(0,len(raw),4)]
    need([w for w in words if w>>26==3]==[0x0C002EA8]
         and not any(w>>26==15 for w in words),
         'Exact tree/speed closure may not add calls or global literal dependencies')
    for address in (lo-4,hi):
        try:
            LoaderRom.offset(address)
        except ValueError:
            pass
        else:
            raise ValueError('Private resident mapping escaped its exact function boundaries')
    return dict(schema='trex-private-native-format32-dependencies-v3',
        source_primary=str(PRIMARY),source_primary_sha256=PRIMARY_SHA256,
        original_ROM_sha256=ROM_SHA256,new_readonly_text=dict(start=hex(lo),end_exclusive=hex(hi),
            ROM_start=hex(lo-RESIDENT_DELTA),ROM_end_exclusive=hex(hi-RESIDENT_DELTA),
            sha256=SPEED_TEXT_SHA256,functions=['gcGetTreeDObjNext','gcSetAnimSpeed']),
        actual_words={hex(pc):hex(w)for pc,w in WORDS.items()},
        native_call_edge=dict(caller='0x800e7800',callee='0x8000bb04',
            reason='Actual loader compares requested speed with TopN speed before native setter'),
        speed_function_only_call='0x8000baa0',new_mutable_data_or_literal_ranges=[],
        existing_format32_attach='Inherited lbCommonAddDObjAnimJointAll800C8758 and gcAddDObjAnimJoint8000BD1C',
        existing_format32_parser_player='Inherited KitRom8000BFE8..8000E008, unchanged',
        new_native_traps_or_result_forcing=False,actual_native_execution_positive=None)


def literal_proof(rom):
    result=Original.literal_proof(rom)
    result['private_format32_dependency_proof']=format32_dependency_proof(rom)
    return result


# Exact original allocation/observation functions, not replacement fixtures.
AnimPool=Original.AnimPool
SCRIPT=Original.SCRIPT
state=Original.state
pointers=Original.pointers
