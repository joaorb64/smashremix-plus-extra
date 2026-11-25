# Skellington authoring guide

The editable source is **`skellington.blend`**. It contains the fitted Kingdom
Hearts II model, packed textures, the native `HumanoidRig`, ordinary/held/scary
head displays and 63 supported Actions, including the returned Mac animation
pass, revised airborne/presentation performances and PC defensive starters.
Use **Blender 5.2.x**.

The latest [smash/throw pass](../../docs/skellington-smashes-throws-2026-11-23.md)
adds dramatic smash animations, correct knee bending, a two-sided low sweep and
the wrapping spin for back throw. The [direction correction](../../docs/skellington-throw-direction-2026-11-24.md)
fixes the forward/back launch signs while preserving those animations.
The user's first Mac animation pass remains
integrated. The earlier
[PC performance and voice pass](../../docs/skellington-performance-2026-11-22.md)
records the airborne/acting and audio work completed on this PC; no Mac work
is required.
The earlier [polish handoff](../../docs/skellington-polish-2026-11-22.md) is
retained as a historical kit and ownership record.
Live gameplay acceptance belongs to the user's manual emulator test. See the
latest [gameplay tuning record](../../docs/skellington-gameplay-tuning-2026-11-22.md),
current [return integration record](../../docs/skellington-animation-return-2026-11-21.md)
and historical [first-pass validation](../../docs/skellington-validation.md).

## Open and animate

1. Open `skellington.blend`, select `HumanoidRig` and enter Pose Mode.
2. Use bones in the **Pose** collection. The hidden **Runtime compatibility**
   collection is intentional; keep those bones fixed.
3. Select an Action beginning `SKELLINGTON_` in the Action Editor. The scene runs
   at 60 FPS. Loop contracts are recorded in `animation_sources.json`; the
   handoff kit's `ACTION_GUIDE.txt` lists every range and loop.
4. Edit bone rotations and allowed pelvis movement. Keep bone names, hierarchy,
   rest transforms and armature/mesh object transforms unchanged. Do not key
   bone scale, translated limb joints, object visibility, materials or shape keys.
5. Preserve Action pose marker names. They control exported hit/release windows.
   Keep markers before the final frame and close loops on their initial pose.
6. Save the `.blend`, then export/build with the command below. Builds read the
   saved source; they do not rerun the one-time fitting or animation scripts.

The `.blend` is self-contained. If you choose to edit on a Mac later, use the
same Blender series and return the saved file. No rigging, image relinking,
assembly edits or Mac ROM build is needed.

## Current choreography

| Category | Actions / behavior |
| --- | --- |
| Movement | Returned 160-tick marionette idle and corrected 44-tick strut; expressive jump/double-jump and backward variants, soft landings, restrained helpless fall. Run, dash, braking and turns retained. |
| A attacks | Three-hit punch/kick jab, dash attack, five forward-tilt angles, up/down tilt, three forward-smash angles, up/down smash, five aerials and their landing clips. |
| Smashes | Chambered long kick with corrected knee; rising uppercut with low pickup; low full-turn down smash that sweeps front and rear with one hit per opponent. |
| Neutral B | Original throw motion; descending skull bounces from the floor. Take at 8, release at 24, restore at 46; finish at 60. Projectile rolls forward every 12 ticks per full turn. |
| Up B | Burning-scarecrow pose and two full body turns; launch at 8, hit window 8–22, then helpless fall. |
| Down B | Lunging claw scare with a separate angry, open-jaw skull during ticks 15–29; head contact plus lower fright reach share one damaging window and one hit per target. |
| Throws | Forward/back share the ballroom hold and full pirouette; release at tick 26 in the selected direction, then theatrical recovery. |
| Taunt | 156-tick skull-in-hand soliloquy and bow. Head held during 20–111; restored at 112. No projectile. |
| Presentation | Smoke/bow entrance, select flourish, theatrical victory and polite losing clap; custom portrait, skull stock icon and bat-bow-tie emblems. |
| Support poses | Crouch, shield transitions/body, rolls and post-Up-B fall/landing starters, retaining native defensive movement and timing. |

Get-up/ledge attacks and ordinary lifecycle animations
remain inherited. Impact sounds and fire effects use verified existing
resources. Short Skellington game clips supply attacks/hurt/KO; the full-name
announcer call is explicitly synthetic offline speech. The donor crowd call
stays muted. See `audio_sources.json` for provenance and hashes.
The scare-only expression uses separate geometry and native flat colors, leaving
the normal/held head and all eight packed textures unchanged. Gameplay balance
and effect readability still require the user's manual test.

`animation_sources.json` binds the source Actions to game slots. `profile.json`
owns the native 26-joint contract; `HumanoidRig` is a format name, not a leftover
character identity. Generated `.bin`, `model_data.asm` and `moves_data.asm` files
come from the saved source and are installed together. Never hand-patch them.

The normal head disappears only during the take/throw window. The held head
appears on the right hand; the ordinary head returns independently of projectile
lifetime. Release at 24 plus the 36-tick projectile lifetime means expiry at 60;
the ordinary head returns at its authored marker 46. A centered display wrapper
reuses the normal head geometry while keeping collision aligned during rolling
and reflection. Fright uses a static enlarged mesh instead of bone scale.
The preview helper follows the same Action marker intervals. Native fire and
hit particles are not simulated by the Blender previews.

## Export, build and preview

From the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/build-skellington.ps1
```

The local build uses the existing locked environment, the verified `original.z64`
donor and local vanilla `ssb.rom` under `smashremix/roms/`. It never installs,
upgrades or relocks packages. A fresh checkout needs the pinned submodule,
Blender 5.2.x, those local ROM inputs and the dependencies from `Pipfile.lock`.
The original donor hash is
`CF2E1875A9B136975E03799FEB1EF38D1C351EC153017CE077E3092C72627846`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' --background --disable-autoexec extra_characters/Skellington/skellington.blend --python-exit-code 1 --python scripts/skellington/render_preview.py -- --output-dir artifacts/skellington/previews --slots IDLE,NSP_GROUND,USP_GROUND,DSP_GROUND,THROW_F --facings three-quarter,right --sheet
```

Use `--slots MELEE --contact-only --sheet` for attack contact poses, or
`--motion-sequence --frame-step 2 --slots RUN` for a full loop sequence. Previews
do not save the scene. Build manifests retain the exact ROM, symbols, source
hashes and logs under ignored `artifacts/skellington/`.

## Source provenance and one-time preparation

The requested [Models Resource asset 284121](https://models.spriters-resource.com/playstation_2/kh2/asset/284121/)
is Jack Skellington from Kingdom Hearts II for PlayStation 2, ripped by
**Roxas358**. Its readme says credit is not required; provenance is retained here.
Source ZIP SHA-256:
`385b66dd3534ec2309d87a8994dfc9b3c5453da71ef3359e75ed7038c51cbadb`.

The supplied SMD provides 3,013 triangles and 246 reference nodes. Its body,
finger, face and coat weights are used to fit rigid regions to the existing
26-joint rig. Finger/face/coat bones are not added to the game skeleton.
`scripts/skellington/import_model.py` records fitting, joint caps and the fixed
held/scary alternatives. The companion OBJ confirms that SMD V coordinates
must be inverted. `prepare_textures.py` uses the locked Pillow dependency to
prepare two 128×64 atlases as eight packed 64×32 RGBA16 tiles.
`create_actions.py` records the initial choreography. These are one-time
authoring tools; rerunning them is not the normal edit/build workflow.
`import_animation_return.py` records the audited Action-only import, and
`create_scare_head.py` records the new scare expression. The saved `.blend` owns
the current animation/asset edits; do not regenerate the initial Actions.

The foundation rig comes from `16aeaa2`, with the required export improvements
carried over from Boris. The repository itself branches from updated upstream
`main` at `62fef3b` and uses its pinned native submodule `5e04fe7`. The main
checkout's Gengar development merge was excluded after its Gengar-only submodule
hooks prevented an independent character build. Boris and the separate Humanoid
checkout remain independent.
