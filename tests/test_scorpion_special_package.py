"""Complete matched resources and actual atomic rollback, using installed set."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes,slots_for_manifest
from scripts.scorpion.specials_data import ALL_SLOTS,SLOTS
from scripts.scorpion.flame_data import build
from scripts.scorpion_pipeline import install_specials
from scripts.blitz_humanoid.animation import decode_tracks


@unittest.skipUnless((PACKAGE/'special-source.json').exists(),'New matched Scorpion group not installed yet')
class ScorpionSpecialPackageTests(unittest.TestCase):
    def stage(self,root):
        stage=root/'stage';stage.mkdir();manifest=verify(PACKAGE)
        names=[*manifest['matched_outputs'],'source-manifest.json',*manifest['reference_files']]
        for name in names:
            dst=stage/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)
        # A real valid source-only comment change exercises replacement,
        # including the manifest, without inventing fake model/animation data.
        if manifest.get('spear_damage_correction'):
            # The fixed current181 correction allows no documentary edits to
            # old proofs. An identical valid full transaction still executes
            # every copy/rollback boundary below, including the manifest.
            pass
        elif manifest.get('own_grounded_entry'):
            note=json.loads((stage/'entrance-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid entry transaction; all qualified177 historical files remain exact'
            (stage/'entrance-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_stock_hud_icons'):
            note=json.loads((stage/'stock-hud-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid stock/HUD transaction control; qualified174 historical subject stays exact'
            (stage/'stock-hud-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_source_portrait'):
            note=json.loads((stage/'portrait-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid portrait transaction replacement control; pinned historical171 remains exact'
            (stage/'portrait-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_menu_presentation'):
            note=json.loads((stage/'menu-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid full-menu transaction replacement control'
            (stage/'menu-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_taunt'):
            note=json.loads((stage/'taunt-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid transaction replacement control'
            (stage/'taunt-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_special_air_continuity'):
            note=json.loads((stage/'continuity-source.json').read_text(encoding='utf-8'));note['transaction_fixture_note']='Documentary-only valid transaction replacement control'
            (stage/'continuity-source.json').write_text(json.dumps(note,indent=2)+'\n',encoding='utf-8')
        elif manifest.get('own_air_motions'):
            note=json.loads((stage/'air-source.json').read_text());note['transaction_fixture_note']='Documentary-only valid transaction replacement control'
            (stage/'air-source.json').write_text(json.dumps(note,indent=2)+'\n')
        elif manifest.get('own_major_motions'):
            note=json.loads((stage/'motion-source.json').read_text());note['transaction_fixture_note']='Documentary-only valid transaction replacement control'
            (stage/'motion-source.json').write_text(json.dumps(note,indent=2)+'\n')
        elif manifest.get('own_native_dash'):
            note=json.loads((stage/'dash-source.json').read_text());note['transaction_fixture_note']='Documentary-only valid transaction replacement control'
            (stage/'dash-source.json').write_text(json.dumps(note,indent=2)+'\n')
        else:
            with (stage/'main.asm').open('ab')as stream:stream.write(b'\n// Atomic transaction fixture candidate.\n')
        for name,row in manifest['matched_outputs'].items():row.update(sha256=content_sha(stage/name),bytes=len(logical_bytes(stage/name)),raw_stage_sha256=sha(stage/name))
        for name,row in manifest['reference_files'].items():row['raw_stage_sha256']=sha(stage/name)
        manifest['runtime_sources']['main.asm']=content_sha(stage/'main.asm');(stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        report={group:{n:dict(sha256=sha(stage/n),bytes=(stage/n).stat().st_size) for n in values} for group,values in
                (('files',[*manifest['matched_outputs'],'source-manifest.json']),('reference_files',manifest['reference_files']))}
        (stage/'report.json').write_text(json.dumps(report));verify(stage,stage=True);return stage,names

    def copy_package(self,root,names):
        package=root/'package'
        for name in names:
            dst=package/name;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,dst)
        return package

    def snapshot(self,path):return {str(p.relative_to(path)):sha(p) for p in path.rglob('*') if p.is_file()}

    def test_complete_eight_clips_original_body_and_visible_flame_surface(self):
        manifest=verify(PACKAGE);self.assertEqual(set(manifest['animations']),set(slots_for_manifest(manifest)));contract=json.loads((PACKAGE/'signature-contract.json').read_text())
        for slot in SLOTS:
            tracks=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);self.assertEqual(len(tracks),26)
            self.assertEqual({t.loop for t in tracks.values()},{slot=='FALL_SPECIAL'})
        generated,flame=build(contract['flame']['geometry']);self.assertEqual(generated.replace(b'\r\n',b'\n'),logical_bytes(PACKAGE/'flame_data.asm'))
        self.assertEqual((flame['source_faces'],flame['source_vertices'],flame['radius']),(23,29,124));self.assertGreater(flame['coverage_margin'],2)

    def test_failure_midway_restores_every_managed_file_and_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);stage,names=self.stage(root);package=self.copy_package(root,names);before=self.snapshot(package);copy=shutil.copyfile
            def fail(source,target,*args,**kwargs):
                if Path(source).name==('source-manifest.json'if (stage/'dash-source.json').exists()else 'ScorpionFlame.asm'):raise OSError('deliberate middle replacement interruption')
                return copy(source,target,*args,**kwargs)
            with patch('scripts.scorpion_pipeline.shutil.copyfile',side_effect=fail),self.assertRaises(OSError):install_specials(stage,package)
            self.assertEqual(self.snapshot(package),before)

    def test_failed_first_install_removes_only_new_transaction_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);stage,names=self.stage(root);package=root/'package';package.mkdir();(package/'unrelated.txt').write_text('preserve');before=self.snapshot(package);copy=shutil.copyfile
            def fail(source,target,*args,**kwargs):
                if Path(source).name==('source-manifest.json'if (stage/'dash-source.json').exists()else 'ScorpionFlame.asm'):raise OSError('deliberate first-install interruption')
                return copy(source,target,*args,**kwargs)
            with patch('scripts.scorpion_pipeline.shutil.copyfile',side_effect=fail),self.assertRaises(OSError):install_specials(stage,package)
            self.assertEqual(self.snapshot(package),before)

    def test_corrupt_native_or_reference_is_rejected_before_any_replacement(self):
        for bad in ('character.bin','config.yaml','sounds/get_over_here.wav'):
            with self.subTest(file=bad),tempfile.TemporaryDirectory() as temporary:
                root=Path(temporary);stage,names=self.stage(root);package=self.copy_package(root,names);before=self.snapshot(package)
                with (stage/bad).open('ab') as stream:stream.write(b'corruption')
                with self.assertRaises(ValueError):install_specials(stage,package)
                self.assertEqual(self.snapshot(package),before)

    def test_partial_transaction_inventory_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);stage,names=self.stage(root);package=self.copy_package(root,names);before=self.snapshot(package)
            report=json.loads((stage/'report.json').read_text());del report['files']['source-manifest.json'];(stage/'report.json').write_text(json.dumps(report))
            with self.assertRaises(ValueError):install_specials(stage,package)
            self.assertEqual(self.snapshot(package),before)

    def test_durable_text_identity_accepts_crlf_but_fresh_stage_raw_guard_does_not(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);stage,names=self.stage(root);package=self.copy_package(root,names);manifest=verify(package)
            for name in (*manifest['matched_outputs'],*manifest['reference_files']):
                path=package/name
                if name in manifest['reference_files'] and manifest['reference_files'][name]['raw_source_asset']:continue
                if path.suffix.lower() in ('.asm','.json','.txt','.yaml','.md'):path.write_bytes(logical_bytes(path).replace(b'\n',b'\r\n'))
            if manifest.get('own_major_motions'):
                # v9 deliberately pins the qualified135 non-overlay inputs
                # RAW. Rewriting those protected files is a real mutation;
                # the historical v8 logical-text positive remains below.
                with self.assertRaises(ValueError):verify(package)
            else:verify(package)
            with self.assertRaises(ValueError):verify(package,stage=True)


if __name__=='__main__':unittest.main()
