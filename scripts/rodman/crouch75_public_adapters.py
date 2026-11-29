"""Canonical embedded-proof controls for existing named Rodman data cases.

Source selection uses only the package. Production/captured authority is the
separate five-receipt guard; no ignored source/model fallback is supplied.
"""
import copy
from pathlib import Path
import shutil
import tempfile
from scripts.rodman import crouch75_contract as C


def guard(package):
    proof,_=C.S.guard(package)
    return proof,C.S.manifest(package,proof)


def select_source(package,study=None):
    if study is not None:raise ValueError('Installed Rodman75 rejects external source/study override before export')
    proof,_=guard(package);return Path(package)/'rodman.blend',proof


def verify_complete75(case,package,proof):
    package=Path(package);actual=C.inventory(package);C.S.validate_base(proof)
    case.assertEqual(len(actual),75);case.assertEqual(len(proof['predecessor63_RAW']),63)
    case.assertEqual(set(actual),set(proof['predecessor63_RAW'])|C.S.ADDITIONS)
    case.assertEqual((len(C.S.OVERLAYS),len(C.S.ADDITIONS)),(4,12))
    for name,value in proof['predecessor63_RAW'].items():
        if name not in C.S.OVERLAYS:case.assertEqual(actual[name],value,name)
    case.assertEqual((len(proof['all29_Actions']),len(proof['animations'])),(29,20))
    for slot,row in proof['animations'].items():case.assertEqual(actual['animations/'+slot+'.bin'],row['sha256'])
    for control in('tilt_clip','crouch_clip','new_event','review_RAW','source_export_RAW','native_proof_RAW','base63_RAW'):
        with case.subTest(crouch75_negative=control),tempfile.TemporaryDirectory(prefix='rodman75-control-')as folder:
            target=Path(folder)/'package';shutil.copytree(package,target)
            if control in('tilt_clip','crouch_clip'):
                name='animations/'+('UP_TILT'if control=='tilt_clip'else'DOWN_TILT')+'.bin'
                path=target/name;value=bytearray(path.read_bytes());value[-1]^=1;path.write_bytes(value)
            elif control=='new_event':
                path=target/'crouch_data.asm';path.write_bytes(path.read_bytes().replace(b'Moveset.WAIT(2)',b'Moveset.WAIT(1)',1))
            else:
                changed=copy.deepcopy(proof)
                if control=='base63_RAW':changed['predecessor63_RAW']['profile.json']='0'*64
                else:changed[{'review_RAW':'accepted_review_RAW'}.get(control,control)]+='\n'
                (target/'crouch-source.json').write_bytes(C.encode(changed))
            current=C.read(target/'source-manifest.json')
            for name in('crouch-source.json','crouch_data.asm','animations/UP_TILT.bin','animations/DOWN_TILT.bin'):
                current['generated_files'][name]=C.S.T.artifact_digest(name,(target/name).read_bytes())
            (target/'source-manifest.json').write_bytes(C.encode(current))
            with case.assertRaises((ValueError,FileNotFoundError)):guard(target)
    case.assertEqual(C.inventory(package),actual)
