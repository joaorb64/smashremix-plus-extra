"""Named-case reconciliation only; never runs tests or native code.

The15-case old captured CLI contains13 native plus two data cases. Seven
additional source data cases form the22 distinct predecessor intents.
New six data/six native cases are reconciled from actual verbose logs.
"""
import ast,hashlib,json,re
from pathlib import Path

OLD_MODULES=('test_rodman_source','test_rodman_package','test_rodman_signatures')
NEW_DATA='test_rodman_kit'
NEW_NATIVE='test_rodman_kit_runtime'
NATIVE_CLASSES={('test_rodman_signatures','RodmanCompiledTests'),(NEW_NATIVE,'FreshCompiledKitTests')}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def method_ids(path):
    path=Path(path);tree=ast.parse(path.read_text(encoding='utf-8-sig'));module=path.stem
    return {module+'.'+c.name+'.'+f.name for c in tree.body if isinstance(c,ast.ClassDef)for f in c.body if isinstance(f,(ast.FunctionDef,ast.AsyncFunctionDef))and f.name.startswith('test_')}

def inventory(tests):
    tests=Path(tests);modules=(*OLD_MODULES,NEW_DATA,NEW_NATIVE)
    actual={p.stem for p in tests.glob('test_rodman*.py')}
    if actual!=set(modules):raise ValueError('Exact reviewed Rodman old/new test module set required')
    rows={m:method_ids(tests/(m+'.py'))for m in modules}
    native={i for m,ids in rows.items()for i in ids if any(i.startswith(a+'.'+b+'.')for a,b in NATIVE_CLASSES)}
    all_ids=set().union(*rows.values());data=all_ids-native
    old=set().union(*(rows[m]for m in OLD_MODULES));old_native=native&old;old_data=data&old
    new_data=rows[NEW_DATA];new_native=rows[NEW_NATIVE]
    if len(old)!=22 or len(old_native)!=13 or len(old_data)!=9 or len(rows['test_rodman_signatures'])!=15 or len(new_data)!=6 or len(new_native)!=6:raise ValueError('Frozen predecessor22 plus exact six/six method inventory differs')
    if new_data&native or new_native&data or len(all_ids)!=34 or len(data)!=15 or len(native)!=19:raise ValueError('Named old/new data/native methods overlap or are misclassified')
    return dict(modules={m:sorted(v)for m,v in rows.items()},data_ids=sorted(data),native_ids=sorted(native),predecessor_ids=sorted(old),predecessor_data_ids=sorted(old_data),predecessor_native_ids=sorted(old_native),new_data_ids=sorted(new_data),new_native_ids=sorted(new_native),test_sha256={str((tests/(m+'.py')).resolve()):sha(tests/(m+'.py'))for m in modules})

def suite(path,cli_module=None):
    path=Path(path);text=path.read_text(encoding='utf-8');ends=re.findall(r'^Ran (\d+) tests? in ([0-9.]+)s$',text,re.M)
    if len(ends)!=1 or re.search(r'^(FAILED|ERROR:|FAIL:)',text,re.M)or not re.search(r'^OK(?: \(skipped=\d+\))?$',text,re.M):raise ValueError('Complete successful actual suite required: '+str(path))
    good=[];skipped=[]
    for method,inside,status in re.findall(r'^(test_\w+) \(([^)]+)\) \.\.\. (ok|skipped(?: [^\n]*)?)$',text,re.M):
        ident=inside if inside.endswith('.'+method)else inside+'.'+method
        if ident.startswith('__main__.'):
            if cli_module is None:raise ValueError('Unexpected CLI identity in discovery log')
            ident=cli_module+ident[len('__main__'):]
        (good if status=='ok'else skipped).append(ident)
    summary_skip=re.search(r'^OK \(skipped=(\d+)\)$',text,re.M);count=int(ends[0][0]);skip_count=int(summary_skip[1])if summary_skip else 0
    if len(good)+len(skipped)!=count or len(skipped)!=skip_count or len(set(good)|set(skipped))!=count:raise ValueError('Verbose named actual cases do not reconcile summary: '+str(path))
    return dict(cases=count,seconds=float(ends[0][1]),successful_ids=sorted(good),skipped_ids=sorted(skipped),stderr_sha256=sha(path))

def reconcile(tests,capture,declared=None):
    capture=Path(capture);expected=inventory(tests)
    if declared is not None and expected!=declared:raise ValueError('Captured test method/source inventory changed after execution')
    unit=suite(capture/'unit.stderr.log');old=suite(capture/'callbacks.stderr.log','test_rodman_signatures');new=suite(capture/'kit-callbacks.stderr.log',NEW_NATIVE)
    data=set(expected['data_ids']);native=set(expected['native_ids']);old_cli=set(expected['modules']['test_rodman_signatures']);new_cli=set(expected['new_native_ids'])
    if set(unit['successful_ids'])!=data or set(unit['skipped_ids'])!=native:raise ValueError('Actual data successes/native discovery skips differ from exact named inventory')
    if set(old['successful_ids'])!=old_cli or old['skipped_ids']or set(new['successful_ids'])!=new_cli or new['skipped_ids']:raise ValueError('Both old captured15 and new native6 must actually pass with no skips')
    actual_native=(set(old['successful_ids'])|set(new['successful_ids']))-data;duplicates=set(old['successful_ids'])&data
    if actual_native!=native or len(duplicates)!=2 or not set(expected['predecessor_ids'])<=data|actual_native:raise ValueError('Actual native completeness or old15+seven-source retention failed')
    return dict(unique_checks=len(data|actual_native),data_checks=len(data),native_checks=len(actual_native),data_ids=sorted(data),native_ids=sorted(actual_native),predecessor_ids=expected['predecessor_ids'],all15_captured_plus_seven_other_source_intents_preserved=True,duplicate_signature_data_ids=sorted(duplicates),unit=unit,old_captured_group=old,new_native_group=new)
