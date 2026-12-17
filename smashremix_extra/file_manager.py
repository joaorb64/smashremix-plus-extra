import hashlib
import os
import re
from .constants import SMASHREMIX_PATH as smashremix_path
from .hex_util import find_last_hex_id
from .logger import logger
from dataclasses import dataclass

@dataclass
class ImportFile:
    id: int
    name: str
    path: str
    internal_file_table_offset: int
    internal_file_resource_offset: int
    reqlist_path: str = None
    compression_level: int = 0
    extend_reqlist: int = 0
    # Opt-in: this file is only reached through reqlists or File.<NAME> asm
    # constants (never via id+N arithmetic or ids printed at registration), so FileManager.dedupe() may replace it by
    # a stub when another registered file is byte-identical.
    dedupe: bool = False
    stub: bool = False
    # id the File.<NAME> constant should resolve to (the canonical duplicate)
    canonical_id: int | None = None
    # Files the game addresses as id+N from this one (victory image top/bottom):
    # they only dedupe together, as a pair identical in all members.
    dedupe_group: list = None

    def __post_init__(self):
        if self.name is None:
            self.name = os.path.basename(self.path).upper()
        else:
            self.name = self.name.upper()

        self.name = self.name.replace("/", "_")

        self.validate_reqlist()

    def to_csv_entry(self, relative_path: str = ""):
        return (
            f","
            f"{relative_path}{self.path},"
            f"{1 if self.compression_level != 0 else 0},"
            f"{self.internal_file_table_offset:04X},"
            f"{self.internal_file_resource_offset:04X},"
            f"{relative_path+self.reqlist_path if self.reqlist_path else ''},"
            f"{self.compression_level}"
        )

    def validate_reqlist(self):
        '''
            Validate if file reqlist's size matches provided reqlist txt
        '''
        with open(self.path, 'rb') as _f:
            data = bytearray(_f.read())

        # Process second linked list to get the number of entries
        current_address = self.internal_file_resource_offset
        file_list_size = 0

        logger.debug(f"== Validating reqlist for file: {self.path} ==")

        while current_address != 0x3FFFC:
            file_list_size += 1
            next_list_item = int.from_bytes(
                data[current_address:current_address+2], byteorder='big')
            logger.debug(
                f">Entry #{file_list_size} at {current_address:04X} - Next {next_list_item:04X}"
            )
            current_address = int(next_list_item * 4)

        # Read reqlist and get the number of entries
        reqlist_list_size = 0

        try:
            with open(self.reqlist_path, 'r', encoding='utf-8') as _f:
                contents = _f.readlines()
                # Remove "END OF REQLIST" line if present
                contents = [
                    l for l in contents if not l.startswith("END OF")]
                reqlist_list_size = len(contents)
        except:
            # No reqlist?
            pass

        if file_list_size+self.extend_reqlist != reqlist_list_size:
            logger.error(
                f"File {self.path}: reqlist size mismatch: "
                f"File's linked list length: {file_list_size} (+{self.extend_reqlist} extend_reqlist), "
                f"reqlist txt length: {reqlist_list_size}."
            )
            exit(1)


class FileManager:
    _import_files: ImportFile = []
    _last_file_id = None

    @staticmethod
    def get_last_file_id():
        if FileManager._last_file_id is None:
            FileManager._last_file_id = int(find_last_hex_id(
                os.path.join(smashremix_path, 'src/File.asm')), 16)
            logger.info(f"Last file ID: 0x{FileManager._last_file_id:04X}")
        return FileManager._last_file_id

    @staticmethod
    def get_new_file_id():
        logger.info(
            f"Generating new file ID from last ID: 0x{FileManager._last_file_id:04X}")
        FileManager._last_file_id += 1
        return FileManager._last_file_id

    @staticmethod
    def add_file(
        path: str, name: str,
        internal_file_table_offset: int | str, internal_file_resource_offset: int | str,
        reqlist_path: str = None, compression_level: int = 0, extend_reqlist: int = 0,
        dedupe: bool = False
    ) -> ImportFile:
        file_id = FileManager.get_new_file_id()

        # Convert hex to int if necessary
        if isinstance(internal_file_table_offset, str):
            internal_file_table_offset = int(internal_file_table_offset, 16)
        if isinstance(internal_file_resource_offset, str):
            internal_file_resource_offset = int(
                internal_file_resource_offset, 16)

        import_file = ImportFile(
            id=file_id,
            name=name,
            path=path,
            internal_file_table_offset=internal_file_table_offset,
            internal_file_resource_offset=internal_file_resource_offset,
            reqlist_path=reqlist_path,
            compression_level=compression_level,
            extend_reqlist=extend_reqlist,
            dedupe=dedupe
        )
        FileManager._import_files.append(import_file)
        logger.info(f"Added file: {import_file}")
        return import_file

    @staticmethod
    def dedupe() -> dict[int, int]:
        """Merge byte-identical files that opted in with dedupe=True.

        File ids stay allocated (other code may do id+N arithmetic), but every
        duplicate becomes a stub and each reqlist entry pointing at it is
        rewritten to the canonical file's id. Returns {duplicate_id: canonical_id}.
        Disabled with SMASHREMIX_NO_DEDUPE=1.
        """
        if os.environ.get("SMASHREMIX_NO_DEDUPE"):
            return {}

        def key(f):
            h = hashlib.sha1()
            with open(f.path, "rb") as _f:
                h.update(_f.read())
            if f.reqlist_path and os.path.exists(f.reqlist_path):
                with open(f.reqlist_path, "rb") as _f:
                    h.update(b"\0reqlist\0" + _f.read())
            for g in (f.dedupe_group or []):
                with open(g.path, "rb") as _f:
                    h.update(b"\0group\0" + _f.read())
            h.update(f"{f.internal_file_table_offset}/{f.internal_file_resource_offset}"
                     f"/{f.compression_level}/{f.extend_reqlist}".encode())
            return h.digest()

        canonical = {}
        remap = {}
        saved = 0
        for f in FileManager._import_files:
            if not f.dedupe or f.stub:
                continue
            k = key(f)
            first = canonical.setdefault(k, f)
            if first is f:
                continue
            f.stub = True
            f.canonical_id = first.id
            remap[f.id] = first.id
            saved += os.path.getsize(f.path)
            logger.info(f"Dedupe: {f.name} (0x{f.id:04X}) -> {first.name} (0x{first.id:04X})")

        if not remap:
            return remap

        # Pointer fixes: reqlist lines are "<hex id> <name>"
        line_re = re.compile(r"^(\s*)([0-9A-Fa-f]{1,4})(\b.*)$", re.S)
        for f in FileManager._import_files:
            if not f.reqlist_path or not os.path.exists(f.reqlist_path):
                continue
            with open(f.reqlist_path, "r", encoding="utf-8") as _f:
                lines = _f.readlines()
            changed = False
            for i, line in enumerate(lines):
                m = line_re.match(line)
                if not m or line.upper().startswith("END OF"):
                    continue
                new = remap.get(int(m.group(2), 16))
                if new is not None:
                    lines[i] = f"{m.group(1)}{new:04X}{m.group(3)}"
                    changed = True
            if changed:
                with open(f.reqlist_path, "w", encoding="utf-8") as _f:
                    _f.writelines(lines)

        logger.info(f"Dedupe: {len(remap)} duplicate files stubbed, "
                    f"~{saved} uncompressed bytes saved")
        print(f"Dedupe: {len(remap)} duplicate files merged "
              f"(~{saved // 1024} KiB uncompressed)")
        return remap

    @staticmethod
    def asm_id(f: "ImportFile") -> int:
        """Id that File.<NAME> must resolve to (canonical one for stubs)."""
        return f.canonical_id if f.canonical_id is not None else f.id

    @staticmethod
    def get_import_files() -> list[ImportFile]:
        return FileManager._import_files

    @staticmethod
    def gen_import_strings(relative_path: str = ""):
        import_strings = []
        for import_file in FileManager._import_files:
            import_strings.append(
                "ADD,"+import_file.to_csv_entry(relative_path=relative_path)
            )
        return import_strings


if os.path.exists(os.path.join(smashremix_path, "src/File.asm")):
    FileManager.get_last_file_id()
