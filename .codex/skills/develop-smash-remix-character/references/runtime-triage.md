# Character model crash triage

Keep these compatibility layers aligned:

1. main and character relocation chains;
2. skeleton joint count/topology and every animation source;
3. hidden/withheld-part roots, parents, and joint kinds;
4. hurtboxes, shield pose, skipped-parts flags, and auxiliary pointers.

A later crash after correcting relocation metadata is progress, not proof that
the model is valid. Map the faulting PC in a matching decomp and identify the
data field being consumed. For example, a fault in
`ftMainUpdateHiddenPartID` points to main/model hidden-part incompatibility,
not menu pose selection.

Change one compatibility layer at a time and record the fault PC, virtual
address, active binary hashes, and metadata offsets. Revert failed shared-code
experiments immediately. Prefer a matched native donor pair as the gameplay
baseline while custom visual work proceeds separately.
