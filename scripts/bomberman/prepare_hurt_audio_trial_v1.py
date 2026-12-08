"""Apply the exact uninstalled hurt role to two fresh matched V12 exports."""
import argparse,json,os,shutil,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import hurt_audio_contract_v1 as C


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('prefix-repeat','audition','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh candidate trial required')
    receipt=json.loads(a.prefix_repeat.read_bytes())
    if not receipt['passed']or receipt['independent_current_source_exports']!=2 or not receipt['all_managed_and_manifest_RAW_exact']or receipt['installed']:raise ValueError('Actual two fresh qualified V12 predecessors required')
    stages=[Path(x)for x in receipt['stages']]
    if len(stages)!=2 or stages[0].resolve()==stages[1].resolve():raise ValueError('Two actual independent export folders required')
    canon=ROOT/'extra_characters/Bomberman';before=C.inventory(canon)
    if before!=receipt['source272_RAW']:raise ValueError('Canonical predecessor changed since fresh export')
    raw=a.audition.read_bytes();audition=json.loads(raw)
    if C.sha(raw)!=C.AUDITION_SHA:raise ValueError('Actual qualified hurt0 dry audition required')
    for n,d in audition['prerequisites'].items():
        if C.sha(Path(d['path']).read_bytes())!=C.PREREQUISITES[n]:raise ValueError('Actual source prerequisite changed: '+n)
    packed=bytearray((a.audition.parent/'hero-hurt-transition-0-audition-only.aifc').read_bytes());struct.pack_into('>I',packed,4,7406);asset=bytes(packed)
    C.validate_legacy_asset(asset,audition)
    _,baseline=C.validate_prefix(canon)
    export_maps=[C.validate_export(stage,canon)[1]for stage in stages]
    if export_maps[0]!=export_maps[1]:raise ValueError('Two fresh producer exports/reports differ')
    a.output.mkdir(parents=True);outputs=[];proofs=[]
    for i,stage in enumerate(stages,1):
        dest=a.output/('candidate-'+str(i))/'Bomberman';shutil.copytree(canon,dest)
        manifest=json.loads((stage/'source-manifest.json').read_bytes())
        for name in[*manifest['files'],'source-manifest.json']:shutil.copyfile(stage/name,dest/name)
        profile=dict(schema=C.SCHEMA,role='damaged_fgm',proposed_source_FGM='7FF1',audible_review_accepted=False,installed=False,
          prefix272_RAW=baseline,prefix_manifest_RAW=(canon/'source-manifest.json').read_bytes().decode('utf-8'),prefix_config_RAW_hex=(canon/'config.yaml').read_bytes().hex(),
          audition_RAW=raw.decode('utf-8'),audition=audition,source_frames_reencoded=False,gain_trim_resample=False,
          source_fidelity_qualified=True,native_Smash_routing_qualified=False)
        profile_raw=C.encode(profile);config=C.configuration((stage/'config.yaml').read_bytes())
        for name,data in[(C.ORIGINAL,asset),(C.MAPPED,asset),(C.PROFILE,profile_raw),('config.yaml',config),('source-manifest.json',C.expected_manifest(profile,profile_raw,config,asset))]:
            q=dest/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data)
        proofs.append(C.validate_candidate(dest));outputs.append(dest)
    if C.inventory(outputs[0])!=C.inventory(outputs[1]):raise ValueError('Two fresh matched candidate overlays do not reproduce RAW exactly')
    if C.inventory(canon)!=before or any(C.inventory(s)!=v for s,v in zip(stages,export_maps)):raise ValueError('Preparation changed canonical or actual predecessor exports')
    report=dict(passed=True,schema='bomberman-Hero-hurt-only-two-matched-exports-v1',prefix_repeat_sha256=C.sha(a.prefix_repeat.read_bytes()),
      actual_independent_source_exports=2,export_managed_inputs=229,export_physical_inputs=len(export_maps[0]),support_source_preserved_from_actual272=True,candidates=[str(s.resolve())for s in outputs],candidate275_RAW=C.inventory(outputs[0]),
      candidate_manifest_sha256=C.sha((outputs[0]/'source-manifest.json').read_bytes()),checks=proofs,source_fidelity=True,
      compiled_allocation=False,native_hurt_request=False,audible_reviewed=False,installed=False,canonical_unchanged=True)
    (a.output/'repeat.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items()if k not in('candidate275_RAW','checks')}),flush=True)


if __name__=='__main__':main()
