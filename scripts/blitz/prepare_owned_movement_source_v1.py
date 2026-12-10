"""Materialize a fresh portable92 source from the actual passed V3 study.

This preparation uses historical evidence once. Routine exports subsequently
read only the owned package, locked original ROM and current locked helpers.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('study-root','preview','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();study=O.chain(a.study_root);preview=O.chain(a.preview);out=O.chain(a.output)
    O.need(not out.exists() and study!=out and study not in out.parents and out not in study.parents,
           'Fresh disjoint owned preparation output required')
    raw=(study/'movement-study.json').read_bytes()
    O.need(O.sha(raw)=='0c226620f8497c19c1d21273c309da9f5cfa9e3723de22f11c27da95f883ad62',
           'Actual V3 complete source/export authority required')
    outer=json.loads(raw);sraw=(study/'study/study.json').read_bytes();s=json.loads(sraw)
    praw=preview.read_bytes();m=json.loads(praw)
    O.need(O.sha(praw)=='46658d5c5f7fac6e7d098bf9feea5096cd7c4387e7085ff2cf122dcc9af22b5f'
           and m['passed'] is True and all(m['protections'].values()),'Actual complete V3 source/decoded review required')
    O.need(outer['passed'] is True and all(outer['protections'].values()) and s['passed'] is True
           and O.sha(sraw)==outer['study_sha256'] and s['old86_records_exact'] is True
           and s['model_Main_uniforms_moves_RAW_exact'] is True,'Full original86 and matched export proof required')
    source=study/'Blitz';before=O.inventory(source)
    O.need(before==outer['candidate_inventory'] and O.sha(O.canonical(before))==O.SOURCE_MAP_SHA,
           'Actual121 source set differs')
    eraw=(study/'study/candidate-export/report.json').read_bytes();e=json.loads(eraw)
    generated={n:v['sha256'] for n,v in e['files'].items()}
    O.need(O.sha(eraw)==s['candidate_report_sha256'] and O.sha(O.canonical(generated))==O.GENERATED_MAP_SHA,
           'Actual regenerated83-output authority differs')
    bindings=json.loads((source/'animation_sources.json').read_bytes())
    profile=dict(schema=O.SCHEMA,source_payload_RAW_sha256=before,source_scene_sha256=O.SCENE_SHA,
        source_assets_sha256=O.ASSETS_SHA,original_ROM_sha256=O.ORIGINAL_ROM_SHA,
        original_Action_count=86,Action_count=92,original86_Action_records=s['old_Action_records'],
        active_six_bindings={n:bindings[n] for n in O.SLOTS},generated83_RAW_sha256=generated,
        provenance=dict(private_source_export_receipt_sha256=O.sha(raw),source_study_sha256=O.sha(sraw),
            complete_CPU_media_sha256=O.sha(praw),
            meaning='Historical identity only; no artifact paths are read by routine validation/export'),
        boundaries=['Old86 Actions and assets protected; six active appended Actions.',
            'Successful tackle acting, both DSP packets, runtime, physics and four uniforms unchanged.',
            'CPU source/decoded media accepted for native checks; native movement/gameplay acceptance remains external.'])
    out.mkdir(parents=True);package=out/'Blitz';package.mkdir()
    for n in before:
        dest=package/n;dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write((source/n).read_bytes())
    with (package/O.PROFILE).open('xb') as f:f.write(O.canonical(profile)+b'\n')
    result=O.guard(package);O.need(O.inventory(source)==before,'Historical source changed during preparation')
    receipt=dict(schema='blitz-portable92-owned-source-preparation-v1',passed=True,
        source_package=str(package),profile_sha256=result['profile_sha256'],required_files=len(result['required_inventory']),
        source_unchanged=True,scene_or_existing_payload_changed=False,
        helpers={n:O.sha((ROOT/n).read_bytes()) for n in ('scripts/blitz/owned_movement_source_v1.py',
            'scripts/blitz/prepare_owned_movement_source_v1.py')},
        fresh_export_or_native_or_install_executed=False)
    (out/'preparation.json').write_bytes(O.canonical(receipt)+b'\n');print(json.dumps(receipt))


if __name__=='__main__':main()
