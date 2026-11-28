"""Read-only exact-name material retention/content diagnosis, no source save."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.hurley_data import INSPECTION_SHA256,SOURCE_SHA256
SAVED='a9c7130e86bfd38a1f6c1211478f8140aef79da5530f1a2fc289382b237d8dfa'
FIRST='8f669befc5901a4c611830100001c5b3b99d2baa884264dbf2870d402322b1e1'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--base-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();base=a.base_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every read-only material diagnosis')
    out.mkdir(parents=True);result=dict(measurement_completed=False,pass_all=False,source_saved=False,new_retention_holder_or_correction_created=False)
    def save():(out/'material-name-diagnosis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        measured=read(base/'source-inspection-v1/source-inspection.json');prior=base/'hurley-saved-assets-diagnosis-v1/saved-assets-diagnosis.json';saved=base/'hurley-source-v1/cu-chulainn-hurley.blend';original=inspect.PACKAGE/'cu_chulainn.blend'
        if sha(prior)!=FIRST or not read(prior)['measurement_completed']or read(prior)['missing_old_Action_names']or read(prior)['actual_saved_Action_count']!=27 or sha(base/'source-inspection-v1/source-inspection.json')!=INSPECTION_SHA256 or sha(saved)!=SAVED or sha(original)!=SOURCE_SHA256:raise ValueError('Exact closed first diagnostic/original/failed saved subjects required')
        snapshots={};usage={}
        for label,path in(('original',original),('failed_saved',saved)):
            bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);snapshots[label]={r['name']:r for r in inspect.assets()['materials']};usage[label]={m.name:dict(users=m.users,use_fake_user=m.use_fake_user,use_nodes=m.use_nodes)for m in bpy.data.materials}
        before,after=snapshots['original'],snapshots['failed_saved'];missing=sorted(set(before)-set(after));added=sorted(set(after)-set(before));retained=sorted(set(before)&set(after));changed=[n for n in retained if before[n]!=after[n]]
        if sha(saved)!=SAVED or sha(original)!=SOURCE_SHA256 or any(sha(inspect.PACKAGE/n)!=h for n,h in measured['all35_RAW'].items()):raise ValueError('Read-only name diagnosis changed source/current35')
        result.update(measurement_completed=True,helper_sha256=sha(__file__),prior_exact_Action_assets_diagnosis_sha256=FIRST,original_source_sha256=SOURCE_SHA256,failed_saved_source_sha256=SAVED,actual_original_material_count=len(before),actual_saved_material_count=len(after),missing_original_material_names=missing,added_material_names=added,retained_material_names=retained,changed_retained_material_names=changed,original_material_usage=usage['original'],saved_material_usage=usage['failed_saved'],original_material_records=before,saved_material_records=after,all_original_retained_material_contents_exact=not changed,missing_materials_originally_zero_users=all(usage['original'][n]['users']==0 for n in missing),all35_RAW_unchanged=True,boundaries=['Actual material records compared by exact name, not shifted list index','The preceding23-old/27-total Action proof is hash-pinned and retained; no new Action/native bank rerun','No material flag/node/user mutation, retention holder, scene save, export or acceptance']);save();print(json.dumps(dict(measurement_completed=True,original=len(before),saved=len(after),missing=missing,changed_retained=changed)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
