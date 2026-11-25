"""Exercise the real mesh exporter with Boris's complete attachment registry.

The production package exporter explicitly supplies the keyboard prop. Source
tests must supply it too; omitting it correctly rejects an unregistered mesh.
"""
from functools import partial
from pathlib import Path

from scripts.boris.up_special import load_up_special
from scripts.humanoid.export_model import (
    collect_triangles as collect_with_registry,
    export_model as export_with_registry,
)

ROOT = Path(__file__).resolve().parents[1]
SPECIAL_PROPS = [load_up_special(ROOT/'extra_characters/Boris/up_special.json')['prop']]
collect_triangles = partial(collect_with_registry, special_props=SPECIAL_PROPS)
export_model = partial(export_with_registry, special_props=SPECIAL_PROPS)
