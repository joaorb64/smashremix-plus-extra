"""Safe cleanup for the repository's generated build directory."""

from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path
from types import TracebackType
from typing import Callable


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
GENERATED_BUILD_ROOT = (REPOSITORY_ROOT / "build").resolve()


def _is_within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _retry_readonly_removal(
    function: Callable[[str], object],
    path: str,
    exc_info: tuple[type[BaseException], BaseException, TracebackType | None],
    *,
    deletion_root: Path,
) -> None:
    """Clear a generated path's read-only bit and retry one failed removal."""
    error = exc_info[1]
    resolved_path = Path(path).resolve(strict=False)
    if not isinstance(error, PermissionError) or not _is_within(resolved_path, deletion_root):
        raise error

    mode = os.stat(path, follow_symlinks=False).st_mode
    if mode & stat.S_IWRITE:
        raise error

    os.chmod(path, mode | stat.S_IWRITE, follow_symlinks=False)
    function(path)


def cleanup_generated_build_path(target: str | os.PathLike[str]) -> None:
    """Remove the build root or one of its descendants, and nothing else."""
    resolved_target = Path(target).resolve(strict=False)
    if not _is_within(resolved_target, GENERATED_BUILD_ROOT):
        raise ValueError(
            f"Refusing to delete out-of-scope path {resolved_target}; "
            f"expected {GENERATED_BUILD_ROOT} or a descendant"
        )
    if not resolved_target.exists():
        return

    def onerror(function, path, exc_info):
        _retry_readonly_removal(
            function,
            path,
            exc_info,
            deletion_root=resolved_target,
        )

    shutil.rmtree(resolved_target, onerror=onerror)
