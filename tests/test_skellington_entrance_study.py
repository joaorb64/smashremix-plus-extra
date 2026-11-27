"""Uninstalled hill geometry/resource contracts, no Blender or ROM mutation."""
from collections import Counter
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as original
from scripts.skellington import refine_entrance as refined
from scripts.skellington import diagonal_entrance as diagonal
from scripts.skellington import forward_entrance as forward


class CurledHillStudyContracts(unittest.TestCase):
    def setUp(self):
        self.old=(original.body_arc,original.hill_vertices,original.PROP_CLEAR_MODE)

    def tearDown(self):
        original.body_arc,original.hill_vertices,original.PROP_CLEAR_MODE=self.old

    def test_solid_original_prop_is_closed_and_walk_stays_before_vertical_curl(self):
        vertices=refined.hill_vertices(0);faces=original.hill_faces()
        counts=Counter(tuple(sorted((f[i],f[(i+1)%3]))) for f in faces for i in range(3))
        self.assertTrue(all(n==2 for n in counts.values()))
        self.assertEqual(len(vertices)-len(counts)+len(faces),2)
        self.assertGreaterEqual(vertices[0][2]-vertices[3][2],.39999)
        y,z,slope=original.at_arc(0,refined.body_arc(0))
        self.assertAlmostEqual(refined.surface(0,y),z)
        self.assertLess(abs(slope),math.radians(45))
        with self.assertRaisesRegex(ValueError,'leaves walking shoulder'):refined.surface(0,1.3)

    def test_real_prop_relocation_budget_and_double_sided_geometry_mode(self):
        refined.configure()
        with tempfile.TemporaryDirectory() as d:
            report=original.native_prop(Path(d));data=(Path(d)/'hill-native-feasibility.bin').read_bytes()
        self.assertLess(len(data),0x3FFFC)
        self.assertEqual(report['private_buffers_per_actor_bytes'],4104)
        display=(struct.unpack_from('>I',data,8)[0]&65535)*4
        first,second=struct.unpack_from('>II',data,display+16)
        clear=(~first)&0xFFFFFF
        self.assertEqual(clear&(0x20000|0x600),0x20600)
        self.assertEqual(second,5)
        self.assertEqual(report['resource_head'],0x3FFFC)
        self.assertEqual(report['motion_table_bytes'],61*184*6)

    def test_diagonal_option_rotates_the_whole_prop_and_rejoins_without_new_timing(self):
        for frame in (0,15,30,46,53,54,60):
            angle=diagonal.angle(frame);c,s=math.cos(angle),math.sin(angle)
            for p,q in zip(refined.hill_vertices(frame),diagonal.hill_vertices(frame)):
                self.assertAlmostEqual(q[0],c*p[0]-s*p[1]);self.assertAlmostEqual(q[1],s*p[0]+c*p[1]);self.assertEqual(q[2],p[2])
        self.assertEqual(diagonal.angle(54),0)
        self.assertEqual(diagonal.angle(60),0)
        self.assertEqual(original.DURATION,60)

    def test_direct_feedback_forward_steps_advance_in_facing_direction_and_hold_plants(self):
        carry=[forward.body_y(t) for t in range(61)]
        self.assertTrue(all(b<=a for a,b in zip(carry,carry[1:])))
        self.assertEqual(carry[-1],0)
        for side,start,end in (('R',2,20),('L',22,40)):
            steps=[forward.step(side,t)[0] for t in range(61)]
            self.assertTrue(all(b<=a for a,b in zip(steps,steps[1:])))
            self.assertGreater(steps[0]-steps[-1],.5)
            self.assertEqual(steps[0],steps[start]);self.assertEqual(steps[end],steps[-1])
            self.assertEqual(forward.step(side,start)[1],0)
            self.assertAlmostEqual(forward.step(side,end)[1],0)

    def test_forward_curl_center_goes_down_inward_and_turn_never_unfurls(self):
        centers=[];turns=[]
        for t in range(61):
            q,h,r,turn,amount=forward.shape(t);a=math.atan2(max(0,h),max(q,1e-8))
            centers.append((q+r*math.sin(a),h-r*math.cos(a)));turns.append(turn)
        self.assertTrue(all(b[0]<=a[0] and b[1]<=a[1] for a,b in zip(centers,centers[1:])))
        self.assertTrue(all(b>=a for a,b in zip(turns,turns[1:])))
        self.assertEqual(centers[54],(0,-.18));self.assertEqual(forward.yaw(54),0)


if __name__=='__main__':unittest.main()
