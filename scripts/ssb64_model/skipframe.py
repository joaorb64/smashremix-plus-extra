"""The first frame the game never draws (decomp ftMainSetStatus + ftMainPlayAnimEventsAll).

ftMainSetStatus already plays frame 0 of a status' animation; most status functions then call
ftMainPlayAnimEventsAll again before anything is drawn, so the first frame on screen is anim 1.
An animation whose first pose matters is exported with that pose twice (f1, f1, f2, ...): then
anim frame N shows pose N (Ultimate's script frame N). add() does that to a Blender action, and
while it is locked, every export writes frame 0 as a copy of frame 1 (lock()).

SKIPPED: the shared actions whose status function plays the extra frame (every shared action is listed,
with its function, in docs/first-frame-actions.md). A character's own specials depend on its code
(jal 0x800E0830), not listed.
"""
SKIPPED = set('''
    Revive1 Revive2 Walk1 Walk2 Walk3 Dash Turn Crouch CrouchEnd DamageHigh1 DamageHigh2
    DamageHigh3 DamageMid1 DamageMid2 DamageMid3 DamageLow1 DamageLow2 DamageLow3 DamageAir1
    DamageAir2 DamageAir3 DamageElec1 DamageElec2 DamageFlyHigh DamageFlyMid DamageFlyLow
    DamageFlyTop DamageFlyRoll Tornado Barrel EnterPipe CeilingBonk DownForwardD DownForwardU
    DownBackD DownBackU DownAttackD DownAttackU CliffCatch CliffQuick CliffSlow LightItemPickup
    HeavyItemPickup ItemDrop ItemThrowDash ItemThrowF ItemThrowB ItemThrowU ItemThrowD
    ItemThrowSmashF ItemThrowSmashB ItemThrowSmashU ItemThrowSmashD ItemThrowAirF ItemThrowAirB
    ItemThrowAirU ItemThrowAirD ItemThrowAirSmashF ItemThrowAirSmashB ItemThrowAirSmashU
    ItemThrowAirSmashD HeavyItemThrowF HeavyItemThrowB HeavyItemThrowSmashF HeavyItemThrowSmashB
    BeamSwordNeutral BeamSwordTilt BeamSwordSmash BeamSwordDash BatNeutral BatTilt BatSmash
    BatDash FanNeutral FanTilt FanSmash FanDash StarRodNeutral StarRodTilt StarRodSmash
    StarRodDash RayGunShoot RayGunShootAir FireFlowerShoot FireFlowerShootAir ShieldOn ShieldOff
    RollF RollB ShieldBreak Grab ThrowF ThrowB CapturePulled InhalePulled EggLayPulled
    FalconDivePulled ThrownDonkeyUnk ThrownDKPulled ThrownMarioBros ThrownFoxFStart ThrownDK
    Thrown1 Thrown2 Thrown3 ThrownFoxB Jab1 Jab2 FTiltHigh FTiltMidHigh FTilt FTiltMidLow
    FTiltLow AttackHi3F UTilt AttackHi3B DTilt FSmashHigh FSmashMidHigh FSmash FSmashMidLow
    FSmashLow USmash DSmash AttackAirN AttackAirF AttackAirB AttackAirU AttackAirD
'''.split())


def skipped(labels):
    """labels: an action's 'n64_actions' ('Jab1, FSmash') -> those that skip frame 0."""
    return [a for a in (x.strip() for x in str(labels or '').split(',')) if a in SKIPPED]


def add(act):
    """Every key one frame later and the first pose held at 0; the action stays locked."""
    import keyreduce as KR
    if act.get('n64_skip_frame'):
        return
    for fc in KR.action_fcurves(act):
        points = list(fc.keyframe_points)
        if not points:
            continue
        first = fc.evaluate(0)
        for kp in reversed(points):
            kp.co.x += 1
            kp.handle_left.x += 1
            kp.handle_right.x += 1
        fc.keyframe_points.insert(0, first, options={'FAST'}).interpolation = 'LINEAR'
        fc.update()
    if act.use_frame_range:
        end = act.frame_end
        act.frame_start, act.frame_end = 0, end + 1
    m = act.pose_markers.new('never drawn')
    m.frame = 0
    act['n64_skip_frame'] = True
    act['n64_skip_lock'] = True


def lock(act, vals):
    """vals {bone: {track: per frame}}: frame 0 := frame 1 while the action is locked."""
    if act.get('n64_skip_frame') and act.get('n64_skip_lock'):
        for tracks in vals.values():
            for xs in tracks.values():
                if len(xs) > 1:
                    xs[0] = xs[1]
