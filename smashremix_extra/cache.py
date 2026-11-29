"""Content-addressed cache for expensive, deterministic build conversions.

``CharacterAppender`` rebuilds every generated file from scratch on each run
(``build/`` is deleted in its constructor), so files whose inputs never
changed - virtually all extra characters/stages during a single-character
iteration - were still VPK0-compressed and VADPCM-encoded again.

This module keeps those outputs in a per-user cache keyed by a hash of the
input bytes plus a fingerprint of the converter's source. Because the
conversions are deterministic, a hit produces byte-for-byte the same output
as re-running them.

Environment variables:
    SMASHREMIX_NO_CACHE=1     bypass the cache entirely
    SMASHREMIX_CACHE_DIR=...  store the cache somewhere else
"""

import hashlib
import os
import sys
import tempfile
from typing import Optional, Union

_FORMAT = b"smashremix-extra-cache-1"

_Part = Union[bytes, bytearray, memoryview, str, int, None]


def enabled() -> bool:
    value = os.environ.get("SMASHREMIX_NO_CACHE", "")
    return value.strip().lower() not in ("1", "true", "yes", "on")


def root() -> str:
    override = os.environ.get("SMASHREMIX_CACHE_DIR")
    if override:
        return override
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library", "Caches")
    else:
        base = os.environ.get("XDG_CACHE_HOME") or os.path.join(
            os.path.expanduser("~"), ".cache")
    return os.path.join(base, "smashremix-extra")


def digest(*parts: _Part) -> str:
    """Hash cache key parts unambiguously (length-prefixed for each part)."""
    h = hashlib.sha256()
    h.update(_FORMAT)
    for part in parts:
        if part is None:
            data = b""
        elif isinstance(part, str):
            data = part.encode("utf-8")
        elif isinstance(part, int):
            data = str(part).encode("ascii")
        else:
            data = bytes(part)
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()


def fingerprint(*paths: str) -> str:
    """Fingerprint source files, so cached outputs are invalidated when the
    converter that produced them changes."""
    h = hashlib.sha256()
    for path in paths:
        try:
            with open(path, "rb") as f:
                h.update(f.read())
        except OSError:
            # Conservatively produce a fingerprint that will never match a
            # cache entry rather than silently reusing stale results.
            return "missing-" + str(path)
    return h.hexdigest()


def get(namespace: str, key: str) -> Optional[bytes]:
    path = _path(namespace, key)
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        return None


def put(namespace: str, key: str, data: bytes) -> None:
    path = _path(namespace, key)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
    except OSError:
        # The cache is an optimization; never fail a build because of it.
        pass


def _path(namespace: str, key: str) -> str:
    return os.path.join(root(), namespace, key[:2], key[2:])
