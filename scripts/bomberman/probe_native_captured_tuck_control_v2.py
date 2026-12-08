"""Actual281 captured-victim File/CUBIC consumer observation; root executes.

The immutable alignment fixture is compiled into a private module with an
explicit281 subject. No old278 receipt is projected onto the new role. This
V2 reads separately qualified assembled metadata; it observes native AObj traffic and cached post-abort ownership;
fighter destruction, complete pool retirement and177 initialization are open.
"""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
PARENT = ROOT/'scripts/bomberman/probe_capture_alignment_control_v1.py'
PARENT_SHA = 'a068a13f329f0d6e9f6734173b7d0c237e0f73df46c8fd498c08d2a888d679db'
HOOKS = {0x800EC238: 'parser16', 0x80008E78: 'add_DObj_AObj',
         0x80007E04: 'Get_AObj', 0x80007E80: 'Attach_DObj_AObj',
         0x80007EB0: 'Return_AObj', 0x80008EE4: 'Remove_DObj_AObjs'}
DOMAIN = [2, *range(4, 28)]
WORDS = {0x800EC47C: 0x0C00239E, 0x800EC5B8: 0x0C00239E,
         0x800EC6F4: 0x0C00239E, 0x800EC824: 0x0C00239E,
         0x800EC93C: 0x0C00239E, 0x800ECAD4: 0x0C00239E,
         0x800ECB20: 0x0C00239E, 0x80008E84: 0x0C001F81,
         0x80008EC8: 0x0C001FA0, 0x80008EF8: 0x8C90006C,
         0x80008F08: 0x0C001FAC, 0x80007E04: 0x3C068004,
         0x80007E08: 0x24C66A20, 0x80007E1C: 0x24040024,
         0x80007E20: 0x0C001260, 0x80007E24: 0x24050004,
         0x80007E80: 0x8C8E006C, 0x80007E84: 0xACAE0000,
         0x80007E8C: 0xAC85006C, 0x80007EB0: 0x3C028004,
         0x80007EC4: 0xAC8E0000, 0x80007ECC: 0xAC440000}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Consumer:
    """Host ledger only. The original CPU remains sole writer/executor."""
    def __init__(self, q, subject):
        self.q, self.subject = q, subject
        self.events, self.pending, self.snapshots, self.writes = [], [], [], []
        self.generations, self.serial = {}, 0
        self.watched_words = set()
        self.started = False

    def watch(self, at, live):
        need(at % 4 == 0, 'Native AObj record must be word aligned')
        words = set(range(at, at+0x24, 4))
        if live:
            self.watched_words.update(words)
        else:
            self.watched_words.difference_update(words)

    def raw(self, at, size):
        q = self.q
        need(0x80000000 <= at <= 0x80800000-size and q.region(at, size) is not None,
             'Bounded mapped native consumer operand required')
        return bytes(q.read(at+i, 1) for i in range(size)).hex()

    def pool(self):
        return dict(head=self.q.read(0x80046A20), checked_out=self.q.read(0x80046A24))

    def nodes(self):
        q, c = self.q, self.q.capture
        fp = c['target_FP']; top = q.read(fp+4)
        need(q.read(top+0x84) == fp, 'Actual target GObj/FP identity changed')
        slots = [q.read(fp+0x8E8+i*4) for i in range(32)]
        return fp, top, slots

    def aobjs(self, node):
        q = self.q; rows = []; at = q.read(node+0x6C); seen = set()
        while at:
            need(at not in seen and len(seen) < 64, 'Cyclic/unbounded actual DObj AObj list')
            seen.add(at); raw = self.raw(at, 0x24)
            rows.append(dict(address=at, next=q.read(at), track=q.read(at+4, 1),
                kind=q.read(at+5, 1), RAW=raw,
                generation=self.generations.get(at, {}).get('generation')))
            at = q.read(at)
        return rows

    def dobj(self, node):
        q = self.q
        fp, gobj, slots = self.nodes()
        games = [i for i, at in enumerate(slots) if node and at == node]
        if not games:
            return None
        need(len(games) == 1 and q.read(node+4) == gobj, 'Ambiguous/foreign target DObj')
        return dict(FP=fp, GObj=gobj, game=games[0], DObj=node,
            status=q.read(fp+0x24), motion=q.read(fp+0x28),
            anim_joint=q.read(node+0x70), anim_wait_word=q.read(node+0x74),
            anim_speed_word=q.read(node+0x78), anim_frame_word=q.read(node+0x7C),
            local_TRS_RAW=self.raw(node+0x1C, 0x30), aobjs=self.aobjs(node))

    def start(self):
        if self.started or not getattr(self.q, 'capture', None):
            return
        q = self.q
        for at, word in WORDS.items():
            need(q.read(at, instruction=True) == word == q.rom.word(at),
                 'Actual native16/AObj instruction contract changed: '+hex(at))
        need(all(at not in q.traps for at in HOOKS), 'Native16/AObj consumer must remain untrapped')
        self.started = True
        self.initial_pool = self.pool()
        fp, gobj, slots = self.nodes()
        for node in set(slots)-{0, 1}:
            need(q.read(node+4) == gobj, 'Foreign initial target DObj')
            for row in self.aobjs(node):
                at = row['address']
                need(at not in self.generations, 'Initial target AObj aliased across DObjs')
                self.generations[at] = dict(generation=0, DObj=node, live=True,
                    initial_native_cached=True, initial_RAW=row['RAW'])
                self.watch(at, True)

    def observe(self, pc):
        self.start()
        if not self.started:
            return
        q = self.q
        while self.pending and pc == self.pending[-1]['return_pc'] and q.r[29] == self.pending[-1]['SP']:
            row = self.pending.pop()
            row.update(returned=True, result=q.r[2], pool_after=self.pool())
            kind = row['kind']; a0, a1 = row['args'][:2]
            if kind == 'Get_AObj':
                at = row['result']; self.raw(at, 0x24)
                need(self.pool()['checked_out'] == row['pool_before']['checked_out']+1,
                     'Actual native AObj Get count did not increment')
                old = self.generations.get(at)
                need(old is None or not old['live'], 'Native Get reused a live tracked AObj generation')
                self.serial += 1
                self.generations[at] = dict(generation=self.serial, DObj=None, live=True,
                    Get_event=row['id'], initial_native_cached=False)
                self.watch(at, True)
                row['generation'] = self.serial
            elif kind == 'Attach_DObj_AObj':
                need(q.read(a0+0x6C) == a1 and q.read(a1) == row['old_DObj_head'],
                     'Actual native AObj attach links differ')
                generation = self.generations.get(a1)
                need(generation is not None and generation['live'], 'Attach lacks a current observed Get generation')
                generation['DObj'] = a0; row['generation'] = generation['generation']
            elif kind == 'Return_AObj':
                need(self.pool()['head'] == a0 and self.pool()['checked_out']+1 == row['pool_before']['checked_out'],
                     'Actual native AObj Return did not publish/free exactly one record')
                generation = self.generations.get(a0)
                if generation is not None:
                    need(generation['live'], 'Native AObj generation returned twice')
                    generation['live'] = False; generation['Return_event'] = row['id']
                    row['generation'] = generation['generation']
                    self.watch(a0, False)
            elif kind == 'parser16':
                row['DObj_after'] = self.dobj(a0)
            elif kind == 'Remove_DObj_AObjs':
                need(q.read(a0+0x6C) == 0, 'Native remove-all left an AObj list attached')
        kind = HOOKS.get(pc)
        if kind is None:
            return
        args = list(q.r[4:8]); node = self.dobj(args[0]) if kind in ('parser16', 'add_DObj_AObj', 'Attach_DObj_AObj', 'Remove_DObj_AObjs') else None
        row = dict(id=len(self.events), kind=kind, PC=pc, word=q.read(pc, instruction=True),
            args=args, SP=q.r[29], return_pc=q.r[31], tick=q.capture['tick'], returned=False,
            ancestry=[r['id'] for r in self.pending], pool_before=self.pool(), DObj_before=node,
            native_event_ancestry=[dict(id=r['id'], kind=r['kind']) for r in q.native_pending])
        if kind == 'Attach_DObj_AObj':
            row['old_DObj_head'] = q.read(args[0]+0x6C)
        self.events.append(row); self.pending.append(row)

    def snapshot(self, tick):
        self.start()
        if not self.started:
            return
        need(not self.pending, 'PostGC native consumer tokens did not close')
        fp, gobj, slots = self.nodes()
        rows = [self.dobj(node) for node in dict.fromkeys(slots) if node not in (0, 1)]
        self.snapshots.append(dict(tick=tick, FP=fp, GObj=gobj, pool=self.pool(), joints=rows))

    def before_write(self, address, value, size):
        if not self.started:
            return None
        owned = (address & ~3) in self.watched_words
        if address not in (0x80046A20, 0x80046A24) and not owned:
            return None
        return dict(serial=len(self.writes), PC=self.q.pc, address=address, size=size,
            before=self.q.read(address, size), written=int(value)&((1 << (8*size))-1),
            native_consumer_ancestry=[r['id'] for r in self.pending], tick=self.q.capture['tick'])

    def after_write(self, row):
        if row is not None:
            row['committed'] = self.q.read(row['address'], row['size'])
            need(row['committed'] == row['written'], 'Native AObj/pool write did not commit')
            self.writes.append(row)

    def report(self):
        return dict(started=self.started, initial_pool=getattr(self, 'initial_pool', None),
            events=self.events, pending=self.pending, postGC=self.snapshots,
            committed_writes=self.writes, observed_generations=self.generations,
            final_pool=self.pool() if self.started else None,
            observation_only=True, global_native_pool_capacity_qualified=False,
            fighter_destroy_and_full_AObj_retirement_qualified=False,
            Egg177_initialization_regression_qualified=False)


def validate_consumer(q, subject, actor):
    c = q.tuck_consumer; need(c.started and not c.pending and all(r['returned'] for r in c.events),
        'Actual native16/AObj event ledger incomplete')
    events = actor.get('events') or actor['native_capture_hold']['events']; by_id = {r['id']: r for r in events}
    target = q.capture['target_FP']; gobj = q.read(target+4); binding = subject.bindings[171]
    selected = [r for r in events if r['kind'] == 'FileLoad' and r['args'][0] == binding['file_id'] and any(
        by_id[i]['kind'] == 'SetStatus' and by_id[i]['args'][:2] == [gobj, 171] for i in r['ancestry'])]
    need(len(selected) == 1 and selected[0]['returned'], 'Actual target171 did not causally load the new selected CUBIC File exactly once')
    base = selected[0]['result']; need(base and q.region(base, 4920) is not None, 'Actual selected native File base is not mapped')
    parser = [r for r in c.events if r['kind'] == 'parser16' and r['DObj_before'] is not None
        and r['DObj_before']['status'] == 171
        and base <= r['DObj_before']['anim_joint'] < base+4920]
    need(parser and all(r['DObj_before']['game'] in DOMAIN and r['DObj_before']['motion'] == binding['actual_descriptor']
        for r in parser), 'Actual selected native16 parser DObj/motion domain differs')
    need(any(a['kind'] == 3 for r in parser for a in r['DObj_after']['aobjs']), 'Actual selected native parser produced no CUBIC AObj state')
    target_status = [r for r in events if r['kind'] == 'SetStatus' and r['args'][:2] == [gobj, 171]]
    need(len(target_status) == 1 and target_status[0]['target_after']['status'] == 171
        and target_status[0]['target_after']['motion'] == binding['actual_descriptor'], 'Actual FP171/private descriptor lineage differs')
    held = [r for r in events if r['kind'] == 'SetStatus' and r['args'][:2] == [gobj, 172]]
    need(len(held) == 1 and held[0]['target_after']['motion'] == 0xFFFFFFFE
        and not any(r['kind'] == 'FileLoad' and held[0]['id'] in r['ancestry'] for r in events),
        'Target172 must retain the captured pose through the native minus2 branch')
    callbacks = [r for r in q.alignment_events if r['kind'] == 'package_callback' and r['FP'] == target
        and r['before']['status'] == 171]
    need(len(callbacks) == 1 and callbacks[0]['args'][1] == binding['private_lookup_action'],
         'Actual mapped171 callback lookup identifier differs')
    # The abort suffix has finished, but its native track cache may remain.
    # Observe it as live ownership; do not claim destruction/ReturnAll here.
    c.snapshot(q.capture['tick'])
    return dict(passed=True, target171_FP_status_preserved=True, target171_private_lookup=binding['private_lookup_action'],
        target171_descriptor=binding['actual_descriptor'], selected_File_id=binding['file_id'],
        selected_File_load_event=selected[0]['id'], actual_native_File_base=base,
        actual_native16_selected_parser_events=[r['id'] for r in parser],
        actual_selected_game_joints=sorted({r['DObj_before']['game'] for r in parser}),
        declared_consumer_domain=DOMAIN, native_CUBIC_kind_observed=True,
        target172_no_new_File_minus2_preserved=True,
        native_pool_and_AObj_ledger=c.report(),
        complete_25script_publication_or_native_quarter_geometry_qualified=False,
        complete_AObj_retirement_or_177_or_GPU_qualified=False)


def prepare():
    raw = PARENT.read_bytes(); need(sha(raw) == PARENT_SHA, 'Frozen actual278 observer source changed')
    tree = ast.parse(raw.decode('utf-8')); edits = dict(subject=0, parser_paths=0, parser_abbrev=0,
        read_subject=0, init=0, observer=0, write=0, snapshot=0, result_schema=0, result_path=0,
        observation_receipt=0, direct_capture_metadata=0, actor_capture_metadata=0, actor_capture_edit_guards=0, final=0)

    class Adapt(ast.NodeTransformer):
        def visit_ImportFrom(self, node):
            if node.module == 'scripts.bomberman' and len(node.names) == 1 and node.names[0].name == 'capture_alignment_compiled_subject_v1':
                node.names[0].name = 'captured_tuck_compiled_subject_v2'; edits['subject'] += 1
            return node

        def visit_Constant(self, node):
            if node.value == 'bomberman-private278-capture-alignment-native-control-v1':
                node.value = 'bomberman-private281-cubic-captured-tuck-native-control-v1'; edits['result_schema'] += 1
            elif node.value == 'lower-grab-control.json':
                node.value = 'captured-tuck-control.json'; edits['result_path'] += 1
            return node

        def visit_For(self, node):
            self.generic_visit(node)
            if isinstance(node.iter, ast.Tuple) and all(isinstance(n, ast.Constant) for n in node.iter.elts) and tuple(n.value for n in node.iter.elts) == ('capture', 'output', 'predecessor-source', 'study', 'packets'):
                node.iter.elts.extend([ast.Constant('merged-study'), ast.Constant('cubic-study')]); edits['parser_paths'] += 1
            return node

        def visit_Call(self, node):
            self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id == 'dict'
                    and [k.arg for k in node.keywords] == ['heap', 'graph', 'target_choices', 'target_kind', 'push_width', 'animation_loader_observer', 'paired_snapshot']):
                value = ast.literal_eval(node.keywords[0].value)
                need(value in (0, 1) and all(ast.literal_eval(k.value) == value for k in node.keywords), 'Exact historical actor AST edit guards required')
                node.keywords.append(ast.keyword(arg='qualified_capture_metadata', value=ast.Constant(value)))
                edits['actor_capture_edit_guards'] += 1
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == 'argparse' and node.func.attr == 'ArgumentParser':
                node.keywords.append(ast.keyword(arg='allow_abbrev', value=ast.Constant(False))); edits['parser_abbrev'] += 1
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == 'SUBJECT' and node.func.attr == 'read_subject':
                node.keywords.extend([ast.keyword(arg=n, value=ast.Attribute(value=ast.Name(id='args', ctx=ast.Load()), attr=n, ctx=ast.Load())) for n in ('merged_study', 'cubic_study')]); edits['read_subject'] += 1
            return node

        def visit_FunctionDef(self, node):
            self.generic_visit(node)
            if node.name == 'visit_Assign':
                need(isinstance(node.body[-1], ast.Return) and isinstance(node.body[-1].value, ast.Name) and node.body[-1].value.id == 'node', 'Exact actor metadata transformer endpoint required')
                injection = """if name == 'build':
    expected = ast.parse("json.loads((a.capture / 'build.json').read_bytes())", mode='eval').body
    need(ast.dump(node.value, include_attributes=False) == ast.dump(expected, include_attributes=False), 'Unexpected original failed-build actor read')
    edits['qualified_capture_metadata'] += 1
    node.value = ast.parse("_LOWER_CONTEXT['compiled_capture_context']", mode='eval').body
"""
                node.body.insert(-1, ast.parse(injection).body[0]); edits['actor_capture_metadata'] += 1
            if node.name == '__init__' and any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr == 'alignment_events' for t in n.targets) for n in node.body):
                node.body.append(ast.parse('self.tuck_consumer = _TUCK_CONSUMER(self, subject)').body[0]); edits['init'] += 1
            if node.name == 'observed':
                node.body.insert(0, ast.parse('self.tuck_consumer.observe(pc)').body[0]); edits['observer'] += 1
            if node.name == 'capture_pair_snapshot':
                node.body.append(ast.parse('q.tuck_consumer.snapshot(tick)').body[0]); edits['snapshot'] += 1
            return node

        def visit_Assign(self, node):
            self.generic_visit(node)
            if ast.dump(node, include_attributes=False) == ast.dump(ast.parse("build = json.loads((subject.capture / 'build.json').read_bytes())").body[0], include_attributes=False):
                node.value = ast.parse("subject.report['compiled_capture_context']", mode='eval').body
                edits['direct_capture_metadata'] += 1
            if (len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == 'result' and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == 'dict'
                    and any(k.arg == 'schema' and isinstance(k.value, ast.Constant)
                        and k.value.value == 'bomberman-private281-cubic-captured-tuck-native-control-v1'
                        for k in node.value.keywords)):
                edits['observation_receipt'] += 1
                return [node, ast.parse("result['native_cubic_consumer_observations'] = [cpu.tuck_consumer.report() for cpu in observed]").body[0]]
            if ast.dump(node, include_attributes=False) == ast.dump(ast.parse('result = super().write(address, value, size)').body[0], include_attributes=False):
                edits['write'] += 1
                return [ast.parse('_tuck_write = self.tuck_consumer.before_write(address, value, size) if hasattr(self, "tuck_consumer") else None').body[0], node,
                    ast.parse('self.tuck_consumer.after_write(_tuck_write) if hasattr(self, "tuck_consumer") else None').body[0]]
            return node

        def visit_Expr(self, node):
            self.generic_visit(node)
            if ast.dump(node, include_attributes=False) == ast.dump(ast.parse("result['isolated_negative_guard_controls_accepted']=True").body[0], include_attributes=False):
                raise ValueError('Unexpected assignment expressed as Expr')
            return node

    tree = Adapt().visit(tree)
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    trigger = ast.dump(ast.parse("result['isolated_negative_guard_controls_accepted']=True").body[0], include_attributes=False)
    for i, node in enumerate(main.body):
        if ast.dump(node, include_attributes=False) == trigger:
            main.body.insert(i+1, ast.parse("result['actual_captured_tuck_consumer'] = _TUCK_VALIDATE(q, subject, report)").body[0]); edits['final'] += 1; break
    need(edits == dict(subject=1, parser_paths=1, parser_abbrev=1, read_subject=1, init=1,
        observer=1, write=1, snapshot=1, result_schema=1, result_path=3, observation_receipt=1, direct_capture_metadata=1,
        actor_capture_metadata=1, actor_capture_edit_guards=2, final=1), 'Unexpected private actual281 adapter edits: '+repr(edits))
    tree = ast.fix_missing_locations(tree)
    module = types.ModuleType('_bomberman_actual281_captured_tuck_'+sha(ast.dump(tree, include_attributes=False).encode())[:16])
    module.__file__ = __file__
    module.__dict__.update(_TUCK_CONSUMER=Consumer, _TUCK_VALIDATE=validate_consumer)
    sys.modules[module.__name__] = module
    exec(compile(tree, str(PARENT), 'exec'), module.__dict__)
    return module, dict(parent_helper=str(PARENT), parent_sha256=PARENT_SHA, exact_AST_edits=edits,
        adapted_AST_sha256=sha(ast.dump(tree, include_attributes=False).encode()),
        helper_sha256=sha(Path(__file__).read_bytes()), native_execution=False)


def main():
    module, _metadata = prepare()
    module.main()


if __name__ == '__main__':
    main()
