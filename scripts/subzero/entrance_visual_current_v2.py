"""Visual-only source61 context under authenticated current public97.

The existing source61/strict482 subject remains historical59 plus two unbound
entrance takes. Current RUN60, menu/entry bindings and all native claims stay
separate. Never run the old95 eligibility guard on current97.
"""
from pathlib import Path

from scripts.subzero import run_articulated_public_contract_v1 as P
from scripts.subzero import entrance_data_v1 as D
from scripts.blitz_humanoid.animation import decode_tracks
C = P.C
ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'cc5446624c9558171218224d3ba6aa903d2a5f9b33399863df163328b0f6de44'
AUTHOR = 'e00dbac3bdaee47e5d26bfd6123c97a4d5ea10ef0d0248b96d3ca923ee29b2d1'
AUDIT = 'cd4fe3253d7a6e4e0733e034d326203136f4dcc56db6d6f14099ee369555a62c'
DATA = '8a1a0b4df541b6d93d5dd716bcb26e52d0a19edebbfb84c0d9931c4ee20047a9'
PACKETS = {'ENTRY_START':'d5a2a8ef55087b892ff17e603ff295534c686cb74c785f695ea2f89c85f14867',
           'ENTRY_END':'30fa264d7c3a215ccaf55105be53560aeb2197b171a2543852146afd8310fd15'}
ENTRY,CONTACTS,QUALIFICATION = D.ENTRY,D.CONTACTS,D.QUALIFICATION


def verify(package,study,audit_path):
    package,study,audit_path = (Path(p).resolve() for p in (package,study,audit_path))
    view = P.guard(package)
    if C.sha(Path(D.__file__)) != DATA:
        raise ValueError('Historical entrance definitions changed')
    ap = C.safe(study,'authoring.json')
    source = C.safe(study,'subzero-entrance.blend')
    if C.sha(ap) != AUTHOR or C.sha(source) != SOURCE or C.sha(audit_path) != AUDIT:
        raise ValueError('Only the actual saved61/author/strict482 visual subject is supported')
    author,audit = C.read(ap),C.read(audit_path)
    if (Path(author['candidate']).resolve() != source
            or author['candidate_sha256'] != SOURCE
            or author['baseline95_files'] != view['profile']['predecessor95_RAW']
            or author['source_Actions'] != 61 or author['source_integer_poses'] != 122
            or author['entry_resource_count'] != 2 or author['saved_readback_passed'] is not True
            or author['all59_old_source_Actions_native_reexports_and95_RAW_exact'] is not True
            or set(author['actions']) != set(ENTRY)):
        raise ValueError('Source61 is not the authenticated historical59+two-take subject')
    if (audit['pass_all'] is not True or audit['candidate_sha256'] != SOURCE
            or audit['authoring_sha256'] != AUTHOR or audit['quarter_pose_count'] != 482
            or audit['hurtbox_rows'] != 5302 or audit['violations']
            or audit['maxima']['motion'] > 2 or audit['maxima']['evaluated'] > 2
            or audit['original59_actions_and_native_reexports_and95_files_exact'] is not True
            or audit['live_gameplay_verified'] is not False):
        raise ValueError('Actual strict482/5302 source-only authority differs')
    old = view['historical95_manifest']
    if (C.digest(C.encode(old)) != C.MANIFEST95
            or len(old['model']['textures']) != 32
            or audit['model_sha256'] != view['profile']['predecessor95_RAW']['character.bin']
            or audit['profile_sha256'] != view['profile']['predecessor95_RAW']['profile.json']):
        raise ValueError('Historical geometry/profile/32-tile correspondence differs')
    qpath,bpath = D.CAPTURE/'menu95-qualification.json',D.CAPTURE/'build.json'
    q,build = C.read(qpath),C.read(bpath)
    if (C.sha(qpath) != QUALIFICATION or q['pass_all'] is not True
            or (q['unique_checks'],q['data_checks'],q['native_checks'],q['source_Actions'],
                q['registered_clips'],q['actual_public_wrapper_exit_code']) != (129,50,79,59,59,0)):
        raise ValueError('Historical129 qualification differs; no current-entry credit')
    old_rom,old_symbols = Path(build['captured_rom']),Path(build['symbols'])
    if C.sha(old_rom) != q['rom_sha256'] or C.sha(old_symbols) != q['symbols_sha256']:
        raise ValueError('Historical129 capture identities differ')
    paths = [Path(__file__),Path(P.__file__),Path(C.__file__),Path(D.__file__),ap,source,
             audit_path,qpath,bpath,old_rom,old_symbols,D.OLD_V8]
    for name,h in view['profile']['predecessor95_RAW'].items():
        path = C.safe(D.CAPTURE/'source-inputs',name)
        if C.sha(path) != h:
            raise ValueError('Authenticated historical95 capture role differs: '+name)
        paths.append(path)
    previous = C.read(D.OLD_V8)
    if (C.sha(D.OLD_V8) != D.OLD_V8_SHA or previous['pass_all'] is not False
            or previous['source_saved'] is not False or previous['production_changed'] is not False):
        raise ValueError('Preserve the original V8 negative; never normalize it')
    for slot,spec in ENTRY.items():
        path = C.safe(study,'animations/'+slot+'.bin')
        binary = path.read_bytes()
        tracks = decode_tracks(binary,26)
        if (C.digest(binary) != PACKETS[slot] or author['actions'][slot]['sha256'] != PACKETS[slot]
                or len(tracks) != 26 or {(t.duration,t.loop) for t in tracks.values()} != {(spec['duration'],False)}):
            raise ValueError('Actual unbound entry packet/finite duration differs')
        paths.append(path)
    fingerprints = {str(path):C.sha(path) for path in paths}
    summary = dict(schema='subzero-current97-historical61-entrance-visual-context-v2',
        current_source97_manifest_sha256=view['RAW']['export-manifest.json'],
        current_active_RUN_sha256=C.NEW_RUN,current_RUN_source60_sha256=C.SOURCE60,
        current_RUN_source_rendered_or_replaced=False,historical_source59_sha256=C.SOURCE59,
        historical95_manifest_sha256=C.MANIFEST95,historical129_sha256=QUALIFICATION,
        visual_source61_sha256=SOURCE,source_author_sha256=AUTHOR,strict482_sha256=AUDIT,
        unbound_entry_packets=PACKETS,source_actions=61,integer_resource_poses=122,
        subject='historical59+two unbound entry takes;current RUN97 is a separate preserved subject',
        current97_native_entry_Gameplay_File_binding_install_RSP_GPU_accepted=False)
    return dict(package=package,study=study,audit_path=audit_path,source=source,view=view,
        author=author,audit=audit,historical_manifest=old,readset_RAW=fingerprints,summary=summary)


def unchanged(context):
    if (P.guard(context['package'])['RAW'] != context['view']['RAW']
            or any(C.sha(Path(p)) != h for p,h in context['readset_RAW'].items())):
        raise ValueError('Visual preparation changed a current/historical/source input')
    return True


def output_guard(output,context,extra_read_roots=()):
    output = Path(output).resolve()
    roots = [context['package'],context['study'],D.CAPTURE.resolve(),D.OLD_V8.parent.resolve(),
             *[Path(p).resolve() for p in extra_read_roots]]
    if (output.exists() or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())
            or any(output.is_relative_to(root) or root.is_relative_to(output) for root in roots)):
        raise ValueError('Fresh artifact output must be disjoint from all current/historical/source inputs')
    return output
