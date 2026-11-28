"""Guarded current69 adapters for the existing named Rodman test cases."""
import copy
from pathlib import Path
import shutil
import tempfile
from scripts.rodman import tilt_contract as C


def guard(package):
    proof,_=C.guard(package)
    return proof,C.manifest(package,proof)


def select_source(package,study=None):
    if study is not None:raise ValueError('Installed Rodman tilt layer rejects external source/study override before export')
    proof,_=guard(package)
    return Path(package)/'rodman.blend',proof


def verify_complete69(case,package,proof):
    package=Path(package);actual=C.inventory(package);C.validate_base(proof)
    case.assertEqual(len(actual),69);case.assertEqual(len(proof['predecessor63_RAW']),63)
    case.assertEqual(set(actual),set(proof['predecessor63_RAW'])|C.ADDITIONS)
    case.assertEqual((len(C.OVERLAYS),len(C.ADDITIONS)),(4,6))
    for name,h in proof['predecessor63_RAW'].items():
        if name not in C.OVERLAYS:case.assertEqual(actual[name],h,name)
    case.assertEqual((len(proof['all25_Actions']),len(proof['animations'])),(25,16))
    for slot,row in proof['animations'].items():case.assertEqual(actual['animations/'+slot+'.bin'],row['sha256'])
    # Keep the original15 data IDs; make the existing complete-set intent also
    # reject the new source/native provenance and hand-event corruptions.
    for control in('new_clip','new_event','review_RAW','source_export_RAW','native_proof_RAW','base63_RAW'):
        with case.subTest(tilt69_negative=control),tempfile.TemporaryDirectory(prefix='rodman69-control-')as folder:
            target=Path(folder)/'package';shutil.copytree(package,target)
            if control=='new_clip':
                path=target/'animations/UP_TILT.bin';raw=bytearray(path.read_bytes());raw[-1]^=1;path.write_bytes(raw)
            elif control=='new_event':
                path=target/'tilt_data.asm';path.write_bytes(path.read_bytes().replace(b'Moveset.WAIT(10)',b'Moveset.WAIT(9)',1))
            else:
                changed=copy.deepcopy(proof)
                if control=='base63_RAW':changed['predecessor63_RAW']['profile.json']='0'*64
                else:changed[{'review_RAW':'accepted_review_RAW'}.get(control,control)]+='\n'
                (target/'tilt-source.json').write_bytes(C.encode(changed))
            current=C.read(target/'source-manifest.json')
            for name in('tilt-source.json','tilt_data.asm','animations/UP_TILT.bin'):
                current['generated_files'][name]=C.artifact_digest(name,(target/name).read_bytes())
            (target/'source-manifest.json').write_bytes(C.encode(current))
            with case.assertRaises((ValueError,FileNotFoundError)):C.guard(target)
