# Native stale-state fixture successors

The failed Mises709.0s full input run and Rodman338.3s corrected-input smoke
both reached the fifth stale entry. Their old source/captured fixtures mapped
20 bytes starting at battle+0x7C: four bytes of index and only four entries.
The actual native record needs24 bytes: index plus five four-byte entries.

[SCPlayerData](https://raw.githubusercontent.com/vetritheretri/ssb-decomp-re/master/src/sc/sctypes.h)
declares the index and five pairs of16-bit attack/motion IDs.
[ftParam initialization and staling](https://raw.githubusercontent.com/vetritheretri/ssb-decomp-re/master/src/ft/ftparam.c)
clear all five and select entry4 when the index is0. The actual saved ROM
corroborates this with EA4B8 `24060004`. No larger RAM region is introduced.

Character-local successors use separate battle bases (Mises81708000 and
Rodman81706000). They run guarded native initializer register setup and the
selected queue tail7D78 through its real return, verifying one native word
store plus ten halfword stores. The preceding unrelated place/mode hook is
outside this selected initialization service; no complete match initialization
is claimed. Existing independent controlled inputs remain actor-port0,
game_type0/non-team. Actual1P-stat code compares game type5. No expected
fighter callback, ready/buffer state, pose or postclock is assigned.

Native get/enqueue/damage functions must be untrapped. Rodman's successor
removes its previously declared return-fresh damage service. The short controls
exercise empty-queue fresh, native enqueue, different-motion staling, the
same-motion exemption and native8Ã¢â€ â€™6 damage. Separate fresh actors then execute
Mises's three first-combo/finite paths or Rodman's true low-hand constructor and
first own11 hit. These are bounded component proofs, not full input/contact or
compiled qualification.

Mises source/captured successors include the environment log in their strict
snapshot metadata, retaining independent clone RAM/register/FPR/HI/LO/condition
and mutable-history checks. Physical own11 functions, source geometry, motion
timing, numerical bounds and full counts remain unchanged. The victim helper
does not remap the stale record; it inherits the actor's initialized environment.
Both source and captured20-byte mappings were found and replaced only in new
files. Original110/112, executed124/202 and both actual failures remain exact.

Fresh producers require the actual short witness, then a new same-helper smoke,
then a fresh complete full run. Prior8a smoke and the225-body/236-crouch partial
results remain narrow historical evidence. They are never unioned into a pass.
All future full/contact/captured/production pins remain unset. No worker native,
export, install or build job was run.

## Actual Mises short witness

The new128-helper witness completed206.0s with exit0. Four actual stale controls
pass: empty queue1, queued different-motion0.75, same-motion1, damage8â†’6. Three
fresh actors also pass first-jab no-tap23 updates, tap13 thirteen updates and
finite active-tap/release Jab2. Receipt
`artifacts/mises/attacks-20261128/stale-combo-witness-v1/native-stale-combo-witness.json`
SHA256 `2bc818e77d5aee8d4d919ad9159bd9b7799c405705d982edd76389fdd29dbe4f`.
All128 current/archive helpers and202 inputs remain exact after execution.
The separate root review accepts only these bounded controls. Fresh9/full450,
physical contacts, captured42 and production qualification still require new
same-helper complete runs. Rodman short witness is running separately.

Rodman typed243 smoke subsequently passed359.2s/exit0. Receipt864bd23d
contains236 crouch constructor/input/body/end/Wait and7 hand/Size/own11 rows;
all86helpers307inputs remain exact. The fresh full1690 then failed210.7s
while parsing an original clip's entry event: unmapped audio device800269C0.
This is a separate bounded AV service gap, not a stale-state pass or native
full qualification. Preserve the full failure and fix source/captured AV
service with actual caller/resource guards, followed by a short20clip entry
witness before a fresh complete replay.
