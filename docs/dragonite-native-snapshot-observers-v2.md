# Read-only native snapshot key correction

The old witness77a, audit5b545014 and renderer53f68391 stay exact. Before their
native execution, static review found that the existing constructor reader
builds `nodes[game]` with integer game IDs, while preserved JSON snapshots have
string keys. Direct dictionary comparison would reject identical native state.
The old V1 native paths are held; no failed native execution is invented.

New V2 successors add only strict read-only snapshot normalization. All31 nodes,
every original field, exact nine TRS words and sixteen cached matrix words stay
in the comparison. Integer→JSON string keys are the representation change.
`allow_nan=False` rejects nonfinite values. Malformed, mixed, duplicate-normalized
or out-of-range keys, wrong counts, inconsistent present-node lists and changed
native scalar types are rejected. No native memory, matrix mode, clock, flag,
channel, LUT or point result changes.

The source evidence is existing `constructor_fixture_v3.py:snapshot`: its
pointer map comes from `range(37)` and it writes `nodes[game]`. The actual
preserved first-failure JSON has31 string-key nodes. Cheap representation tests
use that same full snapshot, without executing native code. All24 negative
key/cardinality/field/word/scalar/nonfinite controls reject. After removing only
the added normalization expressions, every original function AST is identical;
all original native execution and safety comparisons remain present.

The new native24 witness remains unexecuted, as do x2 emission, native785 and
eight views. Their positive pins stayNone. Original68/70/71 maps and archives,
the first6s native failure and original source/model are preserved.
