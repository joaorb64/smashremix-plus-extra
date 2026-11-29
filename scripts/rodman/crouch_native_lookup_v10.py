"""Exact private ovl0 Sin/Cos text, lookup table and three referenced literals.

No native float, position or matrix result is supplied. Everything outside
these read-only ranges falls through to the original character ROM mapper.
"""
import hashlib
from pathlib import Path
from scripts.rodman import crouch_contract as C

ROOT=Path(__file__).resolve().parents[2]
DELTA=0x80084620
RANGES=((0x800C7840,0x800C793C,'07f08ffa300527d379bbafb67d1c25f21fcec0d4389495bae4af601c91b0db20'),
    (0x800D4CA0,0x800D5CA0,'926011ac7b1ae378cc87bd4cfee36388cbc9338106744efb41b394f096c893c0'),
    (0x800D5E60,0x800D5E6C,'62ae1a0eaf5a0f3664673982dd80fc57797172d6fd9be7f90fee69bd8faaaebf'))
PRIMARY=ROOT/'artifacts/godzilla/cache-boundary-v1/primary-lbcommon.c'
PRIMARY_SHA='7e55835f6a0915062b2b3b5316aa017fc6dbcfea97ee53f08359a3b79dad1503'
WORDS={0x800C7840:0x3C01800D,0x800C7844:0xC4245E60,0x800C78B0:0x03E00008,0x800C78B4:0,
    0x800C78B8:0x3C01800D,0x800C78BC:0xC4245E64,0x800C7934:0x03E00008,0x800C7938:0,
    0x800ECE08:0x0C031E10}
ACTUAL_ENTRY40_POSITIVE=ACTUAL_SMOKE243_POSITIVE=ACTUAL_FULL1690_POSITIVE=None


def offset(address):
    return next((address-DELTA for low,high,_ in RANGES if low<=address<high),None)


def contract(rom):
    if C.sha(PRIMARY)!=PRIMARY_SHA:raise ValueError('Pinned primary lbCommon source changed')
    for low,high,expected in RANGES:
        if (hashlib.sha256(rom.data[low-DELTA:high-DELTA]).hexdigest()!=expected or
            rom.offset(low)!=low-DELTA or rom.offset(high-1)!=high-1-DELTA or
            rom.block(low,high-low)!=rom.data[low-DELTA:high-DELTA]):
            raise ValueError('Actual native Sin/Cos/table/literals or private range mapping changed')
    if any(rom.word(pc)!=word for pc,word in WORDS.items()):raise ValueError('Actual common-matrix Sin caller or native function words changed')
    return dict(schema='rodman-exact-private-ovl0-lookup-mapping-v10',actual_ROM_sha256=C.digest(rom.data),
        primary_sha256=PRIMARY_SHA,primary_functions='lbCommonSin lines320-337; lbCommonCos339-356; Tan358 excluded',
        readonly_ranges=[dict(low=hex(low),high_exclusive=hex(high),ROM_delta=hex(DELTA),sha256=h)for low,high,h in RANGES],
        actual_native_words={hex(pc):hex(word)for pc,word in WORDS.items()},
        native_code_and_lookup_execution_required=True,no_math_position_matrix_or_result_trap=True,
        native_effect_particle_residency_GPU_or_gameplay_accepted=False)


def wrap(original,path):
    """Keep the captured context's own mapper as the exact fallback."""
    inherited=type(original)
    class LookupRom(inherited):
        @staticmethod
        def offset(address):
            mapped=offset(address)
            return inherited.offset(address)if mapped is None else mapped
    result=LookupRom(path)
    if result.data!=original.data:raise ValueError('Private captured ROM wrapper changed actual bytes')
    contract(result)
    return result
