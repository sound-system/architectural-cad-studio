import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

from geometry import aim_vector, equipment_pose, ray_plane, source_receiver

ROOT = Path(__file__).resolve().parent
MODEL = ROOT.parent / "minimal" / "example.json"


class GeometryTests(unittest.TestCase):
    def test_axes(self):
        for a,e,expected in [(0,0,(1,0,0)),(90,0,(0,1,0)),(180,0,(-1,0,0)),
                             (270,0,(0,-1,0)),(0,90,(0,0,1)),(90,-90,(0,0,-1))]:
            for v,x in zip(aim_vector(a,e), expected):
                self.assertAlmostEqual(v,x)

    def test_distance_and_angles(self):
        d = source_receiver((0,0,0),(3,4,0),0,0)
        self.assertAlmostEqual(d["distance_m"],5)
        self.assertAlmostEqual(d["receiver_azimuth_deg"],53.13010235415598)
        self.assertAlmostEqual(d["off_axis_deg"],53.13010235415598)

    def test_behind_axis(self):
        self.assertAlmostEqual(source_receiver((0,0,0),(-1,0,0),0,0)["off_axis_deg"],180)

    def test_vertical_receiver(self):
        d = source_receiver((0,0,0),(0,0,-2),0,-90)
        self.assertIsNone(d["receiver_azimuth_deg"])
        self.assertEqual(d["receiver_elevation_deg"], -90)
        self.assertAlmostEqual(d["off_axis_deg"],0)

    def test_invalid_input(self):
        for receiver in [(0,0,0),(math.inf,0,0),(math.nan,0,0),(True,0,0)]:
            with self.assertRaises(ValueError):
                source_receiver((0,0,0),receiver,0,0)
        for a,e in [(360,0),(-1,0),(0,91)]:
            with self.assertRaises(ValueError):
                aim_vector(a,e)

    def test_flat_ear_plane(self):
        result = ray_plane((0,0,3.2),aim_vector(0,-8),(0,0,1.2),(0,0,1))
        self.assertEqual(result["status"],"hit")
        self.assertAlmostEqual(result["point_m"][0],14.230739444768417)
        self.assertAlmostEqual(result["point_m"][2],1.2)

    def test_raked_ear_plane(self):
        # z=1.2 + 0.2*(x-6); compare only if intersection is on section [6,26].
        result = ray_plane((0,0,3.2),aim_vector(0,-8),(6,0,1.2),(-.2,0,1))
        self.assertEqual(result["status"],"hit")
        self.assertAlmostEqual(result["point_m"][0],9.396817279773725)
        self.assertTrue(6 <= result["point_m"][0] <= 26)
        self.assertAlmostEqual(result["point_m"][2],1.879363455954745)

    def test_ray_no_hit(self):
        for p,d,expected in [((0,0,1),(1,0,0),"parallel"),
                             ((0,0,0),(1,0,0),"coplanar"),
                             ((0,0,1),(0,0,1),"behind")]:
            self.assertEqual(ray_plane(p,d,(0,0,0),(0,0,1))["status"],expected)
        with self.assertRaises(ValueError):
            ray_plane((0,0,1),(0,0,0),(0,0,0),(0,0,1))

    def test_exactly_one_equipment_and_units(self):
        model = json.loads(MODEL.read_text(encoding="utf-8-sig"))
        self.assertEqual(equipment_pose(model,"speaker"),((4,5,2.5),270))
        with self.assertRaises(ValueError):
            equipment_pose(model,"MISSING")
        model["equipment"].append(model["equipment"][-1])
        with self.assertRaises(ValueError):
            equipment_pose(model,"speaker")
        model["coordinate_system"]["length_unit"] = "mm"
        with self.assertRaises(ValueError):
            equipment_pose(model,"speaker")

    def test_cli(self):
        cmd = [sys.executable,str(ROOT/"geometry.py"),"--model",str(MODEL),
               "--equipment-id","speaker","--receiver","4","3","1.2",
               "--elevation-deg","-20","--plane-z","1.2"]
        run = subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        out=json.loads(run.stdout)
        self.assertAlmostEqual(out["distance_m"],math.hypot(2,1.3))
        self.assertEqual(out["axis_plane_intersection"]["status"],"hit")
        bad=subprocess.run(cmd+["--elevation-deg","nan"],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)

if __name__ == "__main__":
    unittest.main()
