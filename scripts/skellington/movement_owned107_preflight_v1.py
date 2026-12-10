"""Owned107 eligibility only; no launch, export, install or shared route edit.

The coordinator may call this before the legacy entry route. Any movement-layer
marker/scene claims this route and must pass it; incomplete or private subjects
cannot fall through to the original65 exporter. Legacy105 returns None.
"""
import os
from pathlib import Path

from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C


def preflight(args,package):
    package = C.safe(package)
    present = any(os.path.lexists(package/name) for name in Q.ADDITIONS)
    if not present:
        return None
    Q.complete_pins()
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1',
           'Owned107 export requires the existing coordinator resource lease')
    C.need(args.action is None,'An Action override cannot replace the matched owned107 layer')
    C.need(C.safe(Path(args.blend).expanduser()) == package/'skellington.blend',
           'Owned107 uses its declared original65/new70/hill scene roles; external scene override refused')
    return Q.guard(package)
