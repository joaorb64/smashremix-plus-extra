"""Generate scoped ASM offsets for imported character binaries."""

from pathlib import Path
import re

from smashremix_extra import ge_bin
from smashremix_extra.logger import logger


_NO_OFFSET = 0x3FFFC


def _read_offset(value: int | str) -> int:
    if isinstance(value, int):
        return value
    return int(str(value), 16)


def _safe_scope_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name).upper()


def _append_file_scope(
    lines: list[str],
    output_dir: Path,
    file_spec: list,
    scope_name: str,
    file_start: int,
    table_offsets: dict[str, int | str],
    file_id: int | None = None,
) -> None:
    filename = file_spec[0]
    if not isinstance(filename, str):
        return

    data = (output_dir / f"{filename}.bin").read_bytes()
    table_offset = _read_offset(
        table_offsets.get(filename, file_spec[1] if len(file_spec) > 1 else _NO_OFFSET))
    resource_offset = _read_offset(
        file_spec[2] if len(file_spec) > 2 else _NO_OFFSET)
    options = file_spec[3] if len(file_spec) > 3 and isinstance(file_spec[3], dict) else {}
    footer_path = output_dir / f"{options['footer']}.bin" if options.get("footer") else None
    footer = footer_path.read_bytes() if footer_path and footer_path.exists() else None
    if footer_path and footer is None:
        logger.warning(f"{filename}: footer {footer_path.name} not found for generated offsets")
    try:
        described = ge_bin.describe_offsets(data, footer, table_offset)
    except ValueError as error:
        if footer is None:
            raise
        logger.warning(
            f"{filename}: could not describe footer offsets ({error}); retrying without footer")
        described = ge_bin.describe_offsets(data, table_offset=table_offset)

    lines.extend([
        f"        scope {_safe_scope_name(scope_name)} {{",
        f"            constant file_start(0x{file_start:X})",
        f"            constant file_size(0x{len(data):X})",
        f"            constant file_end(0x{file_start + len(data):X})",
        f"            constant table_offset(0x{_relative_offset(table_offset, file_start):X})",
        f"            constant resource_offset(0x{_relative_offset(resource_offset, file_start):X})",
    ])
    if file_id is not None:
        lines.append(f"            constant file_id(0x{file_id:X})")
    for name, offset in described.items():
        lines.append(
            f"            constant {name}(0x{file_start + offset:X})")
    lines.append("        }")


def _relative_offset(offset: int, file_start: int) -> int:
    return offset if offset == _NO_OFFSET else file_start + offset


def generate_character_file_offsets(
    config: dict,
    output_path: str,
    table_offsets: dict[str, int | str],
    merged_constants: list[str],
    file_ids: dict[str, int] | None = None,
) -> bool:
    """Write offsets for every configured file, including members of merged files."""
    output_dir = Path(output_path)
    lines = [
        "// Generated from the character's configured binary files.",
        "scope FILE_OFFSETS {",
    ]
    seen_scopes = set()

    for index, entry in enumerate(config.get("files", []) or []):
        if not isinstance(entry, list) or not entry:
            continue
        if isinstance(entry[0], list):
            merged_filename = f"merged_file_{index}"
            merged_spec = [
                merged_filename,
                entry[0][1] if len(entry[0]) > 1 else _NO_OFFSET,
                entry[0][2] if len(entry[0]) > 2 else _NO_OFFSET,
            ]
            merged_scope = f"MERGED_FILE_{index + 6}"
            safe_merged_scope = _safe_scope_name(merged_scope)
            if safe_merged_scope in seen_scopes:
                raise ValueError(f"Duplicate FILE_OFFSETS scope: {safe_merged_scope}")
            seen_scopes.add(safe_merged_scope)
            _append_file_scope(
                lines, output_dir, merged_spec, merged_scope, 0, {})

            file_start = 0
            for member_index, file_spec in enumerate(entry):
                filename = file_spec[0]
                scope_name = f"MERGED_FILE_{index + 6}_{member_index}_{filename}"
                safe_name = _safe_scope_name(scope_name)
                if safe_name in seen_scopes:
                    raise ValueError(f"Duplicate FILE_OFFSETS scope: {safe_name}")
                seen_scopes.add(safe_name)
                _append_file_scope(
                    lines, output_dir, file_spec, scope_name, file_start, table_offsets)
                file_start += (output_dir / f"{filename}.bin").stat().st_size
        else:
            filename = entry[0]
            if not isinstance(filename, str):
                continue
            scope_name = filename
            safe_name = _safe_scope_name(scope_name)
            if safe_name in seen_scopes:
                raise ValueError(f"Duplicate FILE_OFFSETS scope: {safe_name}")
            seen_scopes.add(safe_name)
            _append_file_scope(lines, output_dir, entry, scope_name, 0, table_offsets)

    for entry in config.get("append_files", []) or []:
        if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
            continue
        filename = entry[0]
        scope_name = filename
        safe_name = _safe_scope_name(scope_name)
        if safe_name in seen_scopes:
            raise ValueError(f"Duplicate FILE_OFFSETS scope: {safe_name}")
        seen_scopes.add(safe_name)
        _append_file_scope(lines, output_dir, entry, scope_name, 0, table_offsets,
                           (file_ids or {}).get(filename))

    lines.extend(f"    {constant}" for constant in merged_constants)
    lines.append("}")
    if not seen_scopes and not merged_constants:
        return False

    (output_dir / "file_offsets.asm").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    return True
