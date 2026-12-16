"""Caption line-wrap, pacing, overlap, and display duration auditor."""

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Sequence


@dataclass(frozen=True)
class CaptionCue:
    """Single rendered subtitle or kinetic caption segment."""

    index: int
    start_sec: float
    end_sec: float
    text: str

    @property
    def duration_sec(self) -> float:
        return round(self.end_sec - self.start_sec, 4)


@dataclass(frozen=True)
class CaptionAuditPolicy:
    """Configurable readability and line-wrap thresholds for mobile and widescreen captions."""

    max_lines: int = 2
    max_chars_per_line: int = 32
    min_duration_sec: float = 0.60
    max_duration_sec: float = 5.50
    max_chars_per_sec: float = 22.0
    allow_overlaps: bool = False


@dataclass(frozen=True)
class CaptionIssue:
    """Structured caption QA violation emitted by `audit_captions`."""

    cue_index: int
    code: str
    message: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CaptionAuditResult:
    """Aggregate caption audit summary."""

    passed: bool
    total_cues: int
    issues: List[CaptionIssue] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "total_cues": self.total_cues,
            "issues": [issue.to_dict() for issue in self.issues],
        }


def audit_captions(
    cues: Sequence[CaptionCue],
    policy: CaptionAuditPolicy = CaptionAuditPolicy(),
) -> CaptionAuditResult:
    """Audit caption cues for line-wrap bounds, duration windows, reading speed, and overlaps."""
    issues: List[CaptionIssue] = []
    ordered = sorted(cues, key=lambda c: (c.start_sec, c.index))

    prev_end: float | None = None
    for cue in ordered:
        lines = [line.strip() for line in cue.text.splitlines() if line.strip()]
        if not lines:
            issues.append(CaptionIssue(cue.index, "EMPTY_CAPTION", "Caption text is empty."))
            continue

        if len(lines) > policy.max_lines:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "TOO_MANY_LINES",
                    f"Caption wraps to {len(lines)} lines (max {policy.max_lines}).",
                )
            )

        longest_line = max(len(line) for line in lines)
        if longest_line > policy.max_chars_per_line:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "LINE_TOO_LONG",
                    f"Line length {longest_line} chars exceeds max {policy.max_chars_per_line}.",
                )
            )

        dur = cue.end_sec - cue.start_sec
        if dur <= 0.0:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "INVALID_TIMING",
                    f"end_sec ({cue.end_sec}) must exceed start_sec ({cue.start_sec}).",
                )
            )
            continue

        if dur < policy.min_duration_sec:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "DURATION_TOO_SHORT",
                    f"Duration {dur:.2f}s is below minimum {policy.min_duration_sec:.2f}s.",
                )
            )
        if dur > policy.max_duration_sec:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "DURATION_TOO_LONG",
                    f"Duration {dur:.2f}s exceeds maximum {policy.max_duration_sec:.2f}s.",
                )
            )

        total_chars = sum(len(line) for line in lines)
        cps = total_chars / dur
        if cps > policy.max_chars_per_sec:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "READING_SPEED_TOO_FAST",
                    f"Reading speed {cps:.1f} chars/sec exceeds max {policy.max_chars_per_sec:.1f}.",
                )
            )

        if not policy.allow_overlaps and prev_end is not None and cue.start_sec < prev_end - 1e-4:
            issues.append(
                CaptionIssue(
                    cue.index,
                    "CUE_OVERLAP",
                    f"Caption starts at {cue.start_sec:.3f}s before previous cue ended at {prev_end:.3f}s.",
                )
            )
        prev_end = max(prev_end, cue.end_sec) if prev_end is not None else cue.end_sec

    return CaptionAuditResult(
        passed=len(issues) == 0,
        total_cues=len(ordered),
        issues=issues,
    )
