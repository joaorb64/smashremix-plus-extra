# Bomberman attached source sprites

Coordinator adoption draft; no package files are modified by these helpers.

`make_resource.py --profile artifacts/bomberman/native_fit/Bomberman/profile.json
--out artifacts/bomberman/sprite-resource-draft` emits a 3,592-byte native
resource containing the supplied hand and helmet-ball triangles/UVs and original
34x34 `Balls.png`. All six source triangles are retained. An orthonormal plane
coordinate change centers each camera-facing quad. Attachment centers use the
fitted 25-joint profile, 72-degree arm fit and scale85. Descriptor indices6/12/8
become fighter game-joint indices10/16/12.

Install resource as `Character.BOMBERMAN_file_7_ptr`, internal relocation
head0x14, external sentinel0x3FFFC; no item/weapon footer is needed. Header0x10
contains three0x20-byte rows: game joint, relocated DL pointer, local centerXYZ,
descriptor index, texture width, texture height. Header magic424D5350, count3,
byte size and rows offset0x10 are plain scalar words.

Include `BombermanSprites.asm` once. Call `BombermanSprites.ensure_` with the
fighter GObj from the initial-script wrapper, then restore that wrapper's stack
and tail-jump to Mario's original table entry0x800D7DCC. Initial-script entries
are internal switch labels in `ftManagerInitFighter`, not callable functions;
0x800D7F0C includes its caller's epilogue and must never be invoked by `jal`.
The original ROM table entry at0xAB294 and actual native switch instructions
were read directly. Compose
`BombermanSprites.on_action_changed_` with Bomberman's existing action-change
callback (a0=FTStruct). Do not overwrite another owned callback. Remove the
same six source sprite triangles from the static body after adoption, retaining
them in the editable scene with a documented export exclusion.

Each native GObj has its own DObj and three XObjs:0x4F attachment-world copy,
0x12 center offset,0x2C camera-facing MVP. These are the engine's existing
effect/shield matrix functions; no shared renderer is patched. Owner membership
is checked before dereference. There are no global handles. Inventory uses the
live native link13 list. Own unanimated DObj.anim_frame (0x7C) stores raw owner
FTStruct identity; no animation callback may be installed on these DObjs.
Every update/draw reacquires current joints and resource DL, checks three matrix
kinds, and suppresses graphics for invisible/hidden/debug-mode/cloaked owners.
Only run callbacks destroy an orphan; display callbacks skip invalid input.
Native allocation rollback ejects just the newly created GObj.

Known qualification requirements: compile the adopted code, execute native
constructor/draw/partial-allocation/owner-reuse/removal controls, and inspect
front/side/opposite-facing and menu/gameplay views. Native allocator exhaustion
can enter the engine's fatal path before returning; postcall null checks do not
turn that fatal engine condition into a recoverable result. Cloak suppression is
fully hidden, not a claimed native fade; electric/fog/magnify interactions still
need compiled and live review. This draft is not a passed runtime candidate.

Primary implementation references:

- [Fighter constructor](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftmanager.c)
- [Fighter parts setup and native attachment matrix0x4F](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/lb/lbcommon.c)
- [Native matrix0x2C and draw cache](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/sys/objdisplay.c)
- [Native GObj/DObj/XObj construction and destruction](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/sys/objman.c)
- [Fighter renderer: no-FTParts children are transformed but not drawn](https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/ftdisplaymain.c)

The fighter descriptor loader tests only0x8000, so generic descriptor billboard
bits0x1000/0x2000/0x4000 do not select a fighter billboard. Appending0x2C directly
to a fighter's0x4B transform also loses inherited scale because0x4B does not
maintain `gGCScaleX`. The separate attachment path preserves the fighter ABI.

`tests/test_bomberman_sprite_runtime.py` prepares11 compiled lifecycle tests
with adversarial o32 caller-register/argument-home-slot clobbers, live-list
ownership, constructor rollback, joint/resource reacquisition and hidden/cloak
controls. Its native allocation/list/XObj/draw APIs are declared fixture
boundaries. Until run against an explicit matching capture, these tests provide
no execution receipt. Coordinator command under the existing resource lease:

```
.venv/Scripts/python.exe tests/test_bomberman_sprite_runtime.py --rom <ROM> --symbols <symbols.log> --out <report.json>
```

Alternatively discovery uses `BOMBERMAN_SPRITE_ROM` and
`BOMBERMAN_SPRITE_SYMBOLS`; absent capture variables explicitly skip the class.
The generated JSON identifies actual ROM, symbols and fixture hashes and keeps
native billboard math/full scheduling/live gameplay outside its claims.
