"""Fresh source-identical entrance study correcting only the two new root codecs."""
import argparse,copy,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.entrance_data import ENTRY,NATIVE_FLAGS,split_body as old_split_body
from scripts.scorpion.entrance_native16 import neutral_root,native_clip,split_body


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--fault-proof',type=Path,required=True);args=p.parse_args();old=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve original32-bit root study and all attempts')
    author_path=old/'authoring.json';original=json.loads(author_path.read_text(encoding='utf-8'));author=copy.deepcopy(original);scene=Path(original['candidate']);fault=json.loads(args.fault_proof.read_text(encoding='utf-8'))
    if sha(author_path)!='35875bfbf8e87f6eec6182c292636dd9fbda3c980308fb3a9ec07c14f35c3b47'or sha(scene)!='6265a1ba1ea81d6b591b22f40946c3820b6c656922b0faadad26fa8e3dace191':raise ValueError('Exact frozen first source study required')
    if fault['pc']!='0x8001e370'or fault['return_address']!='0x8001e554'or fault['GPR'][4]!='0x0'or fault['root_words'][29]!=0x47000000:raise ValueError('Actual native16 misdecode evidence differs')
    baseline=original['canonical_package_sha256']
    if len(baseline)!=177 or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Qualified177 baseline changed')
    audit_path=old/'audit-v1/source-native-entry-audit.json';audit=json.loads(audit_path.read_text(encoding='utf-8'))
    if not audit['pass_all']or audit['candidate_sha256']!=sha(scene)or audit['source_native_quarter_samples']!=482 or audit['actual_source_attributed_native_faces']!=741:raise ValueError('Original passed482-quarter body geometry subject required')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);native_rows=[]
    if FT.joint_order(fighter,NATIVE_FLAGS)!=[1,*range(4,29)]:raise ValueError('Actual flags40000001 hidden/body order differs')
    out.mkdir(parents=True);(out/'strict-body').mkdir();(out/'animations').mkdir();target=out/scene.name;shutil.copyfile(scene,target);details={}
    for slot,row in ENTRY.items():
        body_path=old/'strict-body'/f'{slot}.bin';old_path=old/'animations'/f'{slot}.bin';before=original['animation_reports'][slot];body=body_path.read_bytes();old_native=old_path.read_bytes()
        if sha(body_path)!=before['strict_body_sha256']or sha(old_path)!=before['native_sha256']:raise ValueError('Original new source/body/native bytes changed')
        old_split_body(old_native,body,row['duration_ticks']);native=native_clip(body,row['duration_ticks']);split_body(native,body,row['duration_ticks']);shutil.copyfile(body_path,out/'strict-body'/body_path.name);new_path=out/'animations'/old_path.name;new_path.write_bytes(native)
        after=author['animation_reports'][slot];after.update(native_sha256=sha(new_path),native_bytes=len(native),explicit_neutral_TransN_program_hex=neutral_root(row['duration_ticks']).hex(),native_body_codec='16-bit FigaTree flags1 for25 body AND explicit neutral TransN')
        decoded=FT.load(fighter,native,0,NATIVE_FLAGS);body_tracks=decode_tracks(body,26)
        if decoded['entries']!=26 or decoded['frames']!=row['duration_ticks']+1 or decoded['loop']:raise ValueError('Actual mixed26 native16 parser duration/finite contract differs')
        channels=('rx','ry','rz','tx','ty','tz','sx','sy','sz')
        for tick in range(row['duration_ticks']+1):
            if tuple(decoded['values'][SP.joint_name(1)][key][tick]for key in channels)!=(0.,0.,0.,0.,0.,0.,1.,1.,1.):raise ValueError('Actual16-bit neutral root descriptor playback differs')
            error=max(abs(decoded['values'][f'joint_{i:02d}'][key][tick]-value)for i in range(25)for key,value in zip(channels,unpack_pose(body_tracks[i].sample(tick))))
            if error>1e-5:raise ValueError('Actual mixed body shifted a preserved source channel')
            native_rows.append(dict(slot=slot,tick=tick,root_identity_exact=True,maximum_body_channel_error=error))
        details[slot]=dict(old_native_sha256=sha(old_path),new_native_sha256=sha(new_path),new_native_bytes=len(native),strict_body_sha256=sha(body_path),all25_body_scripts_and_compatibility26_byte_exact=True,neutral16_root_hex=neutral_root(row['duration_ticks']).hex())
    if sha(target)!=sha(scene)or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Codec-only derivation changed saved source/qualified177')
    author.update(candidate=str(target),native_format_correction=dict(version=1,old_author_sha256=sha(author_path),old_author_path=str(author_path),old_source_identical=True,actual_fault_proof_sha256=sha(args.fault_proof),actual_fault_proof_path=str(args.fault_proof.resolve()),measured_cause='flags40000001 dispatches16-bit parsing for all mixed tree joints;32-bit17FB header misread as16-bit LINEAR/flags3FD/duration32768',new_neutral_root_codec='16-bit',changed_new_assets=details,all_old177_RAW_exact=True,all59_original_and2_new_source_Actions_RAW_scene_exact=True,independent_source_native_and_actual_MIPS_reaudit_pending=True),full_geometry_quarter_pose_native_default_and_visual_gates_pending=True)
    (out/'authoring.json').write_text(json.dumps(author,indent=2)+'\n',encoding='utf-8');(out/'root-codec-derivation.json').write_text(json.dumps(dict(source_sha256=sha(target),helper_sha256=sha(__file__),layout_sha256=sha(ROOT/'scripts/scorpion/entrance_native16.py'),**author['native_format_correction']),indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(source_identical=sha(target),new_root_programs=details,source_saved=False)))
    proof={key:value for key,value in audit.items()if key not in('samples','neutral_root_native_MIPS_ownership_and_begin_pending','explicit_neutral32_root_program')}
    proof.update(pass_all=True,root_format_version=1,explicit_neutral16_root_program=True,root_format_parser_rows=native_rows,native_body_source_geometry_rerun=False,source_native_body_geometry_reused_by_exact_scene_and_strict_body_identities=True,original_body_geometry_audit=str(audit_path),original_body_geometry_audit_sha256=sha(audit_path),new_derivation_sha256=sha(out/'root-codec-derivation.json'),original32_bit_root_runtime_rejected=True,actual_ownbegin_savedLR_anchor_native_MIPS_and_rendered_acceptance_pending=True)
    (out/'root-format-proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
