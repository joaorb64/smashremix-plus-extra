"""Exact original C33 proof transport; downstream adoption remains separately gated.

This module never edits the frozen C33 contract or discovers historical files.
Decoded source proofs remain original objects passed to C33.validate_base.
"""
import base64
import hashlib
import json
import zlib

BASE_SCHEMA = 'rodman-owned-defensive-crouch-source33-active20-v1'
SCHEMA = 'rodman-c33-public-source-envelope-v1'
CODEC = 'zlib-rfc1950-level9-mem9-fixed-v1'
BASE_SIZE = 16058201
BASE_SHA = 'beddbbbd7f58835cf597bca5b0071140aefba13c951c710773d7dfbe22deb419'
COMPRESSED_SIZE = 1013550
COMPRESSED_SHA = 'a657328a22297072022bdb5c8df8f939e37adecfb022c25643dd1bed45c740b4'
SOURCE_AUTHORITY = 'f0a55b59fde09437de0d5d852dde0bfa7a52a405a95a92692e9e28761974af69'
# Set only after the actual full run and independent root coverage review.
NATIVE_SHA = '8c0849dacc6d77c60acee22d9f9f635e9b5abf312edd8e2547ee63c62eb7d10d'
ROOT_REVIEW_SHA = 'ff431cb60384305b932a8a2359bfc772a966cf73832e779611ed75b6f0204c21'
MAX_REVIEW = 1048576
MAX_ENVELOPE = 4*((COMPRESSED_SIZE+2)//3)+4*((MAX_REVIEW+2)//3)+16384


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'Duplicate JSON key: '+key)
            result[key] = value
        return result
    def finite(value):
        raise ValueError('Nonfinite JSON constant: '+value)
    require(type(raw) is bytes, 'Exact UTF-8 RAW bytes required')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_constant=finite)


def b64(raw):
    return base64.b64encode(raw).decode('ascii')


def unb64(value, limit):
    require(type(value) is str and value.isascii() and len(value) <= 4*((limit+2)//3),
            'Invalid or oversized base64 payload')
    raw = base64.b64decode(value, validate=True)
    require(len(raw) <= limit and b64(raw) == value, 'Noncanonical or oversized base64 payload')
    return raw


def base_object(raw):
    require(len(raw) == BASE_SIZE and digest(raw) == BASE_SHA, 'Original C33 RAW identity differs')
    obj = read_json(raw)
    require(type(obj) is dict and obj.get('schema') == BASE_SCHEMA, 'Original C33 schema required')
    return obj


def pack_base(raw):
    base_object(raw)
    c = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=15, memLevel=9, strategy=zlib.Z_FIXED)
    compressed = c.compress(raw)+c.flush(zlib.Z_FINISH)
    require(len(compressed) == COMPRESSED_SIZE and digest(compressed) == COMPRESSED_SHA,
            'Pinned original compressed representation differs')
    return dict(codec=CODEC, raw_size=BASE_SIZE, raw_sha256=BASE_SHA,
                compressed_size=COMPRESSED_SIZE, compressed_sha256=COMPRESSED_SHA,
                base64=b64(compressed))


def unpack_base(payload):
    require(type(payload) is dict and set(payload) ==
            {'codec', 'raw_size', 'raw_sha256', 'compressed_size', 'compressed_sha256', 'base64'},
            'Wrong compressed-source schema')
    require(payload['codec'] == CODEC and type(payload['raw_size']) is int and
            payload['raw_size'] == BASE_SIZE and payload['raw_sha256'] == BASE_SHA and
            type(payload['compressed_size']) is int and payload['compressed_size'] == COMPRESSED_SIZE and
            payload['compressed_sha256'] == COMPRESSED_SHA, 'Compressed-source identity differs')
    compressed = unb64(payload['base64'], COMPRESSED_SIZE)
    require(len(compressed) == COMPRESSED_SIZE and digest(compressed) == COMPRESSED_SHA,
            'Compressed RAW identity differs')
    d = zlib.decompressobj(wbits=15)
    raw = d.decompress(compressed, BASE_SIZE+1)
    require(len(raw) == BASE_SIZE and d.eof and not d.unused_data and not d.unconsumed_tail,
            'Invalid, trailing or oversized compressed source')
    base_object(raw)
    return raw


def complete_pins():
    for value in (NATIVE_SHA, ROOT_REVIEW_SHA):
        require(type(value) is str and len(value) == 64 and
                all(c in '0123456789abcdef' for c in value), 'Actual native/root review remains pending')


def review_object(raw):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_REVIEW and digest(raw) == ROOT_REVIEW_SHA,
            'Actual compact native review differs')
    obj = read_json(raw)
    require(type(obj) is dict, 'Compact review must be an object')
    return obj


def encode_envelope(base_raw, review_raw):
    complete_pins()
    review_object(review_raw)
    obj = dict(schema=SCHEMA, source_authority_sha256=SOURCE_AUTHORITY,
               full_native_sha256=NATIVE_SHA, source_base=pack_base(base_raw),
               native_review=dict(raw_size=len(review_raw), raw_sha256=ROOT_REVIEW_SHA, base64=b64(review_raw)))
    raw = (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode('ascii')
    require(len(raw) <= MAX_ENVELOPE, 'Oversized source envelope')
    return raw


def validate_envelope(raw):
    complete_pins()
    require(type(raw) is bytes and len(raw) <= MAX_ENVELOPE, 'Invalid or oversized source envelope')
    obj = read_json(raw)
    require(type(obj) is dict and set(obj) ==
            {'schema', 'source_authority_sha256', 'full_native_sha256', 'source_base', 'native_review'} and
            obj['schema'] == SCHEMA and obj['source_authority_sha256'] == SOURCE_AUTHORITY and
            obj['full_native_sha256'] == NATIVE_SHA, 'Wrong public source-envelope authority')
    base_raw = unpack_base(obj['source_base'])
    record = obj['native_review']
    require(type(record) is dict and set(record) == {'raw_size', 'raw_sha256', 'base64'} and
            type(record['raw_size']) is int and 0 < record['raw_size'] <= MAX_REVIEW and
            record['raw_sha256'] == ROOT_REVIEW_SHA, 'Wrong compact native-review record')
    review_raw = unb64(record['base64'], MAX_REVIEW)
    require(len(review_raw) == record['raw_size'], 'Compact review length differs')
    return dict(source_base=base_object(base_raw), source_base_raw=base_raw,
                native_review=review_object(review_raw), native_review_raw=review_raw,
                envelope=obj, review_semantics_checked=False, public_approval=False)
