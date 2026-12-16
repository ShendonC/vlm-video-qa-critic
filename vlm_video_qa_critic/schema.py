"""Structured JSON report schema definition and strict runtime validator."""

from typing import Any, Dict, List, Tuple

REPORT_SCHEMA_VERSION = "1.0.0"

REQUIRED_FRAME_INVARIANTS = (
    "face_occlusion_clear",
    "text_box_padding_clear",
    "underline_highlight_aligned",
    "product_or_card_uncropped",
    "safe_zone_and_spacing_clear",
    "visual_hierarchy_and_centering",
)


def validate_qa_report_schema(data: Any) -> Tuple[bool, List[str]]:
    """Validate that a QA report dict strictly conforms to the closed-loop schema."""
    errors: List[str] = []
    if not isinstance(data, dict):
        return False, ["Report root must be a JSON object/dict."]

    if not isinstance(data.get("schema_version"), str) or not data["schema_version"]:
        errors.append("Missing or non-string 'schema_version'.")

    if not isinstance(data.get("passed_all"), bool):
        errors.append("Missing or non-boolean 'passed_all'.")

    score = data.get("overall_score")
    if not isinstance(score, (int, float)) or isinstance(score, bool) or not (0 <= score <= 100):
        errors.append("Invalid 'overall_score' (must be numeric in 0..100).")

    frames = data.get("frames")
    if not isinstance(frames, list) or not frames:
        errors.append("'frames' must be a non-empty list.")
    else:
        for idx, frame in enumerate(frames):
            if not isinstance(frame, dict):
                errors.append(f"frames[{idx}] must be an object.")
                continue
            if not isinstance(frame.get("passed"), bool):
                errors.append(f"frames[{idx}] missing boolean 'passed'.")
            for inv in REQUIRED_FRAME_INVARIANTS:
                if not isinstance(frame.get(inv), bool):
                    errors.append(f"frames[{idx}] missing boolean invariant '{inv}'.")

    captions = data.get("captions")
    if not isinstance(captions, dict):
        errors.append("Missing or non-object 'captions' section.")
    else:
        if not isinstance(captions.get("passed"), bool):
            errors.append("captions.passed must be boolean.")
        if not isinstance(captions.get("issues"), list):
            errors.append("captions.issues must be a list.")

    outro = data.get("outro_tail")
    if not isinstance(outro, dict):
        errors.append("Missing or non-object 'outro_tail' section.")
    else:
        if not isinstance(outro.get("passed"), bool):
            errors.append("outro_tail.passed must be boolean.")
        actual = outro.get("actual_tail_sec")
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            errors.append("outro_tail.actual_tail_sec must be numeric.")

    if not isinstance(data.get("remedies"), list):
        errors.append("'remedies' must be a list.")

    return len(errors) == 0, errors


def export_json_schema() -> Dict[str, Any]:
    """Return a JSON Schema (Draft 2020-12) description of the QA report contract."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "ClosedLoopVideoQAReport",
        "type": "object",
        "required": [
            "schema_version",
            "passed_all",
            "overall_score",
            "frames",
            "captions",
            "outro_tail",
            "remedies",
        ],
        "properties": {
            "schema_version": {"type": "string", "const": REPORT_SCHEMA_VERSION},
            "passed_all": {"type": "boolean"},
            "overall_score": {"type": "integer", "minimum": 0, "maximum": 100},
            "frames": {
                "type": "array",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "required": ["frame_index", "timestamp_sec", "passed", *REQUIRED_FRAME_INVARIANTS],
                    "properties": {
                        "frame_index": {"type": "integer", "minimum": 0},
                        "timestamp_sec": {"type": "number", "minimum": 0},
                        "passed": {"type": "boolean"},
                        **{inv: {"type": "boolean"} for inv in REQUIRED_FRAME_INVARIANTS},
                    },
                },
            },
            "captions": {
                "type": "object",
                "required": ["passed", "total_cues", "issues"],
                "properties": {
                    "passed": {"type": "boolean"},
                    "total_cues": {"type": "integer", "minimum": 0},
                    "issues": {"type": "array"},
                },
            },
            "outro_tail": {
                "type": "object",
                "required": ["passed", "actual_tail_sec", "min_tail_sec"],
                "properties": {
                    "passed": {"type": "boolean"},
                    "actual_tail_sec": {"type": "number"},
                    "min_tail_sec": {"type": "number", "minimum": 0},
                },
            },
            "remedies": {"type": "array"},
        },
    }
