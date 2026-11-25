"""Validate saved throw schedules and native stock sprite conversion."""
import unittest
from scripts.boris.lifecycle import schedule,stock_pixels,install_stock

class LifecycleTests(unittest.TestCase):
    def test_release_must_be_unique_integral_and_inside_motion(self):
        for markers in ([],[('RELEASE',0)],[('RELEASE',34)],[('RELEASE',13.5)], [('RELEASE',13),('RELEASE',14)]):
            with self.subTest(markers=markers),self.assertRaises(ValueError):
                schedule('THROW_F',markers,dict(duration_ticks=34))
        self.assertEqual(schedule('THROW_F',[('RELEASE',13)],dict(duration_ticks=34)),dict(RELEASE=13,DURATION=34))
    def test_catch_window_must_close_after_opening(self):
        with self.assertRaises(ValueError):schedule('GRAB',[('CATCH_ON',10),('CATCH_OFF',6)],dict(duration_ticks=24))
    def test_native_ci4_odd_rows_are_swapped_and_palette_is_rgba16(self):
        class Image:
            size=(16,16)
            pixels=[v for y in range(16) for x in range(16) for v in ((1,0,0,1) if x<8 else (0,0,0,0))]
        data,palette=stock_pixels(Image())
        self.assertEqual(data[:8],bytes.fromhex('1111111100000000'))
        self.assertEqual(data[8:16],bytes.fromhex('0000000011111111'))
        self.assertEqual(palette[:4],bytes.fromhex('0000f801'))
        self.assertEqual((len(data),len(palette)),(128,32))

if __name__=='__main__':unittest.main()
