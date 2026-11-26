"""Portable scene selection, independent of Blender and ignored evidence."""
from pathlib import Path


def select_source(study,metadata,candidate,*,explicit=None,cwd=None):
    work=Path.cwd() if cwd is None else Path(cwd)
    def from_work(value):
        path=Path(value)
        return (path if path.is_absolute() else work/path).resolve()
    study=from_work(study);metadata=from_work(metadata)
    if explicit is not None:
        source=from_work(explicit)
    elif (study/'scorpion.blend').is_file():
        source=study/'scorpion.blend'
    else:
        path=Path(candidate)
        source=(path if path.is_absolute() else metadata.parent/path).resolve()
    if not source.is_file():raise FileNotFoundError('Selected saved Scorpion scene is absent: '+str(source))
    return source
