import os
from concurrent.futures import ProcessPoolExecutor
from typing import Callable, Optional

from SSB import N64, NALE, NALEnum, ReplaceData, SSBtbl, FinishROM, fetch, process
from smashremix_extra import cache
from . import vpk0 as _vpk0
from . import vpk0_opt as _vpk0_opt
from . import lz4 as _lz4
from . import aplib_codec as _apl
from . import shrinkler_codec as _shr
from .vpk0 import compress as _vpk0_one_sample
from .file_appender import pad_rom_file

# Cached VPK0 output is only reusable while the encoders are unchanged.
_VPK0_FINGERPRINT = cache.fingerprint(_vpk0.__file__, _vpk0_opt.__file__)


def vpk0_compress(raw: bytes) -> bytes:
    """Smallest of the optimal two-sample parse (what vanilla files use) and
    the quick one-sample encoder; both are decoded by the game."""
    best = _vpk0_one_sample(raw)
    if raw:
        two = _vpk0_opt.compress(raw, 2)
        if len(two) < len(best):
            best = two
    return best
_MAX_COMPRESS_WORKERS = 32
_APL_FINGERPRINT = cache.fingerprint(_apl.__file__) + "b"
_LZ4_FINGERPRINT = cache.fingerprint(_lz4.__file__)
_SHR_FINGERPRINT = cache.fingerprint(_shr.__file__, _shr._EXE)


def _shr_worker(payload):
    """(key, Shrinkler file of raw if smaller and decodable in place, else b"")"""
    key, raw = payload
    blob = _shr.compress(raw)
    return key, (blob if len(blob) < len(raw) and _shr.in_place_ok(blob, raw) else b"")


def _apl_pack(pair):
    return len(pair[0]).to_bytes(4, "big") + pair[0] + pair[1]


def _apl_unpack(data):
    n = int.from_bytes(data[:4], "big")
    return data[4:4 + n], data[4 + n:]


def _apl_worker(payload):
    """(forward blob, backward blob or b"" when the forward one already fits in place)"""
    key, raw = payload
    fwd = _apl.compress(raw)
    bwd = b"" if (fwd and _apl.in_place_ok(fwd)) else _apl.compress(raw, True)
    return key, (fwd, bwd)


def _lz4_worker(payload):
    """(key, LZ4 of raw if smaller and decodable in place, else b"")"""
    key, raw = payload
    packed = _lz4.compress(raw)
    if not (len(packed) < len(raw) and _lz4.in_place_ok(packed)):
        packed = b""
    return key, packed


def _vpk0_dec_pair(payload):
    from SSB import VPK
    key, data = payload
    return key, bytes(VPK.dec_file(data))


def _pool_map(func, items, chunksize=1):
    """Run func over items in a process pool (largest payloads first, for load balance);
    returns {key: result} for (key, payload) items whose func returns (key, result). Falls
    back to running serially when the pool cannot be used."""
    items = sorted(items, key=lambda it: -len(it[1]))
    out = {}
    if len(items) > 1 and _compress_jobs(len(items)) > 1:
        try:
            with ProcessPoolExecutor(max_workers=_compress_jobs(len(items))) as pool:
                for key, res in pool.map(func, items, chunksize=chunksize):
                    out[key] = res
            return out
        except Exception:
            pass
    for it in items:
        if it[0] not in out:
            key, res = func(it)
            out[key] = res
    return out


def _compress_worker(payload):
    key, raw = payload
    return key, vpk0_compress(raw)


def _compress_jobs(count: int) -> int:
    """Number of worker processes to use for a batch of `count` files."""
    override = os.environ.get("SMASHREMIX_JOBS")
    if override:
        try:
            return max(1, min(count, int(override)))
        except ValueError:
            pass
    return max(1, min(count, os.cpu_count() or 1, _MAX_COMPRESS_WORKERS))


# ---------------------------------------------------------------------------
# Modified files - previously the MODIFY rows in incremental_extra.csv.
# (file_id, local_path, tbl_offset, res_offset, compression_level)
# ---------------------------------------------------------------------------
MODIFIED_FILES = [
    (0x000B, "scripts/000B.bin",  0x01EF8, 0x3FFFC, 2),  # 1P icons
    (0x000C, "scripts/000C.bin",  0x00130, 0x3FFFC, 2),  # 1P nameplates
    (0x0011, "scripts/0011.bin",  0x00038, 0x3FFFC, 2),  # CSS nameplates
    # 2D series logos (CSS, SSS)
    (0x0014, "scripts/0014.bin",  0x00610, 0x3FFFC, 2),
    # 3D series logos (Results, Data)
    (0x0023, "scripts/0023.bin",  0x00004, 0x3FFFC, 2),
    (0x153E, "scripts/153E.bin",  0x00970, 0x3FFFC, 2),  # Stage icons 2
    (0x0A05, "scripts/0A05.bin",  0x00810, 0x3FFFC, 2),  # Character portraits
    (0x0A06, "scripts/0A06.bin",  0x00210, 0x3FFFC, 2),  # CSS images
    (0x10F5, "scripts/10F5.bin",  0x02410, 0x3FFFC, 2),  # Data screen bios
    # Data screen names, works, special attacks
    (0x10F6, "scripts/10F6.bin",  0x00A10, 0x3FFFC, 2),
]


def _parse_reqlist(path: Optional[str]) -> bytes:
    """Read a compiled reqlist text file → packed 2-byte big-endian file IDs."""
    if not path or not os.path.exists(path):
        return b""
    idx = bytearray()
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.upper().startswith("END OF"):
                continue
            hex_id = line.split()[0]
            idx.extend(int(hex_id, 16).to_bytes(2, "big"))
    return bytes(idx)


class ROMInjector:
    """
    Loads an SSB64 ROM, accepts modify/add operations, then writes the result.

    Files with compression_level > 0 are VPK0-compressed before being stored.
    The isCompressed bit in the file-table entry is set automatically by
    SSBtbl.tblentry.tobytes() when it detects a "vpk0" header.

    Usage:
        injector = ROMInjector("original.z64", "original_extra.z64")
        injector.modify(0x000C, "scripts/000C.bin", 0x00130, 0x3FFFC, compression_level=2)
        injector.add("build/char/main.bin", 0x0190, 0x06D8,
                     reqlist_path="build/char/main_reqlist.txt", compression_level=2)
        injector.save(on_progress=print)
    """

    def __init__(self, input_rom: str, output_rom: str):
        with open(input_rom, "rb") as f:
            self.n64 = N64(f.read())
        self.entries = SSBtbl.fromROM(self.n64)
        self._initial_count = len(self.entries)
        self._output_rom = output_rom
        self._modified = 0
        self._added = 0
        self._pending_compression = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def modify(
        self,
        file_id: int,
        file_path: str,
        tbl_offset: int,
        res_offset: int,
        reqlist_path: Optional[str] = None,
        compression_level: int = 0,
    ) -> None:
        """Replace an existing ROM file, optionally VPK0-compressing it first."""
        with open(file_path, "rb") as f:
            raw = f.read()
        idx = _parse_reqlist(reqlist_path)

        entry = self.entries[file_id]
        entry.data = raw
        entry.idx = idx
        entry.tbl = tbl_offset if tbl_offset != 0x3FFFC else None
        entry.res = res_offset if res_offset != 0x3FFFC else None
        if compression_level > 0:
            # Compression is deferred to save() so it can be done in parallel
            # and served from the build cache.
            self._pending_compression.append((entry, raw))
        self._modified += 1

    def add(
        self,
        file_path: str,
        tbl_offset: int,
        res_offset: int,
        reqlist_path: Optional[str] = None,
        compression_level: int = 0,
    ) -> None:
        """Append a new file to the ROM, optionally VPK0-compressing it first."""
        with open(file_path, "rb") as f:
            raw = f.read()
        idx = _parse_reqlist(reqlist_path)

        tbl = tbl_offset if tbl_offset != 0x3FFFC else None
        res = res_offset if res_offset != 0x3FFFC else None
        self.entries.append(raw, idx, tbl, res)
        if compression_level > 0:
            self._pending_compression.append((self.entries[-1], raw))
        self._added += 1

    def replace_data(self, updates) -> None:
        """New content for existing files: [(file_id, raw, tbl_offset)]. The reqlist and
        external chain stay; a file that was VPK0 is VPK0 compressed again."""
        later, self._pending_compression = self._pending_compression, []
        for file_id, raw, tbl in updates:
            entry = self.entries[file_id]
            was_vpk0 = bytes(entry.data[:4]) == b"vpk0"
            entry.data = raw
            entry.tbl = tbl
            if was_vpk0:
                self._pending_compression.append((entry, raw))
            self._modified += 1
        self._compress_pending()
        self._pending_compression = later

    def lz4_raw(self, min_bytes: int, default_codec: str = "lz4") -> int:
        """LZ4 / aPLib for every file still stored raw. An entry's `codec` attribute
        (none | lz4 | aplib) overrides default_codec. aPLib falls back to LZ4 when it is not
        smaller or cannot be decoded in place; files are only replaced when smaller and when
        LZ4.asm can decode them in place (see lz4.in_place_ok)."""
        todo = []
        for file_id, entry in enumerate(self.entries):
            raw = bytes(entry.data)
            codec = getattr(entry, "codec", default_codec)
            if (codec in ("none", "vpk0") or len(raw) < min_bytes
                    or raw[:4] in (b"vpk0", b"lz4 ", b"shr ") or raw[:3] == b"apl"):
                continue
            todo.append((file_id, entry, raw, codec))
        apl, keys = {}, {}
        self.aplib_files = 0
        if _apl.available():
            apl, keys = self._aplib_blobs([(file_id, raw) for file_id, _e, raw, c in todo
                                           if c in ("aplib", "shrinkler")])
        shr = self._shrinkler_blobs([raw for _f, _e, raw, c in todo if c == "shrinkler"]) \
            if _shr.available() else {}
        self.shrinkler_files = 0
        done = 0
        lz4_blobs = self._lz4_blobs([raw for _f, _e, raw, _c in todo])
        for (file_id, entry, raw, codec), packed in zip(todo, lz4_blobs):
            if codec == "shrinkler":
                blob = shr.get(raw)
                if blob:
                    packed = blob
                    self.shrinkler_files += 1
                    entry.data = packed
                    done += 1
                    continue
                codec = "aplib"         # not smaller / not in place: aPLib, else LZ4
            if codec == "aplib" and apl:
                for blob in apl.get(keys[file_id], ()):
                    if (blob and len(blob) < len(raw) and (packed is None or len(blob) < len(packed))
                            and _apl.in_place_ok(blob)):
                        packed = blob
                        self.aplib_files += 1
                        break
            if packed is not None:
                entry.data = packed
                done += 1
        return done

    @staticmethod
    def _shrinkler_blobs(raws):
        """{raw: Shrinkler file or b""}, cached on disk, the misses compressed in parallel."""
        use_cache = cache.enabled()
        out, misses = {}, {}
        for raw in dict.fromkeys(raws):
            key = cache.digest("shrinkler", _SHR_FINGERPRINT, raw) if use_cache else str(len(misses))
            hit = cache.get("shrinkler", key) if use_cache else None
            if hit is not None:
                out[raw] = hit
            else:
                misses[key] = raw
        if misses:
            for key, blob in _pool_map(_shr_worker, list(misses.items()), 1).items():
                out[misses[key]] = blob
                if use_cache:
                    cache.put("shrinkler", key, blob)
        return out

    @staticmethod
    def _lz4_blobs(raws):
        """_lz4_packed for many files: [raw] -> [packed or None], cached on disk, the misses
        compressed in parallel."""
        use_cache = cache.enabled()
        keys = [cache.digest("lz4", _LZ4_FINGERPRINT, raw) if use_cache else str(i)
                for i, raw in enumerate(raws)]
        packed, misses = {}, {}
        for key, raw in zip(keys, raws):
            hit = cache.get("lz4", key) if use_cache else None
            if hit is not None:
                packed[key] = hit
            elif key not in misses:
                misses[key] = raw
        for key, blob in _pool_map(_lz4_worker, list(misses.items()), 8).items():
            packed[key] = blob
            if use_cache:
                cache.put("lz4", key, blob)
        return [packed[key] or None for key in keys]

    @staticmethod
    def _lz4_packed(raw):
        """LZ4 of `raw` if smaller and decodable in place, else None (cached on disk)."""
        key = cache.digest("lz4", _LZ4_FINGERPRINT, raw) if cache.enabled() else None
        if key is not None:
            hit = cache.get("lz4", key)
            if hit is not None:
                return hit or None
        packed = _lz4.compress(raw)
        if not (len(packed) < len(raw) and _lz4.in_place_ok(packed)):
            packed = None
        if key is not None:
            cache.put("lz4", key, packed or b"")
        return packed

    def _aplib_blobs(self, items):
        """items: [(file_id, raw)] -> (blobs by key, key by file_id); a blob entry is the
        (forward, backward) pair from _apl_worker. Cached on disk, compressed in parallel."""
        apl, keys = {}, {}
        use_cache = cache.enabled()
        misses = []
        for file_id, raw in items:
            key = cache.digest("aplib", _APL_FINGERPRINT, raw) if use_cache else "%d" % file_id
            keys[file_id] = key
            cached = cache.get("aplib", key) if use_cache else None
            if cached is not None:
                apl[key] = _apl_unpack(cached)
            elif key not in apl and all(key != m[0] for m in misses):
                misses.append((key, raw))
        if misses:
            apl.update(_pool_map(_apl_worker, misses, 2))
            if use_cache:
                for key, _raw in misses:
                    cache.put("aplib", key, _apl_pack(apl[key]))
        return apl, keys

    def report_sizes(self, path: str, shrinkler_max: int = 300000) -> None:
        """SIZE_REPORT=<json>: per file, its class and the stored size under every codec
        (raw / vpk0 / lz4 / aplib / shrinkler, None = not available / not computed)."""
        import json
        todo = [(i, e) for i, e in enumerate(self.entries) if getattr(e, "klass", None)]
        vpk = [(i, bytes(e.data)) for i, e in todo if bytes(e.data[:4]) == b"vpk0"]
        raws = _pool_map(_vpk0_dec_pair, vpk, 8)
        raw = {i: (raws[i] if i in raws else bytes(e.data)) for i, e in todo}
        packed_lz4 = dict(zip([i for i, _e in todo], self._lz4_blobs([raw[i] for i, _e in todo])))
        apl, keys = self._aplib_blobs([(i, raw[i]) for i, _e in todo])
        small = [i for i, _e in todo if len(raw[i]) <= shrinkler_max and _shr.available()
                 and self.entries[i].klass in ("images", "characters")]
        shr = self._shrinkler_blobs([raw[i] for i in small]) if small else {}
        rows = []
        for i, e in todo:
            r = raw[i]
            a = [len(b) for b in apl.get(keys[i], ()) if b]
            vp = len(e.data) if bytes(e.data[:4]) == b"vpk0" else None
            if vp is None:
                hit = cache.get("vpk0", cache.digest("vpk0", _VPK0_FINGERPRINT, r)) if cache.enabled() else None
                vp = len(hit) if hit else None
            rows.append(dict(id=i, klass=e.klass, raw=len(r), vpk0=vp,
                             lz4=len(packed_lz4[i]) if packed_lz4.get(i) else None,
                             aplib=min(a) if a else None,
                             shrinkler=len(shr[r]) if i in small and shr.get(r) else None))
        with open(path, "w") as f:
            json.dump(rows, f)
        print(f"size report: {len(rows)} files -> {path}")

    def vpk0_raw(self, min_bytes: int) -> int:
        """VPK0-compress the files stored raw whose codec is "vpk0" (cached, parallel)."""
        self._pending_compression = [
            (e, bytes(e.data)) for e in self.entries
            if getattr(e, "codec", None) == "vpk0" and len(e.data) >= min_bytes
            and bytes(e.data[:4]) not in (b"vpk0", b"lz4 ", b"shr ") and bytes(e.data[:3]) != b"apl"]
        n = len(self._pending_compression)
        self._compress_pending()
        self._pending_compression = []
        return n

    def aplib_vpk0(self, min_saving: int, default_codec: str = "aplib") -> tuple:
        """Re-encode the files the game stores as VPK0 as aPLib when that saves at least
        min_saving bytes and the file can be decoded in place. Returns (files, bytes saved).
        Character files are re-encoded even when that saves nothing: the character select's
        background loader (extra_imports/DeferredLoad.asm) can't use the game's VPK0 decoder."""
        if not _apl.available():
            return 0, 0
        use_cache = cache.enabled()
        files = saved = 0
        todo = []
        for i, e in enumerate(self.entries):
            if bytes(e.data[:4]) != b"vpk0" or getattr(e, "codec", default_codec) not in ("aplib", "shrinkler"):
                continue
            # the result only depends on the stored VPK0 bytes: cached, so the (slow)
            # VPK0 decode and the compression are skipped for files that did not change
            floor = -(1 << 30) if getattr(e, "klass", "") == "characters" else min_saving
            key = cache.digest("aplib-vpk0", _APL_FINGERPRINT, floor,
                               _SHR_FINGERPRINT if getattr(e, "codec", "") == "shrinkler" else "",
                               e.data) if use_cache else None
            hit = cache.get("aplib-vpk0", key) if key is not None else None
            if hit is None:
                todo.append((i, e, key))
            elif hit:
                saved += len(e.data) - len(hit)
                e.data = hit
                files += 1
        raws = _pool_map(_vpk0_dec_pair, [(i, bytes(e.data)) for i, e, _k in todo], 8)
        decoded = [(i, e, raws[i]) for i, e, _k in todo]
        apl, keys = self._aplib_blobs([(i, raw) for i, _e, raw in decoded])
        shr = self._shrinkler_blobs([raw for _i, e, raw in decoded if getattr(e, "codec", "") == "shrinkler"]) \
            if _shr.available() else {}
        for (file_id, entry, raw), (_i, _e, key) in zip(decoded, todo):
            best = None
            sblob = shr.get(raw) if getattr(entry, "codec", "") == "shrinkler" else None
            if sblob:
                best = sblob
            for blob in (apl.get(keys[file_id], ()) if best is None else ()):
                if blob and (best is None or len(blob) < len(best)) and _apl.in_place_ok(blob):
                    best = blob
            floor = -(1 << 30) if getattr(entry, "klass", "") == "characters" else min_saving
            if best is not None and len(entry.data) - len(best) < floor:
                best = None
            if key is not None:
                cache.put("aplib-vpk0", key, best or b"")
            if best is not None:
                saved += len(entry.data) - len(best)
                entry.data = best
                files += 1
        return files, saved

    def lz4_vpk0(self, default_codec: str = "lz4") -> tuple:
        """Re-encode every VPK0 file as LZ4 (faster to decode, but bigger than VPK0) when it can
        be decoded in place. Returns (files, bytes added)."""
        use_cache = cache.enabled()
        files = added = 0
        todo = []
        hits = {}
        for i, e in enumerate(self.entries):
            if bytes(e.data[:4]) != b"vpk0" or getattr(e, "codec", default_codec) != "lz4":
                continue
            key = cache.digest("lz4-vpk0", _LZ4_FINGERPRINT, e.data) if use_cache else None
            hit = cache.get("lz4-vpk0", key) if key is not None else None
            if hit is None:
                todo.append((i, key))
            else:
                hits[i] = hit
        raws = _pool_map(_vpk0_dec_pair, [(i, bytes(self.entries[i].data)) for i, _k in todo], 8)
        blobs = self._lz4_blobs([raws[i] for i, _k in todo])
        for (i, key), blob in zip(todo, blobs):
            hits[i] = blob or b""
            if key is not None:
                cache.put("lz4-vpk0", key, hits[i])
        for i in sorted(hits):
            e, hit = self.entries[i], hits[i]
            if hit:
                added += len(hit) - len(e.data)
                e.data = hit
                files += 1
        return files, added

    def add_stub(self) -> None:
        """Append a placeholder for a deduplicated file (its id stays valid;
        every reference was rewritten to the canonical file)."""
        self.entries.append(b"\0\0\0\0", b"", None, None)
        self._added += 1

    def _calculate_min_rom_size(self) -> int:
        """
        Calculate the minimum ROM size needed for all entries and file table.

        From SSBFileInjector.cpp lines 976-994:
        Computes: file_table_end + all_file_data + req_indices, rounded to 0x10
        """
        # Rough estimate: sum of all file data sizes
        total_data = sum(len(entry.data) if hasattr(entry, 'data') and entry.data else 0
                         for entry in self.entries)

        # File table: ~12 bytes per entry + terminator
        file_table_size = len(self.entries) * 0xC + 0xC

        # Conservative estimate: file_table + all data
        min_size = file_table_size + total_data

        # Round up to nearest 16-byte boundary (like SSBFileInjector)
        if min_size % 0x10 != 0:
            min_size += 0x10 - (min_size % 0x10)

        return min_size

    def _compress_pending(self) -> None:
        """VPK0-compress every pending file, using the content cache and, for
        cache misses, a process pool (the pure-Python encoder is CPU-bound)."""
        if not self._pending_compression:
            return

        use_cache = cache.enabled()
        groups = {}  # key -> [raw, entries]
        unkeyed = []
        for entry, raw in self._pending_compression:
            if use_cache:
                key = cache.digest("vpk0", _VPK0_FINGERPRINT, raw)
                groups.setdefault(key, [raw, []])[1].append(entry)
            else:
                unkeyed.append((entry, raw))

        results = {}
        misses = []
        for key, (raw, _entries) in groups.items():
            cached = cache.get("vpk0", key)
            if cached is None:
                misses.append((key, raw))
            else:
                results[key] = cached

        if misses:
            # largest first; a broken/blocked pool falls back to serial (see _pool_map)
            results.update(_pool_map(_compress_worker, misses))

            if use_cache:
                for key, _raw in misses:
                    cache.put("vpk0", key, results[key])

        for key, (_raw, entries) in groups.items():
            data = results[key]
            for entry in entries:
                if len(data) < len(entry.data):   # never grow a file
                    entry.data = data
        for entry, raw in unkeyed:
            data = vpk0_compress(raw)
            if len(data) < len(entry.data):
                entry.data = data

        self._pending_compression.clear()

    def save(self, on_progress: Optional[Callable[[str], None]] = None) -> None:
        """Rebuild the file table, recalculate the CRC, and write the ROM."""
        self._compress_pending()

        if on_progress:
            on_progress(
                f"Injecting {self._modified} modified + {self._added} new files …"
            )

        new_tbl = self.entries.tobytes()

        # ReplaceData shifts everything after the file table (sound banks
        # .ctl/.tbl, sequences, ...) by len(new_tbl) - old_size. tobytes() only
        # pads to 2 bytes, so that shift used to leave the audio data
        # misaligned (e.g. CTL at ...BC6). The RSP ignores the low 3 bits of
        # DMA addresses on real hardware / ares, so ADPCM books, loop state and
        # samples were fetched from the wrong place -> crackling SFX (HLE
        # emulators like mupen read exact addresses and hid it). Pad so the
        # shift is a multiple of 16 and every following asset keeps the
        # alignment it had in the base ROM.
        s = fetch(self.n64, NALE[0][1][0])
        e = fetch(self.n64, NALE[1][1][0])
        dz = len(new_tbl) - (e - s)
        if dz % 0x10:
            new_tbl += bytes(0x10 - dz % 0x10)

        # Calculate minimum ROM size needed for all entries + file table
        # This mimics SSBFileInjector.cpp lines 1009-1027
        min_rom_size = self._calculate_min_rom_size()

        # Expand ROM buffer if needed (mimics SSBFileInjector.exe behavior)
        current_size = len(self.n64.rom)
        if min_rom_size > current_size:
            # Expand in 4MB increments like the C++ version
            expanded_size = current_size
            while expanded_size < min_rom_size:
                expanded_size += 4 * 0x100000  # +4MB

            if on_progress:
                on_progress(
                    f"Expanding ROM from {current_size} to {expanded_size} bytes")

            # Extend with 0xFF padding (N64 unmapped space)
            self.n64.rom.extend(b'\xFF' * (expanded_size - current_size))

        ReplaceData(self.n64, "filetable.bin", new_tbl)

        count_delta = len(self.entries) - self._initial_count
        if count_delta:
            for ptr in NALEnum:
                process(self.n64, ptr, count_delta)

        # 64KB is all the boot DMA needs (it loads the code from this address).
        # 4MB steps here used to leave up to 4MB of 0xFF before the code.
        FinishROM(self.n64, pad=True, align=0x10000)

        # Pad ROM to 4096-byte alignment (matching SSBFileInjector.exe behavior)
        rom_data = bytes(self.n64.rom)
        rom_data = pad_rom_file(rom_data)

        os.makedirs(os.path.dirname(
            os.path.abspath(self._output_rom)), exist_ok=True)
        with open(self._output_rom, "wb") as f:
            f.write(rom_data)

        if on_progress:
            on_progress(f"Done - wrote {self._output_rom}")
        print(f"ROM written -> {self._output_rom}")
