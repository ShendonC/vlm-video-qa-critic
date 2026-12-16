"""Unit tests for caption line-wrap/duration auditing and post-VO outro tail invariant."""

import unittest

from vlm_video_qa_critic.captions import CaptionAuditPolicy, CaptionCue, audit_captions
from vlm_video_qa_critic.outro import OutroTailSpec, audit_outro_tail


class TestCaptionsAndOutro(unittest.TestCase):
    def test_valid_captions_pass_audit(self) -> None:
        cues = [
            CaptionCue(1, 0.0, 1.8, "Clear mobile pacing\nin two short lines"),
            CaptionCue(2, 1.9, 3.7, "Zero overlap between\nconsecutive cues"),
        ]
        res = audit_captions(cues)
        self.assertTrue(res.passed)
        self.assertEqual(res.total_cues, 2)
        self.assertEqual(res.issues, [])

    def test_caption_auditor_flags_line_wrap_speed_duration_and_overlap(self) -> None:
        cues = [
            CaptionCue(1, 0.0, 0.3, "Too brief"),
            CaptionCue(2, 0.2, 2.0, "Line one\nLine two\nLine three exceeds limit"),
            CaptionCue(
                3,
                2.5,
                3.5,
                "This single line is far too long for a 9:16 mobile container",
            ),
        ]
        res = audit_captions(cues, CaptionAuditPolicy(max_lines=2, max_chars_per_line=32))
        self.assertFalse(res.passed)
        codes = {issue.code for issue in res.issues}
        self.assertIn("DURATION_TOO_SHORT", codes)
        self.assertIn("CUE_OVERLAP", codes)
        self.assertIn("TOO_MANY_LINES", codes)
        self.assertIn("LINE_TOO_LONG", codes)
        self.assertIn("READING_SPEED_TOO_FAST", codes)

    def test_outro_tail_enforces_minimum_two_seconds(self) -> None:
        ok = audit_outro_tail(OutroTailSpec(video_duration_sec=30.0, voiceover_end_sec=28.0))
        self.assertTrue(ok.passed)
        self.assertEqual(ok.actual_tail_sec, 2.0)
        self.assertEqual(ok.shortfall_sec, 0.0)

        short = audit_outro_tail(OutroTailSpec(video_duration_sec=29.2, voiceover_end_sec=28.0))
        self.assertFalse(short.passed)
        self.assertAlmostEqual(short.actual_tail_sec, 1.2, places=3)
        self.assertAlmostEqual(short.shortfall_sec, 0.8, places=3)

        clipped = audit_outro_tail(OutroTailSpec(video_duration_sec=27.5, voiceover_end_sec=28.0))
        self.assertFalse(clipped.passed)
        self.assertIn("clipped", clipped.notes)


if __name__ == "__main__":
    unittest.main()
