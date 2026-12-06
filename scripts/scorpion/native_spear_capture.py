"""Strict matching-capture inputs for the real spear contact observation."""
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_capture(capture, rom, symbols):
    capture,rom,symbols=map(lambda p:Path(p).resolve(),(capture,rom,symbols))
    build_path=capture/'build.json'
    build=json.loads(build_path.read_text(encoding='utf-8'))
    if build['character']!='Scorpion' or Path(build['rom']).resolve()!=rom or Path(build['symbols']).resolve()!=symbols:
        raise ValueError('Requires the actual matching scoped Scorpion capture')
    if sha(rom)!=build['rom_sha256'] or sha(symbols)!=build['symbols_sha256']:
        raise ValueError('Captured ROM/symbol bytes differ')
    index=capture/'source-inputs.json';inputs=json.loads(index.read_text(encoding='utf-8'))
    if sha(index)!=build['source_inputs_sha256']:
        raise ValueError('Captured full source-input inventory differs')
    actual={p.relative_to(capture/'inputs').as_posix():sha(p) for p in (capture/'inputs').rglob('*') if p.is_file()}
    if actual!=inputs:
        raise ValueError('Actual full captured source inputs differ')
    if sha(capture/'inputs/source-manifest.json')!=build['source_manifest_sha256']:
        raise ValueError('Captured source manifest differs')
    return dict(build_json_sha256=sha(build_path),source_inputs_sha256=sha(index),
                source_manifest_sha256=build['source_manifest_sha256'],physical_inputs=len(inputs))


def size_seed(path,rom,symbols,begin,end):
    report=json.loads(Path(path).read_text(encoding='utf-8'))
    if report['schema']!='scorpion-native-animation-size-table-v1' or not report['pass_all']:
        raise ValueError('Actual native matching size scan required')
    if report['rom_sha256']!=sha(rom) or report['symbols_sha256']!=sha(symbols):
        raise ValueError('Animation size scan belongs to a different capture')
    if (report['segment_begin'],report['segment_end'])!=(begin,end) or end<=begin or (end-begin)%12:
        raise ValueError('Animation size scan table extent differs')
    data=bytes.fromhex(report['native_size_table_hex'])
    if len(data)!=end-begin or report['fighter_count']!=len(data)//12 or hashlib.sha256(data).hexdigest()!=report['native_size_table_sha256']:
        raise ValueError('Actual native size table bytes/count differ')
    return data
