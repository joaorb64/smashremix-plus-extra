"""The unchanged status/Step experiment, on an authenticated fresh battle actor.

Private source adaptation replaces only CSS context labels and its explicit
forbidden-overlay guard. New instruction fetches in the initialized battle
overlay must match the captured ROM; no callback/status/parser is trapped.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/blitz/observe_native_movement_steps_v1.py'
BASE_SHA='e6caec8ba1d6e8af48a8fa1cc56f98afe384902616755bbc5d27b1d86dcc07cf'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def observe(context):
    raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'Frozen CSS negative observer differs')
    actual=context['fresh_battle_context'];q=context['cpu'];rom=context['rom']
    need(actual['schema']=='blitz-fresh-native-battle-actor-status-context-v1' and actual['initialized'] is True
         and (actual['actor'],actual['FP'])==(context['actor'],context['fp']),
         'Matching actual freshly constructed battle actor required')
    need(all(actual['published_files'][k]['base'] for k in ('Main','motionbank','model')),
         'Actual native three-file publication required')
    text=raw.decode()
    pairs=[
        ('blitz-real-CSS-actor-native-status-initial-step-v1','blitz-fresh-battle-actor-native-status-initial-step-v2'),
        ('CSS-created actor; ordinary status APIs only, no Man scheduling or terrain.',
         'Fresh native battle actor; ordinary status APIs only, no Man scheduling or terrain acceptance.'),
        ('''        if instruction:
            need(not 0x8013D930<=address<0x80190000,
                 'CSS context cannot execute battle-only overlay: '+hex(address))
''',''),
        ('''            if 0x800D6FE0<=address<0x80116000:offset=address-0x80084800;expected=rom.data[offset:offset+size]
''','''            if 0x80131B00<=address<0x8018CF80:expected=rom.block(address,size)
            elif 0x800A1980<=address<0x800A3F80:expected=rom.block(address,size)
            elif 0x800D6FE0<=address<0x80116000:offset=address-0x80084800;expected=rom.data[offset:offset+size]
'''),
        ('forbidden_battle_instruction_fetches=0','unmatched_battle_instruction_fetches=0')]
    for old,new in pairs:
        need(text.count(old)==1,'Frozen status observer source shape differs: '+old[:80])
        text=text.replace(old,new)
    own=Path(__file__).absolute()
    ns=dict(__name__='_blitz_fresh_battle_steps_private',__file__=str(own))
    exec(compile(text,str(BASE)+'::<fresh-battle-context-only>','exec'),ns)
    result=ns['observe'](context)
    receipt=Path(result['receipt']);report=json.loads(receipt.read_bytes())
    report.update(frozen_CSS_negative_observer_sha256=BASE_SHA,
        fresh_battle_constructor_context=actual,
        adaptation='Only context labels/guard and matching native battle instruction mapping changed',
        native_API_cases_and_TRS_checks_unchanged=True)
    receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    need(BASE.read_bytes()==raw,'Frozen negative observer changed')
    result['receipt_sha256']=sha(receipt.read_bytes());return result
