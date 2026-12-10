"""Explicit owned107 donor extraction; no canonical-profile default or install.

The native-support extraction body matches the original with the owned profile
passed explicitly. Read/derive the donor from an explicit original ROM through
the existing coordinator lease. The eight donor files are separate from the
owned107 source package and from this external preparation receipt.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington.native_motion import MOTIONS, digest, offsets
from scripts.skellington_humanoid.profile import read_donor,derive_profile,load_profile

DONOR_FILES = {'main.bin','character.bin','native-support.json','shield_pose.bin',
               *(slot+'.bin' for slot in MOTIONS)}


def stage_native_support(rom_path, directory, profile):
    """The ordinary Python pipeline extracts these verified native inputs."""
    from SSB import N64, SSBtbl
    from scripts.skellington_humanoid.profile import chain
    rom = Path(rom_path).read_bytes()
    table = SSBtbl.fromROM(N64(rom))
    def offset(address):
        if 0x80400000 <= address < 0x80800000:
            return 0x2C00000 + address-0x80400000
        if 0x80084800 <= address < 0x80400000:
            return address-0x80084800
        raise ValueError('Native pointer outside verified ROM segments')
    def word(address):
        return struct.unpack_from('>I',rom,offset(address))[0]
    captain = struct.unpack_from('>I', rom, 0x92610+7*4)[0]
    params = word(captain+0x64)
    report = {'rom_sha256': digest(rom), 'motions': {}}
    directory = Path(directory)
    for slot, (action, expected_flags) in MOTIONS.items():
        index = struct.unpack_from('>H',rom,0xA45D8+action*20)[0] >> 6
        resource, _, flags = struct.unpack_from('>III',rom,offset(params+index*12))
        if flags != expected_flags:
            raise ValueError(f'{slot}: donor compatibility flags changed')
        data = bytes(table[resource].extract('data'))
        (directory/f'{slot}.bin').write_bytes(data)
        report['motions'][slot] = dict(resource=resource, flags=flags,
            bytes=len(data), sha256=digest(data), pointers=len(offsets(data)))
    main = (directory/'main.bin').read_bytes()
    fields = chain(main, profile['donor']['main']['resource_head'])
    dependencies = dict(zip(fields,profile['donor']['main']['dependencies']))
    shield_fields = [profile['engine']['attribute_offset']+0x2D8+i*4 for i in range(9)]
    shield_ids = {dependencies[field] for field in shield_fields}
    if len(shield_ids) != 1:
        raise ValueError('Native shield references disagree')
    shield_id = shield_ids.pop()
    shield = bytes(table[shield_id].extract('data'))
    (directory/'shield_pose.bin').write_bytes(shield)
    report['shield'] = dict(resource=shield_id, table_head=table[shield_id].tbl,
                            bytes=len(shield),sha256=digest(shield))
    (directory/'native-support.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def verify_donor(folder,profile):
    raw = C.inventory(folder)
    C.need(set(raw) == DONOR_FILES,'Exact eight-file explicit donor domain required')
    for role,name in (('main','main.bin'),('character','character.bin')):
        C.need(raw[name] == profile['donor'][role]['sha256']
               and (folder/name).stat().st_size == profile['donor'][role]['bytes'],
               'Actual donor profile payload differs: '+role)
    support = json.loads((folder/'native-support.json').read_bytes())
    C.need(set(support['motions']) == set(MOTIONS),'Complete native roll/shield compatibility inputs required')
    for slot,(_,flags) in MOTIONS.items():
        row = support['motions'][slot]
        C.need(row['flags'] == flags and row['sha256'] == raw[slot+'.bin']
               and row['bytes'] == (folder/(slot+'.bin')).stat().st_size,
               'Native compatibility donor report/payload differs: '+slot)
    C.need(support['shield']['sha256'] == raw['shield_pose.bin']
           and support['shield']['bytes'] == (folder/'shield_pose.bin').stat().st_size,
           'Native shield donor report/payload differs')
    return raw


def prepare(package,rom_path,output):
    Q.complete_pins()
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    subject = Q.guard(package)
    package,rom_path,output = subject['package'],C.safe(rom_path),C.safe(output)
    C.need('..' not in output.parts and output.is_relative_to(ROOT/'artifacts/skellington'),
           'Owned donor output must stay in ignored artifacts/skellington')
    C.need(not os.path.lexists(output),'Fresh explicit donor preparation output required')
    for source in (package,rom_path):
        C.need(output != source and source not in output.parents and output not in source.parents,
               'Donor output must be disjoint from all inputs')
    profile_path = package/'profile.json'
    profile = load_profile(profile_path)
    rom_before = C.sha(rom_path)
    resources,main,model = read_donor(rom_path)
    C.need(Q.canonical(derive_profile(resources,main,model)) == Q.canonical(profile),
           'Explicit ROM donor does not derive the exact owned profile')
    output.mkdir(parents=True)
    folder = output/'donor'
    folder.mkdir()
    (folder/'main.bin').write_bytes(main)
    (folder/'character.bin').write_bytes(model)
    support = stage_native_support(rom_path,folder,profile)
    raw = verify_donor(folder,profile)
    C.need(support['rom_sha256'] == rom_before and C.sha(rom_path) == rom_before
           and C.inventory(package) == subject['RAW'],'Donor extraction changed an owned input')
    report = dict(schema='skellington-owned107-explicit-donor-v1',passed=True,
        ROM_sha256=rom_before,profile_sha256=C.sha(profile_path),donor_RAW=raw,
        owned107_RAW=subject['RAW'],helper_sha256=C.sha(Path(__file__)),
        canonical_profile_default_used=False,all_inputs_unchanged=True,
        native_or_install_accepted=False)
    with (output/'donor.json').open('xb')as stream:stream.write(Q.encode(report))
    return folder,report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--rom',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args()
    folder,report = prepare(a.package,a.rom,a.output)
    print(json.dumps(dict(passed=True,donor=str(folder),receipt=str(a.output/'donor.json'))))
