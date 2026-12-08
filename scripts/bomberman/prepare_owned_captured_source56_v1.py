"""Prepare a fresh closed owned280-core view; never installs or exports."""
import argparse
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--private-source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(); source=OWN.chain(a.private_source); out=OWN.chain(a.output,True)
    OWN.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman')
        and not out.is_relative_to(source) and not source.is_relative_to(out),'Fresh disjoint own output required')
    before=OWN.SAFE.snapshot(source,281); helper=Path(__file__).read_bytes()
    files=OWN.from_private(source); out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-closed-owned280-source-preparation-v1',passed=False,installed=False,
        private_source_RAW={n:OWN.sha(b)for n,b in before.items()},phase='materialize-owned-source')
    try:
        stage=OWN.materialize(files,out/'Bomberman'); checked=OWN.guard(stage)
        report.update(passed=True,phase='complete',stage=str(stage),required_core_files=280,
            physical_files=checked['physical_files'],actual280_RAW={n:OWN.sha(b)for n,b in checked['core_files'].items()},
            public_export_and_compiled_parity_qualified=False,historical_profile_flags_inert=True)
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        report['protection']=dict(private_source_RAW_exact=OWN.SAFE.snapshot(source,281)==before,
            helper_RAW_exact=Path(__file__).read_bytes()==helper)
        report['passed']=report['passed']and all(report['protection'].values())
        with(out/'prepare.json').open('xb')as stream:stream.write(OWN.encode(report))
        OWN.need(all(report['protection'].values()),'Owned preparation input/helper protection failed')
    print(OWN.encode(report).decode())


if __name__=='__main__':main()
