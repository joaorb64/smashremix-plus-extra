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


# ---------------------------------------------------------------------------
# Helpers for caching whole conversion steps
# ---------------------------------------------------------------------------

def source_fingerprint(*modules_or_paths) -> str:
    """fingerprint() of modules (their __file__) or paths."""
    paths = []
    for m in modules_or_paths:
        paths.append(m if isinstance(m, str) else m.__file__)
    return fingerprint(*paths)


def file_digest(path: str) -> str:
    """Content hash of a file (or "missing" so a missing file keys differently)."""
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return "missing"


def memo_bytes(namespace: str, key_parts, produce):
    """produce() -> bytes, cached under the hash of key_parts."""
    if not enabled():
        return produce()
    key = digest(*key_parts)
    hit = get(namespace, key)
    if hit is not None:
        return hit
    value = produce()
    put(namespace, key, bytes(value))
    return value


def memo_json(namespace: str, key_parts, produce):
    """produce() -> JSON-able value (ints, strings, lists, dicts with string keys), cached.
    A value that would not survive a JSON round trip unchanged is not cached."""
    import json
    if not enabled():
        return produce()
    key = digest(*key_parts)
    hit = get(namespace, key)
    if hit is not None:
        try:
            return json.loads(hit.decode("utf-8"))
        except ValueError:
            pass
    value = produce()
    try:
        text = json.dumps(value)
        if json.loads(text) == value:
            put(namespace, key, text.encode("utf-8"))
    except (TypeError, ValueError):
        pass
    return value


def pack_files(files: dict, extra: Optional[dict] = None) -> bytes:
    """{name: bytes} (+ a JSON-able dict) -> one blob."""
    import json
    names = list(files)
    header = json.dumps({"names": names, "sizes": [len(files[n]) for n in names],
                         "extra": extra}).encode("utf-8")
    return len(header).to_bytes(8, "big") + header + b"".join(bytes(files[n]) for n in names)


def unpack_files(blob: bytes):
    """Inverse of pack_files -> ({name: bytes}, extra)."""
    import json
    n = int.from_bytes(blob[:8], "big")
    header = json.loads(blob[8:8 + n].decode("utf-8"))
    pos, files = 8 + n, {}
    for name, size in zip(header["names"], header["sizes"]):
        files[name] = blob[pos:pos + size]
        pos += size
    return files, header["extra"]


class _LogRecorder:
    """Records the log records and the stdout / stderr text of a build step so a cache hit
    can replay them (the per-item build logs and their warning counts stay the same)."""

    def __init__(self):
        self.events = []        # ["log", logger name, level, message] | ["out"/"err", text]

    def __enter__(self):
        import logging
        rec = self

        class H(logging.Handler):
            def emit(self, record):
                try:
                    rec.events.append(["log", record.name, record.levelno, record.getMessage(),
                                       record.pathname, record.lineno, record.funcName])
                except Exception:
                    pass
        self._handler = H(level=logging.DEBUG)
        logging.getLogger().addHandler(self._handler)
        self._out, self._err = sys.stdout, sys.stderr

        class T:
            def __init__(s, real, kind):
                s.real, s.kind = real, kind

            def write(s, text):
                rec.events.append([s.kind, text])
                return s.real.write(text)

            def __getattr__(s, name):
                return getattr(s.real, name)
        sys.stdout, sys.stderr = T(self._out, "out"), T(self._err, "err")
        return self

    def __exit__(self, *exc):
        import logging
        sys.stdout, sys.stderr = self._out, self._err
        logging.getLogger().removeHandler(self._handler)
        return False


def replay(events) -> None:
    import logging
    for ev in events:
        if ev[0] == "log":
            log = logging.getLogger(ev[1])
            if log.isEnabledFor(ev[2]):
                log.handle(logging.makeLogRecord({
                    "name": ev[1], "levelno": ev[2], "levelname": logging.getLevelName(ev[2]),
                    "msg": ev[3], "args": (), "pathname": ev[4], "filename": os.path.basename(ev[4]),
                    "lineno": ev[5], "funcName": ev[6]}))
        elif ev[0] == "out":
            sys.stdout.write(ev[1])
        else:
            sys.stderr.write(ev[1])


def cached_step(namespace: str, key_parts, outputs, produce, extra=None):
    """Run a deterministic step that writes files, or restore them from the cache.

    outputs: paths the step writes. produce() runs on a miss and must write them all; the
    files are then stored together with the step's log output. On a hit the files are written
    and the logging / stdout / stderr the step produced originally are replayed, so build logs
    and warning counts match a real run. A step that raises is never cached.
    produce()'s return value is cached too if JSON-able (returned on a hit as well).
    """
    import json
    if not enabled():
        return produce()
    key = digest(*key_parts)
    blob = get(namespace, key)
    if blob is not None:
        try:
            files, meta = unpack_files(blob)
            for path, data in files.items():
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, "wb") as f:
                    f.write(data)
            replay(meta["events"])
            return meta["result"]
        except (ValueError, KeyError, OSError):
            pass
    with _LogRecorder() as rec:
        result = produce()
    try:
        files = {}
        for path in outputs:
            with open(path, "rb") as f:
                files[path] = f.read()
        json.dumps(result)
        put(namespace, key, pack_files(files, {"events": rec.events, "result": result}))
    except (OSError, TypeError, ValueError):
        pass
    return result


def tree_digest(root: str, subdirs=("",), suffixes=None, recursive=True) -> str:
    """Hash of the files under root/<subdir> (path relative to root + content), optionally only
    those with one of the given suffixes. For keys that depend on a whole folder."""
    h = hashlib.sha256()
    for sub in subdirs:
        base = os.path.join(root, sub)
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for name in sorted(filenames):
                if suffixes and not name.lower().endswith(tuple(suffixes)):
                    continue
                path = os.path.join(dirpath, name)
                h.update(os.path.relpath(path, root).replace("\\", "/").encode("utf-8"))
                h.update(b"\0")
                try:
                    with open(path, "rb") as f:
                        h.update(hashlib.sha256(f.read()).digest())
                except OSError:
                    h.update(b"unreadable")
            if not recursive:
                break
    return h.hexdigest()


_FILE_DIGESTS = {}


def file_digest_once(path: str) -> str:
    """file_digest(), computed once per process and file (for big inputs such as the ROM)."""
    if path not in _FILE_DIGESTS:
        _FILE_DIGESTS[path] = file_digest(path)
    return _FILE_DIGESTS[path]


def cached_outputs(namespace: str, outputs, inputs=(), deps=()):
    """Decorator for a function that writes files (and may return a JSON-able value).

    outputs: names of the parameters holding the paths written. inputs: names of parameters
    holding paths that are read (a file, or a folder: all of it is hashed). deps: source files
    the function uses besides the one it is defined in. All other arguments go into the key as
    they are. A hit restores the files and replays what the function logged / printed; a tuple
    result comes back as a tuple."""
    import functools
    import inspect

    def decorate(fn):
        sig = inspect.signature(fn)
        fp = fingerprint(inspect.getsourcefile(fn), *deps)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if not enabled():
                return fn(*args, **kwargs)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            parts = [namespace, fp, fn.__qualname__]
            paths = []
            for name, value in bound.arguments.items():
                if name in outputs:
                    paths.append(value)
                    continue
                if name in inputs and isinstance(value, (str, os.PathLike)):
                    value = os.fspath(value)
                    if os.path.isdir(value):
                        parts.append(name + ":" + tree_digest(value))
                    else:
                        parts.append(name + ":" + file_digest(value))
                else:
                    parts.append(name + "=" + repr(value))
            # the output paths are in the key too: the replayed log names them
            parts.extend(str(p).replace("\\", "/") for p in paths)
            result = cached_step(namespace, parts, paths, lambda: _jsonable(fn(*args, **kwargs)))
            if isinstance(result, list):
                return tuple(result)
            return result
        return wrapper
    return decorate


def _jsonable(value):
    """Tuples become lists in JSON: return them as lists here too (cached_outputs turns the
    result back into a tuple), so a hit and a miss return the same thing. numpy scalars
    become plain numbers."""
    if isinstance(value, (tuple, list)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            return value.item()
        except (ValueError, TypeError):
            return value
    return value
