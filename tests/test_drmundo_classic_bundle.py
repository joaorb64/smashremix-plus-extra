"""Independent native classic matched-set and source-preservation contracts."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest
from PIL import Image

from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_inherited_bank import normalized_blob
from scripts.drmundo.signature_data import artifact_digest

ROOT=Path(__file__).resolve().parents[1];PACKAGE=ROOT/'extra_characters/DrMundo'


@unittest.skipUnless((PACKAGE/'classic-integration.json').exists(),'Classic matched bundle not installed')
class ClassicBundleTests(unittest.TestCase):
    def test_native_abi_preserved_outside_explicit_rest_transport(self):
        original=json.loads((PACKAGE/'native-original-profile.json').read_text());new=json.loads((PACKAGE/'profile.json').read_text())
        restored=copy.deepcopy(new)
        self.assertEqual(len(new['joints']),26)
        for p,q in zip(restored['joints'],original['joints']):p['bind_local']=q['bind_local']
        self.assertEqual(restored,original)
        record=json.loads((PACKAGE/'classic-integration.json').read_text())
        self.assertEqual(record['original_profile_sha256'],hashlib.sha256((PACKAGE/'native-original-profile.json').read_bytes()).hexdigest())
        self.assertTrue(record['original_editable_action_curves_and_timing_preserved'])

    def test_all159_native_resources_and_original_hidden_control_blob_survive(self):
        report=json.loads((PACKAGE/'native-bank-report.json').read_text());self.assertEqual(len(report['assets']),159)
        self.assertEqual(report['menu_ram_base'],0x80288A20)
        self.assertEqual(sum(a['original_format_bits']==32 for a in report['assets'].values()),4)
        for name,asset in report['assets'].items():
            data=(PACKAGE/'animations'/f'{name}.bin').read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),asset['sha256'])
            pointers={f:target(data,f) for f in chain(data,asset['table_head'])}
            self.assertTrue(all(0<=v<len(data) for v in pointers.values()))
            start=asset['source_blob_offset'];length=asset['source_blob_bytes']
            old_pointers={f-start:v-start for f,v in pointers.items() if start<=f<start+length}
            self.assertTrue(all(0<=v<length for v in old_pointers.values()))
            self.assertEqual(hashlib.sha256(normalized_blob(data[start:start+length],old_pointers)).hexdigest(),asset['carried_source_blob_normalized_sha256'])

    def test_owned_shield_all_nine_fields_and_eleven_body_boxes_are_bound(self):
        profile=json.loads((PACKAGE/'profile.json').read_text());main=(PACKAGE/'main.bin').read_bytes();attrs=profile['engine']['attribute_offset']
        fields=chain(main,profile['donor']['main']['resource_head']);requests=(PACKAGE/'main_reqlist.txt').read_text().splitlines()
        shield=json.loads((PACKAGE/'shield-retarget.json').read_text());data=(PACKAGE/'shield_pose.bin').read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),shield['sha256'])
        for i,expected in enumerate(shield['new_main_guard_pointer_targets']):
            field=attrs+0x2D8+i*4;self.assertEqual(requests[fields.index(field)],'${SHIELD_POSE}');self.assertEqual(target(main,field),expected)
        coverage=json.loads((PACKAGE/'body-coverage.json').read_text());self.assertEqual(len(coverage['boxes']),11)
        self.assertEqual(coverage['bank_assets'],159);self.assertGreater(coverage['integer_pose_samples'],6000)
        for b in coverage['boxes']:
            actual=struct.unpack_from('>3i6f',main,attrs+0x104+b['index']*36)
            self.assertEqual(actual[:3],(b['engine_joint'],b['placement'],b['grabbable']))
            for x,y in zip(actual[3:],b['offset']+b['full_width']):self.assertAlmostEqual(x,y,places=3)

    def test_actual_size_muzzle_and_source_identity_have_native_budgets(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text());profile=json.loads((PACKAGE/'profile.json').read_text());main=(PACKAGE/'main.bin').read_bytes()
        info=manifest['projectile_source'];actual_size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        self.assertEqual(info['default_fighter_size'],actual_size);self.assertEqual(info['weapon_dobj_scale'],[1,1,1])
        self.assertTrue(info['source_model_geometry_scaled_by_default_fighter_size'])
        for name,size in (('portrait.png',(32,32)),('portrait_flash.png',(32,32)),('stock_icon_0.png',(8,10))):
            with Image.open(PACKAGE/name) as im:
                self.assertEqual(im.size,size)
                if name.startswith('stock'):self.assertLessEqual(len({p[:3] for p in im.convert('RGBA').get_flattened_data() if p[3]}),15)


if __name__=='__main__':unittest.main()
