"""Command-line interface for vlm-video-qa-critic."""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .captions import CaptionCue
from .critic import ClosedLoopVideoQACritic, VideoAuditInput
from .geometry import BoundingBox, FrameTelemetry
from .outro import OutroTailSpec
from .schema import export_json_schema, validate_qa_report_schema


def _build_demo_input(defective: bool = False) -> VideoAuditInput:
    if defective:
        frames = [
            FrameTelemetry(
                frame_index=1,
                timestamp_sec=1.5,
                profile_name="feed_4_5_in_9_16",
                face_boxes=[BoundingBox(280, 340, 800, 950)],
                hud_box=BoundingBox(80, 880, 1000, 1090),
                subtitle_box=BoundingBox(90, 1095, 990, 1385),
                min_text_padding_px=10,
                highlight_baseline_delta_px=6,
            )
        ]
        outro = OutroTailSpec(video_duration_sec=28.8, voiceover_end_sec=28.0, min_tail_sec=2.0)
    else:
        frames = [
            FrameTelemetry(
                frame_index=1,
                timestamp_sec=1.5,
                profile_name="feed_4_5_in_9_16",
                face_boxes=[BoundingBox(280, 340, 800, 920)],
                hud_box=BoundingBox(80, 1000, 1000, 1210),
                subtitle_box=BoundingBox(90, 1230, 990, 1515),
                min_text_padding_px=22,
                highlight_baseline_delta_px=1,
            )
        ]
        outro = OutroTailSpec(video_duration_sec=30.5, voiceover_end_sec=28.0, min_tail_sec=2.0)

    captions = [
        CaptionCue(index=1, start_sec=0.2, end_sec=2.1, text="Deterministic QA\nfor mobile video"),
        CaptionCue(index=2, start_sec=2.2, end_sec=4.4, text="Zero face overlap\nin 4:5 safe zones"),
    ]
    return VideoAuditInput(frames=frames, captions=captions, outro=outro)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vlm-video-qa-critic",
        description="Closed-loop video QA validator for safe zones, facial occlusion, captions, and outro tails.",
    )
    parser.add_argument("--demo", action="store_true", help="Run a built-in deterministic audit demonstration.")
    parser.add_argument(
        "--auto-heal",
        action="store_true",
        help="Simulate a defective frame + short outro and demonstrate closed-loop auto-remediation.",
    )
    parser.add_argument("--validate-report", default=None, help="Path to a JSON QA report file to validate.")
    parser.add_argument("--export-schema", action="store_true", help="Print the JSON Schema (Draft 2020-12).")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.export_schema:
        print(json.dumps(export_json_schema(), indent=2))
        return 0

    if args.validate_report:
        raw = json.loads(Path(args.validate_report).read_text(encoding="utf-8"))
        ok, errors = validate_qa_report_schema(raw)
        print(json.dumps({"valid": ok, "errors": errors}, indent=2))
        return 0 if ok else 1

    if args.auto_heal:
        before_input = _build_demo_input(defective=True)
        before_report = ClosedLoopVideoQACritic.evaluate(before_input)
        _, after_report = ClosedLoopVideoQACritic.auto_heal(before_input)
        print(json.dumps({"before": before_report, "after": after_report}, indent=2))
        return 0 if after_report["passed_all"] else 1

    report = ClosedLoopVideoQACritic.evaluate(_build_demo_input(defective=False))
    print(json.dumps(report, indent=2))
    return 0 if report["passed_all"] else 1


if __name__ == "__main__":
    sys.exit(main())
