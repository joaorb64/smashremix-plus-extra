# Dragonite native32 observer schema correction

The actual high-detail native9 V3 job closed exit1 after8.2 seconds. Receipt
`16d40570…` retains zero rows and zero packed,float-local or basis queries.
The real constructor and loader returned to800E78A8, then the observer raised
KeyError for `motion_flags`. This is a Python observer-schema failure, not a
claimed native instruction fault. The before-finally context preserves
PC800E78A8/RA800E7808 and the real register/read/write history.

The existing shared reader `constructor_loader_fixture.py:95–98` returns
`motion_flags` under `graph`; its value comes from the actual FP+0x198 read.
The old fixture accessed the nonexistent top-level field. A named fixtureV3
changes only `loaded['motion_flags']` to `loaded['graph']['motion_flags']`.
The equality guard still requires actual8; no flag, byte, status, mode, clock,
NULL state or result is supplied or changed.

Named probeV4 changes only its imports to fixtureV3 and contractV4. Every
probe function AST is exact V3. ContractV4 changes only the future native9
producer filename expected by its full-budget gate; all function ASTs match
after that one filename normalization. Fixture functions match after the
single dictionary-path normalization. Source578, source review, native32
export, four source movies/root review and their literal hashes stay exact.

The original117-helper/1194-input freeze, original archives and failed receipt
are preserved. The new120 closure includes the three proposed named helpers
and adds the old readiness plus actual failure as current inputs. Root must
review the real failure, adopt the new files and seal that review before fresh
high/low commands. No old failed result is relabeled or counted as native9.

Each fresh native9 still requests7065 direct packed queries,7065 direct
float-local queries and216 weighted-basis observations under the real ordinary
flags8/30-script constructor/loader/player. Scalar1e-4,world2 and Size1.25 once
stay unchanged. Nine rows cover only Idle0..2; they are not Walk or loop proof.
Both native9 positives, paired review, full578 and budget pins remain None.
The unchanged full-budget formula waits for actual paired peak-row timings,
factor>=4 and explicit prefix/Walk/second-loop uncertainty. No fixed full-run
timeout or full eight-movie rerun is added here.

The worker performed only schema inspection, byte hashing, named-file
composition and AST checks. No native, source save, export, render, test,
process, install or build was executed for this transition. Native/GPU and
functional acceptance remain separate.
