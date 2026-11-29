"""Additive metadata rejection controls; no actual capture/native/device credit."""
import copy
from pathlib import Path
import struct
import tempfile
import unittest
from scripts.sram96 import verify_capture_v1 as V

class Banked96CaptureMetadataTests(unittest.TestCase):
    def header(self):
        baseline=bytearray(64);baseline[:4]=bytes.fromhex('80371240');baseline[0x3B:]=b'NALE\0'
        raw=bytearray(baseline);raw[0x20:0x34]=V.TITLE.encode().ljust(20,b' ');raw[0x3C:0x3E]=b'ED';raw[0x3F]=0x40
        return raw,baseline
    def manifest(self,path='subject'):
        return dict(schema='banked96-fresh-capture-inputs-v1',paths={k:path for k in V.REQUIRED},
                    RAW_sha256={k:'a'*64 for k in V.REQUIRED},File_table=dict(ROM_offset=0x1000,count=2))
    def profile(self):
        return dict(schema='smash-extra-explicit-SRAM-profile-v1',profile='banked96',identity_u64='ab'*8,
          identity_subject=dict(format_version=0xF8),banked96=dict(logical_capacity=0x18000,bank_bytes=0x8000,
          physical_bank_shift=18,official_Pro_enum=4,official_Pro_brm_size=0x18000,candidate_ROM_title=V.TITLE,
          candidate_cartridge_ID='ED',ED_header_config=0x40,Pro_automatic_ED_header_parsing_proven=False,
          Pro_manual_profile_and_hardware_acceptance=None))
    def table_fixture(self):
        raw=bytearray(0x52810);header,unused=self.header();raw[:64]=header
        struct.pack_into('>I',raw,V.TABLE_POINTER_ROM,0x1000)
        struct.pack_into('>I',raw,V.TABLE_COUNT_IMMEDIATES[0],0x3C050000)
        struct.pack_into('>I',raw,V.TABLE_COUNT_IMMEDIATES[1],0x34A50002)
        for i in range(2):struct.pack_into('>I4H',raw,0x1000+i*12,i*4,0xFFFF,1,0xFFFF,1)
        struct.pack_into('>I4H',raw,0x1018,8,0,0,0,0);raw[0x1024:0x102C]=b'abcdEFGH'
        return raw

    def test_missing_actual_pins_or_zero_count_never_use_auto_parser(self):
        V.manifest_guard(self.manifest())
        for field,value in [('count',0),('count',None),('ROM_offset','0x1000')]:
            m=self.manifest();m['File_table'][field]=value
            with self.assertRaises(ValueError):V.manifest_guard(m)
        m=self.manifest();m['RAW_sha256']['rom']=None
        with self.assertRaises(ValueError):V.manifest_guard(m)

    def test_old_header_title_version_country_and_unknown_byte_changes_refuse(self):
        raw,base=self.header();V.header_guard(raw,base)
        for at,value in((0x3F,0),(0x3C,ord('A')),(0x3E,ord('J')),(0x20,ord('X')),(0x38,0x18)):
            changed=bytearray(raw);changed[at]=value
            with self.assertRaises(ValueError):V.header_guard(changed,base)

    def test_profile_capacity_identity_or_unearned_hardware_claim_refuse(self):
        record=self.profile();V.profile_guard(record)
        for field,value in [('logical_capacity',0x20000),('bank_bytes',0x10000),('official_Pro_enum',6),
                             ('Pro_automatic_ED_header_parsing_proven',True)]:
            q=copy.deepcopy(record);q['banked96'][field]=value
            with self.assertRaises(ValueError):V.profile_guard(q)
        q=copy.deepcopy(record);q['identity_subject']['format_version']=0xF7
        with self.assertRaises(ValueError):V.profile_guard(q)

    def test_explicit_table_API_retains_real_ED40_in_control_fixture(self):
        raw=self.table_fixture();table,record=V.file_table(raw,0x1000,2)
        self.assertEqual((len(table),table[0].data,table[1].data),(2,b'abcd',b'EFGH'))
        self.assertEqual(raw[0x3F],0x40)
        self.assertEqual(record['ROM_offset'],0x1000)

    def test_pointer_count_extent_and_terminal_metadata_mismatches_refuse(self):
        raw=self.table_fixture()
        for pos,num in((0x1010,2),(0x1000,1),(0x1000,0)):
            with self.assertRaises(ValueError):V.file_table(raw,pos,num)
        changed=bytearray(raw);struct.pack_into('>I',changed,0x1018,0xFFFFFF)
        with self.assertRaises(ValueError):V.file_table(changed,0x1000,2)
        changed=bytearray(raw);struct.pack_into('>H',changed,0x101C,1)
        with self.assertRaises(ValueError):V.file_table(changed,0x1000,2)

    def test_actual_RAW_mismatch_rejects_before_capture_or_table_credit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bytes';p.write_bytes(b'x');m=self.manifest(str(p))
            m['RAW_sha256']={k:V.sha(b'x') for k in V.REQUIRED};m['RAW_sha256']['rom']='0'*64
            with self.assertRaisesRegex(ValueError,'RAW mismatch: rom'):V.verify(m)

if __name__=='__main__':unittest.main()
