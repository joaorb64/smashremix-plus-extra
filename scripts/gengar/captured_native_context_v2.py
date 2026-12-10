"""Disabled metadata-only successor for actual Root R3 Gengar authority.

Preserves V1's incompatible proposed-authority boundary as evidence. Does not
rewrite authority/build records, run a clock observer, or alter native engine845.
"""
import ast
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
V1 = Path(__file__).with_name('captured_native_context_v1.py')
V1_SHA = '46d7259370f9e397394c8bf94b34fbfb72e6755518a6bad430988a61aa1b1bae'
AUTHORITY_SHA = 'f5e8ec97cf1d93071cb84b4f98b65a02c5d17dd823e81540e2667673fe075534'
EARNED_AUTHORITY_SHA = 'f5e8ec97cf1d93071cb84b4f98b65a02c5d17dd823e81540e2667673fe075534'
PARENTS = {
    'build-receipt.json': 'bd1730223814bca6e19f5496e813a1245e9574c851500c3af8d025c353236fe3',
    'File.asm': '098b13324fce80dd7e75e68b5a1b269308b4b5b4eaff1eaf5a6ef13782ad1c8b',
    'symbols.log': '4fbee5f7ed8977339e406b4a6d85165a984a296136d86ee48cc8be82472c8ea7',
    'package-before.json': '00ed0f2ceda5e43bdb453c72b4edc4de45d220806fda232be0d69a9c7b3793d6',
    'package-after.json': '00ed0f2ceda5e43bdb453c72b4edc4de45d220806fda232be0d69a9c7b3793d6',
}


def validate_actual_authority(a):
    def need(ok):
        if not ok:
            raise ValueError('Exact actual R3 Gengar authority contract differs')
    source, tracked = a['source_snapshot_RAW'], a['tracked505_build_inputs_RAW']
    need(a['passed'] is True and a['source_unmodified'] is True
         and a['processed_Main_model_native_RAW_exact'] is True
         and a['actor_native_GPU_accepted'] is False)
    need(len(source) == 511 and len(tracked) == 505 and source == a['canonical511_RAW'])
    need(all(source.get(n) == h for n, h in tracked.items()))
    need(sorted(set(source) - set(tracked)) == sorted(a['explicit_six_unchanged_editor_backups'])
         and len(a['explicit_six_unchanged_editor_backups']) == 6
         and all(n.endswith('.blend1') for n in a['explicit_six_unchanged_editor_backups']))


def rom_name(build):
    name = Path(build['rom']).name
    if name != 'EXTRA29-FINISHING-R3-SRAM96.z64':
        raise ValueError('Actual R3 parent ROM basename differs')
    return name


def file_ids(main, model, authority):
    if (main, model) != (authority['Main_File'], authority['model_File']):
        raise ValueError('Actual R3 authority File IDs differ from compiled FTData/File definitions')


class ActualAuthority(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(pin=0, schema=0, parent_fields=0, source_field=0, processed_field=0,
                         filename_field=0, authority_guard=0, file_ID_guard=0)

    def visit_Assign(self, n):
        if ast.dump(n) == ast.dump(ast.parse('AUTHORITY_SHA=None').body[0]):
            self.hits['pin'] += 1
            n.value = ast.Name(id='_reviewed_authority_pin', ctx=ast.Load())
            return n
        if ast.dump(n) == ast.dump(ast.parse("authority=json.loads(authority_path.read_bytes())").body[0]):
            self.hits['authority_guard'] += 1
            return [n, ast.parse('_validate_actual_authority(authority)').body[0]]
        return self.generic_visit(n)

    def visit_Constant(self, n):
        if n.value == 'gengar-current-full29-captured-authority-v1':
            self.hits['schema'] += 1
            n.value = 'full29-R3-Gengar511-processed-native-capture-authority-v1'
        return n

    def visit_Subscript(self, n):
        if isinstance(n.value, ast.Name) and n.value.id == 'authority' and isinstance(n.slice, ast.Constant):
            key = n.slice.value
            if key == 'parent_evidence_SHA256':
                self.hits['parent_fields'] += 1
                return ast.Name(id='_actual_parent_pins', ctx=ast.Load())
            if key == 'ROM_filename':
                self.hits['filename_field'] += 1
                return ast.parse('_actual_rom_name(build)', mode='eval').body
            if key == 'source511_SHA256':
                self.hits['source_field'] += 1
                n.slice.value = 'source_snapshot_RAW'
            elif key == 'processed_SHA256':
                self.hits['processed_field'] += 1
                n.slice.value = 'processed_RAW'
        return self.generic_visit(n)

    def visit_Expr(self, n):
        expected = ast.parse("need((main_id,model_id)==(ids['GENGAR_MAIN'],ids['GENGAR_CHARACTER']),'Actual File definitions and GENGAR FTData pair disagree')").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['file_ID_guard'] += 1
            return [n, ast.parse('_actual_file_ids(main_id,model_id,authority)').body[0]]
        return self.generic_visit(n)


def adapted_tree():
    if hashlib.sha256(V1.read_bytes()).hexdigest() != V1_SHA:
        raise ValueError('Frozen disabled V1 captured-role helper differs')
    a = ActualAuthority()
    tree = a.visit(ast.parse(V1.read_bytes()))
    expected = dict(pin=1, schema=1, parent_fields=3, source_field=1, processed_field=1,
                    filename_field=1, authority_guard=1, file_ID_guard=1)
    if a.hits != expected:
        raise ValueError('Exact actual-authority metadata boundary shape differs: '+repr(a.hits))
    return ast.fix_missing_locations(tree), a.hits


def main():
    if '--readback-only' not in sys.argv[1:]:
        raise ValueError('Only readback is authorized; native constructor/observer remains disabled')
    if AUTHORITY_SHA is not None and AUTHORITY_SHA != EARNED_AUTHORITY_SHA:
        raise ValueError('Only actual independently reviewed R3 authority can be enabled')
    tree, hits = adapted_tree()
    ns = dict(__name__='_gengar_actual_R3_authority_metadata_only_v2',
              __file__=str(Path(__file__).absolute()), _reviewed_authority_pin=AUTHORITY_SHA,
              _actual_parent_pins=PARENTS, _validate_actual_authority=validate_actual_authority,
              _actual_rom_name=rom_name, _actual_file_ids=file_ids)
    exec(compile(tree, str(V1)+'::<actual-R3-authority-fields-only>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        if hashlib.sha256(V1.read_bytes()).hexdigest() != V1_SHA:
            raise ValueError('Frozen V1 metadata helper changed')


if __name__ == '__main__':
    main()
