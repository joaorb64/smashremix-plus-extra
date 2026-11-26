"""Replay native16/native32 retarget fixtures with carried hidden scripts."""
import copy
import struct
import unittest

from scripts.drmundo.retarget_inherited_bank import build_variant,CHANNELS,values
from scripts.blitz_humanoid.animation import encode_track,pack_pose,serialize_tracks
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_contact import append_root
import figatree as FT
import jointanim as JA


def profiles():
    old=dict(joints=[dict(bind_local=dict(rotation_radians=[0,0,0],translation=[0,0,0],scale=[1,1,1]))])
    new=copy.deepcopy(old);new['joints'][0]['bind_local'].update(rotation_radians=[0,0,.3],translation=[10,20,30])
    return old,new


class NativeRetargetTests(unittest.TestCase):
    def test_contact_translation_keeps_original_nonroot_track_and_nested_blob(self):
        old,new=profiles();poses=[(0,0,0,0,0,0,1,1,1)]*3
        hidden=encode_track([pack_pose((0,0,0,0,12,0,1,1,1))]*3,loop=False)
        body=encode_track([pack_pose(p) for p in poses],loop=False);source=serialize_tracks({0:hidden,1:body},2)
        detail=dict(runtime_order=[1,4],flags=0x40000000)
        asset=dict(table_head=0,source_blob_offset=0)
        rows=[dict(zip(CHANNELS,(0,0,0,0,y,0,1,1,1))) for y in (10,20,30)]
        result,report=append_root(source,detail,asset,rows,False,old)
        start=report['contact_base_bank_offset'];self.assertEqual(target(result,0),start+target(source,0))
        pointers={f:target(result,f) for f in chain(result,report['table_head'])}
        playback=FT.play(result,pointers,target(result,4),values(old['joints'][0]['bind_local']),max_frames=2)
        self.assertEqual(playback['samples']['ty'],[10,20,30])
        self.assertEqual(playback['samples']['rz'],[0,0,0])
        self.assertEqual(target(result,start),start+target(source,0))

    def test_native16_loop_carries_original_hidden_blob_and_changes_body_rest_only(self):
        old,new=profiles();poses=[(0,0,angle,0,0,0,1,1,1) for angle in (0,.2,0)]
        hidden=encode_track([pack_pose((0,0,0,12,0,0,1,1,1))]*3,loop=True)
        body=encode_track([pack_pose(p) for p in poses],loop=True);source=serialize_tracks({0:hidden,1:body},2)
        pointers={f:target(source,f) for f in chain(source,0)}
        detail=dict(flags=0x40000000,format_bits=16,runtime_order=[1,4],internal_pointer_fields=pointers,tracks=[
            dict(slot=0,body_index=None,source_pointer=pointers[0],events={}),
            dict(slot=1,body_index=0,source_pointer=pointers[4],events=dict(duration=2,loop=True,loop_start=0,flags_events=[],paths=[]))])
        result,report=build_variant(source,detail,old,new)
        self.assertEqual(report['hidden_tracks_carried'],1)
        self.assertEqual(report['body_tracks_retargeted'],1)
        self.assertEqual(report['original_format_bits'],16)
        offset=report['source_blob_offset']
        self.assertEqual(target(result,0),offset+pointers[0])
        self.assertEqual(result[offset+pointers[0]:offset+pointers[0]+len(hidden)],hidden)
        self.assertLess(report['playback_errors']['translation'],.13)

    def test_native32_retains_format_and_relocates_nested_source_jump_meaning(self):
        old,new=profiles();rows=[dict(zip(CHANNELS,(0,0,angle,0,0,0,1,1,1))) for angle in (0,.2,.1)]
        samples={k:[r[k] for r in rows] for k in CHANNELS}
        body,body_links,_=JA.build(dict(frames=2,loop=False,samples=samples),values(old['joints'][0]['bind_local']),keep_tracks=CHANNELS)
        hidden,hidden_links,_=JA.build(dict(frames=2,loop=True,samples={k:[values(old['joints'][0]['bind_local'])[k]]*3 for k in CHANNELS}),values(old['joints'][0]['bind_local']),keep_tracks=CHANNELS)
        data=bytearray(8);dest={0:8};data.extend(hidden);data.extend(bytes(-len(data)%4));body_start=len(data);dest[4]=body_start;data.extend(body)
        for field,value in hidden_links:dest[8+field]=8+value
        for field,value in body_links:dest[body_start+field]=body_start+value
        fields=sorted(dest)
        for index,field in enumerate(fields):struct.pack_into('>HH',data,field,(fields[index+1]//4 if index+1<len(fields) else 65535),dest[field]//4)
        source=bytes(data)
        detail=dict(flags=0x40000008,format_bits=32,runtime_order=[1,4],internal_pointer_fields=dest,tracks=[
            dict(slot=0,body_index=None,source_pointer=8,events={}),
            dict(slot=1,body_index=0,source_pointer=body_start,events=dict(duration=2,loop=False,loop_start=None,flags_events=[],paths=[]))])
        result,report=build_variant(source,detail,old,new);offset=report['source_blob_offset']
        self.assertEqual(report['original_format_bits'],32)
        for field,value in dest.items():self.assertEqual(target(result,offset+field),offset+value)
        self.assertLess(report['playback_errors']['rotation_matrix'],1e-5)
        self.assertEqual(report['hidden_tracks_carried'],1)


if __name__=='__main__':unittest.main()
