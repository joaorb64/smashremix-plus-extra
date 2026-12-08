"""Fresh actual281 consumer control followed by one native destructor prefix.

No scheduler suffix follows target destruction; no roster repair is performed.
"""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import probe_native_captured_tuck_control_v2 as BASE
from scripts.bomberman import native_captured_tuck_teardown_v1 as TEARDOWN

BASE_SHA='c5f0789703c3e0b4cb1ca53770f265c14c884013cbe4e2ff6f486df3dad8416f'


def main():
    if hashlib.sha256(Path(BASE.__file__).read_bytes()).hexdigest()!=BASE_SHA:
        raise ValueError('Frozen actual281 consumer helper changed')
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True)
    a,_=p.parse_known_args()
    module,_metadata=BASE.prepare()
    module.__file__=__file__
    def qualified_prefix_then_teardown(q,subject,actor):
        prefix=BASE.validate_consumer(q,subject,actor)
        result=TEARDOWN.run_teardown(q,subject,prefix,a.output/'native-teardown')
        return dict(prefix,native_destructor_prefix=result,
                    scheduler_8GC_retirement_qualified=False)
    module.__dict__['_TUCK_VALIDATE']=qualified_prefix_then_teardown
    module.main()


if __name__=='__main__':main()
