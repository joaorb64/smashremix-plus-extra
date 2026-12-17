"""Sound effects added by several characters / stages / imports share one
FGM sound when they are identical (same sample file and settings)."""
import hashlib
import os

_SOUNDS = {}          # key -> FGM id of the first sound added with it


def lookup(aifc_path, *settings):
    """(key, fgm_id or None): the id of an identical sound added earlier."""
    if os.environ.get("SMASHREMIX_NO_DEDUPE"):
        return None, None
    h = hashlib.sha1(open(aifc_path, "rb").read())
    h.update(repr(settings).encode())
    key = h.hexdigest()
    return key, _SOUNDS.get(key)


def remember(key, fgm_id):
    if key is not None:
        _SOUNDS.setdefault(key, fgm_id)
