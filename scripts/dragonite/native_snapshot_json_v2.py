"""Strict read-only native-graph representation bridge, without projection."""
import json


def normalize_native_graph(observed, *, expected_count):
    if not isinstance(observed,dict) or not isinstance(observed.get('nodes'),dict):
        raise ValueError('Actual native graph/nodes must be complete dictionaries')
    nodes=observed['nodes'];keys=list(nodes)
    if (type(expected_count) is not int or not 1<=expected_count<=37 or len(keys)!=expected_count or
            any(type(k) is not int or not 0<=k<37 for k in keys) or len(set(map(str,keys)))!=len(keys)):
        raise ValueError('Actual native node keys/count are malformed, mixed, duplicate or out of ABI')
    present=observed.get('present_game_joints')
    if (not isinstance(present,list) or any(type(k) is not int for k in present) or
            len(present)!=expected_count or len(set(present))!=expected_count or
            present!=sorted(keys) or 0 not in nodes):
        raise ValueError('Actual native full present-node list/cardinality differs')
    for row in nodes.values():
        if not isinstance(row,dict):
            raise ValueError('Actual native node record must be a dictionary')
        for field,count in (('local_TRS_words',9),('native_local_matrix_words',16)):
            values=row.get(field)
            if (not isinstance(values,list) or len(values)!=count or
                    any(type(v) is not int or not 0<=v<=0xFFFFFFFF for v in values)):
                raise ValueError('Actual native channel/matrix words must retain exact uint32 type/count')
        for field in ('flags','FTParts_flags','native_transform_mode','native_transform_aux_word'):
            value=row.get(field)
            if type(value) is not int or not 0<=value<=0xFFFFFFFF:
                raise ValueError('Actual native scalar word type changed')
        for field in ('parent','child','next','prev'):
            value=row.get(field)
            if value is not None and value!='GObj-root' and (type(value) is not int or value not in nodes):
                raise ValueError('Actual native node link type/ownership changed')
    # Values and every field are retained. JSON changes only representation of
    # integer dictionary keys. NaN/Infinity/unsupported objects are errors.
    result=json.loads(json.dumps(observed,allow_nan=False))
    if len(result['nodes'])!=expected_count or set(result['nodes'])!={str(k)for k in keys}:
        raise ValueError('Read-only graph serialization lost or merged native nodes')
    return result
