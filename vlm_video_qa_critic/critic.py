"""Closed-loop Video QA Critic orchestrating geometry, captions, outro tail, and auto-remediation."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Tuple

from .captions import CaptionAuditPolicy, CaptionCue, audit_captions
from .geometry import FrameTelemetry, apply_layout_remedy, audit_frame_geometry
from .outro import OutroTailSpec, audit_outro_tail
from .schema import REPORT_SCHEMA_VERSION, validate_qa_report_schema


@dataclass(frozen=True)
class VideoAuditInput:
    """Complete deliverable snapshot evaluated by `ClosedLoopVideoQACritic`."""

    frames: List[FrameTelemetry]
    captions: List[CaptionCue]
    outro: OutroTailSpec
    caption_policy: CaptionAuditPolicy = field(default_factory=CaptionAuditPolicy)


class ClosedLoopVideoQACritic:
    """Evaluates visual geometry, captions, and outro tail invariants with auto-remediation."""

    @staticmethod
    def evaluate(audit_input: VideoAuditInput) -> Dict[str, Any]:
        if not audit_input.frames:
            raise ValueError("VideoAuditInput.frames must contain at least one frame.")

        frame_dicts: List[Dict[str, Any]] = []
        remedies: List[Dict[str, Any]] = []
        passed_checks = 0
        total_checks = 0

        for ft in audit_input.frames:
            res, frame_remedies = audit_frame_geometry(ft)
            frame_dicts.append(asdict(res))
            remedies.extend(frame_remedies)
            checks = (
                res.face_occlusion_clear,
                res.text_box_padding_clear,
                res.underline_highlight_aligned,
                res.product_or_card_uncropped,
                res.safe_zone_and_spacing_clear,
                res.visual_hierarchy_and_centering,
            )
            passed_checks += sum(1 for ok in checks if ok)
            total_checks += len(checks)

        caption_res = audit_captions(audit_input.captions, policy=audit_input.caption_policy)
        total_checks += 1
        if caption_res.passed:
            passed_checks += 1
        else:
            for issue in caption_res.issues:
                remedies.append({"action": "fix_caption", "cue_index": issue.cue_index, "code": issue.code})

        outro_res = audit_outro_tail(audit_input.outro)
        total_checks += 1
        if outro_res.passed:
            passed_checks += 1
        else:
            remedies.append(
                {
                    "action": "extend_outro_tail_sec",
                    "value": outro_res.shortfall_sec,
                    "min_tail_sec": outro_res.min_tail_sec,
                }
            )

        score = int(round((passed_checks / float(total_checks)) * 100.0)) if total_checks else 0
        passed_all = (
            all(f["passed"] for f in frame_dicts)
            and caption_res.passed
            and outro_res.passed
        )

        report: Dict[str, Any] = {
            "schema_version": REPORT_SCHEMA_VERSION,
            "passed_all": passed_all,
            "overall_score": score,
            "frames": frame_dicts,
            "captions": caption_res.to_dict(),
            "outro_tail": outro_res.to_dict(),
            "remedies": remedies,
        }
        valid, errs = validate_qa_report_schema(report)
        if not valid:
            raise RuntimeError(f"Internal QA report schema violation: {errs}")
        return report

    @classmethod
    def auto_heal(cls, audit_input: VideoAuditInput) -> Tuple[VideoAuditInput, Dict[str, Any]]:
        """Apply deterministic layout and outro tail remedies and re-audit in a closed loop."""
        healed_frames = [apply_layout_remedy(ft) for ft in audit_input.frames]
        outro = audit_input.outro
        min_required_dur = outro.voiceover_end_sec + outro.min_tail_sec
        healed_outro = OutroTailSpec(
            video_duration_sec=max(outro.video_duration_sec, min_required_dur),
            voiceover_end_sec=outro.voiceover_end_sec,
            min_tail_sec=outro.min_tail_sec,
        )
        healed_input = VideoAuditInput(
            frames=healed_frames,
            captions=list(audit_input.captions),
            outro=healed_outro,
            caption_policy=audit_input.caption_policy,
        )
        return healed_input, cls.evaluate(healed_input)
