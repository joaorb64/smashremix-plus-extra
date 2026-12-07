"""Actual compiled typed25 resource reset/load/playback on explicit fixture DObjs.

The fixture constructs DObjs/AObj banks and supplies a quiet event stream.
It does not execute actor construction, hidden-part insertion, victim capture,
real Wait transitions, FTParts world caches or GPU rendering.
"""
import argparse
import ast
import hashlib
import inspect
import json
import math
import os
from pathlib import Path
import struct
import sys
import textwrap
from types import SimpleNamespace
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from scripts.rodman import kit_compiled_fixture as K
from scripts.rodman.kit_native_fixture import KitRom, KitMips, O, FP, TOP, ATTR, NODES, TRS, body_pose, fault_context
from scripts.bomberman.prepare import load_folder
from scripts.bomberman.grab_data import BOUND_ACTIONS, FLAGS
import test_bomberman_runtime as B
from blitz_mips import symbols
from SSB import N64, SSBtbl
import figatree as FT
import jointanim as JA

QUIET = 0x81600000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class GrabRom(KitRom):
    @staticmethod
    def offset(address):
        if 0x8000BAA0 <= address < 0x8000BB4C:
            return address - 0x7FFFF400
        if 0x800D5E80 <= address < 0x800D5E84:
            return address - 0x80084620
        return KitRom.offset(address)


def typed_loader():
    import copy
    original = ast.parse(textwrap.dedent(inspect.getsource(K.load_actual_body)))
    tree = copy.deepcopy(original)
    original_guard = next(n for n in original.body[0].body if isinstance(n, ast.If))
    original_pointer = next(n for n in ast.walk(original) if isinstance(n, ast.Call) and ast.unparse(n.func)=='c.write' and n.args and ast.unparse(n.args[0])=='ARRAY + i * 4')
    original_rest = next(n for n in ast.walk(original) if isinstance(n, ast.For) and isinstance(n.target,ast.Name) and n.target.id=='off' and isinstance(n.iter,ast.Name) and n.iter.id=='TRS')
    class Adapt(ast.NodeTransformer):
        def visit_If(self,node):
            if ast.dump(node.test)==ast.dump(original_guard.test):
                node.test=ast.parse("flags != 0x10000001 or len(FT.pointer_array(binary,FT.first_pointer_head(binary))[0]) != 25",mode='eval').body
            return self.generic_visit(node)
        def visit_Call(self,node):
            if ast.unparse(node.func)=='c.write' and node.args and ast.unparse(node.args[0])=='ARRAY + i * 4':
                node.args[1]=ast.parse('_bom_pointer(binary,i)',mode='eval').body
            return self.generic_visit(node)
        def visit_For(self,node):
            if isinstance(node.target,ast.Name) and node.target.id=='off' and isinstance(node.iter,ast.Name) and node.iter.id=='TRS':
                return ast.parse('for off,value in zip(TRS,_bom_rest(player,i)):\n    c.float_at(node+off,value)').body[0]
            return self.generic_visit(node)
    tree=Adapt().visit(tree)
    proof=copy.deepcopy(tree)
    next(n for n in proof.body[0].body if isinstance(n,ast.If)).test=copy.deepcopy(original_guard.test)
    pointer=next(n for n in ast.walk(proof) if isinstance(n,ast.Call) and ast.unparse(n.func)=='c.write' and n.args and ast.unparse(n.args[0])=='ARRAY + i * 4')
    pointer.args[1]=copy.deepcopy(original_pointer.args[1])
    class Restore(ast.NodeTransformer):
        def visit_For(self,node):
            if isinstance(node.target,ast.Tuple) and ast.unparse(node.target)=='(off, value)' and ast.unparse(node.iter)=='zip(TRS, _bom_rest(player, i))':
                return copy.deepcopy(original_rest)
            return self.generic_visit(node)
    proof=Restore().visit(proof)
    if ast.dump(proof,include_attributes=False)!=ast.dump(original,include_attributes=False):
        raise ValueError('Typed fixture differs outside flag/array gate, actual NULL relocation and cold Main-rest construction')
    def pointer(binary,index):
        target=FT.pointer_array(binary,FT.first_pointer_head(binary))[0][index]
        return 0 if target is None else K.SCRIPT+target
    def rest(player,index):
        t0,t1,t2,r0,r1,r2,s0,s1,s2=struct.unpack_from('>9f',player.descriptor,index*44+8)
        return r0,r1,r2,t0,t1,t2,s0,s1,s2
    env=dict(K.__dict__,FT=FT,_bom_pointer=pointer,_bom_rest=rest)
    exec(compile(ast.fix_missing_locations(tree),'<Bomberman actual nullable typed25 fixture>','exec'),env)
    return env['load_actual_body']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--mode', choices=('cold', 'integer'), default='cold')
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    a.output.mkdir(parents=True)
    result = dict(schema='bomberman-actual-typed25-resource-playback-v2', passed=False, mode=a.mode,
                  rows=[], native_actor_or_hidden_insertion_or_victim_or_Wait_or_world_or_GPU=False,
                  boundaries=['explicit25 DObj/AObj/descriptor construction', 'FTParts/GPU cache service',
                              'private quiet END event stream; native moveset/capture callbacks not executed'])
    cpu = None
    report_path = a.output / 'native25.json'
    def save():
        report_path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    try:
        build = json.loads((a.capture / 'build.json').read_bytes())
        rom = GrabRom(a.capture / 'ssb64asm_extra.z64')
        syms = symbols(a.capture / 'symbols.log')
        if sha(a.capture / 'ssb64asm_extra.z64') != build['rom_sha256'] or sha(a.capture / 'symbols.log') != build['symbols_sha256']:
            raise ValueError('Exact matching compiled capture required')
        own = syms['Character.BOMBERMAN_character_struct']
        table = SSBtbl.fromROM(N64(rom.data))
        source = a.capture / 'inputs'
        f = load_folder(source)
        profile = json.loads((source / 'profile.json').read_bytes())
        own_id = rom.fighter_id(own)
        model_id, main_id = rom.word(own + 12), rom.word(own)
        bases = {main_id: 0x81400000, model_id: 0x81500000}
        main = B.relocated(table[main_id], bases[main_id], bases)
        model = B.relocated(table[model_id], bases[model_id], bases)
        attrs = rom.word(own + 0x60)
        if int.from_bytes(main[attrs + 0x334:attrs + 0x338], 'big') != 28 or FT.joint_order(f, FLAGS) != list(range(4, 29)):
            raise ValueError('Actual compiled capture25/heavy28 contract required')
        children = {}
        for joint in profile['joints']:
            children.setdefault(joint['parent'], []).append(joint['index'])
        def source_dfs(index):
            return [index] + [i for child in children.get(index, []) for i in source_dfs(child)]
        if children.get(None) != [0] or source_dfs(0) != list(range(25)):
            raise ValueError('Actual profile DFS differs from capture25 traversal')
        player = SimpleNamespace(rom=rom, profile=profile,
                                 descriptor=model[f.details['hi']['dobjdesc']:f.details['hi']['dobjdesc'] + 25 * 44])
        load = typed_loader()
        result.update(rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'], fighter_id=own_id,
                      actual_native_flags=FLAGS, shared_loader_sha256=sha(K.__file__),
                      fixture_sha256=sha(__file__), construction_is_not_native_hidden_insertion=True)
        for facing in (1, -1):
            for slot, action in BOUND_ACTIONS.items():
                words = struct.unpack('>5I', rom.block(0x80128DD8 + action * 20, 20))
                index = words[0] >> 22
                fid, events, flags = struct.unpack('>3I', rom.block(rom.word(own + 0x64) + index * 12, 12))
                raw = bytes(table[fid].extract('data'))
                if raw != (source / 'animations' / (slot + '.bin')).read_bytes() or flags != FLAGS:
                    raise ValueError('Actual compiled typed packet identity differs')
                arr, _ = FT.pointer_array(raw, FT.first_pointer_head(raw))
                if len(arr) != 25:
                    raise ValueError('Exactly25 actual native array entries required')
                decoded = FT.load(f, raw, flags=flags)
                if decoded['note'] or decoded['entries'] != 25 or decoded['loop']:
                    raise ValueError('Actual finite25 packet contract differs')
                cpu = KitMips(rom)
                cpu.map(O, bytes(0x10000))
                cpu.map(ATTR, main[attrs:attrs + 0x348])
                cpu.map(bases[main_id], main)
                cpu.map(bases[model_id], model)
                cpu.map(QUIET, bytes(4))
                cpu.write(O, 0x3E8)
                cpu.write(O + 0x84, FP)
                cpu.write(O + 0x74, TOP)
                cpu.write(FP + 4, O)
                cpu.write(FP + 8, own_id)
                cpu.write(FP + 0x9C8, ATTR)
                cpu.write(FP + 0x44, facing & 0xFFFFFFFF)
                cpu.write(FP + 0x8E8, TOP)
                cpu.write(FP + 0x78, TOP + 0x1C)
                cpu.write(TOP + 0x84, 0x8100E000)
                cpu.traps[0x800EB648] = lambda state: None
                binding = dict(binary=raw, flags=flags, action=action, index=index)
                load(player, cpu, binding, QUIET, facing)
                visited = []
                def actual_dfs(node):
                    while node:
                        if node in visited or len(visited) >= 25:
                            raise ValueError('Native-reset fixture graph is cyclic or exceeds25')
                        visited.append(node)
                        actual_dfs(cpu.read(node + 0x10))
                        node = cpu.read(node + 8)
                actual_dfs(cpu.read(TOP + 0x10))
                if visited != [NODES + i * 0x100 for i in range(25)]:
                    raise ValueError('Post-reset actual fixture graph differs from native declared order')
                final = decoded['frames'] - 1
                ticks = range(final + 5) if a.mode == 'integer' else range(1)
                for tick in ticks:
                    if tick:
                        cpu.run(0x800E07D4, a0=O, limit=160000)
                    actual = body_pose(cpu)
                    expected = []
                    for joint in f.details['hi']['joints']:
                        rest = JA.rest_values(joint)
                        channels = decoded['values'].get(f'joint_{joint.index:02d}', {})
                        expected.append([channels[k][min(tick, final)] if k in channels else rest[k]
                                         for k in ('rx', 'ry', 'rz', 'tx', 'ty', 'tz', 'sx', 'sy', 'sz')])
                    error = max(abs(x - y) for aa, bb in zip(actual, expected) for x, y in zip(aa, bb))
                    row = dict(slot=slot, facing=facing, tick=tick, native_NULL_script_source_joints=[i for i,pointer in enumerate(arr) if pointer is None],
                               finite_resource_EOF_hold=tick > final,
                               max25x9_error=error, GObj_clock=cpu.float_at(O + 0x78),
                               actual_flags=cpu.read(FP + 0x198), heavy_pointer=cpu.read(FP + 0x8E8 + 28 * 4),
                               FTParts_cache_service_calls=[args for pc,args in cpu.calls if pc == 0x800EB648],
                               actual25x9=actual, expected25x9=expected)
                    result['rows'].append(row)
                    if error > 1e-4 or cpu.read(FP + 0x198) != FLAGS or cpu.read(FP + 0x24) != action:
                        raise ValueError('Actual typed25 native playback differs: ' + str((slot, facing, tick, error)))
                save()
        result.update(passed=True, selected_rows=len(result['rows']),
                      native_functions_executed=['800E766C..800E780C reset fragment', '800E0830 loader/frame0',
                                                 '800E07D4 ordinary player' if a.mode == 'integer' else 'cold frame0 only'])
        save()
        print(json.dumps({k: v for k, v in result.items() if k != 'rows'}), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        if cpu is not None:
            result['first_fault_before_restore'] = getattr(cpu, 'actual_fault_context', fault_context(cpu, 'Bomberman actual typed25 resource'))
        save()
        raise


if __name__ == '__main__':
    main()
