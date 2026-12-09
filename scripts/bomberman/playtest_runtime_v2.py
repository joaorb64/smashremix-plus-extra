"""Preserve V1 feedback behavior; correct enlarged-bomb release clearance."""
from pathlib import Path
import hashlib
from scripts.bomberman import playtest_runtime_v1 as V1
PARENT_SHA256='5458bd7878640433fdb210d9b93474facbe88757c621de12bad78bf6d648663f'
bomb=V1.bomb
sizzle=V1.sizzle

def runtime(text):
    assert hashlib.sha256(Path(V1.__file__).read_bytes()).hexdigest()==PARENT_SHA256
    result=V1.runtime(text)
    return V1.once(result,'lui t1, 0x4220 //40 high, close to floor',
        'lui t1, 0x428C //70 high: native bottom bound -53 starts above the floor')
