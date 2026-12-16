"""Post-voiceover outro tail invariant checker (default >= 2.0s breathing room)."""

from dataclasses import asdict, dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class OutroTailSpec:
    """Video master duration vs last spoken voiceover end timestamp."""

    video_duration_sec: float
    voiceover_end_sec: float
    min_tail_sec: float = 2.0


@dataclass(frozen=True)
class OutroAuditResult:
    """Result of validating the post-VO outro tail invariant."""

    passed: bool
    video_duration_sec: float
    voiceover_end_sec: float
    actual_tail_sec: float
    min_tail_sec: float
    shortfall_sec: float
    notes: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def audit_outro_tail(spec: OutroTailSpec) -> OutroAuditResult:
    """Enforce that video duration extends at least `min_tail_sec` (default 2.0s) past VO end."""
    if spec.video_duration_sec <= 0.0:
        raise ValueError(f"video_duration_sec must be positive, got {spec.video_duration_sec}")
    if spec.voiceover_end_sec < 0.0:
        raise ValueError(f"voiceover_end_sec must be >= 0.0, got {spec.voiceover_end_sec}")
    if spec.min_tail_sec < 0.0:
        raise ValueError(f"min_tail_sec must be >= 0.0, got {spec.min_tail_sec}")

    tail = round(spec.video_duration_sec - spec.voiceover_end_sec, 4)
    passed = tail >= spec.min_tail_sec - 1e-6
    shortfall = 0.0 if passed else round(spec.min_tail_sec - tail, 4)

    if tail < 0.0:
        notes = f"Voiceover clipped by {-tail:.2f}s past video duration."
    elif passed:
        notes = f"Post-VO outro tail {tail:.2f}s satisfies >= {spec.min_tail_sec:.2f}s invariant."
    else:
        notes = (
            f"Post-VO outro tail {tail:.2f}s is below required {spec.min_tail_sec:.2f}s "
            f"(extend master by {shortfall:.2f}s)."
        )

    return OutroAuditResult(
        passed=passed,
        video_duration_sec=round(spec.video_duration_sec, 4),
        voiceover_end_sec=round(spec.voiceover_end_sec, 4),
        actual_tail_sec=tail,
        min_tail_sec=round(spec.min_tail_sec, 4),
        shortfall_sec=shortfall,
        notes=notes,
    )
