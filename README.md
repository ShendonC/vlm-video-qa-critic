<p align="center">
  <img src="docs/assets/vlm-video-qa-critic_header.png" alt="vlm-video-qa-critic" width="840" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-0D0F1A?style=for-the-badge&logo=python&logoColor=F43F5E" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Dependencies-Zero%20(Stdlib)-0D0F1A?style=for-the-badge&color=34D399" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/JSON%20Schema-Draft%202020--12-0D0F1A?style=for-the-badge&color=F43F5E" alt="JSON Schema Draft 2020-12" />
  <img src="https://img.shields.io/badge/Tests-10%2F10%20Offline-0D0F1A?style=for-the-badge&color=38BDF8" alt="10/10 Offline Tests" />
  <img src="https://img.shields.io/badge/License-MIT-0D0F1A?style=for-the-badge&color=F8FAFC" alt="MIT License" />
</p>

**vlm-video-qa-critic** is a zero-dependency Python closed-loop video QA validator and VLM JSON report schema engine. It enforces `9:16`, `4:5`, and `16:9` safe-zone geometry, facial occlusion clearance, caption line-wrap and reading-speed budgets, and post-voiceover outro tails (`>= 2.0s`), paired with deterministic auto-remediation (`ClosedLoopVideoQACritic.auto_heal`) before final render delivery.

---

## Closed-Loop Architecture

<p align="center">
  <img src="docs/assets/qa_critic_loop.png" alt="Closed-Loop QA Evaluation and Auto-Remediation Architecture" width="880" />
</p>

Every evaluation returns a strict Draft 2020-12 schema-validated JSON report (`schema_version: "1.0.0"`) with an integer `overall_score` (`0..100`), per-frame boolean invariants, caption issue codes, outro shortfall telemetry, and machine-actionable `remedies[]`.

---

## Enforced QA Invariants

| Category | Invariant / Rule | Default Threshold |
| :--- | :--- | :--- |
| **Geometry** | `face_occlusion_clear` | Zero overlap with `face_boxes` + `12px` clearance margin |
| **Geometry** | `text_box_padding_clear` | Internal typography padding `>= 16px` |
| **Geometry** | `underline_highlight_aligned` | Kinetic highlight baseline drift `<= 3px` |
| **Geometry** | `product_or_card_uncropped` | Horizontal canvas bleed margin `>= 24px` (within canvas height) |
| **Geometry** | `safe_zone_and_spacing_clear` | Inside profile safe bounds + `>= 12px` HUD-to-subtitle vertical gap |
| **Geometry** | `visual_hierarchy_and_centering` | Optical horizontal centering within `<= 4.0px` of canvas center |
| **Captions** | Line wrap, pacing & overlap | `<= 2` lines, `<= 32` chars/line, `0.60s–5.50s` duration, `<= 22.0` chars/sec, zero cue overlap |
| **Outro** | Post-voiceover breathing room | `video_duration_sec - voiceover_end_sec >= 2.0s` |

### Built-In Safe-Zone Profiles

| Profile | Canvas | Safe Horizontal (`X`) | Safe Vertical (`Y`) | Use Case |
| :--- | :---: | :---: | :---: | :--- |
| `mobile_9_16` | `1080 × 1920` | `48 .. 1032` | `220 .. 1580` | Vertical short-form with top status & bottom chrome clearance |
| `feed_4_5_in_9_16` | `1080 × 1920` | `48 .. 1032` | `305 .. 1615` | Centered `4:5` feed-safe crop envelope inside a `9:16` master |
| `broadcast_16_9` | `1920 × 1080` | `96 .. 1824` | `54 .. 1026` | Widescreen broadcast `90%` inner title-safe envelope |

---

## Quick Start

### Install (Zero External Dependencies)

```bash
pip install -e .
```

### CLI Commands

Run a passing audit demo, simulate a defective frame + closed-loop auto-heal, export the Draft 2020-12 JSON Schema, or gate an external VLM report file:

```bash
python -m vlm_video_qa_critic --demo
python -m vlm_video_qa_critic --auto-heal
python -m vlm_video_qa_critic --export-schema
python -m vlm_video_qa_critic --validate-report path/to/qa_report.json
```

*(Also available via the installed console script `vlm-video-qa-critic`.)*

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

To repair a failing layout and short outro in a closed loop:

```python
healed_input, healed_report = ClosedLoopVideoQACritic.auto_heal(defective_input)
assert healed_report["passed_all"] is True
```

---

## Project Structure

- `vlm_video_qa_critic/geometry.py` — `BoundingBox`, `SAFE_ZONE_PROFILES`, `audit_frame_geometry()`, and `apply_layout_remedy()`.
- `vlm_video_qa_critic/captions.py` — `CaptionCue`, `CaptionAuditPolicy`, and `audit_captions()` (wrap, duration, CPS, overlap checks).
- `vlm_video_qa_critic/outro.py` — `OutroTailSpec` and `audit_outro_tail()` post-VO breathing room validator.
- `vlm_video_qa_critic/schema.py` — Draft 2020-12 JSON Schema exporter (`export_json_schema`) and strict runtime validator (`validate_qa_report_schema`).
- `vlm_video_qa_critic/critic.py` — `ClosedLoopVideoQACritic.evaluate()` and `.auto_heal()` orchestrator.
- `vlm_video_qa_critic/cli.py` — Command-line entrypoint (`--demo`, `--auto-heal`, `--export-schema`, `--validate-report`).
- `tests/` — 10 offline unit tests covering geometry, auto-remediation, captions, outro tails, schema validation, and CLI flows.

---

## Running Tests

All unit tests run offline using only the Python standard library:

```bash
python -m unittest discover -s tests -v
```

---

## License

MIT — see [LICENSE](LICENSE).
