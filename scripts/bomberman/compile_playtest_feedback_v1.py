"""Compile a matched gameplay trial in an isolated existing-tool build directory."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,os,re,shutil,subprocess,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import playtest_feedback_v1 as P

def main():
    global P
    ap=argparse.ArgumentParser();ap.add_argument('--package',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1' and not a.output.exists()
    manifest=json.loads((a.package/'source-manifest.json').read_bytes())
    if manifest.get('playtest_feedback',{}).get('schema')=='bomberman-playtest-feedback-package-v2':
        from scripts.bomberman import playtest_feedback_v2 as P
    checked=P.guard(a.package);before=P.files(ROOT/'extra_characters/Bomberman')
    delay=(ROOT/'src/InputDelay.asm').read_bytes()
    assert delay==(ROOT/'smashremix/src/InputDelay.asm').read_bytes()
    out=a.output.resolve();space=out/'workspace';capture=out/'capture';space.mkdir(parents=True);capture.mkdir()
    shutil.copytree(a.package,space/'extra_characters/Bomberman')
    # Junctions are read inputs. Extraction/scripts, src/build and ROM outputs
    # stay private; the original tool finds shared overwrite sources by __file__.
    for name in ('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
        subprocess.run([os.environ['COMSPEC'],'/d','/c','mklink','/J',str(space/name),str(ROOT/name)],
                       check=True,capture_output=True)
    shutil.copytree(a.package,capture/'inputs')
    started=datetime.now(timezone.utc)
    for name,args in [('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
                      ('assemble',[os.environ['COMSPEC'],'/d','/c',str(ROOT/'patch_extra.bat')])]:
        print('Starting '+name,flush=True)
        with(capture/(name+'.stdout.log')).open('wb')as so,(capture/(name+'.stderr.log')).open('wb')as se:
            subprocess.run(args,cwd=space,stdout=so,stderr=se,check=True)
        print(name+' passed',flush=True)
    for old,new in [('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
        assert datetime.fromtimestamp((space/old).stat().st_mtime,timezone.utc)>=started
        shutil.copy2(space/old,capture/new)
    for name in ('File','Character','CharacterSelect','ExtraCharacterSelect','TagTeam','BGM','FGM'):
        shutil.copy2(space/'src'/f'{name}.asm',capture/f'{name}.asm')
    shutil.copytree(space/'build/extra_characters/Bomberman',capture/'package')
    text=(capture/'output.log').read_text(errors='replace')
    match=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',text,re.M);assert match
    assert 'Added Character: BOMBERMAN'in text
    assert P.files(ROOT/'extra_characters/Bomberman')==before
    assert P.guard(a.package)['files']==checked['files']==P.files(space/'extra_characters/Bomberman')
    assert (ROOT/'src/InputDelay.asm').read_bytes()==(space/'src/InputDelay.asm').read_bytes()==delay
    receipt=dict(schema='bomberman-playtest-feedback-private-compiled-v1',fighter_id=match[1],
        rom=str(capture/'ssb64asm_extra.z64'),rom_sha256=P.sha((capture/'ssb64asm_extra.z64').read_bytes()),
        symbols=str(capture/'symbols.log'),symbols_sha256=P.sha((capture/'symbols.log').read_bytes()),
        source_package=str(a.package),source_inputs_SHA256={n:P.sha(b)for n,b in checked['files'].items()},
        canonical_package_unchanged=True,canonical_InputDelay=True,started_UTC=started.isoformat(),
        completed_UTC=datetime.now(timezone.utc).isoformat(),installed=False,native_gameplay_pass=False)
    P.write(capture,'build.json',P.encoded(receipt));print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
