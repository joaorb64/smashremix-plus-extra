"""A new stage folder from a vanilla stage (ssb64_model.py new-stage BASE FOLDER): the starting
point for a stage made in Blender.

Writes FOLDER/header.bin, stage.bin, background.bin (the base stage's, from the original ROM),
header_reqlist.txt (its stage / background files -> ${STAGE} / ${BACKGROUND}, other files by
vanilla ID), and config.yaml (offsets, name, series, no hazards, spawn points from the base's start
markers). Then export FOLDER, edit, import.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.normpath(os.path.join(HERE, '..', '..')))


def main(argv=None):
    import export_model as EX
    import motions as MO
    from SSB import SSBtbl, N64
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('base', type=str.upper, help='vanilla stage: ' + ', '.join(EX.VANILLA_STAGES))
    ap.add_argument('folder', help='the new stage folder (extra_stages/<Name>)')
    ap.add_argument('--name', help='display name (default: the folder name)')
    ap.add_argument('--series', default='SMASH', help='series logo constant (default SMASH)')
    ap.add_argument('--force', action='store_true', help='write into an existing folder')
    a = ap.parse_args(argv)
    if a.base not in EX.VANILLA_STAGES:
        raise SystemExit(f'{a.base}: not a vanilla stage ({", ".join(EX.VANILLA_STAGES)})')
    folder = a.folder.rstrip('/\\')
    name = os.path.basename(folder)
    if not name.isidentifier():
        raise SystemExit(f'{name}: letters, digits and _ only')
    if os.path.exists(os.path.join(folder, 'config.yaml')) and not a.force:
        raise SystemExit(f'{folder} already has a config.yaml (--force to overwrite)')
    os.makedirs(folder, exist_ok=True)

    rom = SSBtbl.fromROM(N64(open(MO.ORIGINAL_ROM, 'rb').read()))
    hid = EX.VANILLA_STAGES[a.base]
    eh = rom[hid]
    idx = eh.extract('idx')
    req = [int.from_bytes(idx[k:k + 2], 'big') for k in range(0, len(idx), 2)]
    stage_id = req[0]
    bg_id = next((x for x in req if x != stage_id), None)
    if bg_id is None:
        raise SystemExit(f'{a.base}: header 0x{hid:X} has no background file')
    es, eb = rom[stage_id], rom[bg_id]

    def off(e):
        return '["%04X", "%04X"]' % (e.tbl if e.tbl is not None else 0x3FFFC,
                                     e.res if e.res is not None else 0x3FFFC)
    open(os.path.join(folder, 'header.bin'), 'wb').write(eh.extract('data'))
    open(os.path.join(folder, 'stage.bin'), 'wb').write(es.extract('data'))
    open(os.path.join(folder, 'background.bin'), 'wb').write(eb.extract('data'))
    with open(os.path.join(folder, 'header_reqlist.txt'), 'w', encoding='utf-8') as f:
        for x in req:
            f.write('${STAGE}\n' if x == stage_id else '${BACKGROUND}\n' if x == bg_id else f'{x:04X}\n')
        f.write('END OF REQ LIST')
    sidx = es.extract('idx')
    sreq = [int.from_bytes(sidx[k:k + 2], 'big') for k in range(0, len(sidx or b''), 2)]
    if es.res is not None and sreq:                       # stage.bin's own external pointers
        with open(os.path.join(folder, 'stage_reqlist.txt'), 'w', encoding='utf-8') as f:
            for x in sreq:
                f.write(f'{x:04X}\n')
            f.write('END OF REQ LIST')
    from smashremix_extra.stage import collision
    geo = collision.decode(es.extract('data'), es.tbl if es.tbl is not None else 0x3FFFC)
    starts = {k: (x, y) for k, x, y in geo.mapobjs if 0 <= k <= 3}
    sp = '\n'.join(f'    p{i + 1}: [{starts.get(i, (0, 0))[0]}, {starts.get(i, (0, 0))[1]}]' for i in range(4))
    disp = a.name or name
    cfg = f"""# New stage based on {a.base} (ssb64_model.py new-stage): export this folder, edit it in Blender, import
# [InternalFileTableOffsetBytes, InternalFileResourceOffsetBytes]
offsets:
  header: {off(eh)}
  stage: {off(es)}
  background: {off(eb)}

name: "{disp}"
series: {a.series}
hazard_type: "NONE"       # NONE | HAZARDS | MOVEMENT | BOTH

# Where the fighters start (the base stage's start points)
spawn_locations:
  default:
{sp}
  neutral:
{sp}
"""
    open(os.path.join(folder, 'config.yaml'), 'w', encoding='utf-8').write(cfg)
    print(f'{folder}: {a.base} (header 0x{hid:X}, stage 0x{stage_id:X}, background 0x{bg_id:X})')
    print(f'next: ssb64_model.py export {folder} OUT_DIR')


if __name__ == '__main__':
    main()
