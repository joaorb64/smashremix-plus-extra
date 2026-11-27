"""Portable profile pins preserve content/value gates across Git EOL changes."""
import json
from pathlib import Path
import tempfile
import unittest

from scripts.skellington.entry_source_contract import profile_identity,verify_profile


class EntryProfileIdentityTests(unittest.TestCase):
    def test_lf_crlf_checkouts_keep_same_pinned_content_and_json(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'profile.json';lf=b'{\n  "joint": 4,\n  "parent": 0\n}\n';p.write_bytes(lf);pin=profile_identity(p)
            p.write_bytes(lf.replace(b'\n',b'\r\n'));actual=verify_profile(p,pin)
            self.assertNotEqual(actual['profile_sha256'],pin['profile_sha256']);self.assertEqual(actual['profile_content_sha256'],pin['profile_content_sha256'])

    def test_real_anatomical_or_abi_value_change_still_fails(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'profile.json';p.write_text(json.dumps(dict(joint=4,parent=0)));pin=profile_identity(p)
            p.write_text(json.dumps(dict(joint=4,parent=1)))
            with self.assertRaisesRegex(ValueError,'pinned selected contract'):verify_profile(p,pin)

    def test_semantic_pin_cannot_be_rebased_by_only_updating_text_digest(self):
        with tempfile.TemporaryDirectory()as d:
            p=Path(d)/'profile.json';p.write_text('{"joint":4}');pin=profile_identity(p);p.write_text('{"joint":5}')
            bad=dict(pin,profile_content_sha256=profile_identity(p)['profile_content_sha256'])
            with self.assertRaisesRegex(ValueError,'pinned selected contract'):verify_profile(p,bad)
