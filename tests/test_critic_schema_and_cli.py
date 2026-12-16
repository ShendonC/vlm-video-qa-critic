"""Unit tests for ClosedLoopVideoQACritic, JSON report schema validation, and CLI."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from vlm_video_qa_critic.captions import CaptionCue
from vlm_video_qa_critic.cli import main as cli_main
from vlm_video_qa_critic.critic import ClosedLoopVideoQACritic, VideoAuditInput
from vlm_video_qa_critic.geometry import BoundingBox, FrameTelemetry
from vlm_video_qa_critic.outro import OutroTailSpec
from vlm_video_qa_critic.schema import export_json_schema, validate_qa_report_schema


class TestCriticSchemaAndCLI(unittest.TestCase):
    def test_closed_loop_auto_heal_repairs_defective_video_to_100(self) -> None:
        defective_input = VideoAuditInput(
            frames=[
                FrameTelemetry(
                    frame_index=1,
                    timestamp_sec=2.0,
                    face_boxes=[BoundingBox(280, 340, 800, 950)],
                    hud_box=BoundingBox(80, 880, 1000, 1090),
                    subtitle_box=BoundingBox(90, 1095, 990, 1385),
                    min_text_padding_px=10,
                    highlight_baseline_delta_px=6,
                )
            ],
            captions=[CaptionCue(1, 0.2, 2.2, "Clean two-line\ncaption sample")],
            outro=OutroTailSpec(video_duration_sec=28.5, voiceover_end_sec=28.0, min_tail_sec=2.0),
        )
        before = ClosedLoopVideoQACritic.evaluate(defective_input)
        self.assertFalse(before["passed_all"])
        self.assertLess(before["overall_score"], 100)
        self.assertTrue(any(r.get("action") == "extend_outro_tail_sec" for r in before["remedies"]))

        _, after = ClosedLoopVideoQACritic.auto_heal(defective_input)
        self.assertTrue(after["passed_all"])
        self.assertEqual(after["overall_score"], 100)
        self.assertEqual(after["remedies"], [])
        self.assertGreaterEqual(after["outro_tail"]["actual_tail_sec"], 2.0)

    def test_schema_validator_rejects_malformed_reports(self) -> None:
        ok, errs = validate_qa_report_schema("not_a_dict")
        self.assertFalse(ok)
        self.assertTrue(errs)

        bad_payload = {"schema_version": 1, "passed_all": "yes", "overall_score": 150, "frames": [{}]}
        ok2, errs2 = validate_qa_report_schema(bad_payload)
        self.assertFalse(ok2)
        self.assertGreaterEqual(len(errs2), 5)

        schema_doc = export_json_schema()
        self.assertEqual(schema_doc["title"], "ClosedLoopVideoQAReport")

    def test_cli_demo_auto_heal_and_validate_report(self) -> None:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = cli_main(["--auto-heal"])
        self.assertEqual(rc, 0)
        payload = json.loads(buf.getvalue())
        self.assertFalse(payload["before"]["passed_all"])
        self.assertTrue(payload["after"]["passed_all"])

        with tempfile.TemporaryDirectory() as tmpdir:
            report_file = Path(tmpdir) / "report.json"
            report_file.write_text(json.dumps(payload["after"]), encoding="utf-8")
            val_buf = io.StringIO()
            with contextlib.redirect_stdout(val_buf):
                rc_val = cli_main(["--validate-report", str(report_file)])
            self.assertEqual(rc_val, 0)
            self.assertTrue(json.loads(val_buf.getvalue())["valid"])


if __name__ == "__main__":
    unittest.main()
