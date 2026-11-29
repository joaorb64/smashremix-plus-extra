"""Real captured75 gates; six retained tilt intents plus three complete gates."""
import numpy as np
from scripts.rodman import tilt_capture_checks as TILT
from scripts.rodman import crouch_native_checks_v2 as OWN
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.rodman.kit_native_fixture import body_pose


def constructors(case):
    resources=[dict(group='actual_compiled_File',**row)for row in case.context.resource_rows]
    case.assertEqual(len(resources),23)
    case.assertEqual((len(case.context.binding_rows),len(case.context.tilt_rows),len(case.context.crouch_rows)),(12,6,4))
    TILT.constructors(case)
    case.rows[:0]=resources
    case.assertEqual(len(case.rows),35)


def all_compiled_clips_and_bindings(case):
    x=case.player
    case.assertEqual(len(x.tracks),20)
    bindings={**case.context.binding_rows,**case.context.tilt_rows,**case.context.crouch_rows}
    case.assertEqual(len(bindings),22)
    for slot,row in x.proof['animations'].items():
        action=next(a for a,r in bindings.items()if r['slot']==slot)
        c=case.fixture(action)
        duration=case.context.manifest['animations'][slot]['report']['duration_ticks']
        for tick in range(duration+1):
            if tick:x.advance(c,callbacks=False)
            if tick not in (0,1,duration):continue
            expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(tick))for i in range(25)])
            error=float(np.abs(np.asarray(body_pose(c))-expected).max());case.assertLessEqual(error,1e-4)
            actual_file=case.context.files['RODMAN_ANIM_'+slot]
            case.assertEqual(c.current['file'],actual_file)
            case.rows.append(dict(group='actual_compiled_clip_body',slot=slot,tick=tick,
                actual_File=actual_file,actual25_TRS_error=error,actual_payload_sha256=row['sha256']))
    for action,row in bindings.items():
        case.assertEqual(row['file'],case.context.files['RODMAN_ANIM_'+row['slot']])
        case.rows.append(dict(group='actual_compiled_parameter_binding',**{k:v for k,v in row.items()if k!='binary'}))
    case.assertEqual(len(case.rows),82)


def crouch(case):
    OWN.crouch_constructor_input_body_end(case)
    case.assertEqual(len(case.rows),482)


def hand_and_own11(case):
    OWN.source_hand_and_own11(case)
    case.assertEqual(len(case.rows),258)
