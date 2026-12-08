"""Retain Hero fireball controls with the actual dual-role audio receipt."""
import argparse,hashlib,importlib.util,json,os,re,sys,unittest
from pathlib import Path
PREDECESSOR=Path(__file__).with_name('check_hero_audio_v4.py')
spec=importlib.util.spec_from_file_location('_Hero_audio_runtime_predecessor',PREDECESSOR)
V4=importlib.util.module_from_spec(spec);sys.modules[spec.name]=V4;spec.loader.exec_module(V4)
BASE=V4.BASE


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate audio receipt key '+k)
        result[k]=v
    return result


def nonfinite(value):raise ValueError('Nonfinite audio receipt value '+value)


class HurtAudioChecks(V4.HeroAudioChecks):
    @classmethod
    def setUpClass(cls):
        # Preserve base setup on this subclass, bypassing only V4's obsolete
        # flat receipt interpretation. All inherited test bodies are unchanged.
        BASE.BombermanRuntimeTests.setUpClass.__func__(cls)
        x=json.loads(BASE.CONFIG.audio_readback.read_bytes(),object_pairs_hook=unique,parse_constant=nonfinite)
        if x['schema']!='bomberman-two-compiled-Hero-roles-and-native-timers-v1'or x['passed']is not True or x['ROM_sha256']!=sha(BASE.CONFIG.rom)or x['symbols_sha256']!=sha(BASE.CONFIG.symbols):raise ValueError('Actual matching dual Hero audio receipt required')
        ids={}
        for name in('explosion','hurt'):
            row=x[name];value=row['generated_FGM_id']
            if row['allows_full_nominal_sample']is not True or not isinstance(value,str)or not re.fullmatch('0x[0-9a-f]+',value):raise ValueError('Complete native role and actual hexadecimal global alias required')
            ids[name]=int(value,16)
            if not 0<ids[name]<65536:raise ValueError('Global role alias outside native argument width')
        if ids['explosion']==ids['hurt']:raise ValueError('Distinct native roles alias')
        cls.explosion_sound=ids['explosion'];cls.hurt_sound=ids['hurt']
        raw=cls.table[cls.bomb_id].extract('data')
        if raw!=(BASE.CONFIG.layout.parent/'bomb.bin').read_bytes():raise ValueError('Layout must belong to this exact compiled resource')
        cls.layout={k:int(v,0)for k,v in re.findall(r'constant (\w+)\((0x[0-9A-Fa-f]+|\d+)\)',BASE.CONFIG.layout.read_text())}
        if cls.layout['RESOURCE_BYTES']!=len(raw):raise ValueError('Matched resource length differs')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for n in('rom','symbols','output','layout','audio-readback'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();BASE.CONFIG=a
    if a.output.exists():raise ValueError('Fresh matched runtime receipt required')
    for name,method in vars(BASE.BombermanEntryChecks).items():
        if name.startswith('test_'):setattr(HurtAudioChecks,name,method)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HurtAudioChecks))
    passed=result.wasSuccessful()and not result.skipped and result.testsRun>0
    report=dict(schema='bomberman-compiled-dual-Hero-audio-fireball-controls-v1',passed=passed,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
      rom_sha256=sha(a.rom),symbols_sha256=sha(a.symbols),audio_readback_sha256=sha(a.audio_readback),fixture_sha256=sha(__file__),predecessor_fixture_sha256=sha(PREDECESSOR),
      actual_global_bindings=dict(explosion=getattr(HurtAudioChecks,'explosion_sound',None),hurt=getattr(HurtAudioChecks,'hurt_sound',None)),phase_trace=getattr(HurtAudioChecks,'phase_trace',None),
      GPU_or_audible_or_install_accepted=False,boundaries=['Unchanged Hero runtime/entry case bodies and factory/GC/stage/status/audio service boundaries','Actual dual-role lookup/native timers qualified separately','No new native hurt-API coverage supplied here','No native display submission or GPU/gameplay acceptance'])
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=passed,tests=result.testsRun,failures=len(result.failures),errors=len(result.errors))),flush=True)
    raise SystemExit(0 if passed else 1)


if __name__=='__main__':main()
