"""Per-item build logs: build/<kind>/<Name>/build.log and bass.log, and a <song>.log next to
every converted MIDI (build/extra_music/<game>/<song>.log, the stage / character folders').
Each full log has a <stem>.warnings.log with only its WARNING / ERROR lines; that file exists
only when there is something to look at.

capture(kind, name) mirrors everything the appender prints / logs while it processes one
character, stage, item or import into build/<kind>/<name>/build.log (stdout, stderr, logging
and any traceback), and counts warnings and errors. split_bass() later copies the warning and
error lines of the assembler's output.log that mention an item into its bass.log. Both feed a
summary listing the items that need a look.
"""
import contextlib
import logging
import os
import re
import sys
import traceback

KINDS = ("extra_characters", "extra_stages", "extra_items", "extra_imports")
_WARN = re.compile(r"warning", re.I)
_ERR = re.compile(r"error|exception|traceback|failed", re.I)    # assembler output only

results = {}        # log path -> {"warnings": n, "errors": n}


_LEVEL = re.compile(r"^\s*(WARNING|ERROR|CRITICAL)\b")


class _Sinks:
    """The full log, plus a <stem>.warnings.log that is only created once something at
    WARNING level or above is written (so its existence means there is something to do)."""

    def __init__(self, path):
        self.path = path
        self.warn_path = os.path.splitext(path)[0] + ".warnings.log"
        if os.path.exists(self.warn_path):
            os.remove(self.warn_path)
        self.full = open(path, "w", encoding="utf-8", errors="replace")
        self.warn = None
        self.warnings = self.errors = 0

    def write(self, text, level=None):
        self.full.write(text)
        if level is None:
            m = _LEVEL.match(text)
            level = m.group(1) if m else None
        if level in ("WARNING", "ERROR", "CRITICAL"):
            self.warn_only(text, level)

    def warn_only(self, text, level):
        if self.warn is None:
            self.warn = open(self.warn_path, "w", encoding="utf-8", errors="replace")
        self.warn.write(text)
        if level == "WARNING":
            self.warnings += 1
        else:
            self.errors += 1

    def close(self):
        self.full.close()
        if self.warn:
            self.warn.close()


class _Tee:
    """sys.stdout / sys.stderr replacement: passes everything on, and records each line
    (a line starting with WARNING / ERROR also goes to the warnings log)."""

    def __init__(self, stream, sinks):
        self._stream, self._sinks, self._buf = stream, sinks, ""

    def write(self, text):
        self._stream.write(text)
        self._buf += text
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self._sinks.write(line + "\n")
        return len(text)

    def flush(self):
        self._stream.flush()

    def finish(self):
        if self._buf:
            self._sinks.write(self._buf + "\n")
            self._buf = ""

    def __getattr__(self, name):
        return getattr(self._stream, name)


class _Handler(logging.Handler):
    def __init__(self, sinks):
        super().__init__(logging.INFO)
        self._sinks = sinks
        self.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))

    def emit(self, record):
        self._sinks.write(self.format(record) + "\n", record.levelname)


@contextlib.contextmanager
def log_to(path, kind=None, name=None):
    """Mirror stdout, stderr, logging and any exception raised inside the block into PATH,
    and WARNING+ lines into <PATH minus .log>.warnings.log (see _Sinks); both are counted
    for the summary."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    sinks = _Sinks(path)
    out, err = sys.stdout, sys.stderr
    handler = _Handler(sinks)
    logging.getLogger().addHandler(handler)
    tees = sys.stdout, sys.stderr = _Tee(out, sinks), _Tee(err, sinks)
    try:
        yield path
    except BaseException as e:      # SystemExit from "ERROR: ..." exits too
        if not isinstance(e, SystemExit) or e.code not in (0, None):
            sinks.write("ERROR: " + "".join(traceback.format_exception(e)), "ERROR")
        raise
    finally:
        for t in tees:
            t.finish()
        sys.stdout, sys.stderr = out, err
        logging.getLogger().removeHandler(handler)
        sinks.close()
        if sinks.warn:
            results[sinks.warn_path] = {"warnings": sinks.warnings, "errors": sinks.errors}


def capture(kind, name):
    """build/<kind>/<name>/build.log (+ build.warnings.log) for one character / stage /
    item / import."""
    return log_to(os.path.join("build", kind, name, "build.log"))


def _tokens(name):
    """Spellings of an item's name the assembler output may use: Terry, TERRY,
    LittleMac, LITTLE_MAC, ..."""
    snake = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    return {name.lower(), snake.lower(), name.replace(" ", "_").lower()}


def split_bass(log="output.log"):
    """Copy the warning / error lines of the assembler output that mention an item into
    build/<kind>/<name>/bass.log (matching its name as a word, or its build/ path)."""
    try:
        lines = open(log, errors="replace").read().splitlines()
    except OSError:
        return
    hits = [l for l in lines if _WARN.search(l) or _ERR.search(l)]
    for kind in KINDS:
        root = os.path.join("build", kind)
        if not os.path.isdir(root):
            continue
        for name in sorted(os.listdir(root)):
            folder = os.path.join(root, name)
            if not os.path.isdir(folder):
                continue
            path = os.path.join(folder, "bass.log")
            if os.path.exists(path):
                os.remove(path)
            pats = [re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", re.I)
                    for t in _tokens(name)]
            mine = [l for l in hits if f"/{kind}/{name}/" in l.replace("\\", "/")
                    or any(p.search(l) for p in pats)]
            if not mine:
                continue
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(mine) + "\n")
            results[path] = {"warnings": sum(1 for l in mine if not _ERR.search(l)),
                             "errors": sum(1 for l in mine if _ERR.search(l))}


def summary():
    rows = [(p, r) for p, r in sorted(results.items()) if r["warnings"] or r["errors"]]
    if not rows:
        return "Build logs: no warnings or errors in the per-item logs."
    out = ["Build logs with warnings/errors:"]
    for path, r in rows:
        out.append(f"  {path}: {r['warnings']} warning(s), {r['errors']} error(s)")
    return "\n".join(out)
