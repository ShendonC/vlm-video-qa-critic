# vlm-video-qa-critic

Zero-dependency Python closed-loop video QA validator and VLM report schema engine. Enforces 9:16 and 4:5 mobile safe-zone geometry, facial occlusion clearance, caption line-wrap and reading-speed budgets, and post-voiceover outro tails (`>= 2.0s`), with deterministic auto-remediation before final render delivery.

## Architecture

```mermaid
flowchart LR
    IN["VideoAuditInput<br/>Frames + Captions + Outro"] --> GEO["Geometry & Safe-Zone Engine<br/>9:16 · 4:5 · 16:9 · Face Clearance"]
    IN --> CAP["Caption Auditor<br/>Line Wrap · CPS · Duration · Overlaps"]
    IN --> OUT["Outro Tail Checker<br/>post_vo_tail >= 2.0s"]
    GEO --> REP["Structured JSON QA Report<br/>Score 0..100 + Schema Gate"]
    CAP --> REP
    OUT --> REP
    REP -->|"passed_all = false"| HEAL["Closed-Loop Auto-Remediation<br/>Shift HUD · Fix Padding · Extend Tail"]
    HEAL --> IN
    REP -->|"passed_all = true (100/100)"| SHIP["Approved Render Deliverable"]
```

## Enforced QA Invariants

| Category | Invariant | Default Threshold |
|---|---|---|
| Geometry | `face_occlusion_clear` | Zero overlap with `face_boxes` + `12px` clearance margin |
| Geometry | `text_box_padding_clear` | Internal typography padding `>= 16px` |
| Geometry | `underline_highlight_aligned` | Kinetic highlight baseline drift `<= 3px` |
| Geometry | `product_or_card_uncropped` | Minimum `24px` horizontal canvas bleed margin |
| Geometry | `safe_zone_and_spacing_clear` | Inside `mobile_9_16` / `feed_4_5_in_9_16` / `broadcast_16_9` + `>= 12px` HUD-to-subtitle gap |
| Geometry | `visual_hierarchy_and_centering` | Optical horizontal centering within `<= 4px` |
| Captions | Line wrap & pacing | `<= 2` lines, `<= 32` chars/line, `0.60s..5.50s` duration, `<= 22` chars/sec, zero overlap |
| Outro | Post-VO breathing room | `video_duration_sec - voiceover_end_sec >= 2.0s` |

## Quick Start

### Run Built-In Audit & Closed-Loop Auto-Heal Demo

```bash
python -m vlm_video_qa_critic --demo
python -m vlm_video_qa_critic --auto-heal
```

### Export JSON Schema or Validate an Existing Report

```bash
python -m vlm_video_qa_critic --export-schema
python -m vlm_video_qa_critic --validate-report path/to/qa_report.json
```

### Python Library Usage

```python
from vlm_video_qa_critic import (
    BoundingBox,
    CaptionCue,
    ClosedLoopVideoQACritic,
    FrameTelemetry,
    OutroTailSpec,
    VideoAuditInput,
)

audit_input = VideoAuditInput(
    frames=[
        FrameTelemetry(
            frame_index=1,
            timestamp_sec=1.5,
            profile_name="feed_4_5_in_9_16",
            face_boxes=[BoundingBox(280, 340, 800, 920)],
            hud_box=BoundingBox(80, 1000, 1000, 1210),
            subtitle_box=BoundingBox(90, 1230, 990, 1515),
        )
    ],
    captions=[CaptionCue(1, 0.2, 2.1, "Deterministic QA\nfor mobile video")],
    outro=OutroTailSpec(video_duration_sec=30.5, voiceover_end_sec=28.0),
)

report = ClosedLoopVideoQACritic.evaluate(audit_input)
assert report["passed_all"] is True
assert report["overall_score"] == 100
```

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT License. See [LICENSE](LICENSE).
