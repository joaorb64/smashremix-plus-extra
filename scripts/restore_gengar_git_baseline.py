"""Restore the repository's runtime-verified Gengar visual pair.

This is an explicit diagnostic/recovery action. It avoids the older blockout
backup, whose relocation heads do not match the current package config.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "extra_characters/Gengar"
EXPECTED = {
    "main.bin": "242d411a5f22f6ac689dd9e39114d75f22b08309919b6debb724fd5f50621368",
    "character.bin": "4e8dd1eb350a4172d87c83bc699146feb297e9ded8ccc58005de352dc32a29fa",
}


def main() -> None:
    for name, expected in EXPECTED.items():
        repo_path = f"extra_characters/Gengar/{name}"
        data = subprocess.check_output(["git", "show", f"HEAD:{repo_path}"], cwd=ROOT)
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected:
            raise RuntimeError(f"unexpected HEAD {name} hash: {digest}")
        (PACKAGE / name).write_bytes(data)
        print(f"restored {name}: {len(data)} bytes; {digest}")


if __name__ == "__main__":
    main()
