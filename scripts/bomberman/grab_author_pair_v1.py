"""Read this frozen Hero pair inside Blender without image-export dependencies."""
from pathlib import Path
import hashlib
import model_files as MF
from scripts.bomberman.prepare import PACKAGE


def load_folder(folder):
    folder = Path(folder).resolve()
    if folder != PACKAGE.resolve():
        raise ValueError('Author-only loader requires the exact canonical Hero pair')
    expected = {'config.yaml': '46ba1f107fb206518732ab585c57852f00cff39c602d3ad7a40883b04671567d', 'character_reqlist.txt': '1d0d4d96a6f2279e0ffaa96ebc4792a41f64356997e174d7681affc36b4d1bef'}
    for name, wanted in expected.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != wanted:
            raise ValueError('Selected Hero relocation contract changed: ' + name)
    # Actual config: main internal0420/external0000; character internal0008,
    # external3FFFC and empty request list. No external character append exists.
    return MF.load(folder / 'main.bin', folder / 'character.bin',
                   main_int_head=0x420, main_ext_head=0, char_int_head=8,
                   char_ext={})
