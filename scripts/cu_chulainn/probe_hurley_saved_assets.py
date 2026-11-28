"""Read-only exact original-versus-failed-saved source preservation diagnosis."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.hurley_data import HURLEY_MESH,STUDY,INSPECTION_SHA256,SOURCE_SHA256

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--failed-study',type=Path,required=True);p.add_argument('--inspection',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve original failure and every diagnostic')
    out.mkdir(parents=True);result=dict(measurement_completed=False,pass_all=False,source_saved=False,correction_or_acceptance_claimed=False)
    def save():(out/'saved-assets-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        measured=read(a.inspection);baseline=measured['all35_RAW'];package=inspect.PACKAGE;original=package/'cu_chulainn.blend';saved=a.failed_study/'cu-chulainn-hurley.blend';saved_sha=sha(saved)
        if sha(a.inspection)!=INSPECTION_SHA256 or sha(original)!=SOURCE_SHA256 or not measured['source_inventory_passed']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Actual original23/12/current35 and failed saved source required')
        bpy.ops.wm.open_mainfile(filepath=str(original),load_ui=False);before=inspect.assets();old={x.name:inspect.action_record(x)for x in bpy.data.actions}
        if inspect.digest(before)!=measured['all_source_assets_sha256']or {n:inspect.digest(v)for n,v in old.items()}!=measured['all_actual_Actions']:raise ValueError('Read-only original asset/Action snapshot must reproduce passed inspection exactly')
        bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False);after=inspect.assets();filtered={kind:[r for r in rows if not(kind in('objects','meshes')and r['name']==HURLEY_MESH)]for kind,rows in after.items()};now={x.name:inspect.action_record(x)for x in bpy.data.actions};differences=[]
        def diff(left,right,path):
            if type(left)!=type(right):differences.append(dict(path=path,before=left,after=right));return
            if isinstance(left,dict):
                for key in sorted(set(left)|set(right)):
                    if key not in left or key not in right:differences.append(dict(path=path+'/'+key,before=left.get(key),after=right.get(key)))
                    else:diff(left[key],right[key],path+'/'+key)
            elif isinstance(left,list):
                if len(left)!=len(right):differences.append(dict(path=path+'/length',before=len(left),after=len(right)))
                for i,(a,b)in enumerate(zip(left,right)):diff(a,b,path+'/'+str(i))
            elif left!=right:differences.append(dict(path=path,before=left,after=right))
        diff(before,filtered,'assets')
        for name,row in old.items():
            if name not in now:differences.append(dict(path='Actions/'+name,before='present',after='missing'))
            else:diff(row,now[name],'Actions/'+name)
        expected_new={row['action']for row in STUDY.values()};actual_new=set(now)-set(old)
        if sha(saved)!=saved_sha or sha(original)!=SOURCE_SHA256 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Read-only diagnosis changed saved or canonical source')
        result.update(measurement_completed=True,original_source_sha256=SOURCE_SHA256,failed_saved_source_sha256=saved_sha,actual_original_Action_count=len(old),actual_saved_Action_count=len(now),expected_new_Action_names=sorted(expected_new),actual_added_Action_names=sorted(actual_new),new_Action_set_exact=actual_new==expected_new,missing_old_Action_names=sorted(set(old)-set(now)),original_asset_sha256=inspect.digest(before),saved_old_asset_sha256=inspect.digest(filtered),old_Action_sha256_before={n:inspect.digest(v)for n,v in old.items()},old_Action_sha256_after={n:inspect.digest(now[n])if n in now else None for n in old},persistent_field_difference_count=len(differences),persistent_field_differences=differences,helper_sha256=sha(__file__),all35_RAW_unchanged=True,boundaries=['Complete old persistent assets/Action fields compared read-only before any correction','Only the declared new hurley object/mesh is separated from old assets; no generic property/path/Action exclusion','No reexport, scene save, body/source/math change, geometry acceptance or native execution']);save();print(json.dumps(dict(measurement_completed=True,old_Actions=len(old),saved_Actions=len(now),differences=len(differences),missing_old=result['missing_old_Action_names'])))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
