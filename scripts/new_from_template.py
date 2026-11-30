#!/usr/bin/env python3
"""Copy a template folder (extra item, assist...) under a new name.

    python3 appender/scripts/new_from_template.py SRC DST

The template's name is SRC's folder name without a leading "_" (e.g. ExtraItem,
Template); the new one is DST's folder name (e.g. MyItem). In file names and in
text files (.asm, .yaml, .txt), every

    ExtraItem   -> MyItem       (scope, folder, .asm)
    extra_item  -> my_item      (file names, config.yaml)
    EXTRA_ITEM  -> MY_ITEM      (FILES.* / FGM.* / projectile constants, reqlists)
    Extra Item  -> My Item      (display name)

DST must not exist yet.
"""
import os
import re
import shutil
import sys

TEXT = {".asm", ".yaml", ".yml", ".txt", ".md"}


def snake(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", name).lower()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = (os.path.normpath(p) for p in sys.argv[1:])
    old, new = os.path.basename(src).lstrip("_"), os.path.basename(dst)
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", new):
        sys.exit(f"{new!r}: use a CamelCase name (letters and digits), e.g. MyItem")
    if os.path.exists(dst):
        sys.exit(f"{dst} already exists")
    def words(n):
        return snake(n).replace("_", " ").title()
    pairs = [(old, new), (snake(old), snake(new)), (snake(old).upper(), snake(new).upper()),
             (words(old), words(new))]
    pat = re.compile("|".join(re.escape(a) for a, _ in pairs))
    table = dict(pairs)

    def sub(s):
        return pat.sub(lambda m: table[m.group(0)], s)

    for root, _, files in os.walk(src):
        out = os.path.normpath(os.path.join(dst, sub(os.path.relpath(root, src))))
        os.makedirs(out, exist_ok=True)
        for f in files:
            a, b = os.path.join(root, f), os.path.join(out, sub(f))
            if os.path.splitext(f)[1].lower() in TEXT:
                with open(a, encoding="utf-8") as fa, open(b, "w", encoding="utf-8", newline="") as fb:
                    fb.write(sub(fa.read()))
            else:
                shutil.copy2(a, b)
            print(b)


if __name__ == "__main__":
    main()
