"""Use the unchanged emit_native_tile_packets algorithm with explicit new neighbor-source guard provenance."""
from pathlib import Path
import hashlib
import json
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
NEW_RGB_HELPER="507678946028f113041c2db75c3c67c9c076a90fffd7287c6bcac00bcb1f4483"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def finish(path,base_sha):
    value=json.loads(path.read_bytes());value.update(adapter_helper_sha256=sha(__file__),base_executed_helper_sha256=base_sha,actual_neighbor_source_RGB_helper_sha256=NEW_RGB_HELPER,unchanged_base_algorithm_with_explicit_new_RGB_provenance=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')
from scripts.gyarados import emit_native_tile_packets as BASE

if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:]if"--"in sys.argv else sys.argv[1:];out=Path(args[args.index("--output")+1]).resolve()
    try:
        if sha(BASE.__file__)!="bc1c3436ecf2b118ba31f139f7e46832fa3034b5b07bfcfd399f5b1adb7a27b0"or sha(ROOT/"scripts/gyarados/prepare_RGB_guard_tiles_v2.py")!=NEW_RGB_HELPER:raise ValueError("Exact unchanged base algorithm/new guard helper required")
        BASE.RGB_HELPER=NEW_RGB_HELPER;BASE.main();finish(out/"emitted-tile-packets.json","bc1c3436ecf2b118ba31f139f7e46832fa3034b5b07bfcfd399f5b1adb7a27b0")
    except BaseException:
        if out.exists():(out/"exception-neighbor-source-adapter.txt").write_text(traceback.format_exc(),encoding="utf-8",newline="\n")
        raise
