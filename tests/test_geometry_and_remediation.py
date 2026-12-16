"""Unit tests for 9:16 / 4:5 safe-zone geometry, facial occlusion, and layout auto-remediation."""

import unittest

from vlm_video_qa_critic.geometry import (
    SAFE_ZONE_PROFILES,
    BoundingBox,
    FrameTelemetry,
    apply_layout_remedy,
    audit_frame_geometry,
)


class TestGeometryAndRemediation(unittest.TestCase):
    def test_clean_frame_passes_4_5_in_9_16_profile(self) -> None:
        ft = FrameTelemetry(
            frame_index=0,
            timestamp_sec=1.0,
            profile_name="feed_4_5_in_9_16",
            face_boxes=[BoundingBox(280, 340, 800, 920)],
            hud_box=BoundingBox(80, 1000, 1000, 1210),
            subtitle_box=BoundingBox(90, 1230, 990, 1515),
            min_text_padding_px=22,
            highlight_baseline_delta_px=1,
        )
        res, remedies = audit_frame_geometry(ft)
        self.assertTrue(res.passed)
        self.assertEqual(remedies, [])

    def test_detects_face_occlusion_cramped_gap_and_auto_heals(self) -> None:
        defective = FrameTelemetry(
            frame_index=5,
            timestamp_sec=2.5,
            profile_name="feed_4_5_in_9_16",
            face_boxes=[BoundingBox(280, 340, 800, 950)],
            hud_box=BoundingBox(80, 880, 1000, 1090),
            subtitle_box=BoundingBox(90, 1095, 990, 1385),
            min_text_padding_px=10,
            highlight_baseline_delta_px=6,
        )
        res_bad, remedies = audit_frame_geometry(defective)
        self.assertFalse(res_bad.passed)
        self.assertFalse(res_bad.face_occlusion_clear)
        self.assertFalse(res_bad.text_box_padding_clear)
        self.assertFalse(res_bad.underline_highlight_aligned)
        self.assertFalse(res_bad.safe_zone_and_spacing_clear)
        self.assertGreaterEqual(len(remedies), 4)

        healed = apply_layout_remedy(defective)
        res_ok, remedies_after = audit_frame_geometry(healed)
        self.assertTrue(res_ok.passed, f"Expected healed frame to pass: {res_ok}")
        self.assertEqual(remedies_after, [])

    def test_mobile_9_16_safe_zone_rejects_bottom_chrome_overflow(self) -> None:
        ft = FrameTelemetry(
            frame_index=2,
            timestamp_sec=4.0,
            profile_name="mobile_9_16",
            face_boxes=[BoundingBox(300, 260, 780, 760)],
            hud_box=BoundingBox(80, 900, 1000, 1100),
            subtitle_box=BoundingBox(90, 1450, 990, 1750),  # exceeds mobile_9_16 safe_y_max=1580
        )
        res, _ = audit_frame_geometry(ft)
        self.assertFalse(res.safe_zone_and_spacing_clear)
        self.assertFalse(res.passed)

    def test_bounding_box_intersection_and_validation(self) -> None:
        a = BoundingBox(0, 0, 100, 100)
        b = BoundingBox(50, 50, 150, 150)
        self.assertEqual(a.intersection_area(b), 2500)
        self.assertTrue(a.intersects(b))
        self.assertIn("broadcast_16_9", SAFE_ZONE_PROFILES)
        with self.assertRaises(ValueError):
            BoundingBox(100, 0, 50, 100)


if __name__ == "__main__":
    unittest.main()
